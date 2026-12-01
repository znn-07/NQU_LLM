import os

import chromadb
import ollama

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _resolve_db_path() -> str:
    candidates = [
        os.environ.get("NQU_DB_PATH"),
        os.path.join(_BASE_DIR, "nqu_10", "db"),
        os.path.join(_BASE_DIR, "db"),
        os.path.join(os.getcwd(), "db"),
    ]
    for path in candidates:
        if path and os.path.exists(os.path.join(path, "chroma.sqlite3")):
            return path
    return "./db"


client = chromadb.PersistentClient(path=_resolve_db_path())
try:
    collection = client.get_collection(name="nqu")
except Exception:
    collection = None


def search_historical_docs(query: str) -> str:
    """使用 bge-m3 模型將 query 向量化，並至 ChromaDB 歷史知識庫中檢索 5 筆最相關的文獻。"""
    if collection is None:
        return "錯誤：找不到本地知識庫 'nqu'，請確認是否已建置資料庫。"

    try:
        emb_response = ollama.embed(model="bge-m3:latest", input=query)
        raw_emb = emb_response["embeddings"]
        while isinstance(raw_emb, list) and len(raw_emb) > 0 and isinstance(raw_emb[0], list):
            raw_emb = raw_emb[0]

        result = collection.query(query_embeddings=[raw_emb], n_results=5)

        if result and result["documents"] and len(result["documents"][0]) > 0:
            docs_layer = result["documents"][0]
            metas_layer = result["metadatas"][0]
            context_list = []
            for doc, meta in zip(docs_layer, metas_layer):
                filename = meta.get("source_file") or meta.get("source") or "未知來源.txt"
                context_list.append(f"【文獻來源檔案：{filename}】\n{doc}")
            return "\n\n".join(context_list)
        return "（歷史資料庫中未檢索到相關文獻）"
    except Exception as e:
        return f"歷史知識庫檢索失敗: {str(e)}"
