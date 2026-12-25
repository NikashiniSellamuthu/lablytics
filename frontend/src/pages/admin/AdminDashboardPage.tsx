import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch } from "../../lib/api";
import { AdminDashboardStats } from "../../types/api";

export const AdminDashboardPage: React.FC = () => {
  const [stats, setStats] = useState<AdminDashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<AdminDashboardStats>("/admin/stats")
      .then(setStats)
      .finally(() => setLoading(false));
  }, []);

  if (loading || !stats) return <LoadingSpinner label="Loading admin metrics..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Admin Dashboard</h1>
        <p className="mt-1 text-sm text-slate-600">
          Aggregated system metrics only. No user report content is shown here.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Total Users", value: stats.total_users },
          { label: "Uploads Today", value: stats.uploads_today },
          { label: "OCR Success Rate", value: `${stats.ocr_success_rate}%` },
          { label: "NEEDS_REVIEW Rate", value: `${stats.needs_review_rate}%` },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm font-medium text-slate-600">{card.label}</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{card.value}</p>
          </div>
        ))}
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-lg font-bold text-slate-900">Uploads per Day (Last 14 Days)</h2>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats.uploads_by_day}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" name="Uploads" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-2 text-lg font-bold text-slate-900">Failed Upload Reasons (Aggregated)</h2>
        {Object.keys(stats.failed_upload_reasons).length === 0 ? (
          <p className="text-sm text-slate-600">No failed uploads recorded.</p>
        ) : (
          <ul className="space-y-1 text-sm text-slate-800">
            {Object.entries(stats.failed_upload_reasons).map(([code, cnt]) => (
              <li key={code} className="flex justify-between border-b border-slate-100 py-1.5">
                <span className="font-mono text-xs">{code}</span>
                <span className="font-bold">{cnt}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
};
