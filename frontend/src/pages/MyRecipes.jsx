import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Search,
  Plus,
  Trash2,
  Loader2,
  AlertTriangle,
  BookOpen,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { deleteRecipe, listRecipes } from "../services/api";
import { formatDateShort, formatLanguageLabel } from "../utils/formatters";

export default function MyRecipes() {
  const [recipes, setRecipes] = useState([]);
  const [search, setSearch] = useState("");
  const [languageFilter, setLanguageFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchList = async () => {
    setLoading(true);
    setError("");
    try {
      const items = await listRecipes();
      setRecipes(items);
    } catch (err) {
      setError(err.message || "Could not load saved recipes.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchList();
  }, []);

  const handleDelete = async (e, recipeId, title) => {
    e.preventDefault();
    e.stopPropagation();
    if (!window.confirm(`Delete "${title}" from your saved recipes?`)) {
      return;
    }
    try {
      await deleteRecipe(recipeId);
      setRecipes((prev) => prev.filter((item) => item.recipe_id !== recipeId));
    } catch (err) {
      setError(err.message || "Could not delete recipe.");
    }
  };

  const filtered = recipes.filter((item) => {
    const matchesSearch =
      !search.trim() ||
      item.title?.toLowerCase().includes(search.toLowerCase()) ||
      item.transcript?.toLowerCase().includes(search.toLowerCase());
    const matchesLang =
      languageFilter === "ALL" || item.source_language === languageFilter;
    return matchesSearch && matchesLang;
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
              Family Cookbook
            </p>
            <h1 className="font-display text-3xl font-semibold text-[#2A1F1A] mt-1">
              My Recipes
            </h1>
          </div>
          <Link
            to="/create"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold shadow-sm"
          >
            <Plus className="w-4 h-4" />
            Add New Recipe
          </Link>
        </div>

        {/* Search & Filter */}
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#6E5D53] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by recipe name or spoken phrase…"
              className="w-full pl-10 pr-4 py-2.5 rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
            />
          </div>
          <select
            value={languageFilter}
            onChange={(e) => setLanguageFilter(e.target.value)}
            aria-label="Filter by language"
            className="px-4 py-2.5 rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] text-sm text-[#2A1F1A] focus:outline-none focus:border-[#C85A32]"
          >
            <option value="ALL">All Languages</option>
            <option value="hi-IN">Hindi (हिन्दी)</option>
            <option value="gu-IN">Gujarati (ગુજરાતી)</option>
          </select>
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

        {loading ? (
          <div className="py-16 flex items-center justify-center gap-2 text-sm text-[#6E5D53]">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span>Loading recipes…</span>
          </div>
        ) : filtered.length === 0 ? (
          <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-12 text-center space-y-3">
            <BookOpen className="w-10 h-10 text-[#C85A32] mx-auto" />
            <h2 className="font-display text-xl font-semibold text-[#2A1F1A]">
              No matching recipes found
            </h2>
            <p className="text-sm text-[#6E5D53]">
              Record a Gujarati or Hindi cooking voice note to start building your
              family collection.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filtered.map((recipe) => {
              const targetUrl =
                recipe.status === "READY"
                  ? `/recipes/${recipe.recipe_id}`
                  : `/recipes/${recipe.recipe_id}/processing`;
              const meter = recipe.andaz_meter || {};

              return (
                <Link
                  key={recipe.recipe_id}
                  to={targetUrl}
                  className="group rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] hover:border-[#C85A32] p-5 shadow-2xs flex flex-col justify-between transition-all"
                >
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <span className="px-2.5 py-1 rounded-full bg-[#FAF6EF] border border-[#E9DEC9] text-[11px] font-medium text-[#6E5D53]">
                        {formatLanguageLabel(recipe.source_language)}
                      </span>
                      <button
                        type="button"
                        onClick={(e) =>
                          handleDelete(e, recipe.recipe_id, recipe.title)
                        }
                        aria-label={`Delete ${recipe.title}`}
                        className="p-1.5 rounded-lg text-[#6E5D53] hover:text-[#A63D19] hover:bg-[#C85A32]/10"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    <h2 className="font-display text-xl font-semibold text-[#2A1F1A] group-hover:text-[#C85A32] transition-colors">
                      {recipe.title}
                    </h2>

                    <p className="text-xs text-[#6E5D53] line-clamp-2">
                      {recipe.transcript ||
                        "Voice note submitted — open to view processing status."}
                    </p>
                  </div>

                  <div className="mt-5 pt-4 border-t border-[#E9DEC9]/70 flex items-center justify-between text-xs">
                    <span className="text-[#6E5D53]">
                      {formatDateShort(recipe.created_at)}
                    </span>
                    {recipe.status === "READY" ? (
                      <span className="font-semibold text-[#214E3A]">
                        {meter.completeness_label || "Ready"}
                      </span>
                    ) : (
                      <span className="font-semibold text-[#9A5E00]">
                        {recipe.status}
                      </span>
                    )}
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
