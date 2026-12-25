import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Upload,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../i18n";
import { isDemoMode } from "../lib/demoMode";
import { DisclaimerBanner } from "./DisclaimerBanner";

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { t, locale, setLocale } = useI18n();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navItems = [
    { to: "/dashboard", label: t("nav.dashboard"), icon: LayoutDashboard },
    { to: "/upload", label: t("nav.upload"), icon: Upload },
    { to: "/reports", label: t("nav.myReports"), icon: FileText },
    { to: "/trends", label: t("nav.trends"), icon: Activity },
    { to: "/settings", label: t("nav.settings"), icon: Settings },
  ];

  const adminItems = [
    { to: "/admin", label: "Overview" },
    { to: "/admin/users", label: "Users" },
    { to: "/admin/uploads", label: "Uploads Queue" },
    { to: "/admin/parsers", label: "Parsers & Synonyms" },
    { to: "/admin/models", label: "ML Models" },
    { to: "/admin/audit-logs", label: "Audit Logs" },
    { to: "/admin/settings", label: "System Settings" },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <a
        href="#main-content"
        className="sr-only sr-only-focusable bg-teal-800 px-4 py-2 text-white"
      >
        Skip to main content
      </a>

      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <Link to="/dashboard" className="flex items-center gap-2 text-xl font-bold text-teal-800">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-700 text-white">
              L
            </span>
            <span>{t("appName")}</span>
          </Link>

          <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? "bg-teal-50 text-teal-900"
                      : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                {label}
              </NavLink>
            ))}
            {user?.role === "ADMIN" && (
              <NavLink
                to="/admin"
                className={({ isActive }) =>
                  `flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold transition ${
                    isActive
                      ? "bg-indigo-100 text-indigo-900"
                      : "text-indigo-700 hover:bg-indigo-50"
                  }`
                }
              >
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                {t("nav.admin")}
              </NavLink>
            )}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            <select
              aria-label="Language"
              value={locale}
              onChange={(e) => setLocale(e.target.value as "en" | "ta")}
              className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm text-slate-800"
            >
              <option value="en">English</option>
              <option value="ta">தமிழ் (Tamil)</option>
            </select>
            <button
              onClick={handleLogout}
              className="flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-100"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              {t("nav.logout")}
            </button>
          </div>

          <button
            type="button"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((o) => !o)}
            className="rounded-md p-2 text-slate-700 hover:bg-slate-100 md:hidden"
          >
            {menuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>

        {user?.role === "ADMIN" && (
          <div className="border-t border-indigo-100 bg-indigo-50/70">
            <nav
              aria-label="Admin navigation"
              className="mx-auto flex max-w-7xl flex-wrap gap-2 px-4 py-2 text-sm sm:px-6"
            >
              {adminItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/admin"}
                  className={({ isActive }) =>
                    `rounded-md px-2.5 py-1 font-medium ${
                      isActive
                        ? "bg-indigo-700 text-white"
                        : "text-indigo-900 hover:bg-indigo-100"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
        )}

        {menuOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
            <div className="flex flex-col gap-1">
              {navItems.map(({ to, label }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMenuOpen(false)}
                  className="rounded-md px-3 py-2 text-base font-medium text-slate-800 hover:bg-slate-100"
                >
                  {label}
                </NavLink>
              ))}
              {user?.role === "ADMIN" && (
                <NavLink
                  to="/admin"
                  onClick={() => setMenuOpen(false)}
                  className="rounded-md px-3 py-2 text-base font-semibold text-indigo-800 hover:bg-indigo-50"
                >
                  {t("nav.admin")}
                </NavLink>
              )}
              <button
                onClick={handleLogout}
                className="mt-2 rounded-md border border-slate-300 px-3 py-2 text-left text-base font-medium text-slate-800"
              >
                {t("nav.logout")}
              </button>
            </div>
          </div>
        )}
      </header>

      <main id="main-content" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        {isDemoMode() && (
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs text-sky-950">
            <span>
              <strong>Static Demo Mode:</strong> Running in your browser with 100% synthetic
              sample data (no server or real OCR).
            </span>
            <button
              type="button"
              onClick={() => {
                localStorage.removeItem("lablytics_static_demo_store_v1");
                window.location.reload();
              }}
              className="font-semibold underline hover:text-sky-800"
            >
              Reset demo data
            </button>
          </div>
        )}
        <div className="mb-5">
          <DisclaimerBanner compact />
        </div>
        {children}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-sm text-slate-600">
        LABLYTICS — Non-diagnostic lab report tracking platform.
      </footer>
    </div>
  );
};
