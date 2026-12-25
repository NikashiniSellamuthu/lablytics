import React, { useEffect, useState } from "react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch } from "../../lib/api";

interface SettingItem {
  key: string;
  value: unknown;
  description?: string;
}

export const AdminSettingsPage: React.FC = () => {
  const [items, setItems] = useState<SettingItem[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: SettingItem[] }>("/admin/settings")
      .then((res) => {
        setItems(res.items);
        const initial: Record<string, string> = {};
        for (const it of res.items) {
          initial[it.key] = JSON.stringify(it.value);
        }
        setDrafts(initial);
      })
      .finally(() => setLoading(false));
  }, []);

  const saveSetting = async (key: string) => {
    setMsg(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(drafts[key]);
    } catch {
      parsed = drafts[key];
    }
    await apiFetch(`/admin/settings/${key}`, {
      method: "PUT",
      body: JSON.stringify({ value: parsed }),
    });
    setMsg(`Saved setting "${key}".`);
  };

  if (loading) return <LoadingSpinner label="Loading system settings..." />;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="text-3xl font-bold text-slate-900">System Settings</h1>
      {msg && (
        <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
          {msg}
        </div>
      )}
      <div className="space-y-4">
        {items.map((s) => (
          <div key={s.key} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <label htmlFor={`setting-${s.key}`} className="block font-mono text-sm font-bold text-slate-900">
              {s.key}
            </label>
            {s.description && <p className="mt-0.5 text-xs text-slate-600">{s.description}</p>}
            <div className="mt-2 flex gap-2">
              <input
                id={`setting-${s.key}`}
                type="text"
                value={drafts[s.key] ?? ""}
                onChange={(e) => setDrafts((prev) => ({ ...prev, [s.key]: e.target.value }))}
                className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 font-mono text-sm"
              />
              <button
                type="button"
                onClick={() => saveSetting(s.key)}
                className="rounded-lg bg-indigo-700 px-4 py-1.5 text-sm font-semibold text-white hover:bg-indigo-800"
              >
                Save
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
