from pathlib import Path
from api.schemas.rag import RagSource
import chromadb
import jieba
from rank_bm25 import BM25Okapi
DB_PATH = Path(__file__).parent.parent.parent / "chroma_db"

client = chromadb.PersistentClient(path=str(DB_PATH.resolve()))
collection = client.get_or_create_collection("my_collection", embedding_function=None)


def _normalize_filter(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("不合法的筛选条件")
    return cleaned


def query_embeddings(embeddings, doc_type: str | None = None, version: str | None = None,
                     process: str | None = None):
    if embeddings is None or len(embeddings) == 0:
        raise ValueError("向量不能为空")

    doc_type = _normalize_filter(doc_type)
    version = _normalize_filter(version)
    process = _normalize_filter(process)

    # embeddings = get_question_embedding(question)
    # if embeddings is None:
    #     return

    try:
        where = None
        conditions = []
        if doc_type is not None:
            conditions.append({"doc_type": {"$eq": doc_type}})

        if version is not None:
            conditions.append({"version": {"$eq": version}})

        if process is not None:
            conditions.append({"process": {"$contains": process}})

        if len(conditions) >= 2:
            where = {"$and": conditions}

        if len(conditions) == 1:
            where = conditions[0]

        result = collection.get(
            query_embeddings=[embeddings],
            n_results=3,
            include=["documents", "metadatas", "distances"],
            where=where
        )
        ids = result["ids"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]
        documents = result["documents"][0]
        result_list: list[RagSource] = []
        for index, item in enumerate(ids):
            # print("id:", item)
            # print("metadata:", metadatas[index])
            # print("distance:", distances[index])
            # print("document:", documents[index])
            result_list.append(RagSource(**{
                "chunk_id": item,
                "source": metadatas[index]["source"],
                "distance": distances[index],
                "content": documents[index],
            }))
        return result_list
    except Exception as e:
        print("查询报错", e)
        raise e


def bm25_search(question: str, top_k: int = 3) -> list[tuple[str, float]]:
    result = collection.get(
       include=["documents"],
    )
    ids = result.get("ids") or []
    documents = result.get("documents") or []

    tokenized_corpus: list[list[str]] = [jieba.lcut(document) for document in documents]

    bm25 = BM25Okapi(tokenized_corpus)

    tokenized_query: list[str] = jieba.lcut("")

    scores = bm25.get_scores(tokenized_query)

    # 5. 配对、按分数从大到小排序，取前 top_k 个
    ranked: list[tuple[str, float]] = sorted(
        zip(ids, (float(s) for s in scores)),
        key=lambda item: item[1],
        reverse=True,
    )[:top_k]

    return ranked


result = bm25_search("某批来料共有 30 箱，最少开箱抽检多少箱？关键尺寸公差是多少？")

print("1111",result)