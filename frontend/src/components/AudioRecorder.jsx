import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Mic,
  Square,
  Pause,
  Play,
  RotateCcw,
  UploadCloud,
  AlertTriangle,
  Loader2,
} from "lucide-react";
import {
  requestUploadUrl,
  startRecipeProcessing,
  uploadAudioToS3,
} from "../services/api";
import { convertRecordedBlobToWav, validateAudioFile } from "../utils/audio";
import { formatTimer, LANGUAGE_OPTIONS } from "../utils/formatters";

export default function AudioRecorder() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState("hi-IN");
  const [recordingState, setRecordingState] = useState("idle"); // idle | recording | paused | recorded
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [audioBlob, setAudioBlob] = useState(null);
  const [audioUrl, setAudioUrl] = useState("");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [supportsPause, setSupportsPause] = useState(true);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl);
      }
    };
  }, [audioUrl]);

  const startTimer = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
  };

  const stopTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  const handleStartRecording = async () => {
    setError("");
    if (!navigator?.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError(
        "Microphone recording is not supported in this browser. Please use the Upload Audio page instead."
      );
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const preferredTypes = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
        "audio/ogg;codecs=opus",
      ];
      const mimeType = preferredTypes.find(
        (type) => typeof MediaRecorder.isTypeSupported === "function" && MediaRecorder.isTypeSupported(type)
      );

      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      setSupportsPause(typeof recorder.pause === "function" && typeof recorder.resume === "function");

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        stopTimer();
        stream.getTracks().forEach((track) => track.stop());
        const rawBlob = new Blob(chunksRef.current, {
          type: recorder.mimeType || "audio/webm",
        });

        try {
          const wavBlob = await convertRecordedBlobToWav(rawBlob);
          if (audioUrl) URL.revokeObjectURL(audioUrl);
          const url = URL.createObjectURL(wavBlob);
          setAudioBlob(wavBlob);
          setAudioUrl(url);
          setRecordingState("recorded");
        } catch {
          setError(
            "Recorded audio could not be prepared as WAV. Please try again or upload a .wav/.mp3 file."
          );
          setRecordingState("idle");
        }
      };

      mediaRecorderRef.current = recorder;
      recorder.start(250);
      setElapsedSeconds(0);
      setRecordingState("recording");
      startTimer();
    } catch {
      setError(
        "Microphone access was denied or unavailable. Please allow microphone permission or upload an audio file."
      );
    }
  };

  const handlePauseResume = () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder) return;

    if (recordingState === "recording" && typeof recorder.pause === "function") {
      recorder.pause();
      stopTimer();
      setRecordingState("paused");
    } else if (recordingState === "paused" && typeof recorder.resume === "function") {
      recorder.resume();
      startTimer();
      setRecordingState("recording");
    }
  };

  const handleStopRecording = () => {
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") {
      recorder.stop();
    }
  };

  const handleReset = () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioBlob(null);
    setAudioUrl("");
    setElapsedSeconds(0);
    setUploadProgress(0);
    setError("");
    setRecordingState("idle");
  };

  const handleUploadAndProcess = async () => {
    if (!audioBlob) return;
    setError("");

    const wavFile = new File([audioBlob], `voice-note-${Date.now()}.wav`, {
      type: "audio/wav",
    });
    const validation = validateAudioFile(wavFile);
    if (!validation.valid) {
      setError(validation.error);
      return;
    }

    setIsSubmitting(true);
    setUploadProgress(10);

    try {
      const uploadInit = await requestUploadUrl({
        filename: wavFile.name,
        contentType: validation.contentType,
        fileSizeBytes: wavFile.size,
        language,
      });

      await uploadAudioToS3(
        uploadInit.upload_url,
        wavFile,
        validation.contentType,
        (pct) => setUploadProgress(Math.max(15, pct))
      );

      await startRecipeProcessing({
        recipeId: uploadInit.recipe_id,
        s3Key: uploadInit.s3_key,
        language,
      });

      navigate(`/recipes/${uploadInit.recipe_id}/processing`);
    } catch (err) {
      setError(err.message || "Could not upload and process recording.");
      setIsSubmitting(false);
    }
  };

  return (
    <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 sm:p-8 shadow-sm">
      {/* Spoken Language Selector */}
      <div className="mb-6">
        <label className="block text-sm font-semibold text-[#2A1F1A] mb-2">
          Spoken Language in Recording
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {LANGUAGE_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              disabled={recordingState === "recording" || isSubmitting}
              onClick={() => setLanguage(opt.code)}
              className={`text-left p-3.5 rounded-2xl border transition-all ${
                language === opt.code
                  ? "border-[#C85A32] bg-[#C85A32]/8 ring-2 ring-[#C85A32]/20"
                  : "border-[#E9DEC9] bg-[#FAF6EF] hover:border-[#C85A32]/50"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-[#2A1F1A]">
                  {opt.label} ({opt.nativeLabel})
                </span>
                <span className="text-xs font-mono text-[#6E5D53]">{opt.code}</span>
              </div>
              <p className="text-xs text-[#6E5D53] mt-1 italic">{opt.example}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Microphone Stage */}
      <div className="rounded-2xl bg-[#FAF6EF] border border-[#E9DEC9] py-10 px-6 flex flex-col items-center text-center">
        <div className="relative mb-5">
          {recordingState === "recording" && (
            <span className="absolute inset-0 rounded-full bg-[#C85A32]/30 animate-pulse-ring" />
          )}
          <button
            type="button"
            onClick={
              recordingState === "idle"
                ? handleStartRecording
                : recordingState === "recorded"
                ? handleReset
                : handleStopRecording
            }
            disabled={isSubmitting}
            aria-label={
              recordingState === "idle"
                ? "Start recording"
                : recordingState === "recorded"
                ? "Re-record"
                : "Stop recording"
            }
            className={`relative z-10 w-24 h-24 rounded-full flex items-center justify-center shadow-md transition-transform active:scale-95 ${
              recordingState === "recording"
                ? "bg-[#B23A24] text-[#FFFDF9]"
                : recordingState === "paused"
                ? "bg-[#E59A24] text-[#2A1F1A]"
                : "bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9]"
            }`}
          >
            {recordingState === "recording" || recordingState === "paused" ? (
              <Square className="w-8 h-8 fill-current" />
            ) : (
              <Mic className="w-9 h-9" />
            )}
          </button>
        </div>

        <div className="font-mono text-3xl font-semibold tracking-wider text-[#2A1F1A]">
          {formatTimer(elapsedSeconds)}
        </div>

        <p className="text-sm text-[#6E5D53] mt-2 max-w-md">
          {recordingState === "idle" &&
            "Tap the microphone and explain the dish naturally—just like Nani or Dadi tells you over the phone."}
          {recordingState === "recording" &&
            "Recording in progress… Speak naturally in Gujarati or Hindi."}
          {recordingState === "paused" &&
            "Recording paused. Resume whenever ready or stop to preview."}
          {recordingState === "recorded" &&
            "Recording captured as clear 16-bit WAV audio. Listen back before sending."}
        </p>

        {/* Recording Controls */}
        <div className="flex flex-wrap items-center justify-center gap-3 mt-6">
          {recordingState === "idle" && (
            <button
              type="button"
              onClick={handleStartRecording}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold shadow-sm"
            >
              <Mic className="w-4 h-4" />
              Start Recording
            </button>
          )}

          {(recordingState === "recording" || recordingState === "paused") && (
            <>
              {supportsPause && (
                <button
                  type="button"
                  onClick={handlePauseResume}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] hover:bg-[#EFE7D8] text-sm font-semibold text-[#2A1F1A]"
                >
                  {recordingState === "recording" ? (
                    <>
                      <Pause className="w-4 h-4" />
                      Pause
                    </>
                  ) : (
                    <>
                      <Play className="w-4 h-4" />
                      Resume
                    </>
                  )}
                </button>
              )}
              <button
                type="button"
                onClick={handleStopRecording}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#2A1F1A] hover:bg-[#3F2E27] text-[#FFFDF9] text-sm font-semibold"
              >
                <Square className="w-4 h-4" />
                Stop Recording
              </button>
            </>
          )}
        </div>

        {/* Playback & Upload Preview */}
        {recordingState === "recorded" && audioUrl && (
          <div className="w-full max-w-md mt-6 pt-6 border-t border-[#E9DEC9] space-y-4">
            <audio controls src={audioUrl} className="w-full" />

            {isSubmitting && (
              <div className="space-y-1.5">
                <div className="w-full h-2 rounded-full bg-[#E9DEC9] overflow-hidden">
                  <div
                    className="h-full bg-[#214E3A] transition-all duration-300"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
                <p className="text-xs text-[#6E5D53]">
                  Uploading privately to Amazon S3 ({uploadProgress}%)…
                </p>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-center gap-3">
              <button
                type="button"
                onClick={handleReset}
                disabled={isSubmitting}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] hover:bg-[#EFE7D8] text-sm font-semibold text-[#2A1F1A] disabled:opacity-50"
              >
                <RotateCcw className="w-4 h-4" />
                Re-record
              </button>
              <button
                type="button"
                onClick={handleUploadAndProcess}
                disabled={isSubmitting}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#214E3A] hover:bg-[#193C2C] text-[#FFFDF9] text-sm font-semibold shadow-sm disabled:opacity-50"
              >
                {isSubmitting ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <UploadCloud className="w-4 h-4" />
                )}
                {isSubmitting ? "Uploading…" : "Upload & Extract Recipe"}
              </button>
            </div>
          </div>
        )}
      </div>

      {error && (
        <div
          role="alert"
          className="mt-4 flex items-start gap-2.5 rounded-xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-3.5 text-sm text-[#8F3516]"
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
