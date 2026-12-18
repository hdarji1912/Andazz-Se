import { Link, NavLink } from "react-router-dom";
import { Mic, BookOpen, LayoutDashboard, Sparkles } from "lucide-react";

export function BrandLogo({ size = "md" }) {
  const iconSize = size === "sm" ? "w-8 h-8" : "w-10 h-10";
  return (
    <span className="inline-flex items-center gap-2.5">
      <span
        className={`${iconSize} rounded-xl bg-[#C85A32] text-[#FFFDF9] flex items-center justify-center shadow-sm`}
      >
        <svg
          viewBox="0 0 32 32"
          className="w-6 h-6"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M6 17c0 5.5 4.5 9 10 9s10-3.5 10-9H6Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <path
            d="M4 17h24"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
          <path
            d="M12 11c0-2 1.5-2.5 1.5-4.5M16 12c0-2.5 1.5-3 1.5-5.5M20 11c0-2 1.5-2.5 1.5-4.5"
            stroke="#E59A24"
            strokeWidth="2"
            strokeLinecap="round"
          />
        </svg>
      </span>
      <span className="flex flex-col leading-tight">
        <span className="font-display text-xl font-semibold tracking-tight text-[#2A1F1A]">
          Andaaz Se
        </span>
        <span className="text-[11px] font-medium tracking-wide text-[#6E5D53]">
          HERITAGE RECIPE STUDIO
        </span>
      </span>
    </span>
  );
}

export default function Navbar() {
  const linkClass = ({ isActive }) =>
    `inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? "bg-[#C85A32]/12 text-[#C85A32]"
        : "text-[#6E5D53] hover:text-[#2A1F1A] hover:bg-[#E9DEC9]/40"
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-[#E9DEC9] bg-[#FFFDF9]/95 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link to="/" className="focus:outline-none">
          <BrandLogo />
        </Link>

        <nav className="hidden md:flex items-center gap-1" aria-label="Primary">
          <NavLink to="/dashboard" className={linkClass}>
            <LayoutDashboard className="w-4 h-4" />
            Dashboard
          </NavLink>
          <NavLink to="/create" className={linkClass}>
            <Sparkles className="w-4 h-4" />
            Create Recipe
          </NavLink>
          <NavLink to="/recipes" className={linkClass}>
            <BookOpen className="w-4 h-4" />
            My Recipes
          </NavLink>
        </nav>

        <div className="flex items-center gap-2.5">
          <Link
            to="/create/record"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#C85A32] hover:bg-[#B24D28] text-[#FFFDF9] text-sm font-semibold shadow-sm transition-colors"
          >
            <Mic className="w-4 h-4" />
            <span>Start Recording</span>
          </Link>
        </div>
      </div>
    </header>
  );
}
