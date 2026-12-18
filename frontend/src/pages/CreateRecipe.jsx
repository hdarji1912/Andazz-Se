import { Link } from "react-router-dom";
import { Mic, Upload, ArrowRight, Sparkles } from "lucide-react";
import AppShell from "../components/AppShell";

export default function CreateRecipe() {
  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
            New Family Recipe
          </p>
          <h1 className="font-display text-3xl font-semibold text-[#2A1F1A] mt-1">
            How would you like to add this recipe?
          </h1>
          <p className="text-sm text-[#6E5D53] mt-1">
            Record live while cooking or upload a saved Gujarati / Hindi voice note.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Link
            to="/create/record"
            className="group rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] hover:border-[#C85A32] p-7 shadow-sm flex flex-col justify-between transition-all"
          >
            <div className="space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-[#C85A32]/12 text-[#C85A32] flex items-center justify-center">
                <Mic className="w-7 h-7" />
              </div>
              <h2 className="font-display text-2xl font-semibold text-[#2A1F1A]">
                Record Voice Note
              </h2>
              <p className="text-sm text-[#6E5D53] leading-relaxed">
                Use your device microphone with live timer, pause/resume, and instant
                playback before sending to Amazon Transcribe.
              </p>
            </div>
            <div className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-[#C85A32] group-hover:translate-x-1 transition-transform">
              <span>Open Voice Recorder</span>
              <ArrowRight className="w-4 h-4" />
            </div>
          </Link>

          <Link
            to="/create/upload"
            className="group rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] hover:border-[#214E3A] p-7 shadow-sm flex flex-col justify-between transition-all"
          >
            <div className="space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-[#214E3A]/12 text-[#214E3A] flex items-center justify-center">
                <Upload className="w-7 h-7" />
              </div>
              <h2 className="font-display text-2xl font-semibold text-[#2A1F1A]">
                Upload Audio File
              </h2>
              <p className="text-sm text-[#6E5D53] leading-relaxed">
                Upload existing .wav, .mp3, .m4a, .mp4, .ogg, .flac, or .amr voice
                memos sent by family members.
              </p>
            </div>
            <div className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-[#214E3A] group-hover:translate-x-1 transition-transform">
              <span>Choose Audio File</span>
              <ArrowRight className="w-4 h-4" />
            </div>
          </Link>
        </div>

        <div className="rounded-2xl border border-[#E9DEC9] bg-[#FFFDF9] p-5 flex items-start gap-3">
          <Sparkles className="w-5 h-5 text-[#E59A24] shrink-0 mt-0.5" />
          <div className="text-xs text-[#6E5D53] space-y-1">
            <p className="font-semibold text-[#2A1F1A]">
              Tips for best Gujarati & Hindi transcription
            </p>
            <p>
              Speak at a natural pace, mention the dish name at the start, and don’t
              worry about converting <em>“thoda sa”</em> or <em>“ek katori”</em>—the
              Andaz Meter will keep those phrases intact for you.
            </p>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
