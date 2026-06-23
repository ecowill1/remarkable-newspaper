#!/bin/bash

# Exit immediately if any command fails
set -e

echo "📰 Starting Daily Newspaper Pipeline..."

# Navigate to the correct directory (just in case you run this from somewhere else)
cd ~/Desktop/remarkable-newspaper

# Activate your Python virtual environment
source venv/bin/activate

echo "🧹 1/5: Clearing yesterday's cache..."
rm -rf newspaper_content/*

echo "📥 2/5: Fetching 'remarkable' tagged articles from Readwise..."
python3 fetch_news.py

echo "🧠 3/5: Generating local Llama3 summaries and the Daily Digest..."
python3 summarize.py

echo "🛠️ 4/5: Compiling feed, fixing images, and injecting CSS..."
python3 build_feed.py

echo "🖨️ 5/5: Typesetting the final document via Goosepaper..."
goosepaper --config goosepaper_config.json --output Daily_Newspaper.pdf 2>/dev/null

# Deactivate the virtual environment to leave your terminal clean
deactivate

echo "✅ Success! Your Daily_Newspaper.pdf is ready for the reMarkable."
