from pathlib import Path
import chromadb
import jieba
from rank_bm25 import BM25Okapi
from filters import build_where

DB_PATH = Path(__file__).parents[2].resolve() / "chroma_db"


def bm25_search(question: str, top_k: int = 3,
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
    documents: list[str] = data["documents"]


    tokenized_doc = [jieba.lcut(doc) for doc in documents]
    bm25 = BM25Okapi(tokenized_doc)

    query_tokens = jieba.lcut(question)
    scores = bm25.get_scores(query_tokens)

    ranked = sorted(zip(ids, scores), key=lambda item: item[1], reverse=True)

    return [(doc_id, float(score)) for doc_id, score in ranked[:top_k]]


if __name__ == "__main__":
    print("Chroma path", DB_PATH)
    q1 = "某批来料共有 30 箱，最少开箱抽检多少箱？关键尺寸公差是多少？"
    for rank, (cid, score) in enumerate(bm25_search(q1)):
        print(f"{rank}. {cid} | bm25={score:.4f}")
