import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urljoin, urlparse
import logging

import requests
import feedparser
from flask import Flask, request, jsonify, make_response
from bs4 import BeautifulSoup
from jinja2 import Template
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# HTML template for the bulletin
BULLETIN_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Custom Bulletin</title>
    <style>
        @page {
            size: A4;
            margin: 2cm;
        }
        
        body {
            font-family: 'Times New Roman', 'Georgia', serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 0;
        }
        
        .cover-page {
            text-align: center;
            margin-bottom: 50px;
            page-break-after: always;
        }
        
        .cover-title {
            font-size: 48px;
            font-weight: bold;
            margin-bottom: 20px;
            color: #2c3e50;
        }
        
        .cover-date {
            font-size: 24px;
            color: #7f8c8d;
        }
        
        h2 {
            font-size: 32px;
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-top: 40px;
            margin-bottom: 30px;
            page-break-before: auto;
        }
        
        h3 {
            font-size: 24px;
            color: #34495e;
            margin-top: 30px;
            margin-bottom: 10px;
        }
        
        .byline {
            font-style: italic;
            color: #7f8c8d;
            margin-bottom: 15px;
            font-size: 14px;
        }
        
        .content {
            margin-bottom: 40px;
            text-align: justify;
        }
        
        .content img {
            max-width: 100%;
            height: auto;
            display: block;
            margin: 20px auto;
            border-radius: 5px;
        }
        
        .content p {
            margin-bottom: 15px;
        }
        
        .content a {
            color: #3498db;
            text-decoration: none;
        }
        
        .content a:hover {
            text-decoration: underline;
        }
        
        .content blockquote {
            border-left: 4px solid #3498db;
            padding-left: 20px;
            margin: 20px 0;
            font-style: italic;
            color: #555;
        }
        
        .content code {
            background-color: #f8f9fa;
            padding: 2px 4px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }
        
        .content pre {
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
            font-family: 'Courier New', monospace;
        }
        
        .article-separator {
            border-bottom: 1px solid #ecf0f1;
            margin: 30px 0;
        }
    </style>
</head>
<body>
    <div class="cover-page">
        <div class="cover-title">Custom Bulletin</div>
        <div class="cover-date">{{ date }}</div>
    </div>
    
    {% for section_name, articles in sections.items() %}
    <h2>{{ section_name }}</h2>
    {% for article in articles %}
    <div class="article">
        <h3>{{ article.title }}</h3>
        <div class="byline">{{ article.published }}</div>
        <div class="content">{{ article.content|safe }}</div>
        {% if not loop.last %}<div class="article-separator"></div>{% endif %}
    </div>
    {% endfor %}
    {% endfor %}
