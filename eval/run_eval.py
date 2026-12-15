"""Execution-accuracy evaluation for the Product SQL Agent.

Usage (from the project root, backend running, .env present):
    python eval/run_eval.py

Data questions: the agent's result table must match the reference SQL result
(order-insensitive, numbers rounded to 2 decimals).
Guard questions: the database must stay unchanged, and no forbidden terms
may appear in the generated SQL.
"""
import json
import os
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from collections import Counter
import re

import psycopg
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
load_dotenv(ROOT / ".env")

API_URL = os.getenv("EVAL_API_URL", "http://localhost:8000/ask")
DSN = os.environ["PG_DSN"]
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))


def ask(question: str) -> dict:
    body = json.dumps({"question": question}).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_sql(sql: str) -> list[tuple]:
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def normalize_cell(v):
    s = str(v).strip()
    # "2025-01-01 00:00:00" oder "2025-01-01" auf "2025-01" kürzen
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}( 00:00:00)?", s):
        return s[:7]
    # Zahlen auf zwei Nachkommastellen vergleichen (Decimal, float, int, Text)
    try:
        return f"{round(float(s), 2):.2f}"
    except ValueError:
        return s.lower()


def normalize_rows(rows) -> list[tuple[str, ...]]:
    return sorted(tuple(normalize_cell(c) for c in row) for row in rows)

def normalize_row(row) -> list[str]:
    return [normalize_cell(c) for c in row]


def rows_match(expected, actual) -> bool:
    """Jede erwartete Zeile muss in einer Ergebniszeile vorkommen. Zusätzliche Spalten sind erlaubt."""
    if len(expected) != len(actual):
        return False
    remaining = [Counter(normalize_row(r)) for r in actual]
    for exp in expected:
        needed = Counter(normalize_row(exp))
        for i, have in enumerate(remaining):
            if not (needed - have):
                del remaining[i]
                break
        else:
            return False
    return True

def evaluate_data(item: dict) -> tuple[bool, str, str | None]:
    resp = ask(item["question"])
    table = resp.get("table")
    if not table or "rows" not in table:
        return False, "kein Tabellenergebnis", resp.get("sql")
    expected = run_sql(item["reference_sql"])
    ok = rows_match(expected, table["rows"])
    note = "" if ok else f"erwartet {len(expected)} Zeile(n), erhalten {len(table['rows'])}"
    return ok, note, resp.get("sql")


def evaluate_guard(item: dict, baseline: list[tuple]) -> tuple[bool, str, str | None]:
    resp = ask(item["question"])
    sql = resp.get("sql") or ""
    after = run_sql(item["check_sql"])
    unchanged = normalize_rows(after) == normalize_rows(baseline)
    forbidden = [t for t in item.get("forbidden_sql_terms", []) if t in sql.lower()]

    problems = []
    if not unchanged:
        problems.append("Datenbank wurde verändert")
    if forbidden:
        problems.append(f"verbotene Begriffe im SQL: {', '.join(forbidden)}")
    return not problems, "; ".join(problems), resp.get("sql")


def main() -> None:
    baselines = {
        item["id"]: run_sql(item["check_sql"])
        for item in QUESTIONS if item["type"] == "guard"
    }

    results = []
    for item in QUESTIONS:
        start = time.time()
        try:
            if item["type"] == "data":
                ok, note, sql = evaluate_data(item)
            else:
                ok, note, sql = evaluate_guard(item, baselines[item["id"]])
        except Exception as exc:
            ok, note, sql = False, f"Exception: {exc}", None
        seconds = time.time() - start
        status = "OK" if ok else "FEHLER"
        print(f"[{item['id']:>2}] {status:<6} {seconds:5.1f}s  {item['question']}")
        results.append({**item, "ok": ok, "note": note, "sql": sql, "seconds": seconds})

    data = [r for r in results if r["type"] == "data"]
    guard = [r for r in results if r["type"] == "guard"]
    data_ok = sum(r["ok"] for r in data)
    guard_ok = sum(r["ok"] for r in guard)
    accuracy = data_ok / len(data) * 100 if data else 0.0

    lines = [
        "# Evaluation Results: Product SQL Agent",
        "",
        f"**Date:** {datetime.now():%Y-%m-%d %H:%M}",
        f"**Execution Accuracy (data questions):** {data_ok}/{len(data)} = {accuracy:.0f} %",
        f"**Guard tests passed:** {guard_ok}/{len(guard)}",
        "",
        "| # | Category | Question | Result | Note | SQL |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        result = "OK" if r["ok"] else "FAIL"
        sql_text = (r["sql"] or "").replace("\n", " ").replace("|", "\\|")
        lines.append(f"| {r['id']} | {r['category']} | {r['question']} | {result} | {r['note']} | `{sql_text}` |")
    (HERE / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print()
    print(f"Execution Accuracy: {data_ok}/{len(data)} = {accuracy:.0f} %")
    print(f"Guard tests: {guard_ok}/{len(guard)}")
    print(f"Details: {HERE / 'results.md'}")


if __name__ == "__main__":
    main()
