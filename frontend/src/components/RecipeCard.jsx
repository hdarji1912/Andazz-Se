import {
  Clock,
  Users,
  Languages,
  CheckCircle2,
  HelpCircle,
  AlertCircle,
  Sparkles,
  FileText,
  Edit3,
  Share2,
} from "lucide-react";
import AndazMeter from "./AndazMeter";
import { formatLanguageLabel } from "../utils/formatters";

export function StatusPill({ status }) {
  if (status === "explicit") {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#214E3A]/12 text-[#214E3A]">
        <CheckCircle2 className="w-3.5 h-3.5" />
        Explicit
      </span>
    );
  }
  if (status === "estimated") {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#E59A24]/18 text-[#9A5E00]">
        <HelpCircle className="w-3.5 h-3.5" />
        Estimated
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#C85A32]/12 text-[#A63D19]">
      <AlertCircle className="w-3.5 h-3.5" />
      Unspecified
    </span>
  );
}

export function DishIllustrationBanner({ title }) {
  return (
    <div className="relative rounded-2xl overflow-hidden bg-gradient-to-r from-[#214E3A] via-[#2C5E47] to-[#C85A32] p-6 sm:p-8 text-[#FFFDF9]">
      <svg
        className="absolute right-4 bottom-0 w-40 h-40 opacity-15 pointer-events-none"
        viewBox="0 0 120 120"
        fill="none"
        aria-hidden="true"
      >
        <circle cx="60" cy="65" r="38" stroke="currentColor" strokeWidth="4" />
        <circle cx="60" cy="65" r="24" stroke="#E59A24" strokeWidth="3" />
        <path
          d="M42 26c0-5 5-7 5-12M60 24c0-5 5-7 5-12M78 26c0-5 5-7 5-12"
          stroke="currentColor"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </svg>
      <p className="text-xs font-semibold uppercase tracking-widest text-[#F7D794]">
        Preserved Family Recipe
      </p>
      <h1 className="font-display text-3xl sm:text-4xl font-semibold mt-1.5 tracking-tight">
        {title}
      </h1>
    </div>
  );
}

