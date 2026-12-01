import os

def save_content_to_txt(filename: str, content: str) -> str:
    """將 Agent 整理好的內容，安全地儲存至目前專案目錄下的指定 .txt 檔案中。"""
    try:
        # 安全檢查，防範路徑跳脫
        safe_filename = os.path.basename(filename)
        if not safe_filename.endswith(".txt"):
            safe_filename += ".txt"
            
        with open(safe_filename, "w", encoding="utf-8") as f:
            f.write(content)
        return f"成功：檔案已自動生成並儲存至專案目錄下的 '{safe_filename}'"
    except Exception as e:
        return f"失敗：寫入檔案時發生非預期錯誤 {str(e)}"
