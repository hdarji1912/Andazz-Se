import { CheckCircle2, HelpCircle, AlertCircle, Scale } from "lucide-react";

export function computeClientAndazMeter(ingredients = []) {
  const total = ingredients.length;
  if (total === 0) {
    return {
      explicit_count: 0,
      estimated_count: 0,
      not_specified_count: 0,
      needs_confirmation_count: 0,
      total_items: 0,
      completeness_label: "Awaiting Details",
      summary_note: "Add ingredients to inspect measurement clarity.",
    };
  }

  let explicit_count = 0;
  let estimated_count = 0;
  let not_specified_count = 0;
  let needs_confirmation_count = 0;

  for (const item of ingredients) {
    if (item.status === "explicit") {
      explicit_count += 1;
    } else if (item.status === "estimated") {
      estimated_count += 1;
    } else {
      not_specified_count += 1;
    }
    if (item.status !== "explicit" || item.needs_confirmation) {
      needs_confirmation_count += 1;
    }
  }

  let completeness_label = "Balanced Explicit & Andaaz";
  if (needs_confirmation_count === 0) {
    completeness_label = "Fully Measured";
  } else if (explicit_count === 0) {
    completeness_label = "Pure Traditional Andaaz";
  } else if (explicit_count < needs_confirmation_count) {
    completeness_label = "Mostly Traditional Andaaz";
  }

  const summary_note = `${explicit_count} explicit measurement${explicit_count !== 1 ? "s" : ""}, ${estimated_count} estimated traditional unit${estimated_count !== 1 ? "s" : ""}, and ${not_specified_count} unspecified expression${not_specified_count !== 1 ? "s" : ""}.`;

  return {
    explicit_count,
    estimated_count,
    not_specified_count,
    needs_confirmation_count,
    total_items: total,
    completeness_label,
    summary_note,
  };
}

export default function AndazMeter({ meter, ingredients = [], compact = false }) {
  const data = meter && meter.total_items > 0 ? meter : computeClientAndazMeter(ingredients);
  const total = Math.max(data.total_items, 1);

  const explicitWidth = data.total_items > 0 ? (data.explicit_count / total) * 100 : 0;
  const estimatedWidth = data.total_items > 0 ? (data.estimated_count / total) * 100 : 0;
  const unspecifiedWidth = data.total_items > 0 ? (data.not_specified_count / total) * 100 : 0;

  return (
    <section
      aria-label="Andaz Meter"
      className={`rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] ${
        compact ? "p-4" : "p-6"
      } shadow-sm`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
        <div>
          <div className="inline-flex items-center gap-2 text-[#214E3A] text-xs font-semibold uppercase tracking-wider mb-1">
            <Scale className="w-4 h-4" />
            <span>Andaz Meter • Information Completeness</span>
          </div>
          <h3 className="font-display text-lg font-semibold text-[#2A1F1A]">
            {data.completeness_label}
          </h3>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${
            data.needs_confirmation_count === 0 && data.total_items > 0
              ? "bg-[#214E3A]/12 text-[#214E3A]"
              : "bg-[#E59A24]/18 text-[#9A5E00]"
          }`}
        >
          {data.needs_confirmation_count === 0 && data.total_items > 0
            ? "All measurements confirmed"
            : `${data.needs_confirmation_count} item${
                data.needs_confirmation_count !== 1 ? "s" : ""
              } need confirmation`}
        </span>
      </div>

      {/* Segmented Visual Meter */}
      <div
        className="w-full h-3.5 rounded-full bg-[#EFE7D8] overflow-hidden flex gap-0.5 p-0.5"
        role="img"
        aria-label={data.summary_note}
      >
        {explicitWidth > 0 && (
          <div
            style={{ width: `${explicitWidth}%` }}
            className="h-full bg-[#214E3A] rounded-l-full transition-all duration-300"
            title={`Explicitly mentioned: ${data.explicit_count}`}
          />
        )}
        {estimatedWidth > 0 && (
          <div
            style={{ width: `${estimatedWidth}%` }}
            className="h-full bg-[#E59A24] transition-all duration-300"
            title={`Estimated traditional unit: ${data.estimated_count}`}
          />
        )}
        {unspecifiedWidth > 0 && (
          <div
            style={{ width: `${unspecifiedWidth}%` }}
            className="h-full bg-[#C85A32] rounded-r-full transition-all duration-300"
            title={`Unspecified / Andaaz expression: ${data.not_specified_count}`}
          />
        )}
      </div>

      {/* Breakdown Legend */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4">
        <div className="flex items-center gap-2.5 rounded-xl bg-[#FAF6EF] px-3 py-2.5 border border-[#E9DEC9]/70">
          <CheckCircle2 className="w-4 h-4 text-[#214E3A] shrink-0" />
          <div>
            <p className="text-xs text-[#6E5D53]">Explicitly Stated</p>
            <p className="text-sm font-semibold text-[#2A1F1A]">
              {data.explicit_count} ingredient{data.explicit_count !== 1 ? "s" : ""}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 rounded-xl bg-[#FAF6EF] px-3 py-2.5 border border-[#E9DEC9]/70">
          <HelpCircle className="w-4 h-4 text-[#B7750A] shrink-0" />
          <div>
            <p className="text-xs text-[#6E5D53]">Traditional / Estimated</p>
            <p className="text-sm font-semibold text-[#2A1F1A]">
              {data.estimated_count} ingredient{data.estimated_count !== 1 ? "s" : ""}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 rounded-xl bg-[#FAF6EF] px-3 py-2.5 border border-[#E9DEC9]/70">
          <AlertCircle className="w-4 h-4 text-[#C85A32] shrink-0" />
          <div>
            <p className="text-xs text-[#6E5D53]">Unspecified (Andaaz)</p>
            <p className="text-sm font-semibold text-[#2A1F1A]">
              {data.not_specified_count} ingredient{data.not_specified_count !== 1 ? "s" : ""}
            </p>
          </div>
        </div>
      </div>

      {!compact && (
        <p className="mt-3 text-xs text-[#6E5D53] leading-relaxed">
          {data.summary_note} The Andaz Meter shows what was clearly measured versus
          traditional spoken expressions preserved for your confirmation—never a guessed AI accuracy score.
        </p>
      )}
    </section>
  );
}
