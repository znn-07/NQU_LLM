# 國立金門大學校史智慧 Agent

以本地大型語言模型為核心的國立金門大學校史問答系統。結合 ChromaDB 向量知識庫（RAG）、金門大學官網即時爬蟲與自動存檔工具。每次提問都會自動檢索校史文獻，沿革類問題會補強大事年表，最新消息會自動爬取官網，並可將整理結果寫成文字檔。

## 系統架構

```
使用者
  │
  ▼
Streamlit 網頁 / CLI 對話介面
  │
  ▼
Agent 自動化工具鏈
  ├── 校史知識庫檢索（bge-m3 → ChromaDB）
  ├── 校史大事年表補強檢索（沿革類問題）
  ├── 金門大學官網即時公告爬蟲（最新消息）
  └── 自動存檔（.txt）
  │
  ▼
qwen2.5:7b 依檢索結果生成回答
  │
  ▼
zhconv 轉為台灣標準繁體後輸出
```

- 生成模型：`qwen2.5:7b`
- 嵌入模型：`bge-m3:latest`
- 向量資料庫：ChromaDB（collection 名稱：`nqu`）
- 前端：Streamlit
- 推論後端：Ollama（本機執行）

## 功能特色

- 校史問答：依據 `knowledge/` 內的校史文獻進行檢索增強生成（RAG），並標示資料來源檔名。
- 即時公告：動態爬取金門大學官網最新消息，回答近期公告與校園動態。
- 自動存檔：Agent 可將整理好的內容輸出為 `.txt` 檔。
- 自動工具鏈：每次提問自動檢索校史；沿革問題自動補強年表；最新消息自動爬官網；指定存檔時自動輸出 `.txt`。
- 對話記憶：保留本次對話上下文。
- 來源透明：介面可展開工具執行紀錄，顯示每次呼叫的工具、參數與回傳內容。
- 嚴格繁體中文：生成後再以 `zhconv` 轉為台灣標準繁體，避免簡體字。

## 目錄結構

```
NQU_AI -agent/
├── scraper.py                 # 官網即時公告爬蟲
├── db_search.py               # ChromaDB 校史檢索（自動解析資料庫路徑）
├── file_tool.py               # 將內容儲存為 .txt
├── README.md
└── nqu_10/                    # 主要專案與 Git 儲存庫
    ├── app.py                 # Streamlit Agent 網頁（主要入口）
    ├── chat.py                # 命令列版 Agent（含工具呼叫）
    ├── query.py               # Streamlit 簡易 RAG 問答（僅校史檢索）
    ├── build_db.py            # 建立向量資料庫
    ├── pdf_to_txt.py          # 將校史 PDF 轉為純文字
    ├── agent_prompt.txt       # Agent 回答規則（RAG、沿革完整性、來源標示）
    ├── prompt.txt             # 純 RAG 版系統提示詞與回答規則
    ├── db/                    # ChromaDB 資料庫
    │   └── chroma.sqlite3
    └── knowledge/             # 校史純文字文獻
        ├── 上冊四校_純文字版.txt
        └── 下冊四校_純文字版.txt
```

`app.py`、`chat.py` 會將上層目錄加入 `sys.path`，以匯入 `scraper.py`、`db_search.py`、`file_tool.py`。

## 環境需求

- Python 3.10 以上（本專案以 Python 3.14 測試）
- Ollama
- 建議具備可執行 7B 模型的記憶體或 GPU

### 安裝 Python 套件

```powershell
pip install streamlit chromadb ollama pypdf pdfplumber requests zhconv
```

### 下載 Ollama 模型

```powershell
ollama pull qwen2.5:7b
ollama pull bge-m3
```

確認 Ollama 已啟動：

```powershell
ollama list
```

## 建立知識庫

1. 將校史 PDF 放入 `nqu_10/data/`，檔名預設為 `上冊四校.pdf`、`下冊四校.pdf`。
2. 將 PDF 轉為純文字：

```powershell
cd nqu_10
python pdf_to_txt.py
```

3. 建立向量資料庫：

```powershell
python build_db.py
```

