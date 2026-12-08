import json
from collections import Counter
from pathlib import Path

EVAL_PATH = Path(__file__).parent / "eval_set.jsonl"
REQUIRED = {"id", "type", "question", "filters", "expected_sources", "expected_points", "note"}
TYPES = ("single", "cross", "no_answer", "filter")


def load_items(path: Path) -> list[dict]:
    items: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"第 {line_no} 行 JSON 解析失败: {e}") from e
    return items


def check(items: list[dict]) -> None:
    valid_types = set(TYPES)
    seen_ids: set[str] = set()
    for item in items:
        item_id = item.get("id")
        missing = REQUIRED - item.keys()
        if missing:
            raise ValueError(f"{item_id} 缺字段: {sorted(missing)}")
        if item["type"] not in valid_types:
            raise ValueError(f"{item_id} 非法 type: {item['type']}")
        if item_id in seen_ids:
            raise ValueError(f"重复 id: {item_id}")
        seen_ids.add(item_id)


if __name__ == "__main__":
    items = load_items(EVAL_PATH)
    check(items)
    c = Counter(item["type"] for item in items)
    print(" ".join(f"{t}={c[t]}" for t in TYPES))
    print(f"总数: {len(items)}")