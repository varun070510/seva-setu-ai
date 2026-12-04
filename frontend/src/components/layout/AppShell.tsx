import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Bot,
  CheckCircle2,
  ClipboardList,
  Compass,
  FileSearch,
  Globe,
  Landmark,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  User,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { t } from "../../i18n/translations";
import { SupportedLanguage } from "../../types";
import { Button } from "../ui/primitives";

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, language, setLanguage, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { to: "/dashboard", label: t(language, "navDashboard"), icon: LayoutDashboard },
    { to: "/assistant", label: t(language, "navAssistant"), icon: Bot },
    { to: "/schemes", label: t(language, "navSchemes"), icon: Compass },
    { to: "/portals", label: "Gov Portals & APIs", icon: Landmark },
    { to: "/eligibility", label: t(language, "navEligibility"), icon: CheckCircle2 },
    { to: "/documents", label: t(language, "navDocuments"), icon: FileSearch },
    { to: "/tracker", label: t(language, "navTracker"), icon: ClipboardList },
    { to: "/inspector", label: t(language, "navInspector"), icon: Activity },
    { to: "/profile", label: t(language, "navProfile"), icon: User },
    { to: "/settings", label: t(language, "navSettings"), icon: Settings },
  ];

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 gov-glass">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <Link to="/" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F2744] text-teal-300 shadow-sm">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="text-sm font-extrabold tracking-tight text-[#0F2744]">
                  {t(language, "brand")}
                </div>
                <div className="hidden text-[11px] font-medium text-slate-500 sm:block">
                  One Citizen. Every Service.
                </div>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-3">
            {/* Language Switcher */}
            <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs">
              <Globe className="h-3.5 w-3.5 text-teal-600" />
              <select
                aria-label="Language"
                value={language}
                onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
                className="bg-transparent font-medium text-slate-700 focus:outline-none"
              >
                <option value="en">English</option>
                <option value="kn">ಕನ್ನಡ</option>
                <option value="hi">हिन्दी</option>
              </select>
            </div>

            {user ? (
              <div className="flex items-center gap-2">
                <Link
                  to="/profile"
                  className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 sm:flex"
                >
                  <User className="h-3.5 w-3.5 text-blue-600" />
                  {user.name}
                </Link>
                <Button variant="outline" size="sm" onClick={handleLogout}>
                  <LogOut className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">{t(language, "signOut")}</span>
                </Button>
              </div>
            ) : (
              <Link to="/auth">
                <Button size="sm">{t(language, "signIn")}</Button>
              </Link>
            )}
          </div>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6">
        {/* Desktop Sidebar */}
        <aside className="hidden w-60 shrink-0 lg:block">
          <nav className="sticky top-20 space-y-1 rounded-2xl border border-slate-200/80 bg-white p-3 shadow-sm">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-[#0F2744] text-white shadow-sm"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 bg-slate-900/40 lg:hidden" onClick={() => setMobileOpen(false)}>
            <nav
              className="h-full w-72 bg-white p-4 shadow-xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                <span className="font-bold text-[#0F2744]">{t(language, "brand")}</span>
                <button type="button" onClick={() => setMobileOpen(false)}>
                  <X className="h-5 w-5 text-slate-500" />
                </button>
              </div>
              <div className="space-y-1">
                {navItems.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                        isActive ? "bg-[#0F2744] text-white" : "text-slate-700 hover:bg-slate-100"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{label}</span>
                  </NavLink>
                ))}
              </div>
            </nav>
          </div>
        )}

        {/* Main Content */}
        <main className="min-w-0 flex-1 space-y-6">
          {children}
          <footer className="rounded-xl border border-slate-200/80 bg-white px-4 py-3 text-xs text-slate-500">
            {t(language, "disclaimerBanner")}
          </footer>
        </main>
      </div>
    </div>
  );
};