export default function RecipeCard({
  recipe,
  onEdit,
  onShare,
  shareCopied = false,
}) {
  if (!recipe) return null;

  const ingredients = recipe.ingredients || [];
  const steps = recipe.steps || [];
  const unclearNotes = recipe.unclear_notes || [];

  return (
    <div className="space-y-6">
      {/* Header Banner + Actions */}
      <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-4 sm:p-6 shadow-sm space-y-5">
        <DishIllustrationBanner title={recipe.title} />

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3 text-sm text-[#6E5D53]">
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9]">
              <Languages className="w-4 h-4 text-[#C85A32]" />
              {formatLanguageLabel(recipe.source_language)}
            </span>

            {recipe.servings && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9]">
                <Users className="w-4 h-4 text-[#214E3A]" />
                Serves {recipe.servings}
              </span>
            )}

            {recipe.prep_time_minutes != null && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9]">
                <Clock className="w-4 h-4 text-[#E59A24]" />
                Prep: {recipe.prep_time_minutes} min
              </span>
            )}

            {recipe.cook_time_minutes != null && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9]">
                <Clock className="w-4 h-4 text-[#C85A32]" />
                Cook: {recipe.cook_time_minutes} min
              </span>
            )}
          </div>

          <div className="flex items-center gap-2.5">
            {onShare && (
              <button
                type="button"
                onClick={onShare}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] hover:bg-[#EFE7D8] text-sm font-semibold text-[#2A1F1A]"
              >
                <Share2 className="w-4 h-4" />
                <span>{shareCopied ? "Copied!" : "Share"}</span>
              </button>
            )}
            {onEdit && (
              <button
                type="button"
                onClick={onEdit}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold shadow-sm"
              >
                <Edit3 className="w-4 h-4" />
                <span>Edit & Confirm</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Andaz Meter */}
      <AndazMeter meter={recipe.andaz_meter} ingredients={ingredients} />

      {/* Ingredients Table */}
      <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
        <div className="flex items-center justify-between gap-3 mb-4">
          <h2 className="font-display text-2xl font-semibold text-[#2A1F1A]">
            Ingredients
          </h2>
          <span className="text-xs font-medium text-[#6E5D53]">
            {ingredients.length} item{ingredients.length !== 1 ? "s" : ""}
          </span>
        </div>

        {ingredients.length === 0 ? (
          <p className="text-sm text-[#6E5D53]">
            No ingredients extracted yet. Use Edit & Confirm to add them.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[#E9DEC9] text-xs font-semibold uppercase tracking-wider text-[#6E5D53]">
                  <th className="py-3 pr-4">Ingredient</th>
                  <th className="py-3 pr-4">Measured Quantity</th>
                  <th className="py-3 pr-4">Spoken Phrase</th>
                  <th className="py-3">Andaz Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E9DEC9]/60 text-sm">
                {ingredients.map((ing, idx) => (
                  <tr key={`${ing.name}-${idx}`} className="align-top">
                    <td className="py-3.5 pr-4 font-semibold text-[#2A1F1A]">
                      {ing.name}
                      {ing.notes && (
                        <p className="text-xs font-normal text-[#6E5D53] mt-0.5">
                          {ing.notes}
                        </p>
                      )}
                    </td>
                    <td className="py-3.5 pr-4 text-[#2A1F1A]">
                      {ing.quantity ? (
                        <span className="font-medium">
                          {ing.quantity} {ing.unit || ""}
                        </span>
                      ) : (
                        <span className="italic text-[#6E5D53]">
                          Not explicitly measured
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 pr-4 text-[#6E5D53] italic">
                      {ing.original_phrase ? `“${ing.original_phrase}”` : "—"}
                    </td>
                    <td className="py-3.5">
                      <StatusPill status={ing.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Cooking Steps */}
      <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
        <h2 className="font-display text-2xl font-semibold text-[#2A1F1A] mb-4">
          Cooking Method
        </h2>

        {steps.length === 0 ? (
          <p className="text-sm text-[#6E5D53]">No cooking steps recorded yet.</p>
        ) : (
          <ol className="space-y-4">
            {steps.map((step, idx) => (
              <li
                key={`step-${step.step || idx + 1}`}
                className="flex gap-4 rounded-2xl border border-[#E9DEC9]/80 bg-[#FAF6EF] p-4"
              >
                <span className="w-8 h-8 rounded-full bg-[#C85A32] text-[#FFFDF9] font-semibold text-sm flex items-center justify-center shrink-0">
                  {step.step || idx + 1}
                </span>
                <div className="space-y-2 flex-1">
                  <p className="text-sm sm:text-base leading-relaxed text-[#2A1F1A]">
                    {step.instruction}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {step.time_minutes != null && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#FFFDF9] border border-[#E9DEC9] text-xs font-medium text-[#214E3A]">
                        <Clock className="w-3.5 h-3.5" />
                        {step.time_minutes} min
                      </span>
                    )}
                    {step.visual_or_sensory_cue && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#E59A24]/15 text-xs font-medium text-[#8B5300]">
                        <Sparkles className="w-3.5 h-3.5" />
                        Cue: {step.visual_or_sensory_cue}
                      </span>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>

      {/* Unclear Notes & Original Verbatim Transcript */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
          <div className="flex items-center gap-2 text-[#C85A32] font-semibold text-sm mb-3">
            <AlertCircle className="w-4 h-4" />
            <span>Items Flagged for Family Confirmation</span>
          </div>
          {unclearNotes.length === 0 ? (
            <p className="text-sm text-[#6E5D53]">
              No uncertain notes flagged.
            </p>
          ) : (
            <ul className="space-y-2 text-sm text-[#2A1F1A] list-disc pl-5">
              {unclearNotes.map((note, idx) => (
                <li key={idx}>{note}</li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
          <div className="flex items-center gap-2 text-[#214E3A] font-semibold text-sm mb-3">
            <FileText className="w-4 h-4" />
            <span>Original Preserved Transcript</span>
          </div>
          <p className="text-sm leading-relaxed text-[#6E5D53] whitespace-pre-wrap bg-[#FAF6EF] rounded-2xl p-4 border border-[#E9DEC9]">
            {recipe.transcript || "Transcript unavailable."}
          </p>
        </section>
      </div>
    </div>
  );
}
