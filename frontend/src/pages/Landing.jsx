import { Link } from "react-router-dom";
import {
  Mic,
  ArrowDown,
  Languages,
  Sparkles,
  Scale,
  Edit3,
  HeartHandshake,
  UploadCloud,
  CheckCircle2,
  HelpCircle,
  AlertCircle,
} from "lucide-react";
import Navbar, { BrandLogo } from "../components/Navbar";
import AndazMeter from "../components/AndazMeter";

const EXAMPLE_THEPLA_INGREDIENTS = [
  {
    name: "Wheat flour (Ghau no lot)",
    quantity: "2",
    unit: "cups",
    status: "explicit",
    original_phrase: "be cup lot",
    needs_confirmation: false,
  },
  {
    name: "Turmeric (Haldar)",
    quantity: null,
    unit: null,
    status: "not_specified",
    original_phrase: "thodu haldar",
    needs_confirmation: true,
  },
  {
    name: "Salt (Mithu)",
    quantity: null,
    unit: null,
    status: "not_specified",
    original_phrase: "swad mujab mithu",
    needs_confirmation: true,
  },
  {
    name: "Oil (Tel)",
    quantity: "2",
    unit: "spoons",
    status: "explicit",
    original_phrase: "be chamchi tel",
    needs_confirmation: false,
  },
];

const SPOKEN_TRADITIONS = [
  "“Thoda sa namak.”",
  "“Do mutthi besan.”",
  "“Ek chamach tel.”",
  "“Jab tak achha colour aa jaye.”",
  "“Zarurat ke hisab se pani.”",
];

