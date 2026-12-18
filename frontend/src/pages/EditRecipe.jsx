import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import {
  ArrowLeft,
  Save,
  Plus,
  Trash2,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import AppShell from "../components/AppShell";
import AndazMeter, { computeClientAndazMeter } from "../components/AndazMeter";
import IngredientEditor from "../components/IngredientEditor";
import { getRecipe, updateRecipe } from "../services/api";
import { LANGUAGE_OPTIONS } from "../utils/formatters";

export default function EditRecipe() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await getRecipe(id);
        if (active) {
          setForm({
            title: data.title || "",
            source_language: data.source_language || "hi-IN",
            servings: data.servings || "",
            prep_time_minutes: data.prep_time_minutes ?? "",
            cook_time_minutes: data.cook_time_minutes ?? "",
            ingredients: data.ingredients || [],
            steps: data.steps || [],
            unclear_notes: data.unclear_notes || [],
            transcript: data.transcript || "",
          });
        }
      } catch (err) {
        if (active) setError(err.message || "Could not load recipe for editing.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  const handleStepChange = (idx, field, value) => {
    setForm((prev) => ({
      ...prev,
      steps: prev.steps.map((s, i) => (i === idx ? { ...s, [field]: value } : s)),
    }));
  };

  const handleAddStep = () => {
    setForm((prev) => ({
      ...prev,
      steps: [
        ...prev.steps,
        {
          step: prev.steps.length + 1,
          instruction: "",
          time_minutes: null,
          time_status: "not_specified",
          visual_or_sensory_cue: "",
        },
      ],
    }));
  };

  const handleRemoveStep = (idx) => {
    setForm((prev) => ({
      ...prev,
      steps: prev.steps
        .filter((_, i) => i !== idx)
        .map((s, newIdx) => ({ ...s, step: newIdx + 1 })),
    }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form) return;

    if (!form.title.trim()) {
      setError("Recipe title cannot be empty.");
      return;
    }

    setSaving(true);
    setError("");

    const cleanIngredients = form.ingredients
      .filter((item) => item.name && item.name.trim())
      .map((item) => ({
        ...item,
        name: item.name.trim(),
        quantity: item.quantity === "" ? null : item.quantity,
        unit: item.unit === "" ? null : item.unit,
      }));

    const cleanSteps = form.steps
      .filter((s) => s.instruction && s.instruction.trim())
      .map((s, idx) => ({
        step: idx + 1,
        instruction: s.instruction.trim(),
        time_minutes:
          s.time_minutes === "" || s.time_minutes === null
            ? null
            : Number(s.time_minutes),
        time_status:
          s.time_minutes === "" || s.time_minutes === null
            ? "not_specified"
            : "explicit",
        visual_or_sensory_cue: s.visual_or_sensory_cue || null,
        original_phrase: s.original_phrase || null,
      }));

    const liveAndaz = computeClientAndazMeter(cleanIngredients);

    try {
      await updateRecipe(id, {
        title: form.title.trim(),
        source_language: form.source_language,
        servings: form.servings.trim() || null,
        prep_time_minutes:
          form.prep_time_minutes === "" ? null : Number(form.prep_time_minutes),
        cook_time_minutes:
          form.cook_time_minutes === "" ? null : Number(form.cook_time_minutes),
        ingredients: cleanIngredients,
        steps: cleanSteps,
        unclear_notes: form.unclear_notes,
        transcript: form.transcript,
        review_required: liveAndaz.needs_confirmation_count > 0,
      });
      navigate(`/recipes/${id}`);
    } catch (err) {
      setError(err.message || "Could not save recipe updates.");
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <AppShell>
        <div className="py-16 flex items-center justify-center gap-2 text-sm text-[#6E5D53]">
          <Loader2 className="w-5 h-5 animate-spin" />
          <span>Loading recipe editor…</span>
        </div>
      </AppShell>
    );
  }

  if (!form) {
    return (
      <AppShell>
        <div className="max-w-3xl mx-auto rounded-2xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-6 text-sm text-[#8F3516]">
          {error || "Recipe not found."}
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <form onSubmit={handleSave} className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              to={`/recipes/${id}`}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#6E5D53] hover:text-[#2A1F1A] mb-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to Recipe
            </Link>
            <h1 className="font-display text-3xl font-semibold text-[#2A1F1A]">
              Edit & Confirm Recipe
            </h1>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#214E3A] hover:bg-[#193C2C] text-[#FFFDF9] text-sm font-semibold shadow-sm disabled:opacity-50"
          >
            {saving ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            <span>{saving ? "Saving…" : "Save Family Recipe"}</span>
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-2xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-4 flex items-start gap-2.5 text-sm text-[#8F3516]"
          >
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Live Andaz Meter Preview */}
        <AndazMeter ingredients={form.ingredients} />

        {/* Metadata Card */}
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-[#6E5D53] mb-1">
              Recipe Title
            </label>
            <input
              type="text"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] text-sm font-medium text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#6E5D53] mb-1">
              Source Language
            </label>
            <select
              value={form.source_language}
              onChange={(e) =>
                setForm({ ...form, source_language: e.target.value })
              }
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            >
              {LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.code} value={opt.code}>
                  {opt.label} ({opt.nativeLabel})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#6E5D53] mb-1">
              Servings (optional)
            </label>
            <input
              type="text"
              value={form.servings}
              onChange={(e) => setForm({ ...form, servings: e.target.value })}
              placeholder="e.g., 4 people"
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#6E5D53] mb-1">
              Prep Time (minutes)
            </label>
            <input
              type="number"
              min="0"
              value={form.prep_time_minutes}
              onChange={(e) =>
                setForm({ ...form, prep_time_minutes: e.target.value })
              }
              placeholder="Leave blank if unknown"
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#6E5D53] mb-1">
              Cook Time (minutes)
            </label>
            <input
              type="number"
              min="0"
              value={form.cook_time_minutes}
              onChange={(e) =>
                setForm({ ...form, cook_time_minutes: e.target.value })
              }
              placeholder="Leave blank if unknown"
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E9DEC9] bg-[#FAF6EF] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            />
          </div>
        </section>

        {/* Ingredients Editor */}
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
          <IngredientEditor
            ingredients={form.ingredients}
            onChange={(next) => setForm({ ...form, ingredients: next })}
          />
        </section>

        {/* Cooking Steps Editor */}
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h3 className="font-display text-xl font-semibold text-[#2A1F1A]">
                Cooking Steps
              </h3>
              <p className="text-xs text-[#6E5D53]">
                Keep visual cues like “jab tak achha colour aa jaye” intact if no timer was mentioned.
              </p>
            </div>
            <button
              type="button"
              onClick={handleAddStep}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#FAF6EF] border border-[#E9DEC9] hover:bg-[#EFE7D8] text-xs font-semibold text-[#2A1F1A]"
            >
              <Plus className="w-4 h-4" />
              Add Step
            </button>
          </div>

          <div className="space-y-3">
            {form.steps.map((step, idx) => (
              <div
                key={idx}
                className="rounded-2xl border border-[#E9DEC9] bg-[#FAF6EF] p-4 space-y-3"
              >
                <div className="flex items-start gap-3">
                  <span className="w-7 h-7 rounded-full bg-[#C85A32] text-[#FFFDF9] text-xs font-semibold flex items-center justify-center shrink-0 mt-1">
                    {idx + 1}
                  </span>
                  <div className="flex-1 space-y-3">
                    <textarea
                      rows={2}
                      value={step.instruction || ""}
                      onChange={(e) =>
                        handleStepChange(idx, "instruction", e.target.value)
                      }
                      placeholder="Describe this cooking step…"
                      className="w-full px-3 py-2 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                    />
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <input
                        type="number"
                        min="0"
                        value={step.time_minutes ?? ""}
                        onChange={(e) =>
                          handleStepChange(
                            idx,
                            "time_minutes",
                            e.target.value === "" ? null : Number(e.target.value)
                          )
                        }
                        placeholder="Explicit time (minutes, optional)"
                        className="px-3 py-1.5 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-xs text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                      />
                      <input
                        type="text"
                        value={step.visual_or_sensory_cue || ""}
                        onChange={(e) =>
                          handleStepChange(
                            idx,
                            "visual_or_sensory_cue",
                            e.target.value
                          )
                        }
                        placeholder="Sensory cue (e.g., golden brown color)"
                        className="px-3 py-1.5 rounded-xl border border-[#E9DEC9] bg-[#FFFDF9] text-xs text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
                      />
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRemoveStep(idx)}
                    aria-label={`Remove step ${idx + 1}`}
                    className="p-2 rounded-xl text-[#6E5D53] hover:text-[#A63D19] hover:bg-[#C85A32]/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      </form>
    </AppShell>
  );
}
