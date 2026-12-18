import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import AppShell from "../components/AppShell";
import AudioRecorder from "../components/AudioRecorder";

export default function RecordRecipe() {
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
            Record Cooking Voice Note
          </h1>
          <p className="text-sm text-[#6E5D53] mt-1">
            Speak naturally in Gujarati or Hindi. Your audio uploads securely to S3 for
            transcription and Strands Agent extraction.
          </p>
        </div>

        <AudioRecorder />
      </div>
    </AppShell>
  );
}
