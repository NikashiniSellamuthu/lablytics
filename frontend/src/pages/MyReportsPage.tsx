import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { StatusBadge } from "../components/StatusBadge";
import { apiFetch } from "../lib/api";
import { REPORT_TYPE_OPTIONS } from "../lib/constants";
import { UploadSummary } from "../types/api";

export const MyReportsPage: React.FC = () => {
  const [reports, setReports] = useState<UploadSummary[]>([]);
  const [search, setSearch] = useState("");
  const [reportType, setReportType] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [loading, setLoading] = useState(true);

  const loadReports = useCallback(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (reportType) params.set("report_type", reportType);
    if (dateFrom) params.set("date_from", dateFrom);
    apiFetch<{ items: UploadSummary[] }>(`/reports?${params.toString()}`)
      .then((res) => setReports(res.items))
      .finally(() => setLoading(false));
  }, [search, reportType, dateFrom]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleDelete = async (id: string) => {
    if (!window.confirm("Permanently delete this report and its encrypted file?")) return;
    await apiFetch(`/reports/${id}`, { method: "DELETE" });
    loadReports();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-3xl font-bold text-slate-900">My Reports</h1>
        <Link
          to="/upload"
          className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
        >
          Upload Report
        </Link>
      </div>

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <input
          type="search"
          aria-label="Search reports"
          placeholder="Search filename, type, lab..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          aria-label="Filter by report type"
          value={reportType}
          onChange={(e) => setReportType(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All report types</option>
          {REPORT_TYPE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
        <input
          type="date"
          aria-label="Filter from date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
      </div>

      {loading ? (
        <LoadingSpinner label="Loading reports..." />
      ) : reports.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-slate-600">
          No reports match your filters.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                <th className="px-4 py-3 font-semibold">Filename</th>
                <th className="px-4 py-3 font-semibold">Type</th>
                <th className="px-4 py-3 font-semibold">Report Date</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reports.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">{r.original_filename}</td>
                  <td className="px-4 py-3 text-slate-700">{r.report_type_detected || "—"}</td>
                  <td className="px-4 py-3 text-slate-700">
                    {r.report_date || new Date(r.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={r.status} />
                  </td>
                  <td className="flex items-center gap-3 px-4 py-3">
                    <Link
                      to={
                        r.status === "NEEDS_VERIFICATION"
                          ? `/reports/${r.id}/verify`
                          : `/reports/${r.id}`
                      }
                      className="font-semibold text-teal-800 underline"
                    >
                      {r.status === "NEEDS_VERIFICATION" ? "Verify" : "View"}
                    </Link>
                    <button
                      type="button"
                      onClick={() => handleDelete(r.id)}
                      aria-label={`Delete ${r.original_filename}`}
                      className="rounded p-1 text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
