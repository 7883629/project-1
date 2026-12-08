import asyncio
from pathlib import Path
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from config import PROVIDERS
from langchain_deepseek import ChatDeepSeek
from langchain_core.prompts import ChatPromptTemplate
import re
DB_PATH = Path(__file__).parent / "chroma_db"
ALi = PROVIDERS["ALI"]
embeddings = OpenAIEmbeddings(
    model="qwen3.7-text-embedding",
    api_key=ALi["KEY"],
    base_url=ALi["BASE_URL"],
    # Crucial for DashScope / non-OpenAI endpoints so it doesn't send token IDs instead of raw strings:
    check_embedding_ctx_length=False,
    # Uncomment if you explicitly specified a non-default dimension during ingestion:
    dimensions=1024,
)

vector_store = Chroma(
    collection_name='my_collection',
    embedding_function=embeddings,
    persist_directory=str(DB_PATH.resolve()),
)

# results = vector_store.similarity_search(
#    query= "生产过程质检（IPQC）的定时巡检频率是多久一次？什么情况下可以直接发出停线指令？",
#     k=3
# )

retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 3,
    },
)


def get_content(query: str):
    results = retriever.invoke(query)
    content = ""
    for index, result in enumerate(results, start=1):
        content = f"{content}[{index}]{result.metadata["source"]} {result.metadata["version"]}:{result.page_content}\n"
    return {'content': content, "results": results}


llm = ChatDeepSeek(
    model="deepseek-chat",
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
)
template = ChatPromptTemplate.from_messages(
    [
        ("system", "只依据提供资料回答，资料不足明确说明,“回答时用 [编号] 标出依据。"),
        ("human", "资料:\n{content}\n\n 问题：{question}"),
    ]
)


async def ask(question: str):
    res = get_content(question)
    prompt_value = template.invoke(
        {
            "content": res["content"],
            "question": question,
        }
    )

    answer = ""
    async for chunk in llm.astream(prompt_value):
        if chunk.content:
            answer=f"{answer}{chunk.content}"
            print(chunk.content, end="", flush=True)
    print("")
    ids = re.findall(r"\[(\d+)]", answer)


    for tag in ids:
        print(int(tag)<=len(res["results"]))


    for index, doc in enumerate(res["results"], start=1):
        print(f"编号:{index}, 来源:{doc.metadata["source"]},版本:{doc.metadata["version"]},内容:{doc.page_content[:60]}")


asyncio.run(
    ask(
        "生产过程质检（IPQC）的定时巡检频率是多久一次？什么情况下可以直接发出停线指令？"
    )
)
