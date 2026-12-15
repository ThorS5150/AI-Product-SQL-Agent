import json
import os
import io
import sys
import tempfile
import wave
import base64
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, File, UploadFile
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from pydantic import BaseModel

from agent.graph import build_graph, model_name

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

CHARTS_DIR = ROOT / "charts"
state: dict = {}

PIPER_EXE = os.getenv("PIPER_EXE", str(ROOT / "piper" / "piper.exe"))

VOICE_FILES = {
    "en": os.getenv("PIPER_MODEL_EN", str(ROOT / "voices" / "en_US-lessac-medium.onnx")),
    "fr": os.getenv("PIPER_MODEL_FR", str(ROOT / "voices" / "fr_FR-siwis-medium.onnx")),
}

class SpeakRequest(BaseModel):
    text: str
    language: str = "en"

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MultiServerMCPClient({
        "product-db": {
            "command": sys.executable,
            "args": [str(ROOT / "mcp_server" / "server.py")],
            "transport": "stdio",
            # Umgebung vollständig übernehmen (Windows braucht Systemvariablen)
            "env": {**os.environ, "PG_DSN": os.environ["PG_DSN"]},
        }
    })
    tools = await client.get_tools()
    state["graph"] = build_graph(tools)
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Ask(BaseModel):
    question: str
    language: str = "en"
    provider: str = "anthropic"


def to_text(content) -> str:
    """Macht aus Message-Inhalten immer einen reinen Text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts)
    return str(content)

def extract_result(messages):
    """Holt SQL, Tabelle und Diagrammdatei aus dem Verlauf."""
    sql, table, chart_file = None, None, None
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                if call["name"] in ("query", "chart_query"):
                    sql = call["args"].get("sql")
                    table = None
        elif isinstance(m, ToolMessage):
            try:
                data = json.loads(to_text(m.content))
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            if "chart_file" in data:
                chart_file = data["chart_file"]
            elif "columns" in data and sql:
                table = data
    return sql, table, chart_file


def load_chart_base64(chart_file):
    if not chart_file:
        return None
    path = CHARTS_DIR / Path(chart_file).name  # Pfad auf den Dateinamen begrenzen
    if not path.is_file():  
        return None
    return base64.b64encode(path.read_bytes()).decode("ascii")

@app.post("/ask")



async def ask(body: Ask):

    result = await state["graph"].ainvoke(
        {"messages": [HumanMessage(body.question)], "language": body.language, "provider": body.provider},
        {"recursion_limit": 12},
    )

    messages = result["messages"]
    sql, table, chart_file = extract_result(messages)
    chart = load_chart_base64(chart_file)

    print(f"RESULT sql={sql!r} chart_file={chart_file!r} "
          f"chart_b64={'yes' if chart else 'no'} "
          f"table={'yes' if table else 'no'}", flush=True)
    
    return {
        "answer": to_text(messages[-1].content),
        "sql": sql, 
        "table": table, 
        "chart": chart, 
        "provider": body.provider, 
        "model": model_name(body.provider),
    }



_whisper = None
voice = None
def get_whisper():
    """Lädt das Whisper-Modell beim ersten Aufruf und behält es im Speicher."""
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
    return _whisper


@app.post("/voice/transcribe")
def transcribe(audio: UploadFile = File(...), language: str = Form("en")):
    # def statt async def: die Erkennung ist rechenintensiv und läuft so im Threadpool
    suffix = Path(audio.filename or "speech.webm").suffix or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio.file.read())
        path = tmp.name
    try:
        segments, _ = get_whisper().transcribe(path, language=language, vad_filter=True)
        text = " ".join(s.text.strip() for s in segments).strip()
    finally:
        os.unlink(path)
    return {"text": text}


@app.post("/voice/speak")
def speak(body: SpeakRequest):
    if not body.text.strip():
        return Response(status_code=400)
    model = VOICE_FILES.get(body.language, VOICE_FILES["en"])
    with tempfile.TemporaryDirectory() as tmpdir:
        out = Path(tmpdir) / "speech.wav"
        # Piper liest den Text von stdin und schreibt die WAV-Datei
        subprocess.run(
            [PIPER_EXE, "--model", model, "--output_file", str(out)],
            input=body.text.encode("utf-8"),
            check=True,
            capture_output=True,
        )
        data = out.read_bytes()
    return Response(content=data, media_type="audio/wav")