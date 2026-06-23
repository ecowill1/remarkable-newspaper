import os
import requests
from markdownify import markdownify as md
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Load the variables from .env
load_dotenv()
READWISE_TOKEN = os.getenv("READWISE_TOKEN")

OUTPUT_DIR = "./newspaper_content"

def ensure_output_directory():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def fetch_and_save_news():
    ensure_output_directory()
    
    url = "https://readwise.io/api/v3/list/"
    headers = {"Authorization": f"Token {READWISE_TOKEN}"}
    
    params = {
        "location": "new",
        "withHtmlContent": "true"
    } 
    
    print("Fetching 'New' articles from Readwise...")
    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code != 200:
        print(f"Failed to fetch data: {response.status_code}")
        return

    items = response.json().get("results", [])
    print(f"Scanning {len(items)} items for the 'remarkable' tag...")

    saved_count = 0
    for index, item in enumerate(items):
        tags = item.get("tags", {})
        if "remarkable" not in tags:
            continue

        raw_title = item.get("title") or f"Article_{index}"
        title = raw_title.replace("/", "-")
        
        category = item.get("category") or "article"
        author = item.get("author") or "Unknown Author"
        raw_html = item.get("html_content") or ""
        
        if raw_html:
            # Intercept the HTML and surgically remove captions and alt-text
            soup = BeautifulSoup(raw_html, "html.parser")
            
            # Destroy caption blocks
            for caption in soup.find_all(["figcaption", "caption"]):
                caption.decompose()
                
            # Erase hidden alt text and titles from all images
            for img in soup.find_all("img"):
                img['alt'] = ""
                img['title'] = ""
                
            cleaned_html = str(soup)
            
            # Convert to Markdown (images will stay, but their text is gone)
            content = md(cleaned_html, heading_style="ATX")
        else:
            content = item.get("summary") or "No content available."

        prefix = "pdf_" if "pdf" in category.lower() else "article_"
        filename = f"{OUTPUT_DIR}/{prefix}{index}.md"
        
        markdown_document = f"# {title}\n### By {author}\n\n{content}"
        
        with open(filename, "w", encoding="utf-8") as f:
            f.write(markdown_document)
            
        print(f"Saved: [{category.upper()}] {title} -> {filename}")
        saved_count += 1

    print(f"Finished! Successfully downloaded {saved_count} curated articles.")

if __name__ == "__main__":
    fetch_and_save_news()