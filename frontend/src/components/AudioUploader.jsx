import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  UploadCloud,
  FileAudio,
  AlertTriangle,
  Loader2,
  X,
} from "lucide-react";
import {
  requestUploadUrl,
  startRecipeProcessing,
  uploadAudioToS3,
} from "../services/api";
import {
  MAX_AUDIO_SIZE_MB,
  SUPPORTED_AUDIO_EXTENSIONS,
  validateAudioFile,
} from "../utils/audio";
import { LANGUAGE_OPTIONS } from "../utils/formatters";

export default function AudioUploader() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState("hi-IN");
  const [selectedFile, setSelectedFile] = useState(null);
  const [validationMeta, setValidationMeta] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFilePicked = (file) => {
    setError("");
    const result = validateAudioFile(file);
    if (!result.valid) {
      setSelectedFile(null);
      setValidationMeta(null);
      setError(result.error);
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setValidationMeta(result);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleClear = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setValidationMeta(null);
    setPreviewUrl("");
    setUploadProgress(0);
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile || !validationMeta) {
      setError("Please select a valid audio file first.");
      return;
    }

    setError("");
    setIsUploading(true);
    setUploadProgress(10);

    try {
      const init = await requestUploadUrl({
        filename: selectedFile.name,
        contentType: validationMeta.contentType,
        fileSizeBytes: selectedFile.size,
        language,
      });

      await uploadAudioToS3(
        init.upload_url,
        selectedFile,
        validationMeta.contentType,
        (pct) => setUploadProgress(Math.max(15, pct))
      );

      await startRecipeProcessing({
        recipeId: init.recipe_id,
        s3Key: init.s3_key,
        language,
      });

      navigate(`/recipes/${init.recipe_id}/processing`);
    } catch (err) {
      setError(err.message || "Audio upload failed. Please try again.");
      setIsUploading(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 sm:p-8 shadow-sm space-y-6"
    >
      <div>
        <label className="block text-sm font-semibold text-[#2A1F1A] mb-2">
          Spoken Language in Audio File
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {LANGUAGE_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              disabled={isUploading}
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

      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          const file = e.dataTransfer?.files?.[0];
          if (file) handleFilePicked(file);
        }}
        className={`rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${
          isDragging
            ? "border-[#C85A32] bg-[#C85A32]/8"
            : "border-[#D7C8AE] bg-[#FAF6EF]"
        }`}
      >
        <UploadCloud className="w-10 h-10 text-[#C85A32] mx-auto mb-3" />
        <p className="font-medium text-[#2A1F1A]">
          Drag and drop your family cooking voice note here
        </p>
        <p className="text-xs text-[#6E5D53] mt-1">
          Supported: {SUPPORTED_AUDIO_EXTENSIONS.join(", ").toUpperCase()} • Max {MAX_AUDIO_SIZE_MB} MB
        </p>

        <label className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#FFFDF9] border border-[#E9DEC9] hover:bg-[#EFE7D8] text-sm font-semibold text-[#2A1F1A] cursor-pointer shadow-xs">
          <span>Choose Audio File</span>
          <input
            type="file"
            accept=".wav,.mp3,.mp4,.m4a,.flac,.ogg,.amr,audio/*"
            className="sr-only"
            disabled={isUploading}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) handleFilePicked(file);
            }}
          />
        </label>
      </div>

      {/* Selected File Card */}
      {selectedFile && (
        <div className="rounded-2xl border border-[#E9DEC9] bg-[#FAF6EF] p-4 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-10 h-10 rounded-xl bg-[#214E3A]/12 text-[#214E3A] flex items-center justify-center shrink-0">
                <FileAudio className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[#2A1F1A] truncate">
                  {selectedFile.name}
                </p>
                <p className="text-xs text-[#6E5D53]">
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB •{" "}
                  {validationMeta?.ext?.toUpperCase()}
                </p>
              </div>
            </div>
            {!isUploading && (
              <button
                type="button"
                onClick={handleClear}
                aria-label="Remove file"
                className="p-1.5 rounded-lg text-[#6E5D53] hover:text-[#2A1F1A] hover:bg-[#E9DEC9]/50"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          {previewUrl && <audio controls src={previewUrl} className="w-full" />}

          {isUploading && (
            <div className="space-y-1.5">
              <div className="w-full h-2 rounded-full bg-[#E9DEC9] overflow-hidden">
                <div
                  className="h-full bg-[#214E3A] transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
              <p className="text-xs text-[#6E5D53]">
                Uploading directly to Amazon S3 ({uploadProgress}%)…
              </p>
            </div>
          )}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-3.5 text-sm text-[#8F3516]"
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={!selectedFile || isUploading}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#214E3A] hover:bg-[#193C2C] text-[#FFFDF9] text-sm font-semibold shadow-sm disabled:opacity-50"
        >
          {isUploading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <UploadCloud className="w-4 h-4" />
          )}
          {isUploading ? "Uploading & Starting…" : "Upload & Extract Recipe"}
        </button>
      </div>
    </form>
  );
}
