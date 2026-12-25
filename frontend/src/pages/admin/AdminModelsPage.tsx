import React, { useCallback, useEffect, useState } from "react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch } from "../../lib/api";

interface MLModelRow {
  id: string;
  model_name: string;
  version: string;
  algorithm: string;
  training_data_source: string;
  model_card_path: string;
  created_at: string;
}

export const AdminModelsPage: React.FC = () => {
  const [models, setModels] = useState<MLModelRow[]>([]);
  const [modelCard, setModelCard] = useState("");
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);
  const [retraining, setRetraining] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    apiFetch<{ models: MLModelRow[]; model_card_markdown: string }>("/admin/models")
      .then((res) => {
        setModels(res.models);
        setModelCard(res.model_card_markdown);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleRetrain = async () => {
    if (
      !window.confirm(
        "Retrain the Isolation Forest demonstration model using SYNTHETIC data only?"
      )
    ) {
      return;
    }
    setRetraining(true);
    setMsg(null);
    try {
      const res = await apiFetch<{ message: string }>("/admin/models/retrain", {
        method: "POST",
      });
      setMsg(res.message);
      load();
    } finally {
      setRetraining(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading ML models..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Model Management</h1>
          <p className="mt-1 text-sm text-slate-600">
            Statistical-only IsolationForest models. Demonstration only — requires clinical
            validation before any real use.
          </p>
        </div>
        <button
          type="button"
          onClick={handleRetrain}
          disabled={retraining}
          className="rounded-lg bg-indigo-700 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
        >
          {retraining ? "Retraining..." : "Retrain Synthetic Cohort Model"}
        </button>
      </div>

      {msg && (
        <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
          {msg}
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
              <th className="px-4 py-3 font-semibold">Model Name</th>
              <th className="px-4 py-3 font-semibold">Version</th>
              <th className="px-4 py-3 font-semibold">Algorithm</th>
              <th className="px-4 py-3 font-semibold">Data Source</th>
              <th className="px-4 py-3 font-semibold">Last Trained</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {models.map((m) => (
              <tr key={m.id}>
                <td className="px-4 py-3 font-medium text-slate-900">{m.model_name}</td>
                <td className="px-4 py-3 font-mono text-xs">{m.version}</td>
                <td className="px-4 py-3">{m.algorithm}</td>
                <td className="px-4 py-3 font-semibold text-indigo-800">{m.training_data_source}</td>
                <td className="px-4 py-3 text-slate-600">
                  {new Date(m.created_at).toLocaleString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-2 text-lg font-bold text-slate-900">Model Card</h2>
        <pre className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 font-sans text-sm leading-relaxed text-slate-800">
          {modelCard || "Model card unavailable."}
        </pre>
      </section>
    </div>
  );
};
