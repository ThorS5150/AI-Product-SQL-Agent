import { useEffect, useRef, useState, type FormEvent } from "react";
import { t, SPEECH_LANG, type Lang, type Key } from "./iLangLib";
import {
  createRecognizer,
  speak,
  stopSpeaking,
  startLocalRecording,
  transcribeLocal,
  speakLocal,
  stopLocalSpeaking,
} from "./voice";

import logo from './DDI.png';

type Table = { columns: string[]; rows: string[][] };
type Result = {
  answer: string;
  sql: string | null;
  table: Table | null;
  chart: string | null;
  provider: string;
  model: string;
};

export default function App() {
  const [lang, setLang] = useState<Lang>("en");
  const T = (key: Key) => t(lang, key);

  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [listening, setListening] = useState(false);
  const [localMode, setLocalMode] = useState(false);
  const [voiceOut, setVoiceOut] = useState(true);
  const recognizerRef = useRef<any>(null);
  const [recording, setRecording] = useState<{ stop: () => Promise<Blob> } | null>(null);
  const [provider, setProvider] = useState("anthropic");

  async function ask(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("http://localhost:8000/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, language: lang, provider }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setResult(await res.json());
    } catch (err) {
      setError(String(err));
    } finally {
      setLoading(false);
    }
  }

  async function toggleMic() {
    if (localMode) {
      if (!recording) {
        try {
          setRecording(await startLocalRecording());
          setListening(true);
        } catch {
          setError(T("micUnavailable"));
        }
        return;
      }
      const audio = await recording.stop();
      setRecording(null);
      setListening(false);
      try {
        setQuestion(await transcribeLocal(audio, lang));
      } catch (err) {
        setError(String(err));
      }
      return;
    }

    if (listening) {
      recognizerRef.current?.stop();
      return;
    }
    const rec = createRecognizer(
      (text) => setQuestion(text),
      () => setListening(false),
      SPEECH_LANG[lang]
    );
    if (!rec) {
      setError(T("unsupportedSpeech"));
      return;
    }
    recognizerRef.current = rec;
    setListening(true);
    rec.start();
  }

  // Antwort nach dem Laden vorlesen. Die Sprache wird bewusst nicht als Abhängigkeit
  // geführt, damit ein Sprachwechsel nicht erneut vorliest.
  useEffect(() => {
    if (!voiceOut || !result?.answer) return;
    if (localMode) {
      speakLocal(result.answer, lang).catch(() => setError(T("localVoiceError")));
    } else {
      speak(result.answer, SPEECH_LANG[lang]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [result, voiceOut]);

  return (
    <main style={{ maxWidth: 900, margin: "2rem auto", fontFamily: "system-ui", backgroundColor: "lightblue" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <img src={logo} alt="DeliverDataInsights" width={150}  style={{ padding: 10 }} />
        <h1>{T("title")}</h1>
        <div role="group" style={{ display: "flex", gap: 4 }}>
          {(["en", "fr"] as Lang[]).map((l) => (
            <button
              key={l}
              type="button"
              aria-pressed={lang === l}
              onClick={() => setLang(l)}
              style={{ fontWeight: lang === l ? "bold" : "normal" }}
            >
              {l === "en" ? "English" : "Français"}
            </button>
          ))}
        </div>
        <select value={provider} onChange={(e) => setProvider(e.target.value)}>
           <option value="anthropic">Anthropic (Claude Haiku)</option>
            <option value="huggingface">Hugging Face (Llama)</option>
            <option value="ollama">Ollama (lokal)</option>
        </select>
      </div>

      <form onSubmit={ask} style={{ display: "flex", gap: 8 }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={T("placeholder")}
          style={{ flex: 1, padding: 8 }}
        />
        <button type="button" onClick={toggleMic} title={T("mic")}>
          {listening ? "⏹" : "🎤"}
        </button>
        <button disabled={loading || !question}>
          {loading ? T("thinking") : T("ask")}
        </button>
      </form>

      <div style={{ marginTop: 8 }}>
        <label style={{ display: "block" }}>
          <input
            type="checkbox"
            checked={voiceOut}
            onChange={(e) => {
              setVoiceOut(e.target.checked);
              if (!e.target.checked) {
                stopSpeaking();
                stopLocalSpeaking();
              }
            }}
          />{" "}
          {T("readAloud")}
        </label>
        <label style={{ display: "block" }}>
          <input
            type="checkbox"
            checked={localMode}
            onChange={(e) => {
              setLocalMode(e.target.checked);
              stopSpeaking();
              stopLocalSpeaking();
            }}
          />{" "}
          {T("localVoice")}
        </label>
      </div>

      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {result && (
        <section>
          <p>{result.answer}</p>
          {result && (
            <p className="model-info">
              <small>LLM: {result.provider} · {result.model}</small>
            </p>
          )}
          {result.chart && (
            <img
              src={`data:image/png;base64,${result.chart}`}
              alt={T("chart")}
              style={{ maxWidth: "100%", border: "1px solid #ddd", borderRadius: 4, marginTop: 8 }}
            />
          )}

          {result.sql && (
            <details>
              <summary>{T("sql")}</summary>
              <pre>{result.sql}</pre>
            </details>
          )}

          {result.table && (
            <table border={1} cellPadding={4}>
              <thead>
                <tr>
                  {result.table.columns.map((c, j) => (
                    <th key={j}>{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.table.rows.map((row, i) => (
                  <tr key={i}>
                    {row.map((v, j) => (
                      <td key={j}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </main>
  );
}