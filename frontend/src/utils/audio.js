export const SUPPORTED_AUDIO_EXTENSIONS = [
  "wav",
  "mp3",
  "mp4",
  "m4a",
  "flac",
  "ogg",
  "amr",
];

export const MAX_AUDIO_SIZE_MB = 25;
export const MAX_AUDIO_SIZE_BYTES = MAX_AUDIO_SIZE_MB * 1024 * 1024;

const EXTENSION_MIME_MAP = {
  wav: "audio/wav",
  mp3: "audio/mpeg",
  mp4: "audio/mp4",
  m4a: "audio/mp4",
  flac: "audio/flac",
  ogg: "audio/ogg",
  amr: "audio/amr",
};

export function validateAudioFile(file) {
  if (!file) {
    return { valid: false, error: "Please choose an audio file." };
  }

  const name = file.name || "";
  const dotIdx = name.lastIndexOf(".");
  if (dotIdx === -1) {
    return {
      valid: false,
      error: "File must have a valid extension (wav, mp3, m4a, mp4, flac, ogg, amr).",
    };
  }

  const ext = name.slice(dotIdx + 1).toLowerCase();
  if (!SUPPORTED_AUDIO_EXTENSIONS.includes(ext)) {
    return {
      valid: false,
      error: `Format '.${ext}' is not supported by Amazon Transcribe. Please use: ${SUPPORTED_AUDIO_EXTENSIONS.join(", ")}.`,
    };
  }

  if (file.size <= 0) {
    return { valid: false, error: "The selected audio file is empty." };
  }

  if (file.size > MAX_AUDIO_SIZE_BYTES) {
    return {
      valid: false,
      error: `Audio file exceeds the ${MAX_AUDIO_SIZE_MB} MB limit.`,
    };
  }

  const contentType = file.type || EXTENSION_MIME_MAP[ext] || "audio/wav";
  return { valid: true, ext, contentType };
}

export function encodeAudioBufferToWav(audioBuffer) {
  const numChannels = 1; // Mono speech maximizes clarity and keeps size compact
  const sampleRate = audioBuffer.sampleRate;
  const channelData = audioBuffer.getChannelData(0);
  const bufferLength = channelData.length * 2 + 44;
  const arrayBuffer = new ArrayBuffer(bufferLength);
  const view = new DataView(arrayBuffer);

  const writeString = (offset, str) => {
    for (let i = 0; i < str.length; i += 1) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeString(0, "RIFF");
  view.setUint32(4, 36 + channelData.length * 2, true);
  writeString(8, "WAVE");
  writeString(12, "fmt ");
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * numChannels * 2, true);
  view.setUint16(32, numChannels * 2, true);
  view.setUint16(34, 16, true); // 16-bit PCM
  writeString(36, "data");
  view.setUint32(40, channelData.length * 2, true);

  let offset = 44;
  for (let i = 0; i < channelData.length; i += 1) {
    const sample = Math.max(-1, Math.min(1, channelData[i]));
    view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
    offset += 2;
  }

  return new Blob([view], { type: "audio/wav" });
}

export async function convertRecordedBlobToWav(blob) {
  if (blob.type && blob.type.includes("wav")) {
    return blob;
  }
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) {
    throw new Error("Browser audio decoding is unavailable.");
  }
  const ctx = new AudioCtx();
  try {
    const arrayBuffer = await blob.arrayBuffer();
    const audioBuffer = await ctx.decodeAudioData(arrayBuffer);
    return encodeAudioBufferToWav(audioBuffer);
  } finally {
    if (typeof ctx.close === "function") {
      await ctx.close();
    }
  }
}
