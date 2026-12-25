import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Download, Edit3, Trash2 } from "lucide-react";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { StatusBadge } from "../components/StatusBadge";
import { apiFetch, apiFetchBlob } from "../lib/api";
import { ReportDetailResponse } from "../types/api";

export const ReportDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [report, setReport] = useState<ReportDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    apiFetch<ReportDetailResponse>(`/reports/${id}`)
      .then(setReport)
      .catch((err) => setError(err.message || "Could not load report."))
      .finally(() => setLoading(false));
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!id) return;
    const blob = await apiFetchBlob(`/reports/${id}/export/pdf`);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `lablytics_report_${id.slice(0, 8)}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async () => {
    if (!id || !window.confirm("Delete this report and all extracted values permanently?")) return;
    await apiFetch(`/reports/${id}`, { method: "DELETE" });
    navigate("/reports");
  };

  if (loading) return <LoadingSpinner label="Loading report..." />;
  if (!report) {
    return (
      <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-4 text-rose-900">
        {error || "Report not found."}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">
            {report.upload.report_type_detected || "Lab"} Report
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            File: {report.upload.original_filename} &bull; Report Date:{" "}
            {report.upload.report_date || "Not specified"} &bull;{" "}
            <StatusBadge status={report.upload.status} />
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to={`/reports/${report.upload.id}/verify`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100"
          >
            <Edit3 className="h-4 w-4" aria-hidden="true" />
            Edit / Re-verify
          </Link>
          <button
            type="button"
            onClick={handleDownloadPdf}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3.5 py-2 text-sm font-semibold text-white hover:bg-teal-800"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Export PDF
          </button>
          <button
            type="button"
            onClick={handleDelete}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-3.5 py-2 text-sm font-semibold text-rose-800 hover:bg-rose-100"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
            Delete
          </button>
        </div>
      </div>

      {report.unrecognized_warning && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
          {report.unrecognized_warning}
        </div>
      )}

      <section className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
              <th className="px-4 py-3 font-semibold">Test</th>
              <th className="px-4 py-3 font-semibold">Printed Value</th>
              <th className="px-4 py-3 font-semibold">Unit</th>
              <th className="px-4 py-3 font-semibold">Printed Reference Range</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold">Note</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {report.results.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-3 font-medium text-slate-900">
                  {r.raw_test_name}
                  {r.canonical_name && (
                    <Link
                      to={`/trends?test=${encodeURIComponent(r.canonical_name)}`}
                      className="ml-2 text-xs font-semibold text-teal-800 underline"
                    >
                      Trend
                    </Link>
                  )}
                </td>
                <td className="px-4 py-3 font-semibold text-slate-900">
                  {r.value_text ?? "—"}
                </td>
                <td className="px-4 py-3 text-slate-700">{r.unit ?? "—"}</td>
                <td className="px-4 py-3 text-slate-700">
                  {r.reference_text || "Reference range not provided on this report"}
                </td>
                <td className="px-4 py-3">
                  <StatusBadge status={r.range_status} />
                </td>
                <td className="px-4 py-3 text-xs text-slate-600">{r.range_message}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
};
