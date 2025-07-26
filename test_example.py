#!/usr/bin/env python3
"""
Example test script for the Flask Bulletin Generator.
This script demonstrates how to use the service programmatically.
"""

import json
import requests
import time

# Base URL for the service
BASE_URL = "http://localhost:5000"

def test_health_check():
    """Test the health check endpoint."""
    print("Testing health check endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['status']}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_json_bulletin():
    """Test bulletin generation with JSON data."""
    print("\nTesting bulletin generation with JSON data...")
    
    # Sample feeds data
    feeds_data = {
        "feeds": [
            ["Technology", "https://feeds.feedburner.com/TechCrunch"],
            ["Science", "https://rss.cnn.com/rss/cnn_tech.rss"],
            ["News", "https://rss.cnn.com/rss/edition.rss"]
        ]
    }
    
    try:
        print("Sending request to generate bulletin...")
        response = requests.post(
            f"{BASE_URL}/bulletin",
            json=feeds_data,
            headers={"Content-Type": "application/json"},
            timeout=300  # 5 minutes timeout for processing
        )
        
        if response.status_code == 200:
            # Save the PDF
            filename = f"bulletin_json_{int(time.time())}.pdf"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"✅ Bulletin generated successfully: {filename}")
            print(f"   PDF size: {len(response.content)} bytes")
            return True
        else:
            print(f"❌ Bulletin generation failed: {response.status_code}")
            if response.headers.get('content-type') == 'application/json':
                error_data = response.json()
                print(f"   Error: {error_data.get('error', 'Unknown error')}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def create_sample_opml():
    """Create a sample OPML file for testing."""
    opml_content = '''<?xml version="1.0" encoding="UTF-8"?>
<opml version="1.0">
  <head>
    <title>Sample RSS Feeds</title>
    <dateCreated>Mon, 15 Jan 2024 10:00:00 GMT</dateCreated>
  </head>
  <body>
    <outline title="Technology">
      <outline title="TechCrunch" xmlUrl="https://feeds.feedburner.com/TechCrunch"/>
      <outline title="Ars Technica" xmlUrl="http://feeds.arstechnica.com/arstechnica/index"/>
    </outline>
    <outline title="News">
      <outline title="BBC News" xmlUrl="http://feeds.bbci.co.uk/news/rss.xml"/>
      <outline title="Reuters Tech" xmlUrl="https://www.reutersagency.com/feed/?best-topics=tech"/>
    </outline>
    <outline title="Science">
      <outline title="Science Daily" xmlUrl="https://www.sciencedaily.com/rss/all.xml"/>
    </outline>
  </body>
</opml>'''
    
    filename = "sample_feeds.opml"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(opml_content)
    
    print(f"Created sample OPML file: {filename}")
    return filename

def test_opml_bulletin():
    """Test bulletin generation with OPML file upload."""
    print("\nTesting bulletin generation with OPML file...")
    
    # Create sample OPML file
    opml_filename = create_sample_opml()
    
    try:
        print("Uploading OPML file and generating bulletin...")
        with open(opml_filename, 'rb') as f:
            files = {'opml': (opml_filename, f, 'application/xml')}
            response = requests.post(
                f"{BASE_URL}/bulletin",
                files=files,
                timeout=300  # 5 minutes timeout for processing
            )
        
        if response.status_code == 200:
            # Save the PDF
            filename = f"bulletin_opml_{int(time.time())}.pdf"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"✅ Bulletin generated successfully: {filename}")
            print(f"   PDF size: {len(response.content)} bytes")
            return True
        else:
            print(f"❌ Bulletin generation failed: {response.status_code}")
            if response.headers.get('content-type') == 'application/json':
                error_data = response.json()
                print(f"   Error: {error_data.get('error', 'Unknown error')}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Flask Bulletin Generator Test Suite")
    print("=" * 40)
    
    # Test health check first
    if not test_health_check():
        print("\n❌ Service appears to be down. Please start the Flask application first.")
        print("   Run: python app.py")
        return
    
    # Test JSON bulletin generation
    json_success = test_json_bulletin()
    
    # Test OPML bulletin generation
    opml_success = test_opml_bulletin()
    
    # Summary
    print("\n" + "=" * 40)
    print("Test Summary:")
    print(f"  Health Check: ✅")
    print(f"  JSON Bulletin: {'✅' if json_success else '❌'}")
    print(f"  OPML Bulletin: {'✅' if opml_success else '❌'}")
    
    if json_success and opml_success:
        print("\n🎉 All tests passed! Check the generated PDF files.")
    else:
        print("\n⚠️  Some tests failed. Check the error messages above.")

if __name__ == "__main__":
    main()