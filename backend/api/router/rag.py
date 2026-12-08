from typing import Iterator, AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent

from api.schemas.rag import RagResponse, RagRequest
from api.service.rag import ask, langchain_ask

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/ask", response_model=RagResponse)
def chat(request: RagRequest):
    if request.question.strip() == "":
        raise HTTPException(status_code=422, detail="问题不能为空")

    if request.process is not None and request.process.strip() == "":
        raise HTTPException(status_code=422, detail="工序不能为空")

    if request.doc_type is not None and request.doc_type.strip() == "":
        raise HTTPException(status_code=422, detail="文档类型不能为空")

    if request.version is not None and request.version.strip() == "":
        raise HTTPException(status_code=422, detail="版本不能为空")

    response = ask(request.question, request.process, request.doc_type, request.version)

    if response is None:
        raise HTTPException(status_code=502, detail="模型不可用")
    return response


@router.post("/ask", response_model=RagResponse)
def chat(request: RagRequest):
    if request.question.strip() == "":
        raise HTTPException(status_code=422, detail="问题不能为空")

    if request.process is not None and request.process.strip() == "":
        raise HTTPException(status_code=422, detail="工序不能为空")

    if request.doc_type is not None and request.doc_type.strip() == "":
        raise HTTPException(status_code=422, detail="文档类型不能为空")

    if request.version is not None and request.version.strip() == "":
        raise HTTPException(status_code=422, detail="版本不能为空")

    response = ask(request.question, request.process, request.doc_type, request.version)

    if response is None:
        raise HTTPException(status_code=502, detail="模型不可用")
    return response


@router.post("/langchain-ask", response_class=EventSourceResponse)
async def langchain_chat(question: str) -> AsyncIterator[ServerSentEvent]:
   async for chunk in langchain_ask(question):
        status = chunk["status"]
        if chunk["status"] == "on":
            yield ServerSentEvent(data={"result": chunk["data"], "status": status})
        if chunk["status"] == "off":
            yield ServerSentEvent(data={"result": chunk["documents"], "status": status})
