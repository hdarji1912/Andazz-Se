import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  PlusCircle,
  Mic,
  Upload,
  BookOpen,
  Scale,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Home Dashboard", icon: LayoutDashboard, end: true },
  { to: "/create", label: "Create Recipe", icon: PlusCircle, end: true },
  { to: "/create/record", label: "Record Voice Note", icon: Mic },
  { to: "/create/upload", label: "Upload Audio", icon: Upload },
  { to: "/recipes", label: "My Recipes", icon: BookOpen, end: true },
];

export default function Sidebar() {
  return (
    <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:shrink-0 lg:sticky lg:top-16 lg:h-[calc(100vh-4rem)] overflow-y-auto border-r border-[#E9DEC9] bg-[#FFFDF9] p-4">
      <div className="space-y-1">
        <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wider text-[#6E5D53]">
          Family Kitchen
        </p>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#C85A32] text-[#FFFDF9] shadow-sm"
                    : "text-[#2A1F1A] hover:bg-[#FAF6EF]"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="mt-auto rounded-2xl border border-[#E9DEC9] bg-[#FAF6EF] p-4">
        <div className="flex items-center gap-2 text-[#214E3A] font-semibold text-sm mb-1.5">
          <Scale className="w-4 h-4" />
          <span>Andaz Meter Promise</span>
        </div>
        <p className="text-xs leading-relaxed text-[#6E5D53]">
          We never silently invent exact spoonfuls when your family says{" "}
          <span className="font-medium text-[#2A1F1A]">“thoda sa”</span> or{" "}
          <span className="font-medium text-[#2A1F1A]">“andaaz se”</span>.
        </p>
      </div>
    </aside>
  );
}
