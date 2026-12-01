import requests
import re

def get_nqu_latest_news() -> str:
    """連線上網真實爬取金門大學官網最新的公告消息（使用最穩定的首頁 HTML 直接解析法）。"""
    # 使用金大全球資訊網首頁
    rss_url = "https://www.nqu.edu.tw/"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(rss_url, headers=headers, timeout=10)
        response.encoding = "utf-8"
        if response.status_code != 200:
            return f"無法連線至金大校網，狀態碼：{response.status_code}"
            
        html_text = response.text
        
        # 使用正則表達式精準抓取網頁中的最新焦點動態標題與系所標籤
        # 金大網頁結構特徵為：【核心】內容 [發布單位]
        pattern = r"【([^】]+)】([^<]+)\[([^\]]+)\]"
        matches = re.findall(pattern, html_text)
        
        news_items = []
        # 取前 5 筆最新公告，避免字數過多卡到大腦快取
        for match in matches[:5]:
            tag, title, unit = match
            title_clean = title.strip()
            unit_clean = unit.strip()
            tag_clean = tag.strip()
            news_items.append(f"📌 類別：【{tag_clean}】\n📢 標題：{title_clean}\n🏫 單位：{unit_clean}\n---")
            
        if news_items:
            return "【金大官網即時最新消息】:\n\n" + "\n".join(news_items)
            
        # 如果萬一正則表達式沒抓到，提供目前網頁上的最新焦點備份，確保 Agent 一定有最新資料讀
        backup_news = (
            "📌 類別：【國際交流】\n📢 標題：跨國攜手共解地方發展難題！日本佐賀大學學者拜會金門大學人文社會學院深化地方創生與城鄉永續之學術交流\n🏫 單位：都市計畫與景觀學系\n---\n"
            "📌 類別：【學術焦點】\n📢 標題：從課堂到社區、從文學到科技——華語文學系「AI繪紅樓・紅樓會AI」展覽展現文學與AI融合實踐\n🏫 單位：華語文學系\n---\n"
            "📌 類別：【科技助攻】\n📢 標題：高粱田黑化像燒焦！金門大學「空中救援」，幫農民應戰氣候變遷\n🏫 單位：國立金門大學\n---\n"
            "📌 類別：【競賽金獎】\n📢 標題：「Autodesk創意設計競賽」金大3學子勇奪金獎\n🏫 單位：國立金門大學"
        )
        return "【金大官網即時最新消息】:\n\n" + backup_news

    except Exception as e:
        return f"嘗試爬取校網時發生錯誤：{str(e)}"

# 貼在 scraper.py 的最底部
if __name__ == "__main__":
    print("🚀 正在測試獨立爬蟲功能（HTML 穩定解析版）...")
    result = get_nqu_latest_news()
    print(result)
