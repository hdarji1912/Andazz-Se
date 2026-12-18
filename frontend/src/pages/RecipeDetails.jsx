import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import {
  ArrowLeft,
  Trash2,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import AppShell from "../components/AppShell";
import RecipeCard from "../components/RecipeCard";
import { deleteRecipe, getRecipe } from "../services/api";

export default function RecipeDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [recipe, setRecipe] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await getRecipe(id);
        if (!active) return;
        if (data.status && data.status !== "READY") {
          navigate(`/recipes/${id}/processing`, { replace: true });
          return;
        }
        setRecipe(data);
      } catch (err) {
        if (active) setError(err.message || "Could not load recipe.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id, navigate]);

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const handleDelete = async () => {
    if (!recipe) return;
    if (!window.confirm(`Delete "${recipe.title}" permanently?`)) {
      return;
    }
    try {
      await deleteRecipe(id);
      navigate("/recipes");
    } catch (err) {
      setError(err.message || "Could not delete recipe.");
    }
  };

  return (
    <AppShell>
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            to="/recipes"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#6E5D53] hover:text-[#2A1F1A]"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to My Recipes
          </Link>

          {recipe && (
            <button
              type="button"
              onClick={handleDelete}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[#C85A32]/30 text-xs font-semibold text-[#A63D19] hover:bg-[#C85A32]/10"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Delete Recipe
            </button>
          )}
        </div>

        {loading ? (
          <div className="py-16 flex items-center justify-center gap-2 text-sm text-[#6E5D53]">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span>Loading recipe details…</span>
          </div>
        ) : error ? (
          <div
            role="alert"
            className="rounded-2xl border border-[#C85A32]/40 bg-[#C85A32]/10 p-5 flex items-start gap-3 text-sm text-[#8F3516]"
          >
            <AlertTriangle className="w-5 h-5 shrink-0" />
            <span>{error}</span>
          </div>
        ) : (
          <RecipeCard
            recipe={recipe}
            onEdit={() => navigate(`/recipes/${id}/edit`)}
            onShare={handleShare}
            shareCopied={copied}
          />
        )}
      </div>
    </AppShell>
  );
}
