import { Plus, Trash2, Check } from "lucide-react";

const STATUS_OPTIONS = [
  { value: "explicit", label: "Explicit" },
  { value: "estimated", label: "Estimated (Traditional)" },
  { value: "not_specified", label: "Unspecified (Andaaz)" },
];

export default function IngredientEditor({ ingredients = [], onChange }) {
  const handleItemChange = (index, field, value) => {
    const next = ingredients.map((item, idx) => {
      if (idx !== index) return item;
      const updated = { ...item, [field]: value };
      if (field === "status") {
        updated.needs_confirmation = value !== "explicit";
      }
      if (field === "quantity" && value && updated.status === "not_specified") {
        updated.status = "explicit";
        updated.needs_confirmation = false;
      }
      return updated;
    });
    onChange(next);
  };

  const handleConfirmExplicit = (index) => {
    const next = ingredients.map((item, idx) =>
      idx === index
        ? { ...item, status: "explicit", needs_confirmation: false }
        : item
    );
    onChange(next);
  };

  const handleAddIngredient = () => {
    onChange([
      ...ingredients,
      {
        name: "",
        quantity: "",
        unit: "",
        status: "not_specified",
        original_phrase: "",
        needs_confirmation: true,
        notes: "",
      },
    ]);
  };

  const handleRemove = (index) => {
    onChange(ingredients.filter((_, idx) => idx !== index));
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="font-display text-xl font-semibold text-[#2A1F1A]">
            Ingredients & Andaz Measurements
          </h3>
          <p className="text-xs text-[#6E5D53]">
            Confirm traditional expressions or update exact quantities as needed.
          </p>
        </div>
        <button
          type="button"
          onClick={handleAddIngredient}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9] hover:bg-[#EFE7D8] text-xs font-semibold text-[#2A1F1A]"
        >
          <Plus className="w-4 h-4" />
          Add Ingredient
        </button>
      </div>

      <div className="space-y-3">
        {ingredients.map((item, idx) => (
          <div
            key={idx}
            className={`rounded-2xl border p-4 space-y-3 ${
              item.needs_confirmation
                ? "border-[#E59A24]/60 bg-[#E59A24]/6"
                : "border-[#E9DEC9] bg-[#FAF6EF]"
            }`}
          >
            <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
              <div className="sm:col-span-4">
                <label className="block text-xs font-medium text-[#6E5D53] mb-1">
                  Ingredient Name
                </label>
                <input
                  type="text"
                  value={item.name || ""}
                  onChange={(e) => handleItemChange(idx, "name", e.target.value)}
                  placeholder="e.g., Wheat flour"
                  className="w-full px-3 py-2 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-[#6E5D53] mb-1">
                  Quantity
                </label>
                <input
                  type="text"
                  value={item.quantity ?? ""}
                  onChange={(e) =>
                    handleItemChange(idx, "quantity", e.target.value || null)
                  }
                  placeholder="e.g., 2"
                  className="w-full px-3 py-2 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-[#6E5D53] mb-1">
                  Unit
                </label>
                <input
                  type="text"
                  value={item.unit ?? ""}
                  onChange={(e) =>
                    handleItemChange(idx, "unit", e.target.value || null)
                  }
                  placeholder="e.g., cups"
                  className="w-full px-3 py-2 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                />
              </div>

              <div className="sm:col-span-3">
                <label className="block text-xs font-medium text-[#6E5D53] mb-1">
                  Andaz Status
                </label>
                <select
                  value={item.status || "not_specified"}
                  onChange={(e) => handleItemChange(idx, "status", e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                >
                  {STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-1 flex items-end justify-end">
                <button
                  type="button"
                  onClick={() => handleRemove(idx)}
                  aria-label={`Remove ${item.name || "ingredient"}`}
                  className="p-2 rounded-xl text-[#6E5D53] hover:text-[#A63D19] hover:bg-[#C85A32]/10"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex-1 min-w-[200px]">
                <label className="block text-xs font-medium text-[#6E5D53] mb-1">
                  Original Spoken Expression
                </label>
                <input
                  type="text"
                  value={item.original_phrase || ""}
                  onChange={(e) =>
                    handleItemChange(idx, "original_phrase", e.target.value)
                  }
                  placeholder="e.g., thodu haldar"
                  className="w-full px-3 py-1.5 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-xs text-[#6E5D53] italic focus:outline-none focus:border-[#C85A32]"
                />
              </div>

              {item.needs_confirmation && item.quantity && (
                <button
                  type="button"
                  onClick={() => handleConfirmExplicit(idx)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#214E3A] text-[#FFFDF9] text-xs font-semibold mt-4"
                >
                  <Check className="w-3.5 h-3.5" />
                  Mark Confirmed
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
