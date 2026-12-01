import os
import re
import sys

import ollama
import streamlit as st

try:
    from zhconv import convert
except ImportError:
    convert = None

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(CURRENT_DIR)
if PARENT_DIR not in sys.path:
    sys.path.append(PARENT_DIR)

import db_search
from db_search import search_historical_docs
from file_tool import save_content_to_txt
from scraper import get_nqu_latest_news

MODEL = "qwen2.5:7b"
EMBED_MODEL = "bge-m3:latest"

TIMELINE_KEYWORDS = [
    "校史", "沿革", "歷史", "歷程", "創校", "設立", "改名", "改制",
    "升格", "演進", "大事", "年表", "發展", "變遷",
]
NEWS_KEYWORDS = [
    "最新", "公告", "今天", "今日", "近期", "最近", "校網",
    "消息", "動態", "新聞",
]
SAVE_KEYWORDS = ["存成", "存檔", "儲存", "寫成", "輸出", "txt", "檔案", "文件"]

TIMELINE_QUERY = "金門大學 民國86 民國89 民國92 民國99 設立 改立 獨立 改名 大事年表"

DEFAULT_SYSTEM_PROMPT = (
    "你是國立金門大學校史智慧導覽助理，只能根據【參考資料】回答。"
    "年份與名稱一律照抄參考資料，不得自行換算或編造。"
    "校史沿革必須依時間順序完整列出每一個階段，不得省略。"
    "完全使用繁體中文，回答簡潔直接。"
)

st.set_page_config(
    page_title="金門大學校史智慧 Agent",
    page_icon="🎓",
    layout="wide",
)


@st.cache_resource
def init_agent():
    prompt_path = os.path.join(CURRENT_DIR, "agent_prompt.txt")
    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            system_prompt = f.read().strip()
    except FileNotFoundError:
        system_prompt = DEFAULT_SYSTEM_PROMPT

    try:
        db_count = db_search.collection.count() if db_search.collection is not None else 0
    except Exception:
        db_count = 0

    return system_prompt or DEFAULT_SYSTEM_PROMPT, db_count


SYSTEM_PROMPT, DB_COUNT = init_agent()

if "messages" not in st.session_state:
    st.session_state.messages = []


def extract_sources(text):
    return set(re.findall(r"【文獻來源檔案：(.+?)】", text))


def to_traditional(text):
    if convert is None:
        return text
    return convert(text, "zh-tw")


def collect_context(question, status):
    context_parts = []
    tool_logs = []
    sources = set()

    history_output = search_historical_docs(question)
    tool_logs.append(
        {"name": "校史知識庫檢索", "args": {"query": question}, "output": history_output}
    )
    sources.update(extract_sources(history_output))
    context_parts.append(history_output)
    status.write(f"📚 已檢索校史知識庫：`{question}`")

    if any(keyword in question for keyword in TIMELINE_KEYWORDS):
        timeline_output = search_historical_docs(TIMELINE_QUERY)
        tool_logs.append(
            {
                "name": "校史大事年表檢索",
                "args": {"query": TIMELINE_QUERY},
                "output": timeline_output,
            }
        )
        sources.update(extract_sources(timeline_output))
        if timeline_output not in context_parts:
            context_parts.append(timeline_output)
        status.write("📅 已補強檢索校史大事年表")

    if any(keyword in question for keyword in NEWS_KEYWORDS):
        news_output = get_nqu_latest_news()
        tool_logs.append(
            {"name": "官網即時公告爬取", "args": {}, "output": news_output}
        )
        sources.add("金大官網即時公告")
        context_parts.append(news_output)
        status.write("🌐 已爬取金大官網即時公告")

    return "\n\n".join(context_parts), tool_logs, sources


def generate_answer(question, context):
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"【參考資料】\n{context}\n\n"
                    f"【使用者的提問】\n{question}\n\n"
                    "請直接給出答案："
                ),
            },
        ],
        options={"temperature": 0.1},
    )
    return to_traditional((response["message"].get("content") or "").strip())


def maybe_save(question, answer, tool_logs):
    lowered = question.lower()
    if not any(keyword in lowered for keyword in SAVE_KEYWORDS):
        return
    match = re.search(r"([\w\u4e00-\u9fff\-]+\.txt)", question)
    filename = match.group(1) if match else "校史整理.txt"
    output = save_content_to_txt(filename=filename, content=answer)
    tool_logs.append(
        {"name": "自動存檔", "args": {"filename": filename}, "output": output}
    )


def run_agent(question, show_details):
    with st.status("Agent 正在檢索與彙整資料...", expanded=show_details) as status:
        context, tool_logs, sources = collect_context(question, status)
        status.update(label="正在生成回答...")
        answer = generate_answer(question, context)
        source_list = sorted(sources)
        if source_list and "[來源：" not in answer and "【文獻來源檔案：" not in answer:
            answer = answer.rstrip() + "\n\n[來源：" + "、".join(source_list) + "]"
        maybe_save(question, answer, tool_logs)
        status.update(label="✅ 已完成", state="complete")
    return answer, tool_logs, source_list


with st.sidebar:
    st.header("系統資訊")
    st.write(f"🤖 生成模型：`{MODEL}`")
    st.write(f"🧠 嵌入模型：`{EMBED_MODEL}`")
    st.write(f"📚 知識庫區塊：`{DB_COUNT}`")
    show_tool_details = st.toggle("顯示工具執行細節", value=True)
    if st.button("🧹 清空對話紀錄", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.divider()
    st.markdown("**可試問**")
    st.markdown("- 金門大學的校史沿革為何？")
    st.markdown("- 金門大學的校訓是什麼？")
    st.markdown("- 金大的系所是如何演進的？")
    st.markdown("- 金大官網今天有什麼最新公告？")
    st.markdown("- 把金大校史重點整理成檔案")

st.title("🎓 金門大學校史智慧 Agent")
st.caption(f"系統架構：{MODEL} + {EMBED_MODEL} + ChromaDB (RAG) + 官網即時爬蟲 + 自動存檔")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if show_tool_details and msg.get("tool_logs"):
            with st.expander("🛠️ 工具執行紀錄", expanded=False):
                for log in msg["tool_logs"]:
                    st.markdown(f"**{log['name']}**")
                    if log.get("args"):
                        st.json(log["args"])
                    st.text(log["output"][:800])
        if msg.get("sources"):
            st.caption("📚 資料來源：" + "、".join(msg["sources"]))

if question := st.chat_input("請問關於金門大學的校史、系所演進或最新公告..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            answer, tool_logs, sources = run_agent(question, show_tool_details)
            if not answer:
                answer = "資料庫中沒有相關資料"
            st.markdown(answer)
            if show_tool_details and tool_logs:
                with st.expander("🛠️ 工具執行紀錄", expanded=False):
                    for log in tool_logs:
                        st.markdown(f"**{log['name']}**")
                        if log.get("args"):
                            st.json(log["args"])
                        st.text(log["output"][:800])
            if sources:
                st.caption("📚 資料來源：" + "、".join(sources))
        except Exception as e:
            answer = f"❌ 系統發生錯誤：{str(e)}"
            tool_logs = []
            sources = []
            st.error(answer)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "tool_logs": tool_logs,
            "sources": sources,
        }
    )
