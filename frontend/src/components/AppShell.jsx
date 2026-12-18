import { NavLink } from "react-router-dom";
import { LayoutDashboard, PlusCircle, Mic, Upload, BookOpen } from "lucide-react";
import Navbar from "./Navbar";
import Sidebar from "./Sidebar";

const MOBILE_NAV = [
  { to: "/dashboard", label: "Home", icon: LayoutDashboard },
  { to: "/create", label: "Create", icon: PlusCircle },
  { to: "/create/record", label: "Record", icon: Mic },
  { to: "/create/upload", label: "Upload", icon: Upload },
  { to: "/recipes", label: "Recipes", icon: BookOpen },
];

export default function AppShell({ children }) {
  return (
    <div className="min-h-screen flex flex-col bg-[#FAF6EF] text-[#2A1F1A]">
      <Navbar />
      <div className="flex flex-1 max-w-7xl w-full mx-auto">
        <Sidebar />
        <main className="flex-1 min-w-0 px-4 sm:px-6 lg:px-8 py-6 pb-24 lg:pb-10">
          {children}
        </main>
      </div>
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 border-t border-[#E9DEC9] bg-[#FFFDF9]/95 backdrop-blur grid grid-cols-5"
      >
        {MOBILE_NAV.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-2 text-[11px] font-medium ${
                  isActive ? "text-[#C85A32]" : "text-[#6E5D53]"
                }`
              }
            >
              <Icon className="w-4 h-4 mb-0.5" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
