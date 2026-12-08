from pathlib import Path
from embedding_demo import create_embedding
from chromadb_demo import save_to_db
DOC_DIR = Path(__file__).parent / "data/parsed"


def get_docs() -> list[dict]:
    file_list = []
    for item in DOC_DIR.glob("*.md"):
        if item.is_file():
            content = item.read_text(encoding="utf-8")
            has_content = bool(content.strip())
            if has_content:
                file_list.append({
                    "content": content,
                    "source": item.name
                })
            else:
                print(f"{item.name} 没有数据")
    return file_list


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 60) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("非法的chunk_size")

    if 0 <= overlap < chunk_size:
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            print(start, text_len)
            chunks.append(text[start:start + chunk_size])
            if start + chunk_size >= text_len:
                break
            start += chunk_size - overlap
        return chunks
    else:
        raise ValueError("非法的chunk_size,overlap")


docs_metadata = [
    {
        "source": "工序参数表.md",
        "process": ["制程"],
        "doc_type": "参数表",
        "version": "V1.0"
    },
    {
        "source": "质检记录表.md",
        "process": ["制程", "成品"],
        "doc_type": "记录表",
        "version": "V1.0"
    },
]


def build_chunks(docs: list[dict]) -> list[dict]:
    docs_metadata_map = {str(doc["source"]): doc for doc in docs_metadata}

    chunks = []
    for item in docs:
        chunk_list = chunk_text(item["content"])

        metadata = docs_metadata_map[str(item["source"])]

        chunks.extend(
            [{"chunk_id": f"{item['source']}_{index}",
              "source": item["source"],
              "content": row,
              "process": metadata["process"],
              "doc_type": metadata["doc_type"],
              "version": metadata["version"],
              "embedding": create_embedding(row)[0].embedding
              } for index, row in enumerate(chunk_list)])

    return chunks


def filter_chunks(chunks, process=None) -> list[dict]:
    if process is None: return chunks
    process = process.strip()
    if len(process) == 0:
        raise ValueError("不合法的筛选条件")

    new_chunks = []
    for chunk in chunks:
        if process in chunk["process"]:
            new_chunks.append(chunk)
    return new_chunks


files = get_docs()
chunks_list = build_chunks(files)
save_to_db(chunks_list)
print(chunks_list)

# filter_chunks = filter_chunks(chunks_list,"返工")

# print("数组长度",len(filter_chunks))
# for item in chunks_list:
#     # chunk_list = chunk_text(item["content"])
#     #     print(item["source"], len(item["content"]))
#     print(item["source"], len(item["content"]),item["chunk_id"])
