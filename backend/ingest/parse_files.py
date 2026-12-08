import pdfplumber
from pathlib import Path
from openpyxl import load_workbook
import subprocess
import re
from collections import defaultdict
PDF_FILE_PATH = Path(__file__).parents[1].resolve() / "data/raw/工序参数表.pdf"
XLSX_FILE_PATH = Path(__file__).parents[1].resolve() / "data/raw/质检记录表.xlsx"


META_KEYS = {"文档编号", "版本号", "文件类型", "适用范围", "生效日期", "编制", "审核", "批准"}

def is_meta_table(table_data) -> bool:
    """键值对形式的文档信息表：偶数列是标签、奇数列是值"""
    rows = [
        [str(c).replace("\n", " ").strip() if c is not None else "" for c in row]
        for row in table_data or []
    ]
    rows = [r for r in rows if any(r)]
    if not rows or len(rows) > 4:
        return False
    for r in rows:
        if len(r) % 2 != 0:
            return False
        if not all(r[i] in META_KEYS for i in range(0, len(r), 2)):
            return False
    return True

def table_to_markdown(table):
    """Markdown 表格，数据单元格带列名（工序：漂色）"""
    if not table:
        return ""

    cleaned = [
        [str(cell).replace("\n", "").strip() if cell is not None else "" for cell in row]
        for row in table
    ]
    cleaned = [row for row in cleaned if any(row)]
    if len(cleaned) < 1:
        return ""

    header = cleaned[0]
    separator = ["---"] * len(header)

    md_lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]

    for row in cleaned[1:]:
        row_padded = row + [""] * (len(header) - len(row))
        labeled_cells = []
        for col_name, value in zip(header, row_padded[:len(header)]):
            if value:
                labeled_cells.append(f"{col_name}：{value}")
            else:
                labeled_cells.append("")
        md_lines.append("| " + " | ".join(labeled_cells) + " |")

    return "\n".join(md_lines)


PAGE_FOOTER_PATTERN = re.compile(r"Page\s+\d+\s+of\s+\d+", re.IGNORECASE)


def extract_page_mixed(page):
    """按从上到下的顺序组合文本与表格"""
    all_tables = page.find_tables()
    tables = [t for t in all_tables if not is_meta_table(t.extract())]
    table_bboxes = [t.bbox for t in tables]

    def not_within_bboxes(obj):
        if obj.get("object_type") != "char":
            return True
        x_center = (obj["x0"] + obj["x1"]) / 2
        y_center = (obj["top"] + obj["bottom"]) / 2
        for (x0, top, x1, bottom) in table_bboxes:
            if x0 <= x_center <= x1 and top <= y_center <= bottom:
                return False
        return True

    filtered_page = page.filter(not_within_bboxes)
    text_lines = filtered_page.extract_text_lines()

    elements = []
    for line in text_lines:
        if PAGE_FOOTER_PATTERN.search(line["text"]):
            continue
        elements.append({
            "top": line["top"],
            "content": line["text"]
        })

    for table in tables:
        md_table = table_to_markdown(table.extract())
        if md_table:
            elements.append({
                "top": table.bbox[1],
                "content": f"\n{md_table}\n"
            })

    elements.sort(key=lambda x: x["top"])
    return "\n".join(el["content"] for el in elements)

