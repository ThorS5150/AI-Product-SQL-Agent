import os
import pathlib
import sys


# Projektwurzel in den Importpfad aufnehmen, damit "common" gefunden wird
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from mcp.server.fastmcp import FastMCP  # noqa: E402

from common.sql_utils import get_schema, is_safe, run_query  # noqa: E402

# imports to create charts
import uuid
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

mcp = FastMCP("product-db")

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHART_DIR = ROOT / "charts"
CHART_TYPES = {"bar", "line", "pie"}

def connect():
    return psycopg.connect(os.environ["PG_DSN"])

@mcp.tool()
def describe_schema() -> str:
    """Liefert alle Tabellen und Spalten der Datenbank."""
    with connect() as conn:
        return get_schema(conn)


@mcp.tool()
def query(sql: str) -> dict:
    """Führt genau eine SELECT-Abfrage aus und gibt bis zu 100 Zeilen zurück."""
    if not is_safe(sql):
        return {"error": "Nur einzelne SELECT-Abfragen sind erlaubt."}
    with connect() as conn:
        try:
            columns, rows = run_query(conn, sql, max_rows=100)
            return {"columns": columns, "rows": [[str(v) for v in r] for r in rows]}
        except psycopg.Error as exc:
            conn.rollback()
            # Fehler als Ergebnis zurückgeben, damit der Agent korrigieren kann
            return {"error": str(exc)}

@mcp.tool()
def chart_query(sql: str, chart_type: str, x_column: str, y_column: str, title: str = "") -> dict:
    """Run a read-only SQL query and draw a bar, line or pie chart.
    Returns the chart file name plus the data rows, so the answer can name the values."""

    if chart_type not in CHART_TYPES:
        return {"error": f"chart_type must be one of {', '.join(sorted(CHART_TYPES))}."}
    if not is_safe(sql):
        return {"error": "Only single SELECT-Querys allowed."}
    
    try:
        import matplotlib
        matplotlib.use("Agg")  # Diagramm ohne Fenster erzeugen
        import matplotlib.pyplot as plt
    except ImportError:
        return {"error": "matplotlib is not installed."}
    

    with connect() as conn:
        try:
            columns, rows = run_query(conn, sql, max_rows=100)
        except psycopg.Error as exc:
            conn.rollback()
            return {"error": str(exc)}
    
    if not rows:
        return {"error": "The query did not return any data for a chart."}
    if x_column not in columns or y_column not in columns:
        return {"error": f"Columns do not appear in the results. Available:{columns}"}

    xi, yi = columns.index(x_column), columns.index(y_column)
    labels = [str(r[xi]) for r in rows]
    try:
        values = [float(r[yi]) for r in rows]
    except (TypeError, ValueError):
        return {"error": f"Column {y_column} is not nummeric."}

    # create the plot with matplotlib
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if chart_type == "bar":
        ax.bar(labels, values)
    elif chart_type == "line":
        ax.plot(labels, values, marker="o")
    else:
        ax.pie(values, labels=labels, autopct="%1.1f %%")
        ax.axis("equal")

    ax.set_title(title or f"{y_column} nach {x_column}")
    if chart_type != "pie":
        ax.set_xlabel(x_column)
        ax.set_ylabel(y_column)
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()

    # Bild nur als Datei speichern. Der Base64-Inhalt würde sonst im Kontext des LLM landen.
    CHART_DIR.mkdir(exist_ok=True)
    filename = f"{uuid.uuid4().hex}.png"
    fig.savefig(CHART_DIR / filename, dpi=100)
    plt.close(fig)

    return {"chart_file": filename, "chart_type": chart_type, "columns": columns, "rows": [[str(v) for v in r] for r in rows]}

if __name__ == "__main__":
    mcp.run()  # stdio
