import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# ===== 按实际项目配置核对 =====
BASE_URL = os.getenv("RAG_BASE_URL", "http://127.0.0.1:8000")
ASK_ENDPOINT = f"{BASE_URL}/rag/ask"

# 拒答关键词列表（已补上「没有记载」「无法回答」）
REFUSAL_KEYWORDS = [
    "资料不足",
    "未找到",
    "没有相关",
    "未提及",
    "未涉及",
    "无法确定",
    "缺失",
    "没有记载",
    "无法回答",
]

EVAL_SET_PATH = Path(__file__).parent / "eval_set.jsonl"
RESULT_PATH = Path(__file__).parent / "results" / "eval_run.jsonl"

# 若 /rag/ask 的 sources 没带原文，回退从本地 ChromaDB 按 chunk_id 读取
CHROMA_DIR = Path(__file__).resolve().parents[1] / "chroma_db"
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "my_collection")


def normalize(s: str) -> str:
    """去掉所有空白和 Markdown 星号 *，并将各种破折号/波浪号统一为 -"""
    s = re.sub(r"[\s*]+", "", s)
    s = re.sub(r"[–—～~]", "-", s)
    return s


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    return cases


def ask(client: httpx.Client, case: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = {"question": case["question"]}
    if case.get("filters"):
        payload["filters"] = case["filters"]
    resp = client.post(ASK_ENDPOINT, json=payload, timeout=60.0)
    resp.raise_for_status()
    return resp.json()


def _parse_sources(raw_sources: list[Any]) -> tuple[list[str], list[str], list[str]]:
    """
    从 resp['sources'] 提取：
    1. chunk_ids: 原始块 id（如 '工序参数表.md_2'）
    2. filenames: 去掉 '_数字' 后缀的文件名（如 '工序参数表.md'）
    3. labeled_contexts: 带 [chunk_id] 前缀的原文列表
    """
    chunk_ids: list[str] = []
    filenames: list[str] = []
    labeled_contexts: list[str] = []

    for item in raw_sources or []:
        if isinstance(item, str):
            cid = item
            text = ""
        elif isinstance(item, dict):
            cid = str(item.get("id") or item.get("chunk_id") or item.get("source") or "")
            text = str(item.get("content") or item.get("text") or item.get("document") or "")
        else:
            continue

        if cid:
            chunk_ids.append(cid)
            base = os.path.basename(cid)
            fname = re.sub(r"_\d+$", "", base)
            filenames.append(fname)
            if text:
                labeled_contexts.append(f"[{cid}]\n{text}")

    return chunk_ids, filenames, labeled_contexts


def _fetch_contexts_from_chroma(chunk_ids: list[str]) -> list[str]:
    """按 chunk_id 顺序回查原文，并在每段前加上 [chunk_id] 标注"""
    if not chunk_ids or not CHROMA_DIR.exists():
        return []
    try:
        import chromadb

        chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        col = chroma_client.get_collection(name=CHROMA_COLLECTION)
        got = col.get(ids=chunk_ids)
        doc_map = dict(zip(got.get("ids") or [], got.get("documents") or []))
        return [f"[{cid}]\n{doc_map[cid]}" for cid in chunk_ids if doc_map.get(cid)]
    except Exception:
        return []


def source_hit(case: dict[str, Any], filenames: list[str]) -> float | None:
    if case.get("type") == "no_answer":
        return None
    expected = case.get("expected_sources") or []
    if not expected:
        return None
    actual_set = set(filenames)
    hits = sum(1 for src in expected if src in actual_set)
    return round(hits / len(expected), 4)


def point_coverage(case: dict[str, Any], answer: str) -> float | None:
    if case.get("type") == "no_answer":
        return None
    expected_points = case.get("expected_points") or []
    if not expected_points:
        return None
    norm_ans = normalize(answer)
    hits = sum(1 for pt in expected_points if normalize(pt) in norm_ans)
    return round(hits / len(expected_points), 4)


def refused(answer: str) -> bool:
    return any(kw in answer for kw in REFUSAL_KEYWORDS)


def judge_faithful(
    llm: OpenAI, question: str, answer: str, contexts: list[str]
) -> dict[str, Any] | None:
    if refused(answer):
        return None
    if not contexts:
        return {"faithful": False, "reason": "未获取到检索上下文，无法核验"}

    joined_ctx = "\n\n---\n\n".join(contexts)
    prompt = (
        "只回答一个问题：答案里每一条事实（包括事实对应的来源文件名/编号），是否都能在资料中找到？\n"
        "注意：\n"
        "1. 题目中给出的条件不算答案的事实（若答案只是复述或承接题目中的已知条件，不算编造）。\n"
        "2. 每段资料开头方括号内的标识（如 [工序参数表.md_4]）即该段资料的所属文件与切片编号。\n"
        "严格输出 JSON 对象，格式为：{\"faithful\": true或false, \"reason\": \"一句话理由\"}\n\n"
        f"【题目】\n{question}\n\n"
        f"【资料】\n{joined_ctx}\n\n"
        f"【答案】\n{answer}"
    )

    resp = llm.chat.completions.create(
        model="deepseek-chat",
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": "你是严谨的事实核查裁判。只能依据给定资料及其方括号标注的来源判断答案是否忠实，严禁脑补，只输出合法 JSON。",
            },
            {"role": "user", "content": prompt},
        ],
    )
    raw = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(raw)
        return {
            "faithful": bool(data.get("faithful", False)),
            "reason": str(data.get("reason", "")),
        }
    except json.JSONDecodeError:
        return {"faithful": False, "reason": f"JSON解析失败: {raw[:80]}"}


