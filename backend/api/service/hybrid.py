from pathlib import Path
import chromadb
from filters import build_where

from api.service.bm25 import bm25_search
from embedding_demo import get_question_embedding

DB_PATH = Path(__file__).parents[2].resolve() / "chroma_db"


def vector_search(question: str,
                  top_k: int = 3,
                  process: str | None = None,
                  doc_type: str | None = None,
                  version: str | None = None) -> list[tuple[str, float]]:
    client = chromadb.PersistentClient(DB_PATH)
    collection = client.get_collection(name="my_collection", embedding_function=None)
    where = build_where(process=process, doc_type=doc_type, version=version)

    data = collection.get(include=["documents"], where=where)
    ids: list[str] = data["ids"]
    if len(ids) == 0:
        return []

    q_emb = get_question_embedding(question)
    res = collection.query(
        query_embeddings=[q_emb],
        n_results=len(ids),
        include=["distances"],
        where=where,
    )

    ids = res['ids'][0]

    if len(ids) == 0:
        return []

    distances = res['distances'][0]
    return list(zip(ids, distances))[:top_k]


def hybrid_search(question: str, top_k: int = 3,
                  process: str | None = None,
                  doc_type: str | None = None,
                  version: str | None = None) -> list[tuple[str, float]]:
    vec_ranked = vector_search(question, 6, process=process, doc_type=doc_type, version=version)
    bm25_ranked = bm25_search(question, 6, process=process, doc_type=doc_type, version=version)
    k = 60
    rrf_scores: dict[str, float] = {}

    for rank, (doc_id, _) in enumerate(vec_ranked, start=1):
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)

    for rank, (doc_id, _) in enumerate(bm25_ranked, start=1):
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)

    merged = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return merged[:top_k]


if __name__ == "__main__":
    q1 = "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？"
    print("=== 纯向量 top3 ===")
    for item in vector_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)
    print("=== BM25 top3 ===")
    for item in bm25_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)
    print("=== 混合 RRF top3 ===")
    for item in hybrid_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)