def parse_pdf(pdf_path: str | Path) -> str:
    """
    解析 PDF，返回 Markdown 文本。

    用法:
        md = parse_pdf("工序参数表.pdf")
        print(md)
        # 或保存
        Path("output.md").write_text(md, encoding="utf-8")
    """
    pdf_path = Path(pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        all_pages = []
        for i, page in enumerate(pdf.pages, start=1):
            content = extract_page_mixed(page)
            all_pages.append(f"## 第 {i} 页\n\n{content}")

        final_markdown = "\n\n---\n\n".join(all_pages)

    return final_markdown


def recalculate_excel(xlsx_path: Path):
    """Recalculate formulas so data_only=True can see the values."""
    try:
        subprocess.run(
            [
                "python",
                "/usr/share/grok/bundled-skills/bundled__xlsx/scripts/recalc.py",
                str(xlsx_path),
            ],
            check=False,
            capture_output=True,
            timeout=60,
        )
    except Exception:
        pass  # continue even if recalc fails


def looks_like_real_header(cells: list[str]) -> bool:
    non_empty = [c for c in cells if c]
    if len(non_empty) < 4:
        return False
    # Real column headers usually don't contain colons
    if any("：" in c or ":" in c for c in non_empty):
        return False
    short = sum(1 for c in non_empty if len(c) <= 12)
    return short >= 3


def parse_xlsx(xlsx_path: str | Path, recalc: bool = True) -> str:
    """
        Parse 质检记录表.xlsx into clean Markdown.
        Calculates summary statistics itself (no dependency on Excel formula cache).
        """
    xlsx_path = Path(xlsx_path)
    wb = load_workbook(xlsx_path, data_only=True)  # read formulas + values
    result = []

    # ========== 1. 质检记录明细 ==========
    ws = wb["质检记录明细"]
    result.append("# 质检记录明细\n")

    # Title
    title = ws["A1"].value
    if title:
        result.append(f"## {title}\n")

    # Metadata (rows 2-3)
    for row in ws.iter_rows(min_row=2, max_row=3, values_only=True):
        parts = [str(c).strip() for c in row if c is not None]
        if parts:
            result.append(" | ".join(parts) + "\n")

    # Data table (header at row 5)
    header = [str(c).strip() if c else "" for c in next(ws.iter_rows(min_row=5, max_row=5, values_only=True))]
    header = [h for h in header if h]
    header_len = len(header)

    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(["---"] * header_len) + " |",
    ]

    records = []  # for later summary calculation
    for row in ws.iter_rows(min_row=6, max_row=25, values_only=True):
        cells = [str(c).strip() if c is not None else "" for c in row]
        if not any(cells):
            continue
        padded = (cells + [""] * header_len)[:header_len]

        # Special summary row
        if "合计" in padded[0] or "总览" in padded[0]:
            lines.append("| " + " | ".join(padded) + " |")
            continue

        # Normal data row → 列名：值
        labeled = [f"{col}：{val}" if val else "" for col, val in zip(header, padded)]
        lines.append("| " + " | ".join(labeled) + " |")

        # Keep for summary
        records.append({
            "工序": padded[1],
            "数量": int(padded[3] or 0),
            "判定": padded[4],
            "抽检总数": int(padded[5] or 0),
        })

    result.append("\n".join(lines) + "\n")

    # ========== 2. 工序缺陷汇总 (calculated) ==========
    result.append("# 工序缺陷汇总\n")
    result.append("## 各工序质检结果汇总统计（SIM-QC-005）\n")

    # Aggregate
    stats = defaultdict(lambda: {"检验批次数": 0, "合格批数": 0, "返工批数": 0,
                                 "让步接收": 0, "报废批数": 0, "缺陷总数量": 0, "抽检总数量": 0})
    for r in records:
        p = r["工序"]
        stats[p]["检验批次数"] += 1
        stats[p]["缺陷总数量"] += r["数量"]
        stats[p]["抽检总数量"] += r["抽检总数"]
        if r["判定"] == "合格":
            stats[p]["合格批数"] += 1
        elif r["判定"] == "返工":
            stats[p]["返工批数"] += 1
        elif r["判定"] == "让步接收":
            stats[p]["让步接收"] += 1
        elif r["判定"] == "报废":
            stats[p]["报废批数"] += 1

    sum_header = ["工序名称", "检验批次数", "合格批数", "返工批数", "让步接收",
                  "报废批数", "缺陷总数量", "抽检总数量", "综合不良率"]
    sum_lines = [
        "| " + " | ".join(sum_header) + " |",
        "| " + " | ".join(["---"] * len(sum_header)) + " |",
    ]

    total = {k: 0 for k in ["检验批次数", "合格批数", "返工批数", "让步接收", "报废批数", "缺陷总数量", "抽检总数量"]}
    for process in ["原料分拣", "清洗预处理", "漂色", "染色", "烫发", "定型", "护理烘干", "成品包装"]:
        s = stats[process]
        rate = s["缺陷总数量"] / s["抽检总数量"] if s["抽检总数量"] else 0
        row = [
            process,
            str(s["检验批次数"]),
            str(s["合格批数"]),
            str(s["返工批数"]),
            str(s["让步接收"]),
            str(s["报废批数"]),
            str(s["缺陷总数量"]),
            str(s["抽检总数量"]),
            f"{rate:.2%}",
        ]
        labeled = [f"{col}：{val}" for col, val in zip(sum_header, row)]
        sum_lines.append("| " + " | ".join(labeled) + " |")

        for k in total:
            total[k] += s[k]

    # Total row
    total_rate = total["缺陷总数量"] / total["抽检总数量"] if total["抽检总数量"] else 0
    total_row = [
        "总计",
        str(total["检验批次数"]),
        str(total["合格批数"]),
        str(total["返工批数"]),
        str(total["让步接收"]),
        str(total["报废批数"]),
        str(total["缺陷总数量"]),
        str(total["抽检总数量"]),
        f"{total_rate:.2%}",
    ]
    sum_lines.append("| " + " | ".join(total_row) + " |")
    result.append("\n".join(sum_lines) + "\n")

    # ========== 3. 判定标准与规范 ==========
    ws = wb["判定标准与规范"]
    result.append("# 判定标准与规范\n")
    if ws["A1"].value:
        result.append(f"## {ws['A1'].value}\n")

    # Section 1 + table
    result.append("## 一、批次质检判定标准说明\n")
    std_header = [str(c).strip() if c else "" for c in next(ws.iter_rows(min_row=4, max_row=4, values_only=True))]
    std_header = [h for h in std_header if h]
    std_lines = [
        "| " + " | ".join(std_header) + " |",
        "| " + " | ".join(["---"] * len(std_header)) + " |",
    ]
    for row in ws.iter_rows(min_row=5, max_row=8, values_only=True):
        cells = [str(c).strip() if c is not None else "" for c in row]
        padded = (cells + [""] * len(std_header))[:len(std_header)]
        labeled = [f"{col}：{val}" if val else "" for col, val in zip(std_header, padded)]
        std_lines.append("| " + " | ".join(labeled) + " |")
    result.append("\n".join(std_lines) + "\n")

    # Section 2
    result.append("## 二、记录填写与归档规范\n")
    for row in ws.iter_rows(min_row=12, max_row=15, values_only=True):
        parts = [str(c).strip() for c in row if c is not None]
        if parts:
            result.append(" | ".join(parts) + "\n")

    wb.close()
    return "\n".join(result).strip() + "\n"
if __name__ == "__main__":
    FILE_PATH = Path(__file__).parents[1].resolve() / "data/raw/工序参数表.xlsx"

    md_text_1 = parse_xlsx(XLSX_FILE_PATH)
    md_text_2 = parse_pdf(PDF_FILE_PATH)


    # 保存为文件
    output_path_1 = XLSX_FILE_PATH.with_suffix(".md")
    output_path_1.write_text(md_text_1, encoding="utf-8")

    # 保存为文件
    output_path_2 = PDF_FILE_PATH.with_suffix(".md")
    output_path_2.write_text(md_text_2, encoding="utf-8")

    print(md_text_2)

    print(md_text_1)