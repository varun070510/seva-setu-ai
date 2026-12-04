import React, { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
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
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { t, tr } from "../../i18n/translations";
import { NotificationCenterData, SupportedLanguage } from "../../types";
import { Button } from "../ui/primitives";

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, language, setLanguage, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [notifPreview, setNotifPreview] = useState<NotificationCenterData | null>(null);

  useEffect(() => {
    if (!user) {
      setNotifPreview(null);
      return;
    }
    api
      .get<NotificationCenterData>("/api/notifications")
      .then((res) => setNotifPreview(res.data))
      .catch(() => {});
  }, [user]);

  const navItems = [
    { to: "/dashboard", label: t(language, "navDashboard"), icon: LayoutDashboard },
    { to: "/assistant", label: t(language, "navAssistant"), icon: Bot },
    { to: "/schemes", label: t(language, "navSchemes"), icon: Compass },
    { to: "/portals", label: t(language, "navPortals"), icon: Landmark },
    { to: "/eligibility", label: t(language, "navEligibility"), icon: CheckCircle2 },
    { to: "/documents", label: t(language, "navDocuments"), icon: FileSearch },
    { to: "/tracker", label: t(language, "navTracker"), icon: ClipboardList },
    { to: "/inspector", label: t(language, "navInspector"), icon: Activity },
    { to: "/notifications/settings", label: t(language, "navNotifications"), icon: Bell },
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
                  {t(language, "taglineShort") || tr(language, "One Citizen. Every Service.", "ಒಬ್ಬ ನಾಗರಿಕ. ಪ್ರತಿಯೊಂದು ಸೇವೆ.", "एक नागरिक। हर सेवा।")}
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
              <div className="relative flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setBellOpen(!bellOpen)}
                  aria-label={tr(language, "Notifications", "ಅಧಿಸೂಚನೆಗಳು", "सूचनाएँ")}
                  className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                >
                  <Bell className="h-4 w-4 text-[#0F2744]" />
                  {notifPreview && notifPreview.unread_count > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-teal-600 px-1 text-[10px] font-bold text-white">
                      {notifPreview.unread_count > 9 ? "9+" : notifPreview.unread_count}
                    </span>
                  )}
                </button>
                {bellOpen && (
                  <div className="absolute right-0 top-11 z-50 w-80 rounded-2xl border border-slate-200 bg-white p-3 shadow-xl">
                    <div className="mb-2 flex items-center justify-between border-b border-slate-100 pb-2">
                      <span className="text-xs font-bold text-[#0F2744]">
                        {tr(language, "Notifications & Reminders", "ಅಧಿಸೂಚನೆಗಳು ಮತ್ತು ಜ್ಞಾಪನೆಗಳು", "सूचनाएँ व अनुस्मारक")}
                      </span>
                      <Link
                        to="/notifications/settings"
                        onClick={() => setBellOpen(false)}
                        className="text-[11px] font-semibold text-teal-700 hover:underline"
                      >
                        {tr(language, "Settings", "ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "सेटिंग्स")}
                      </Link>
                    </div>
                    <div className="max-h-64 space-y-2 overflow-y-auto text-xs">
                      {!notifPreview || notifPreview.recent_notifications.length === 0 ? (
                        <p className="py-4 text-center text-slate-500">
                          {tr(language, "No notifications yet.", "ಇನ್ನೂ ಯಾವುದೇ ಅಧಿಸೂಚನೆಗಳಿಲ್ಲ.", "अभी कोई सूचना नहीं है।")}
                        </p>
                      ) : (
                        notifPreview.recent_notifications.slice(0, 4).map((n) => (
                          <div
                            key={n.id}
                            className={`rounded-lg border p-2 ${
                              n.is_read ? "border-slate-100 bg-slate-50/70" : "border-teal-200 bg-teal-50/50"
                            }`}
                          >
                            <div className="font-semibold text-[#0F2744] line-clamp-1">{n.subject}</div>
                            <div className="text-[11px] text-slate-500 line-clamp-1">{n.delivery_status}</div>
                          </div>
                        ))
                      )}
                    </div>
                    <div className="mt-2 border-t border-slate-100 pt-2 text-center">
                      <Link
                        to="/dashboard#notifications"
                        onClick={() => setBellOpen(false)}
                        className="text-xs font-semibold text-blue-700 hover:underline"
                      >
                        {tr(language, "Open Notification Center", "ಅಧಿಸೂಚನೆ ಕೇಂದ್ರ ತೆರೆಯಿರಿ", "सूचना केंद्र खोलें")} →
                      </Link>
                    </div>
                  </div>
                )}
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
