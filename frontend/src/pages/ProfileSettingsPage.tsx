import React, { useState } from "react";
import { Download } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../i18n";
import { apiFetch, apiFetchBlob } from "../lib/api";

export const ProfileSettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { locale, setLocale } = useI18n();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleLanguageChange = async (lang: "en" | "ta") => {
    setLocale(lang);
    setMessage(null);
    try {
      await apiFetch("/me/preferences", {
        method: "PATCH",
        body: JSON.stringify({ preferred_language: lang }),
      });
      await refreshUser();
      setMessage("Language preference saved.");
    } catch {
      setMessage("Language switched locally.");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await apiFetch("/me/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated successfully.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not change password.");
    }
  };

  const handleExportCsv = async () => {
    const blob = await apiFetchBlob("/me/export/csv");
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "lablytics_my_reports.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-3xl font-bold text-slate-900">Profile &amp; Settings</h1>

      {message && (
        <div role="status" className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
          {message}
        </div>
      )}
      {error && (
        <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-sm text-rose-900">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Account</h2>
        <p className="mt-2 text-sm text-slate-700">
          <strong>Name:</strong> {user?.full_name}
        </p>
        <p className="text-sm text-slate-700">
          <strong>Email:</strong> {user?.email}
        </p>
        <div className="mt-4">
          <label htmlFor="prefLang" className="block text-sm font-semibold text-slate-800">
            Language (i18n ready)
          </label>
          <select
            id="prefLang"
            value={locale}
            onChange={(e) => handleLanguageChange(e.target.value as "en" | "ta")}
            className="mt-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="en">English (default)</option>
            <option value="ta">தமிழ் (Tamil placeholder)</option>
          </select>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Change Password</h2>
        <form onSubmit={handleChangePassword} className="mt-3 space-y-3">
          <input
            type="password"
            placeholder="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="password"
            placeholder="New password (min 8 chars, letter + number)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
          >
            Update Password
          </button>
        </form>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Data Export</h2>
        <p className="mt-1 text-sm text-slate-600">
          Download all your verified results as a CSV file (includes the non-diagnostic disclaimer).
        </p>
        <button
          type="button"
          onClick={handleExportCsv}
          className="mt-3 inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100"
        >
          <Download className="h-4 w-4" aria-hidden="true" />
          Export Verified Results (CSV)
        </button>
      </section>
    </div>
  );
};
