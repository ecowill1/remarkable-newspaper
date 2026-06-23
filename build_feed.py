import glob
import os
import markdown
import re
import json
from datetime import datetime, timedelta

def sanitize_xml(text):
    # Strip hidden control characters that silently crash XML parsers
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)

# Force alphabetical sorting so 00_Daily_Digest is mathematically guaranteed to be first
md_files = sorted(glob.glob("./newspaper_content/*.md"))

# Ultra-compact typography for reMarkable
STYLESHEET = """
<style>
    @page { margin: 15pt !important; }
    h1, h2, h3 { 
        font-size: 11pt !important; 
        line-height: 1.1 !important; 
        margin-top: 8pt !important; 
        margin-bottom: 3pt !important; 
        font-weight: bold !important; 
        letter-spacing: -0.5px !important; 
    }
    p, li { 
        font-size: 8pt !important; 
        line-height: 1.25 !important; 
        margin-bottom: 5pt !important; 
        text-align: justify !important; 
    }
    ul, ol { 
        margin-top: 2pt !important; 
        padding-left: 12pt !important; 
    }
    .page-break { page-break-after: always; }
    
    img { 
        max-width: 100% !important; 
        height: auto !important;
        font-size: 0 !important; 
        color: transparent !important; 
        margin: 10pt 0 !important;
    }
</style>
"""

base_time = datetime.now()
chunk_size = 4 # Force chunks smaller than Goosepaper's 5-article limit
sources_list = []

# Clear out old fragmented feeds to prevent ghost articles
for old_feed in glob.glob("./newspaper_content/feed_*.xml"):
    os.remove(old_feed)

# Break the articles into chunks of 4 to completely bypass Goosepaper limits
for chunk_idx in range(0, len(md_files), chunk_size):
    chunk_files = md_files[chunk_idx : chunk_idx + chunk_size]
    items_xml = ""
    
    for index, file in enumerate(chunk_files):
        with open(file, "r", encoding="utf-8") as f:
            text = f.read()
        
        title = os.path.basename(file).replace(".md", "")
        body = text
        if text.startswith("# "):
            lines = text.split("\n", 1)
            title = lines[0].replace("# ", "").strip()
            body = lines[1].strip() if len(lines) > 1 else text

        # Strip out broken markdown images and convert to clean HTML
        body = re.sub(r'!\[.*?\]\s*\((.*?)\)', r'<img src="\1" />', body)
        raw_html = markdown.markdown(body)
        
        if title == "00_Daily_Digest":
            title = "Today's Daily Digest"
            raw_html += '<div class="page-break"></div>'
            
        html_body = STYLESHEET + raw_html

        # Stagger timestamps to prevent deduplication
        pubDate = (base_time - timedelta(minutes=(chunk_idx + index))).strftime("%a, %d %b %Y %H:%M:%S +0000")

        safe_title = sanitize_xml(title.replace("]]>", "]]&gt;"))
        safe_body = sanitize_xml(html_body.replace("]]>", "]]&gt;"))

        items_xml += f"""
        <item>
            <title><![CDATA[{safe_title}]]></title>
            <link>http://readwise.local/news/item_{chunk_idx}_{index}</link>
            <pubDate>{pubDate}</pubDate>
            <content:encoded><![CDATA[{safe_body}]]></content:encoded>
        </item>
        """

    feed_xml = f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
    <title>My Readwise Daily - Part {chunk_idx//chunk_size + 1}</title>
    <link>http://readwise.local</link>
    <description>Local compiled feed</description>
    {items_xml}
</channel>
</rss>
"""

    output_path = f"./newspaper_content/feed_{chunk_idx//chunk_size}.xml"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(feed_xml)
        
    # Append this specific chunk to the config list with its absolute machine path
    sources_list.append({
        "type": "rss",
        "url": f"file://{os.path.abspath(output_path)}",
        "body_source": "content"
    })

# Dynamically generate the goosepaper_config.json to include all sources
config = {
    "version": 2,
    "paper": {
        "title": "My Daily Journal",
        "subtitle": "Curated on demand from Readwise",
        "page_profile": "remarkable2",
        "layout": "auto",
        "table_of_contents": True,
        "style": "FifthAvenue",
        "font_size": 8
    },
    "sources": sources_list
}

with open("goosepaper_config.json", "w", encoding="utf-8") as f:
    json.dump(config, f, indent=4)

print(f"Success! Chunked {len(md_files)} articles into {len(sources_list)} feeds.")
print("Dynamically generated goosepaper_config.json to bypass limitations.")