def main() -> None:
    cases = load_cases(EVAL_SET_PATH)
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)

    api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
    llm = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    results: list[dict[str, Any]] = []

    with httpx.Client() as http_client:
        for case in cases:
            resp = ask(http_client, case)
            answer = str(resp.get("answer", ""))
            chunk_ids, filenames, contexts = _parse_sources(resp.get("sources") or [])
            if not contexts and chunk_ids:
                contexts = _fetch_contexts_from_chroma(chunk_ids)

            s_hit = source_hit(case, filenames)
            p_cov = point_coverage(case, answer)
            is_refused = refused(answer)
            is_no_answer = case.get("type") == "no_answer"
            refusal_ok = is_refused if is_no_answer else (not is_refused)
            false_refusal = (not is_no_answer) and is_refused
            faith = judge_faithful(llm, case["question"], answer, contexts)

            record = {
                "id": case["id"],
                "type": case["type"],
                "question": case["question"],
                "answer": answer,
                "sources": chunk_ids,
                "source_hit": s_hit,
                "point_coverage": p_cov,
                "refused": is_refused,
                "refusal_correct": refusal_ok,
                "false_refusal": false_refusal,
                "faithful": faith["faithful"] if faith is not None else None,
                "judge_reason": faith["reason"] if faith is not None else None,
            }
            results.append(record)

    with RESULT_PATH.open("w", encoding="utf-8") as out:
        for r in results:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ===== 汇总统计 =====
    non_na = [r for r in results if r["type"] != "no_answer"]
    na_cases = [r for r in results if r["type"] == "no_answer"]
    judged = [r for r in results if r["faithful"] is not None]
    false_refusal_ids = [r["id"] for r in non_na if r["false_refusal"]]

    avg_source = (
        sum(r["source_hit"] for r in non_na if r["source_hit"] is not None)
        / max(1, sum(1 for r in non_na if r["source_hit"] is not None))
    )
    avg_point = (
        sum(r["point_coverage"] for r in non_na if r["point_coverage"] is not None)
        / max(1, sum(1 for r in non_na if r["point_coverage"] is not None))
    )
    na_ok = sum(1 for r in na_cases if r["refused"])
    faith_ok = sum(1 for r in judged if r["faithful"])
    print(results)
    print(f"总题数 {len(results)}")
    print(f"来源命中（非 no_answer，平均）  {avg_source:.2f}")
    print(f"要点覆盖（非 no_answer，平均）  {avg_point:.2f}")
    print(f"拒答正确（no_answer）           {na_ok} / {len(na_cases)}")
    print(
        f"误拒（可答题触发拒答）          {len(false_refusal_ids)} / {len(non_na)}"
        + (f"（{', '.join(false_refusal_ids)}）" if false_refusal_ids else "")
    )
    print(f"忠实度（已判题数）              {faith_ok} / {len(judged)}")

    type_parts = []
    for t in ["single", "cross", "filter"]:
        sub = [r for r in results if r["type"] == t]
        if sub:
            s_avg = sum(r["source_hit"] for r in sub if r["source_hit"] is not None) / len(sub)
            p_avg = sum(r["point_coverage"] for r in sub if r["point_coverage"] is not None) / len(sub)
            type_parts.append(f"{t}(n={len(sub)}, 来源={s_avg:.2f}, 要点={p_avg:.2f})")
    print("按类型：" + " | ".join(type_parts))


if __name__ == "__main__":
    main()