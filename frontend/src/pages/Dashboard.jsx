import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Mic,
  Upload,
  BookOpen,
  Clock,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  Plus,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { listRecipes } from "../services/api";
import { formatDateShort, formatLanguageLabel } from "../utils/formatters";

export default function Dashboard() {
  const [recipes, setRecipes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await listRecipes();
        if (active) setRecipes(data);
      } catch (err) {
        if (active) setError(err.message || "Could not load dashboard data.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const readyRecipes = recipes.filter((r) => r.status === "READY");
  const processingRecipes = recipes.filter((r) =>
    ["UPLOADING", "UPLOADED", "TRANSCRIBING", "TRANSCRIBED", "UNDERSTANDING"].includes(
      r.status
    )
  );
  const needsReviewCount = readyRecipes.filter((r) => r.review_required).length;

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Welcome Header */}
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 sm:p-8 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
              Kitchen Studio
            </p>
            <h1 className="font-display text-3xl font-semibold text-[#2A1F1A] mt-1">
              Namaste, Welcome Back
            </h1>
            <p className="text-sm text-[#6E5D53] mt-1.5 max-w-xl">
              Record a new family recipe voice note or check the Andaz Meter on your
              preserved dishes.
            </p>
          </div>
          <Link
            to="/create"
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-2xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold shadow-sm shrink-0"
          >
            <Plus className="w-4 h-4" />
            Create New Recipe
          </Link>
        </section>

        {/* Stats Row */}
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] p-5 shadow-2xs">
            <div className="flex items-center justify-between text-[#6E5D53] text-xs font-semibold uppercase tracking-wider">
              <span>Total Saved Recipes</span>
              <BookOpen className="w-4 h-4 text-[#214E3A]" />
            </div>
            <p className="font-display text-3xl font-semibold text-[#2A1F1A] mt-2">
              {loading ? "—" : readyRecipes.length}
            </p>
          </div>

          <div className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] p-5 shadow-2xs">
            <div className="flex items-center justify-between text-[#6E5D53] text-xs font-semibold uppercase tracking-wider">
              <span>Currently Processing</span>
              <Clock className="w-4 h-4 text-[#E59A24]" />
            </div>
            <p className="font-display text-3xl font-semibold text-[#2A1F1A] mt-2">
              {loading ? "—" : processingRecipes.length}
            </p>
          </div>

          <div className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] p-5 shadow-2xs">
            <div className="flex items-center justify-between text-[#6E5D53] text-xs font-semibold uppercase tracking-wider">
              <span>Awaiting Andaz Review</span>
              <CheckCircle2 className="w-4 h-4 text-[#C85A32]" />
            </div>
            <p className="font-display text-3xl font-semibold text-[#2A1F1A] mt-2">
              {loading ? "—" : needsReviewCount}
            </p>
          </div>
        </section>

        {/* Quick Actions */}
        <section className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Link
            to="/create/record"
            className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] hover:border-[#C85A32] p-5 flex items-center gap-4 transition-colors shadow-2xs"
          >
            <div className="w-12 h-12 rounded-2xl bg-[#C85A32]/12 text-[#C85A32] flex items-center justify-center shrink-0">
              <Mic className="w-6 h-6" />
            </div>
            <div>
              <h2 className="font-display text-lg font-semibold text-[#2A1F1A]">
                Record Voice Note
              </h2>
              <p className="text-xs text-[#6E5D53] mt-0.5">
                Speak in Gujarati or Hindi right from your microphone.
              </p>
            </div>
          </Link>

          <Link
            to="/create/upload"
            className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] hover:border-[#214E3A] p-5 flex items-center gap-4 transition-colors shadow-2xs"
          >
            <div className="w-12 h-12 rounded-2xl bg-[#214E3A]/12 text-[#214E3A] flex items-center justify-center shrink-0">
              <Upload className="w-6 h-6" />
            </div>
            <div>
              <h2 className="font-display text-lg font-semibold text-[#2A1F1A]">
                Upload Existing Audio
              </h2>
              <p className="text-xs text-[#6E5D53] mt-0.5">
                Upload .wav, .mp3, .m4a, .ogg, or .flac kitchen recordings.
              </p>
            </div>
          </Link>
        </section>

        {/* Error Banner */}
        {error && (
          <div
            role="alert"
            className="rounded-2xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-4 flex items-start gap-3 text-sm text-[#8F3516]"
          >
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Recent Recipes & Status */}
        <section className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-xl font-semibold text-[#2A1F1A]">
              Recent Recipes & Processing Jobs
            </h2>
            <Link
              to="/recipes"
              className="text-xs font-semibold text-[#C85A32] hover:underline"
            >
              View All →
            </Link>
          </div>

          {loading ? (
            <div className="py-10 flex items-center justify-center gap-2 text-sm text-[#6E5D53]">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Loading your family archive…</span>
            </div>
          ) : recipes.length === 0 ? (
            <div className="rounded-2xl bg-[#FAF6EF] border border-[#E9DEC9] p-8 text-center space-y-3">
              <p className="font-display text-lg font-semibold text-[#2A1F1A]">
                No recipes preserved yet
              </p>
              <p className="text-sm text-[#6E5D53]">
                Start by recording a Gujarati or Hindi recipe voice note.
              </p>
              <Link
                to="/create/record"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#C85A32] text-[#FFFDF9] text-sm font-semibold"
              >
                <Mic className="w-4 h-4" />
                Record First Recipe
              </Link>
            </div>
          ) : (
            <div className="divide-y divide-[#E9DEC9]/70">
              {recipes.slice(0, 6).map((recipe) => {
                const targetUrl =
                  recipe.status === "READY"
                    ? `/recipes/${recipe.recipe_id}`
                    : `/recipes/${recipe.recipe_id}/processing`;

                return (
                  <Link
                    key={recipe.recipe_id}
                    to={targetUrl}
                    className="py-3.5 flex flex-wrap items-center justify-between gap-3 hover:bg-[#FAF6EF] -mx-3 px-3 rounded-xl transition-colors"
                  >
                    <div>
                      <p className="font-semibold text-sm text-[#2A1F1A]">
                        {recipe.title}
                      </p>
                      <p className="text-xs text-[#6E5D53]">
                        {formatLanguageLabel(recipe.source_language)} •{" "}
                        {formatDateShort(recipe.created_at)}
                      </p>
                    </div>
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-semibold ${
                        recipe.status === "READY"
                          ? "bg-[#214E3A]/12 text-[#214E3A]"
                          : recipe.status === "FAILED"
                          ? "bg-[#C85A32]/15 text-[#A63D19]"
                          : "bg-[#E59A24]/18 text-[#9A5E00]"
                      }`}
                    >
                      {recipe.status}
                    </span>
                  </Link>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
