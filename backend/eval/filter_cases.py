import chromadb
from pathlib import Path
from api.service.filters import build_where

DB_PATH = Path(__file__).parents[1].resolve() / "chroma_db"


def search(process: str | None = None,
           doc_type: str | None = None,
           version: str | None = None):
    client = chromadb.PersistentClient(DB_PATH)
    collection = client.get_collection(name="my_collection", embedding_function=None)
    where = build_where(process=process, doc_type=doc_type, version=version)
    print(where)
    data = collection.get(include=["documents","metadatas"], where=where)
    return data


if __name__ == "__main__":
    r1 = search(None,"作业规范",None)
    r2 = search(None,"参数表",None)
    r3 = search(None,"记录表",None)

    print("r1", r1["ids"])
    print("r2", r2["ids"])
    print("r3", r3["ids"])