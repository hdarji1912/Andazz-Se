export const LANGUAGE_OPTIONS = [
  {
    code: "hi-IN",
    label: "Hindi",
    nativeLabel: "हिन्दी",
    example: "Ek chamach tel, thoda sa namak, do mutthi besan...",
  },
  {
    code: "gu-IN",
    label: "Gujarati",
    nativeLabel: "ગુજરાતી",
    example: "Be cup ghau no lot, thodu haldar, swad mujab mithu...",
  },
];

export function formatLanguageLabel(code) {
  const match = LANGUAGE_OPTIONS.find((item) => item.code === code);
  return match ? `${match.label} (${match.nativeLabel})` : code || "Hindi";
}

export function formatTimer(totalSeconds) {
  const mins = Math.floor(totalSeconds / 60)
    .toString()
    .padStart(2, "0");
  const secs = Math.floor(totalSeconds % 60)
    .toString()
    .padStart(2, "0");
  return `${mins}:${secs}`;
}

export function formatDateShort(isoString) {
  if (!isoString) return "";
  try {
    return new Intl.DateTimeFormat("en-IN", {
      dateStyle: "medium",
    }).format(new Date(isoString));
  } catch {
    return isoString;
  }
}

export const PROCESSING_STEPS = [
  {
    key: "UPLOADING",
    label: "Preparing Secure Upload",
    description: "Creating private storage slot for your voice note.",
  },
  {
    key: "UPLOADED",
    label: "Audio Received",
    description: "Voice recording safely stored in Amazon S3.",
  },
  {
    key: "TRANSCRIBING",
    label: "Listening & Transcribing",
    description: "Amazon Transcribe is converting spoken words to text.",
  },
  {
    key: "TRANSCRIBED",
    label: "Transcript Preserved",
    description: "Original spoken phrases captured verbatim.",
  },
  {
    key: "UNDERSTANDING",
    label: "Structuring Recipe & Andaz",
    description: "Strands Agent + Amazon Bedrock extracting ingredients and cues.",
  },
  {
    key: "READY",
    label: "Recipe Ready",
    description: "Review your Andaz Meter and save family measurements.",
  },
];

export function getStatusOrderIndex(status) {
  const idx = PROCESSING_STEPS.findIndex((s) => s.key === status);
  return idx === -1 ? 0 : idx;
}
