import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { ArrowLeft, RefreshCw } from "lucide-react";
import AppShell from "../components/AppShell";
import ProcessingStatus from "../components/ProcessingStatus";
import { getProcessingStatus } from "../services/api";

const POLL_MS = Number(import.meta.env.VITE_POLL_INTERVAL_MS) || 2500;

export default function ProcessingPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [statusData, setStatusData] = useState(null);
  const [fetchError, setFetchError] = useState("");

  useEffect(() => {
    let active = true;
    let timer = null;

    async function poll() {
      try {
        const data = await getProcessingStatus(id);
        if (!active) return;
        setStatusData(data);
        setFetchError("");

        if (data.status === "READY") {
          timer = setTimeout(() => {
            if (active) navigate(`/recipes/${id}/result`, { replace: true });
          }, 800);
          return;
        }
        if (data.status === "FAILED") {
          return;
        }
        timer = setTimeout(poll, POLL_MS);
      } catch (err) {
        if (!active) return;
        setFetchError(err.message || "Could not check processing status.");
        timer = setTimeout(poll, POLL_MS * 2);
      }
    }

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [id, navigate]);

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#6E5D53] hover:text-[#2A1F1A]"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Dashboard
          </Link>
          <span className="inline-flex items-center gap-1.5 text-xs text-[#6E5D53]">
            <RefreshCw className="w-3.5 h-3.5 animate-spin" />
            Live Status Polling
          </span>
        </div>

        {fetchError && (
          <div className="rounded-2xl border border-[#E59A24]/50 bg-[#E59A24]/10 p-4 text-sm text-[#8B5300]">
            {fetchError}
          </div>
        )}

        <ProcessingStatus
          statusData={statusData}
          onRetry={() => navigate("/create")}
        />
      </div>
    </AppShell>
  );
}
