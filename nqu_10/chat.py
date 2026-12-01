import sys
import os
import json
import ollama

# 🔥 插入這兩行：強制讓 Python 大腦也去上一層資料夾搜尋你的獨立工具包！
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

# 🔥 [完美拆分] 從獨立的 Python 檔案中匯入外部工具函式
from scraper import get_nqu_latest_news
from db_search import search_historical_docs
from file_tool import save_content_to_txt


# ===== 1. 系統初始化與 Prompt 模板讀取 =====
current_dir = os.path.dirname(os.path.abspath(__file__))
prompt_path = os.path.join(current_dir, "prompt.txt")

# 確認基本的 prompt 是否存在
if not os.path.exists(prompt_path):
    print(f"⚠️ 在路徑 [{prompt_path}] 找不到 prompt.txt，請檢查檔案是否存在！")

# ===== 2. 宣告工具結構（這就是給 Qwen2.5 看的工具說明書） =====
available_tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "tool_search_historical_docs",
            "description": "查詢金門大學(金大)的校史、創校年份、科系演進與過去的發展歷史事實。當涉及過去的校史事實時必須使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "要交給 RAG 資料庫檢索的繁體中文核心關鍵字或句子"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "tool_crawl_nqu_latest_news",
            "description": "連線上網動態爬取金門大學官網最新的公告消息、今日通知。當使用者詢問最新、最近、今天、校網公告等即時資訊時呼叫此工具。",
            "parameters": {
                "type": "object",
                "properties": {} # 爬蟲無需參數，直接發動
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "tool_save_to_file",
            "description": "將 AI 整理好的詳細回答內容，儲存成副檔名為 .txt 的本地文字檔案。",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "檔案名稱，必須以 .txt 結尾，例如 '校網公告紀錄.txt'"},
                    "content": {"type": "string", "description": "要寫入檔案的完整繁體中文內容"}
                },
                "required": ["filename", "content"]
            }
        }
    }
]

# ===== 3. 初始化 Agent 連續對話記憶體 (Memory) =====
chat_history = [
    {
        "role": "system",
        "content": (
            "你是一個全能的金門大學 Agent 智慧導覽助理。你具備整合歷史文獻與即時上網爬蟲的能力。\n"
            "【重要核心規則】\n"
            "1. 你必須完全使用繁體中文（台灣標準繁體）回答，絕對不能出現任何一個簡體字。\n"
            "2. 判斷使用者意圖：如果問過去的校史歷史，呼叫 tool_search_historical_docs；如果問最新的公告動態，呼叫 tool_crawl_nqu_latest_news。\n"
            "3. 如果使用者同時想知道歷史和最新消息，你可以分步驟連續呼叫多個不同的工具，將兩者的結果融合成一個回答。\n"
            "4. 回答請保持簡潔、直奔主題，不要有任何多餘的寒暄問候語。\n"
            "5. 對於校史歷史資料，請在句尾標示 [來源：真實檔案名稱.txt]；對於上網爬取的即時消息，請標示 [來源：金大官網即時公告]。"
        )
    }
]

print("🤖 完全模組化 - 金大超級 Agent 系統已就位！")
print("（支援：對話記憶、ChromaDB 檢索、官網即時爬蟲、自動存檔。輸入 'exit' 可結束對話）")

# ===== 4. 對話主迴圈 =====
while True:
    try:
        question = input("\n🙋 請輸入問題或指令：").strip()
    except (KeyboardInterrupt, EOFError):
        break

    if not question:
        continue

    if question.lower() == "exit":
        print("👋 謝謝使用，再見！")
        break

    print("🤖 Agent 正在思考決策中...", end="", flush=True)

    # 紀錄最新提問
    chat_history.append({"role": "user", "content": question})

    try:
        # Agent 自主思維連鎖鏈（限制最多連續調度 5 次，防止思考卡死）
        for loop_count in range(5):
            response = ollama.chat(
                model="qwen2.5:7b",
                messages=chat_history,
                tools=available_tools_schema,
                options={"temperature": 0.1} # 低隨機性，確保工具呼叫極度精準
            )
            
            response_message = response["message"]
            chat_history.append(response_message)
            
            # 檢查 AI 大腦是否下達了呼叫 Python 工具的指令
            if "tool_calls" in response_message and response_message["tool_calls"]:
                for tool_call in response_message["tool_calls"]:
                    func_name = tool_call["function"]["name"]
                    func_args = tool_call["function"]["arguments"] or {}
                    
                    # 🔍 依據大腦的指令，對應分流到各個獨立的 Python 檔案中執行
                    if func_name == "tool_search_historical_docs":
                        print(f"\n🔍 [大腦決策 -> 觸發 db_search 模組] 關鍵字: {func_args.get('query')}")
                        tool_output = search_historical_docs(query=func_args.get("query"))
                    elif func_name == "tool_crawl_nqu_latest_news":
                        print(f"\n🌐 [大腦決策 -> 觸發 scraper 模組] 抓取即時網頁資訊...")
                        tool_output = get_nqu_latest_news()
                    elif func_name == "tool_save_to_file":
                        print(f"\n💾 [大腦決策 -> 觸發 file_tool 模組] 自動生成實體檔案: {func_args.get('filename')}")
                        tool_output = save_content_to_txt(
                            filename=func_args.get("filename"),
                            content=func_args.get("content")
                        )
                    else:
                        tool_output = f"錯誤：找不到對應的子模組工具 {func_name}"
                    
                    # 將實體工具跑完的「真實結果」送回記憶體，讓大腦繼續下一輪思考
                    chat_history.append({
                        "role": "tool",
                        "content": tool_output
                    })
                    print("👁️ [系統回報]: 子模組運算完成，結果已同步回傳大腦。評估下一階段中...")
                
                # 既然用了工具，就需要讓 Qwen 重新看過新資料，繼續執行 for 迴圈
                continue
            else:
                # 大腦覺得資料齊全了，沒有要呼叫工具，輸出最終答案
                print("\n🤖 助理回答：")
                print(response_message["content"])
                break

    except Exception as e:
        print(f"\n❌ 執行過程中發生錯誤：{str(e)}")
