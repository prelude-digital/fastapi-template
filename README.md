# Flask Bulletin Generator

A Flask-based web service that generates PDF bulletins from RSS feeds. The service can accept either OPML files or JSON data containing feed URLs, processes the feeds to extract articles, fetches full article content, and generates a beautifully formatted PDF bulletin.

## Features

- **OPML Support**: Upload OPML files containing organized RSS feed collections
- **JSON API**: Submit feed lists via JSON for programmatic access
- **Full Article Content**: Downloads and cleans full article HTML content
- **Deduplication**: Removes duplicate articles based on URL
- **Beautiful PDF Output**: Professional-looking PDF with serif fonts and clean formatting
- **Error Handling**: Robust error handling for network issues and malformed feeds

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python app.py
```

The service will start on `http://localhost:5000`

## Usage

### Method 1: Upload OPML File

Upload an OPML file using multipart/form-data:

```bash
curl -X POST \
  -F "opml=@feeds.opml" \
  http://localhost:5000/bulletin \
  --output bulletin.pdf
```

### Method 2: JSON API

Send feed data as JSON:

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "feeds": [
      ["Technology", "https://feeds.feedburner.com/TechCrunch"],
      ["News", "https://rss.cnn.com/rss/edition.rss"],
      ["Science", "https://feeds.feedburner.com/oreilly/radar"]
    ]
  }' \
  http://localhost:5000/bulletin \
  --output bulletin.pdf
```

## API Endpoints

### POST /bulletin

Generates a PDF bulletin from RSS feeds.

**Request formats:**

1. **OPML Upload**: 
   - Content-Type: `multipart/form-data`
   - Field name: `opml`
   - File: OPML file containing RSS feeds

2. **JSON Data**:
   - Content-Type: `application/json`
   - Body: `{"feeds": [["Section Name", "RSS URL"], ...]}`

**Response:**
- Success: PDF file with Content-Type: `application/pdf`
- Error: JSON error message with appropriate HTTP status code

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.123456"
}
```

## OPML Format Example

```xml
<?xml version="1.0" encoding="UTF-8"?>
<opml version="1.0">
  <head>
    <title>My RSS Feeds</title>
  </head>
  <body>
    <outline title="Technology">
      <outline title="TechCrunch" xmlUrl="https://feeds.feedburner.com/TechCrunch"/>
      <outline title="Ars Technica" xmlUrl="http://feeds.arstechnica.com/arstechnica/index"/>
    </outline>
    <outline title="News">
      <outline title="BBC News" xmlUrl="http://feeds.bbci.co.uk/news/rss.xml"/>
      <outline title="Reuters" xmlUrl="https://www.reutersagency.com/feed/?best-topics=tech"/>
    </outline>
  </body>
</opml>
```

## PDF Output Features

The generated PDF includes:

- **Cover Page**: Title "Custom Bulletin" with current date
- **Section Organization**: Articles grouped by section with clear headings
- **Article Details**: Title, publication date, and full cleaned content
- **Professional Styling**: Serif fonts, proper margins, and clean layout
- **Image Handling**: Optimized image display with preference for 640px width images
- **Link Preservation**: All links are maintained and properly formatted

## Content Processing

The service performs several content processing steps:

1. **Feed Parsing**: Extracts latest 10 articles from each RSS feed
2. **Content Fetching**: Downloads full HTML content for each article
3. **HTML Cleaning**: Removes scripts, styles, and unwanted elements
4. **Image Optimization**: Processes srcset attributes to select optimal image sizes
5. **Deduplication**: Removes duplicate articles based on URL
6. **PDF Generation**: Renders content into a professional PDF layout

## Error Handling

The service handles various error conditions gracefully:

- Invalid OPML format
- Unreachable RSS feeds
- Network timeouts
- Malformed HTML content
- PDF generation errors

Errors are logged and appropriate HTTP status codes are returned.

## Configuration

Key configuration options in the code:

- **Article Limit**: 10 articles per feed (configurable in `fetch_feed()`)
- **Request Timeout**: 30 seconds for HTTP requests
- **PDF Page Size**: A4 with 2cm margins
- **Font**: Times New Roman/Georgia serif fonts

## Dependencies

- **Flask**: Web framework
- **requests**: HTTP client for fetching content
- **feedparser**: RSS/Atom feed parsing
- **beautifulsoup4**: HTML parsing and cleaning
- **WeasyPrint**: HTML to PDF conversion
- **Jinja2**: Template engine for HTML generation
- **lxml**: XML/HTML parser (BeautifulSoup backend)

## Development

To run in development mode:

```bash
python app.py
```

The application runs with debug mode enabled and listens on all interfaces (`0.0.0.0:5000`).

## License

This project is open source and available under the MIT License.
