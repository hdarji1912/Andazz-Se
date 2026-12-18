import { CheckCircle2, Loader2, XCircle, Circle } from "lucide-react";
import {
  formatLanguageLabel,
  getStatusOrderIndex,
  PROCESSING_STEPS,
} from "../utils/formatters";

export default function ProcessingStatus({ statusData, onRetry }) {
  const status = statusData?.status || "UPLOADING";
  const currentIdx = getStatusOrderIndex(status);
  const isFailed = status === "FAILED";

  return (
    <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 sm:p-8 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 pb-6 border-b border-[#E9DEC9]">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
            Asynchronous AWS Pipeline
          </p>
          <h2 className="font-display text-2xl font-semibold text-[#2A1F1A] mt-1">
            {isFailed
              ? "Processing Interrupted"
              : status === "READY"
              ? "Your Family Recipe Is Ready"
              : "Preserving Your Recipe…"}
          </h2>
        </div>
        {statusData?.source_language && (
          <span className="px-3 py-1.5 rounded-full bg-[#FAF6EF] border border-[#E9DEC9] text-xs font-medium text-[#2A1F1A]">
            {formatLanguageLabel(statusData.source_language)}
          </span>
        )}
      </div>

      {isFailed ? (
        <div className="mt-6 rounded-2xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-5 space-y-3">
          <div className="flex items-start gap-3 text-[#8F3516]">
            <XCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-sm">
                {statusData?.error_code || "PROCESSING_FAILED"}
              </p>
              <p className="text-sm mt-1">
                {statusData?.error_message ||
                  "We could not finish processing this audio file."}
              </p>
            </div>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center px-4 py-2 rounded-xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold"
            >
              Try Another Recording
            </button>
          )}
        </div>
      ) : (
        <ol className="mt-6 space-y-4">
          {PROCESSING_STEPS.map((step, index) => {
            const isComplete = status === "READY" || index < currentIdx;
            const isActive = status !== "READY" && index === currentIdx;

            return (
              <li
                key={step.key}
                className={`flex items-start gap-3.5 rounded-2xl p-3.5 border transition-colors ${
                  isActive
                    ? "border-[#C85A32]/50 bg-[#C85A32]/6"
                    : isComplete
                    ? "border-[#214E3A]/20 bg-[#214E3A]/5"
                    : "border-[#E9DEC9]/60 bg-[#FAF6EF]/50 opacity-65"
                }`}
              >
                <div className="mt-0.5 shrink-0">
                  {isComplete ? (
                    <CheckCircle2 className="w-5 h-5 text-[#214E3A]" />
                  ) : isActive ? (
                    <Loader2 className="w-5 h-5 text-[#C85A32] animate-spin" />
                  ) : (
                    <Circle className="w-5 h-5 text-[#B8A792]" />
                  )}
                </div>
                <div>
                  <p className="text-sm font-semibold text-[#2A1F1A]">
                    {step.label}
                  </p>
                  <p className="text-xs text-[#6E5D53] mt-0.5">
                    {step.description}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
