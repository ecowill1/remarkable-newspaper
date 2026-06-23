import os
import glob
import ollama
from bs4 import BeautifulSoup

INPUT_DIR = "./newspaper_content"

def read_file_content(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def write_file_content(file_path, content):
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

def summarize_text_with_ollama(text, true_title):
    print(f" -> Generating deep technical brief for: '{true_title}'...")
    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert intelligence analyst and senior editor. "
                "Provide a comprehensive, high-density executive briefing of the document. "
                "CRITICAL RULES:\n"
                "1. Start immediately with the first paragraph of the text. Do NOT generate a title.\n"
                "2. Do NOT use introductory filler.\n"
                "3. Never mention word counts or your instructions."
            )
        },
        {"role": "user", "content": f"Analyze and deeply summarize this document (Title: {true_title}):\n\n{text}"}
    ]
    try:
        response = ollama.chat(model='llama3', messages=messages)
        return response['message']['content'].strip()
    except Exception as e:
        print(f"Error communicating with local Ollama: {e}")
        return None

def generate_global_digest(md_files):
    print("\n -> Generating front-page Daily Digest...")
    context_text = ""
    
    # Grab the first 500 characters of every article to give the AI context
    for file in md_files:
        title = os.path.basename(file).replace(".md", "")
        if title != "00_Daily_Digest":
            content = read_file_content(file)
            context_text += f"Article Title: {title}\nExcerpt: {content[:500]}...\n\n"
            
    messages = [
        {
            "role": "system",
            "content": (
                "You are the senior editor of a daily newspaper. "
                "Write a cohesive, 200-word executive briefing summarizing the main themes of today's edition based on the provided excerpts. "
                "Write in clinical, professional paragraphs. Do not use conversational filler or generate titles."
            )
        },
        {"role": "user", "content": f"Write the Daily Digest based on these articles:\n\n{context_text}"}
    ]
    
    try:
        response = ollama.chat(model='llama3', messages=messages)
        digest = response['message']['content'].strip()
        
        # Save as 00_ so it is alphabetized first and becomes the top story
        digest_md = f"# Today's Daily Digest\n\n{digest}\n"
        write_file_content(f"{INPUT_DIR}/00_Daily_Digest.md", digest_md)
        print("Successfully generated global digest.")
    except Exception as e:
        print(f"Error generating digest: {e}")

def process_newspaper_content():
    md_files = glob.glob(f"{INPUT_DIR}/*.md")
    if not md_files:
        print("No files found to process.")
        return

    print(f"Scanning {len(md_files)} files for layout optimization...")

    for file_path in md_files:
        filename = os.path.basename(file_path)
        if "pdf_" in filename:
            print(f"\n[FOUND PDF DOCUMENT] Processing: {filename}")
            raw_content = read_file_content(file_path)
            
            true_title = "Untitled PDF Document"
            for line in raw_content.splitlines():
                if line.startswith("# "):
                    true_title = line.replace("# ", "").strip()
                    break
            
            soup = BeautifulSoup(raw_content, "html.parser")
            raw_text = soup.get_text(separator="\n")
            summary = summarize_text_with_ollama(raw_text, true_title)
            
            if summary:
                optimized_md = f"# {true_title}\n\n{summary}\n"
                write_file_content(file_path, optimized_md)
                print(f"Successfully generated clean summary for {filename}.")
        else:
            print(f"  [Skipped] {filename} is a standard article.")

    # Run the global digest generator last
    generate_global_digest(md_files)

if __name__ == "__main__":
    process_newspaper_content()