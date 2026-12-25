import React, { useCallback, useEffect, useState } from "react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch } from "../../lib/api";

interface ParserInfo {
  id: string;
  code: string;
  display_name: string;
  parser_version: string;
  tests: {
    id: string;
    canonical_name: string;
    display_name: string;
    default_unit?: string;
    synonyms: { id: string; synonym: string; source: string }[];
  }[];
}

export const AdminParsersPage: React.FC = () => {
  const [parsers, setParsers] = useState<ParserInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [newSynonym, setNewSynonym] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    apiFetch<{ parsers: ParserInfo[] }>("/admin/parsers")
      .then((res) => setParsers(res.parsers))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const addSynonym = async (testId: string) => {
    const val = (newSynonym[testId] || "").trim();
    if (!val) return;
    await apiFetch(`/admin/parsers/tests/${testId}/synonyms`, {
      method: "POST",
      body: JSON.stringify({ synonym: val }),
    });
    setNewSynonym((prev) => ({ ...prev, [testId]: "" }));
    setMsg(`Added synonym "${val}".`);
    load();
  };

  if (loading) return <LoadingSpinner label="Loading parsers & synonym dictionaries..." />;

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-slate-900">Parser &amp; Synonym Manager</h1>
      {msg && (
        <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
          {msg}
        </div>
      )}
      {parsers.map((p) => (
        <section key={p.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xl font-bold text-slate-900">
              {p.display_name} ({p.code})
            </h2>
            <span className="rounded-full bg-indigo-100 px-3 py-1 text-xs font-semibold text-indigo-900">
              Parser v{p.parser_version}
            </span>
          </div>
          <div className="space-y-3">
            {p.tests.map((t) => (
              <div
                key={t.id}
                className="flex flex-wrap items-start justify-between gap-3 border-t border-slate-100 pt-3"
              >
                <div>
                  <p className="font-semibold text-slate-900">
                    {t.display_name}{" "}
                    <span className="font-mono text-xs text-slate-500">({t.canonical_name})</span>
                  </p>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {t.synonyms.map((s) => (
                      <span
                        key={s.id}
                        className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-800"
                      >
                        {s.synonym}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Add synonym..."
                    value={newSynonym[t.id] || ""}
                    onChange={(e) =>
                      setNewSynonym((prev) => ({ ...prev, [t.id]: e.target.value }))
                    }
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => addSynonym(t.id)}
                    className="rounded bg-indigo-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-800"
                  >
                    Add
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
};