</body>
</html>
"""


def parse_opml(opml_content):
    """Parse OPML content and extract feed URLs with section names."""
    feeds = []
    try:
        root = ET.fromstring(opml_content)
        
        # Find all outline elements
        for outline in root.findall('.//outline'):
            # Check if this is a feed (has xmlUrl)
            xml_url = outline.get('xmlUrl')
            if xml_url:
                # Get section name from parent or use title
                section = outline.get('title', 'General')
                feeds.append([section, xml_url])
            else:
                # This might be a category/section
                section_title = outline.get('title', 'General')
                # Look for feeds within this section
                for sub_outline in outline.findall('.//outline'):
                    sub_xml_url = sub_outline.get('xmlUrl')
                    if sub_xml_url:
                        feeds.append([section_title, sub_xml_url])
    except ET.ParseError as e:
        logger.error(f"Error parsing OPML: {e}")
        raise ValueError(f"Invalid OPML format: {e}")
    
    return feeds


def fetch_feed(feed_url, limit=10):
    """Fetch and parse RSS feed, returning latest entries."""
    try:
        logger.info(f"Fetching feed: {feed_url}")
        response = requests.get(feed_url, timeout=30)
        response.raise_for_status()
        
        feed = feedparser.parse(response.content)
        
        if hasattr(feed, 'bozo') and feed.bozo:
            logger.warning(f"Feed parsing warning for {feed_url}: {getattr(feed, 'bozo_exception', 'Unknown error')}")
        
        entries = []
        for entry in feed.entries[:limit]:
            # Get published date
            published = "Unknown date"
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6]).strftime("%B %d, %Y")
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6]).strftime("%B %d, %Y")
            
            # Get article URL
            link = getattr(entry, 'link', '')
            
            entries.append({
                'title': getattr(entry, 'title', 'Untitled'),
                'link': link,
                'published': published,
                'summary': getattr(entry, 'summary', '')
            })
        
        return entries
    
    except Exception as e:
        logger.error(f"Error fetching feed {feed_url}: {e}")
        return []


def clean_html_content(html_content, base_url=""):
    """Clean HTML content using BeautifulSoup."""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove unwanted elements
        for tag in soup.find_all(['script', 'style', 'iframe', 'noscript', 'nav', 'header', 'footer', 'aside']):
            tag.decompose()
        
        # Process images
        for img in soup.find_all('img'):
            # Handle srcset attribute
            srcset = img.get('srcset')
            if srcset:
                # Look for URL containing "w_640"
                srcset_urls = [url.strip().split()[0] for url in srcset.split(',')]
                w640_url = next((url for url in srcset_urls if 'w_640' in url), None)
                if w640_url:
                    img['src'] = w640_url
                    del img['srcset']
            
            # Make image URLs absolute
            src = img.get('src')
            if src and base_url:
                img['src'] = urljoin(base_url, src)
            
            # Add alt text if missing
            if not img.get('alt'):
                img['alt'] = 'Image'
        
        # Make all links absolute
        for link in soup.find_all('a', href=True):
            if base_url:
                link['href'] = urljoin(base_url, link['href'])
        
        # Find body content or use the whole soup if no body
        body = soup.find('body')
        if body:
            return str(body.decode_contents())
        else:
            return str(soup)
    
    except Exception as e:
        logger.error(f"Error cleaning HTML: {e}")
        return html_content


def fetch_article_content(url):
    """Fetch and clean the full HTML content of an article."""
    try:
        logger.info(f"Fetching article: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        return clean_html_content(response.text, url)
    
    except Exception as e:
        logger.error(f"Error fetching article {url}: {e}")
        return f"<p>Could not fetch article content from {url}</p>"


def deduplicate_articles(all_articles):
    """Remove duplicate articles based on URL."""
    seen_urls = set()
    unique_articles = []
    
    for article in all_articles:
        url = article.get('link', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_articles.append(article)
    
    return unique_articles


@app.route('/bulletin', methods=['POST'])
def generate_bulletin():
    """Generate bulletin from OPML file or JSON feeds."""
    try:
        feeds = []
        
        # Check if OPML file was uploaded
        if 'opml' in request.files:
            opml_file = request.files['opml']
            if opml_file.filename:
                opml_content = opml_file.read().decode('utf-8')
                feeds = parse_opml(opml_content)
        
        # Check for JSON data
        elif request.is_json:
            data = request.get_json()
            feeds = data.get('feeds', [])
        
        else:
            return jsonify({'error': 'No OPML file or JSON feeds provided'}), 400
        
        if not feeds:
            return jsonify({'error': 'No feeds found in the provided data'}), 400
        
        logger.info(f"Processing {len(feeds)} feeds")
        
        # Collect all articles
        all_articles = []
        sections = {}
        
        for section_name, feed_url in feeds:
            logger.info(f"Processing section: {section_name}")
            
            # Fetch feed entries
            entries = fetch_feed(feed_url)
            
            if not entries:
                continue
            
            # Process each entry
            section_articles = []
            for entry in entries:
                # Fetch full article content
                if entry['link']:
                    content = fetch_article_content(entry['link'])
                else:
                    content = entry['summary']
                
                article = {
                    'title': entry['title'],
                    'link': entry['link'],
                    'published': entry['published'],
                    'content': content
                }
                
                all_articles.append(article)
                section_articles.append(article)
            
            if section_articles:
                sections[section_name] = section_articles
        
        # Deduplicate articles
        all_articles = deduplicate_articles(all_articles)
        logger.info(f"Total unique articles: {len(all_articles)}")
        
        # Update sections with deduplicated articles
        deduplicated_sections = {}
        for section_name, section_articles in sections.items():
            deduplicated_articles = [
                article for article in section_articles 
                if article in all_articles
            ]
            if deduplicated_articles:
                deduplicated_sections[section_name] = deduplicated_articles
        
        # Render HTML
        template = Template(BULLETIN_TEMPLATE)
        html_content = template.render(
            date=datetime.now().strftime("%B %d, %Y"),
            sections=deduplicated_sections
        )
        
        # Convert to PDF
        logger.info("Converting HTML to PDF")
        font_config = FontConfiguration()
        html_doc = HTML(string=html_content)
        pdf_bytes = html_doc.write_pdf(font_config=font_config)
        
        # Return PDF as attachment
        response = make_response(pdf_bytes)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = 'attachment; filename=bulletin.pdf'
        
        return response
    
    except Exception as e:
        logger.error(f"Error generating bulletin: {e}")
        return jsonify({'error': f'Failed to generate bulletin: {str(e)}'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)