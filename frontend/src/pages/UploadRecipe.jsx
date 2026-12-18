import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import AppShell from "../components/AppShell";
import AudioUploader from "../components/AudioUploader";

export default function UploadRecipe() {
  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <Link
            to="/create"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#6E5D53] hover:text-[#2A1F1A] mb-3"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Create Options
          </Link>
          <h1 className="font-display text-3xl font-semibold text-[#2A1F1A]">
            Upload Family Audio Note
          </h1>
          <p className="text-sm text-[#6E5D53] mt-1">
            Select a supported Gujarati or Hindi audio recording to transcribe and
            structure into a digital recipe card.
          </p>
        </div>

        <AudioUploader />
      </div>
    </AppShell>
  );
}
