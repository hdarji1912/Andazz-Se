import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { Loader2, AlertTriangle, CheckCircle2, BookOpen } from "lucide-react";
import AppShell from "../components/AppShell";
import RecipeCard from "../components/RecipeCard";
import { getRecipe } from "../services/api";

export default function RecipeResult() {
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
        if (active) setRecipe(data);
      } catch (err) {
        if (active) setError(err.message || "Could not load extracted recipe.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  const handleShare = async () => {
    const shareUrl = `${window.location.origin}/recipes/${id}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="rounded-2xl border border-[#214E3A]/25 bg-[#214E3A]/8 p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-sm font-medium text-[#214E3A]">
            <CheckCircle2 className="w-5 h-5 shrink-0" />
            <span>
              Extraction complete! Review the Andaz Meter below and confirm any
              traditional expressions.
            </span>
          </div>
          <Link
            to="/recipes"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#214E3A] hover:underline"
          >
            <BookOpen className="w-4 h-4" />
            Go to My Recipes
          </Link>
        </div>

        {loading ? (
          <div className="py-16 flex items-center justify-center gap-2 text-sm text-[#6E5D53]">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span>Loading extracted recipe…</span>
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