`build_db.py` 會讀取 `data/` 與 `knowledge/` 內的 `.pdf`、`.txt`，以 500 字、重疊 100 字切塊，呼叫 `bge-m3` 產生向量後寫入 `db/`。目前知識庫約有 257 個區塊。

若知識庫已存在，可略過此步驟直接啟動。

## 啟動方式

### Streamlit Agent 網頁（建議）

```powershell
cd nqu_10
python -m streamlit run app.py
```

瀏覽器開啟終端機顯示的網址（預設 `http://localhost:8501`）。

### 命令列版 Agent

```powershell
cd nqu_10
python chat.py
```

輸入 `exit` 可結束對話。

### 簡易 RAG 網頁（僅校史檢索）

```powershell
cd nqu_10
python -m streamlit run query.py
```

## 使用範例

- 金門大學是哪一年創校的？
- 金大的系所是如何演進的？
- 金大官網今天有什麼最新公告？
- 請比較金大歷史發展與目前最新消息。
- 把金大校史重點整理成檔案。

Agent 會自動檢索校史；若問題涉及沿革會補強大事年表；若同時涉及歷史與即時資訊，會一併整合官網公告後回答。

## 工具說明

| 功能 | 對應模組 | 說明 |
| --- | --- | --- |
| 校史知識庫檢索 | `db_search.py` | 以 `bge-m3` 將問題向量化，從 ChromaDB 取前 5 筆最相關文獻 |
| 校史大事年表補強 | `db_search.py` | 問題含沿革、歷史、創校、改名等關鍵字時，追加年表查詢，確保四階段完整 |
| 官網即時公告爬取 | `scraper.py` | 問題含最新、公告、今天等關鍵字時，爬取官網首頁；解析失敗時回傳備援消息 |
| 自動存檔 | `file_tool.py` | 問題含存檔、寫成、txt 等關鍵字時，將回答寫入專案工作目錄下的 `.txt` 檔 |

`app.py` 採自動化工具鏈，不依賴模型自行決定是否呼叫工具，以避免漏查或憑記憶作答。

## 設定與注意事項

- Agent 回答規則位於 `nqu_10/agent_prompt.txt`，`app.py` 啟動時會讀取；若檔案不存在則使用內建預設提示詞。純 RAG 版 `query.py` 則使用 `prompt.txt`。
- `app.py` 採自動檢索：每次提問先查知識庫，沿革問題再補強年表，最新消息再爬官網，不依賴模型自行決定是否呼叫工具。
- 生成溫度設為 `0.1`，以降低隨機性；生成後會以 `zhconv` 轉為台灣標準繁體，並在缺少來源時自動補上。
- `db_search.py` 會依序尋找資料庫位置：環境變數 `NQU_DB_PATH`、`nqu_10/db`、專案根目錄 `db`、目前工作目錄 `db`。也可自行指定：

```powershell
$env:NQU_DB_PATH = "C:\path\to\db"
```

- `file_tool.py` 會將檔案存到目前工作目錄；從 `nqu_10` 啟動時，檔案會出現在 `nqu_10/`。
- 校史問題若文獻查無資料，Agent 會回答「資料庫中沒有相關資料」；與校史無關的問題則回答「我無法回答這個問題」。

## 常見問題

**Q：出現 `找不到本地知識庫 'nqu'`**
請先執行 `python build_db.py`，並確認 `nqu_10/db/chroma.sqlite3` 存在。

**Q：出現連線 Ollama 失敗**
確認 Ollama 正在執行，且已下載 `qwen2.5:7b` 與 `bge-m3`。

**Q：爬蟲沒有抓到最新公告**
官網改版可能導致解析規則失效。`scraper.py` 會改用內建備援消息；可依官網 HTML 結構調整正則表達式。

**Q：回答出現簡體字**
生成後會以 `zhconv` 轉為台灣標準繁體。若仍有簡體字，請確認已安裝 `zhconv`，或加強 `agent_prompt.txt` 的用字規範。

**Q：想更換模型**
修改 `app.py`、`chat.py`、`query.py` 內的 `MODEL` 與 `bge-m3:latest` 設定，並先以 `ollama pull` 下載對應模型。
