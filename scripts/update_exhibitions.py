import json
import os
from datetime import datetime
import feedparser
from google import genai
from pydantic import BaseModel

# 定義輸出的資料結構
class Exhibition(BaseModel):
    title: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD
    region: str      # "國內" 或 "國外"
    location: str    # 城市與展館
    categories: list[str]  # ["輔具", "長照", "遠距醫療", "智慧醫療"]
    url: str

class ExhibitionList(BaseModel):
    items: list[Exhibition]

def fetch_and_classify():
    # 1. 從預設的 RSS 或爬蟲來源收集原始資訊 (此處以 RSS 為例)
    rss_urls = [
        "https://news.google.com/rss/search?q=智慧醫療+展覽+OR+輔具展+OR+長照展&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
        "https://news.google.com/rss/search?q=Smart+Healthcare+Expo+OR+Rehabilitation+Exhibition&hl=en-US&gl=US&ceid=US:en"
    ]
    raw_entries = []
    for url in rss_urls:
        feed = feedparser.parse(url)
        for entry in feed.entries[:15]:
            raw_entries.append(f"標題: {entry.title} | 連結: {entry.link} | 摘要: {entry.summary}")

    # 2. 使用 Gemini 自動篩選、去重、結構化並分類
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    today = datetime.now().strftime("%Y-%m-%d")
    
    prompt = f"""
    今天是 {today}。請從以下原始資訊中，篩選出確實為「實體或線上展覽/博覽會」的活動（排除一般新聞報導與已過期展覽）。
    將符合的展覽整理為 JSON，並精準分類至：["輔具", "長照", "遠距醫療", "智慧醫療"]（可複選）。
    台灣舉辦的標記為「國內」，其餘國家標記為「國外」。
    
    原始資料：
    {chr(10).join(raw_entries)}
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": ExhibitionList,
        },
    )

    # 3. 儲存為前端讀取的 JSON 檔案
    data = json.loads(response.text)
    data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    with open("public/exhibitions.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_and_classify()
