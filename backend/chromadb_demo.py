import chromadb
from pathlib import Path
# from api.service.rag import combine_chunks, _normalize_filter
from embedding_data import embeddings_chunk
from embedding_demo import get_question_embedding
from api.schemas.rag import RagSource

DB_PATH = Path(__file__).parent / "chroma_db"

# meta_embeddings_chunk = combine_chunks(embeddings_chunk)

client = chromadb.PersistentClient(path=str(DB_PATH.resolve()))
collection = client.get_or_create_collection("my_collection", embedding_function=None)

# res = collection.get(where={"doc_type": "参数表"})
# collection.delete(ids=res["ids"])
# print(res)
print("count",collection.count())
data = collection.get(
    ids=["工序参数表.md_2", "质检记录表.md_5", "质检记录表.md_6"],
    include=["documents"],
)
for cid, doc in zip(data["ids"], data["documents"]):
    print(f"===== {cid} ({len(doc)} 字) =====")
    print(doc)
def save_to_db(docs: list[dict]):
    chunk_ids = []
    embeddings = []
    meta_datas = []
    documents = []
    for doc in docs:
        chunk_ids.append(doc["chunk_id"])
        embeddings.append(doc["embedding"])
        meta_datas.append({
            "process": doc["process"],
            "doc_type": doc["doc_type"],
            "version": doc["version"],
            "source": doc["source"],
        })
        documents.append(doc["content"])

    collection.upsert(ids=chunk_ids, embeddings=embeddings, metadatas=meta_datas, documents=documents)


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

        result = collection.query(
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
        print("查询报错",e)
        raise e
# save_to_db(meta_embeddings_chunk)
# query_embeddings(
#     "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？",
#     "作业规范", "V2.0","来料")
