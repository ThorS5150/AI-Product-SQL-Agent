// Spracherkennung im Browser (Chrome und Edge)
export function createRecognizer(onText: (text: string) => void, onEnd: () => void, lang: string) {
  const SR = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;
  if (!SR) return null;

  const rec = new SR();
  rec.lang = lang;
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  rec.onresult = (e: any) => onText(e.results[0][0].transcript);
  rec.onend = onEnd;
  return rec;
}

// Sprachausgabe der Antwort
export function speak(text: string, lang: string) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  window.speechSynthesis.speak(utterance);
}

export function stopSpeaking() {
  window.speechSynthesis?.cancel();
}

const API = "http://localhost:8000";

// Lokale Aufnahme: startet sofort, stop() liefert das Audio
export async function startLocalRecording() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const recorder = new MediaRecorder(stream);
  const chunks: Blob[] = [];
  recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.start();

  return {
    stop: () =>
      new Promise<Blob>((resolve) => {
        recorder.onstop = () => {
          stream.getTracks().forEach((t) => t.stop());
          resolve(new Blob(chunks, { type: recorder.mimeType }));
        };
        recorder.stop();
      }),
  };
}

export async function transcribeLocal(audio: Blob): Promise<string> {
  const form = new FormData();
  form.append("audio", audio, "speech.webm");
  const res = await fetch(`${API}/voice/transcribe`, { method: "POST", body: form });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()).text;
}

let currentAudio: HTMLAudioElement | null = null;

export async function speakLocal(text: string) {
  const res = await fetch(`${API}/voice/speak`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  currentAudio?.pause();
  currentAudio = new Audio(URL.createObjectURL(await res.blob()));
  await currentAudio.play();
}

export function stopLocalSpeaking() {
  currentAudio?.pause();
}