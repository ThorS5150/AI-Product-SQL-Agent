import re

import psycopg

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|grant|truncate)\b", re.IGNORECASE
)


def get_schema(conn) -> str:
    """Liest Tabellen und Spalten aus dem information_schema."""
    query = """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()

    tables: dict[str, list[str]] = {}
    for table, column, dtype in rows:
        tables.setdefault(table, []).append(f"{column} {dtype}")
    return "\n".join(f"{t}({', '.join(cols)})" for t, cols in tables.items())


def is_safe(sql: str) -> bool:
    """Erste Verteidigungslinie: nur einzelne SELECT/WITH-Abfragen."""
    s = sql.strip().rstrip(";")
    return (
        s.lower().startswith(("select", "with"))
        and ";" not in s
        and not FORBIDDEN.search(s)
    )


def run_query(conn, sql: str, max_rows: int = 100):
    with conn.cursor() as cur:
        cur.execute(sql)
        columns = [d.name for d in cur.description]
        rows = cur.fetchmany(max_rows)
    return columns, rows
