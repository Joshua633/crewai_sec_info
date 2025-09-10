# youtube_rag_tools.py
import requests
import json
from pathlib import Path
from typing import List, Dict

# -----------------------------
# 1. Embedding function (mock)
# -----------------------------
def embed_text(text: str) -> List[float]:
    """
    Placeholder embedding function.
    Replace with OpenAI or other embedding API if needed.
    """
    return [float(ord(c)) / 1000 for c in text[:100]]  # simple mock vector

# -----------------------------
# 2. Mock YouTube fetch
# -----------------------------
def fetch_youtube_videos(api_key: str, query: str, max_results: int = 5):
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": max_results,
        "key": api_key
    }
    response = requests.get(url, params=params).json()
    videos = []
    for item in response.get("items", []):
        videos.append({
            "title": item["snippet"]["title"],
            "description": item["snippet"]["description"],
            "url": f"https://www.youtube.com/watch?v={item['id']['videoId']}"
        })
    return videos
# -----------------------------
# 3. Save JSON helper
# -----------------------------
def save_video_insights(data: Dict, filepath: Path):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

# -----------------------------
# 4. Generate analysis report
# -----------------------------
def generate_result_txt(rag_folder: str, output_file: str):
    rag_folder = Path(rag_folder)
    output_file = Path(output_file)
    common_queries = [
        "What recent insider trades are discussed?",
        "Are there any unusual trading patterns highlighted?",
        "Any predictions or opinions about stock movement?",
        "Analysis of buy/sell trends in the past week?",
        "Key insights for investors from the video?"
    ]

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("=== SEC Analysis + YouTube Insights Report ===\n\n")

        for json_file in sorted(rag_folder.glob("*_videos.json")):
            if json_file.name == "company_youtube_rag.json":
                continue
            company_name = json_file.stem.replace("_videos", "")
            f.write(f"--- {company_name} ---\n")

            with open(json_file, "r", encoding="utf-8") as jf:
                videos = json.load(jf)

            for i, vid in enumerate(videos, start=1):
                f.write(f"{i}. Title: {vid['title']}\n")
                f.write(f"   Description: {vid['description']}\n")
                f.write(f"   URL: {vid['url']}\n\n")

            f.write("Thoughtful queries based on SEC report:\n")
            for q in common_queries:
                f.write(f"- {q}\n")
            f.write("\n\n")
    print(f"[INFO] Analysis report created: {output_file}")

# -----------------------------
# 5. Main RAG generator
# -----------------------------
def generate_company_youtube_rag(api_key: str, data_file: str, output_dir: str):
    """
    1. Read top companies from data.txt
    2. Fetch YouTube videos for each company
    3. Generate JSON with video info and embeddings
    4. Generate a result.txt report
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Read companies
    with open(data_file, "r", encoding="utf-8") as f:
        companies = [line.strip() for line in f if line.strip()]

    rag_data = {}
    for company in companies:
        videos = fetch_youtube_videos(api_key, query=f"{company} stock analysis", max_results=5)
        for v in videos:
            v["embedding"] = embed_text(v["title"] + " " + v["description"])
        rag_data[company] = videos

        # Save per company JSON
        save_video_insights(videos, output_dir / f"{company}_videos.json")

    # Save complete RAG JSON
    save_video_insights(rag_data, output_dir / "company_youtube_rag.json")
    print(f"[INFO] RAG data saved in {output_dir}")

    # Generate result.txt report
    generate_result_txt(output_dir, output_file="output/result.txt")
