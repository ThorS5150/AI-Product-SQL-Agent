export type Lang = "en" | "fr";

const dict = {
  en: {
    title: "Product Assistant",
    placeholder: "e.g. Which category has the highest revenue?",
    ask: "Ask",
    thinking: "Thinking…",
    mic: "Voice input",
    readAloud: "Read answer aloud",
    localVoice: "Process audio locally (slower; questions and results still go to the Anthropic API)",
    sql: "Generated SQL",
    unsupportedSpeech: "Speech recognition is not supported in this browser. Please use Chrome or Edge.",
    micUnavailable: "",
  },
  fr: {
    title: "Assistant produits",
    placeholder: "ex. Quelle catégorie a le chiffre d'affaires le plus élevé ?",
    ask: "Demander",
    thinking: "Réflexion…",
    mic: "Saisie vocale",
    readAloud: "Lire la réponse à voix haute",
    localVoice: "Traiter l'audio localement (plus lent ; les questions et résultats partent toujours vers l'API Anthropic)",
    sql: "SQL généré",
    unsupportedSpeech: "La reconnaissance vocale n'est pas prise en charge par ce navigateur. Utilisez Chrome ou Edge.",
    micUnavailable: "",
  },
} as const;

export type Key = keyof typeof dict.en;
export const t = (lang: Lang, key: Key) => dict[lang][key];
export const SPEECH_LANG: Record<Lang, string> = { en: "en-US", fr: "fr-FR" };