import json
import sqlite3
from pathlib import Path

DB_PATH = Path("mes.db")
ORDERS_PATH = Path("orders.json")


def create_table(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON")

    result = conn.execute("""
                          SELECT COUNT(q.id), w.id, w.product, q.inspected_qty, q.defect_qty
                          FROM quality_checks AS q
                                   INNER JOIN work_orders AS w ON w.id = q.work_order_id
                          """)

    for row in result:
        print(row)

    # conn.execute("""
    #              CREATE TABLE IF NOT EXISTS sessions
    #              (
    #                  id         TEXT PRIMARY KEY,
    #                  created_at TEXT NOT NULL
    #              )
    #              """)
    #
    # conn.execute("""
    #              CREATE TABLE IF NOT EXISTS messages
    #              (
    #                  id         INTEGER PRIMARY KEY AUTOINCREMENT,
    #                  session_id TEXT NOT NULL REFERENCES sessions(id),
    #                  role       TEXT NOT NULL CHECK ( role IN ('user', 'assistant')),
    #                  content    TEXT NOT NULL,
    #                  created_at TEXT NOT NULL
    #              )
    #              """)
    #
    # conn.execute("""
    #              CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id)
    #              """)
    # conn.commit()

    # conn.execute("""
    #              CREATE TABLE IF NOT EXISTS quality_checks
    #              (
    #                  id            INTEGER PRIMARY KEY AUTOINCREMENT,
    #                  work_order_id INTEGER NOT NULL REFERENCES work_orders (id),
    #                  inspected_qty INTEGER NOT NULL CHECK (inspected_qty > 0),
    #                  defect_qty    INTEGER NOT NULL DEFAULT 0 CHECK (defect_qty >= 0 AND defect_qty <= inspected_qty),
    #                  created_at    TEXT    NOT NULL
    #              )
    #              """)
    #
    # conn.execute("""
    #              INSERT INTO quality_checks (work_order_id, inspected_qty, defect_qty, created_at)
    #              VALUES (1, 50, 3,'1794814360008')
    #              """)
    # conn.execute("""
    #              INSERT INTO quality_checks (work_order_id, inspected_qty, defect_qty, created_at)
    #              VALUES (1, 10, 1, '1794814360008')
    #              """)
    #
    # conn.execute("""
    #              INSERT INTO quality_checks (work_order_id, inspected_qty, defect_qty, created_at)
    #              VALUES (2, 60, 5, '1794814360008')
    #              """)
    # conn.commit()


# def import_orders(conn: sqlite3.Connection) -> int:
#     orders = json.loads(ORDERS_PATH.read_text(encoding="utf-8"))
#     rows = [
#         (
#             o["id"],
#             o["product"],
#             o["total_qty"],
#             o["defect_qty"],
#             o.get("defect_desc"),
#             o.get("created_at"),
#         )
#         for o in orders
#     ]
#     conn.executemany(
#         """
#         INSERT OR REPLACE INTO work_orders
#             (id, product, total_qty, defect_qty, defect_desc, created_at)
#         VALUES (?, ?, ?, ?, ?, ?)
#         """,
#         rows,
#     )
#     return len(rows)


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        create_table(conn)
    #     count = import_orders(conn)
    # print(f"导入 {count} 条工单到 {DB_PATH}")


if __name__ == "__main__":
    main()