export default function Landing() {
  return (
    <div className="min-h-screen flex flex-col bg-[#FAF6EF] text-[#2A1F1A]">
      <Navbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-[#E9DEC9]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#E59A24]/15 border border-[#E59A24]/30 text-xs font-semibold text-[#8B5300]">
              <Sparkles className="w-3.5 h-3.5" />
              Gujarati & Hindi Voice-to-Recipe Preservation
            </span>

            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-semibold tracking-tight leading-[1.08] text-[#2A1F1A]">
              Every Recipe Has a Story.
            </h1>

            <p className="text-lg sm:text-xl text-[#6E5D53] max-w-2xl leading-relaxed">
              <strong className="font-semibold text-[#2A1F1A]">
                Preserving recipes, one voice note at a time.
              </strong>{" "}
              Record your grandmother explaining a beloved Gujarati or Hindi dish, and
              turn her spoken intuition into a structured, editable digital keepsake—without
              erasing her authentic <em>andaaz</em>.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link
                to="/create/record"
                className="inline-flex items-center gap-2.5 px-6 py-3.5 rounded-2xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] font-semibold shadow-sm transition-colors"
              >
                <Mic className="w-5 h-5" />
                <span>Start Recording</span>
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-2xl border border-[#D7C8AE] bg-[#FFFDF9] hover:bg-[#EFE7D8] text-[#2A1F1A] font-semibold transition-colors"
              >
                <span>Explore How It Works</span>
                <ArrowDown className="w-4 h-4" />
              </a>
            </div>
          </div>

          {/* Heritage Preview Card */}
          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-md space-y-4">
              <div className="flex items-center justify-between border-b border-[#E9DEC9] pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
                    Illustrative Voice Note
                  </p>
                  <h2 className="font-display text-2xl font-semibold text-[#2A1F1A]">
                    Nani’s Gujarati Thepla
                  </h2>
                </div>
                <span className="px-3 py-1 rounded-full bg-[#214E3A]/10 text-[#214E3A] text-xs font-semibold">
                  gu-IN
                </span>
              </div>

              <p className="text-sm italic text-[#6E5D53] bg-[#FAF6EF] rounded-2xl p-3.5 border border-[#E9DEC9]">
                “Be cup ghau no lot lo, thodu haldar, swad mujab mithu ane be chamchi tel
                nakhine naram lot bandho…”
              </p>

              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between py-1.5 border-b border-[#E9DEC9]/60">
                  <span className="font-medium">Wheat flour</span>
                  <span className="inline-flex items-center gap-1.5 text-[#214E3A] font-medium">
                    2 cups <CheckCircle2 className="w-4 h-4" />
                  </span>
                </div>
                <div className="flex items-center justify-between py-1.5 border-b border-[#E9DEC9]/60">
                  <span className="font-medium">Turmeric</span>
                  <span className="inline-flex items-center gap-1.5 text-[#A63D19] font-medium">
                    “thodu haldar” <AlertCircle className="w-4 h-4" />
                  </span>
                </div>
                <div className="flex items-center justify-between py-1.5">
                  <span className="font-medium">Oil</span>
                  <span className="inline-flex items-center gap-1.5 text-[#214E3A] font-medium">
                    2 spoons <CheckCircle2 className="w-4 h-4" />
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Traditional Cooking Problem Section */}
      <section className="py-16 sm:py-20 bg-[#FFFDF9] border-b border-[#E9DEC9]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#C85A32]">
              Why Andaaz Se Exists
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold text-[#2A1F1A]">
              Indian kitchens don’t measure memory in milliliters.
            </h2>
            <p className="text-[#6E5D53] leading-relaxed">
              Family recipes live in voice notes, phone calls, and muscle memory. Generic
              AI recipe tools rewrite them into robotic Western measurements—inventing
              teaspoons where none were spoken. Andaaz Se preserves the speaker’s exact
              words while clearly flagging what needs family confirmation.
            </p>
          </div>

          <div className="lg:col-span-6 flex flex-wrap gap-3">
            {SPOKEN_TRADITIONS.map((quote) => (
              <span
                key={quote}
                className="px-4 py-3 rounded-2xl border border-[#E9DEC9] bg-[#FAF6EF] font-display text-base sm:text-lg text-[#2A1F1A] shadow-2xs"
              >
                {quote}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 sm:py-20 border-b border-[#E9DEC9]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#214E3A]">
              How It Works
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold text-[#2A1F1A] mt-1">
              From Voice Note to Family Archive
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 space-y-3 shadow-xs">
              <div className="w-11 h-11 rounded-2xl bg-[#C85A32]/12 text-[#C85A32] flex items-center justify-center">
                <Mic className="w-5 h-5" />
              </div>
              <h3 className="font-display text-xl font-semibold">
                1. Record or Upload Audio
              </h3>
              <p className="text-sm text-[#6E5D53] leading-relaxed">
                Capture a Gujarati or Hindi cooking voice note directly in the browser or
                upload a family WhatsApp audio file privately to Amazon S3.
              </p>
            </div>

            <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 space-y-3 shadow-xs">
              <div className="w-11 h-11 rounded-2xl bg-[#E59A24]/18 text-[#9A5E00] flex items-center justify-center">
                <Languages className="w-5 h-5" />
              </div>
              <h3 className="font-display text-xl font-semibold">
                2. Transcribe & Understand
              </h3>
              <p className="text-sm text-[#6E5D53] leading-relaxed">
                Amazon Transcribe captures spoken instructions verbatim, while Strands
                Agents + Amazon Bedrock extract ingredients, steps, and sensory cues.
              </p>
            </div>

            <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 space-y-3 shadow-xs">
              <div className="w-11 h-11 rounded-2xl bg-[#214E3A]/12 text-[#214E3A] flex items-center justify-center">
                <Edit3 className="w-5 h-5" />
              </div>
              <h3 className="font-display text-xl font-semibold">
                3. Review Andaz & Save
              </h3>
              <p className="text-sm text-[#6E5D53] leading-relaxed">
                Inspect the Andaz Meter to confirm approximate phrases like{" "}
                <em>thoda sa</em>, edit quantities if desired, and save to DynamoDB.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Product Features */}
      <section className="py-16 sm:py-20 bg-[#FFFDF9] border-b border-[#E9DEC9]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: HeartHandshake,
                title: "Zero Silent Fabrication",
                desc: "Missing cooking times stay empty rather than invented, preserving visual cues like golden-brown color.",
              },
              {
                icon: Languages,
                title: "Gujarati & Hindi Native",
                desc: "Built for gu-IN and hi-IN speech plus natural mixed-language kitchen phrases.",
              },
              {
                icon: UploadCloud,
                title: "Private Serverless Vault",
                desc: "Audio uploads go straight to private S3 via short-lived pre-signed URLs.",
              },
              {
                icon: Scale,
                title: "Editable Family Cards",
                desc: "Every generated recipe can be refined, confirmed, saved, and shared with relatives.",
              },
            ].map((feat) => {
              const Icon = feat.icon;
              return (
                <div
                  key={feat.title}
                  className="rounded-2xl border border-[#E9DEC9] bg-[#FAF6EF] p-5 space-y-2"
                >
                  <Icon className="w-5 h-5 text-[#C85A32]" />
                  <h3 className="font-display text-lg font-semibold">{feat.title}</h3>
                  <p className="text-xs leading-relaxed text-[#6E5D53]">{feat.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Andaz Meter Explanation */}
      <section className="py-16 sm:py-20">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
          <div className="text-center max-w-2xl mx-auto space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#214E3A]">
              Signature Feature
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold text-[#2A1F1A]">
              Meet the Andaz Meter
            </h2>
            <p className="text-sm sm:text-base text-[#6E5D53]">
              An honest information-completeness indicator—distinguishing what your
              speaker explicitly measured from what requires your family’s confirmation.
            </p>
          </div>

          <AndazMeter ingredients={EXAMPLE_THEPLA_INGREDIENTS} />

          <div className="rounded-3xl border border-[#E9DEC9] bg-[#FFFDF9] p-6 shadow-sm overflow-x-auto">
            <h3 className="font-display text-lg font-semibold mb-3">
              Example Breakdown: Gujarati Thepla
            </h3>
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-[#E9DEC9] text-xs uppercase tracking-wider text-[#6E5D53]">
                  <th className="py-2.5 pr-4">Ingredient</th>
                  <th className="py-2.5 pr-4">Quantity</th>
                  <th className="py-2.5 pr-4">Original Phrase</th>
                  <th className="py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E9DEC9]/60">
                <tr>
                  <td className="py-3 pr-4 font-medium">Flour</td>
                  <td className="py-3 pr-4">2 cups</td>
                  <td className="py-3 pr-4 italic text-[#6E5D53]">“be cup lot”</td>
                  <td className="py-3 text-[#214E3A] font-semibold">Explicit</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Turmeric</td>
                  <td className="py-3 pr-4">Thoda sa</td>
                  <td className="py-3 pr-4 italic text-[#6E5D53]">“thodu haldar”</td>
                  <td className="py-3 text-[#A63D19] font-semibold">Unspecified</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Salt</td>
                  <td className="py-3 pr-4">To taste</td>
                  <td className="py-3 pr-4 italic text-[#6E5D53]">“swad mujab mithu”</td>
                  <td className="py-3 text-[#A63D19] font-semibold">Unspecified</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-medium">Oil</td>
                  <td className="py-3 pr-4">2 spoons</td>
                  <td className="py-3 pr-4 italic text-[#6E5D53]">“be chamchi tel”</td>
                  <td className="py-3 text-[#214E3A] font-semibold">Explicit</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto border-t border-[#E9DEC9] bg-[#FFFDF9] py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <BrandLogo size="sm" />
          <p className="text-xs text-[#6E5D53] text-center">
            Andaaz Se — Preserving traditional Indian cooking wisdom with Amazon
            Transcribe, Strands Agents & Amazon Bedrock.
          </p>
          <div className="flex items-center gap-4 text-xs font-medium text-[#6E5D53]">
            <Link to="/dashboard" className="hover:text-[#C85A32]">
              Dashboard
            </Link>
            <Link to="/create" className="hover:text-[#C85A32]">
              Create Recipe
            </Link>
            <Link to="/recipes" className="hover:text-[#C85A32]">
              My Recipes
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
