import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, Plus, Trash2 } from "lucide-react";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { StatusBadge } from "../components/StatusBadge";
import { apiFetch, apiFetchBlob } from "../lib/api";
import { REPORT_TYPE_OPTIONS } from "../lib/constants";
import { ExtractionDetailResponse, ExtractionRowDTO } from "../types/api";

export const VerifyExtractionPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [data, setData] = useState<ExtractionDetailResponse | null>(null);
  const [rows, setRows] = useState<ExtractionRowDTO[]>([]);
  const [reportDate, setReportDate] = useState("");
  const [reportType, setReportType] = useState("GENERIC");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    apiFetch<ExtractionDetailResponse>(`/reports/${id}/extraction`)
      .then((res) => {
        setData(res);
        setRows(res.rows);
        setReportDate(res.report_date || "");
        setReportType(res.report_type_detected || "GENERIC");
      })
      .catch((err) => setError(err.message || "Could not load extraction."))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    if (!id) return;
    let objectUrl: string | null = null;
    apiFetchBlob(`/reports/${id}/file?page=${page}`)
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setPreviewUrl(objectUrl);
      })
      .catch(() => setPreviewUrl(null));
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [id, page]);

  const updateRow = (idx: number, field: keyof ExtractionRowDTO, value: string) => {
    setRows((prev) =>
      prev.map((row, i) => {
        if (i !== idx) return row;
        if (field === "reference_low" || field === "reference_high" || field === "value_numeric") {
          const parsed = value.trim() === "" ? null : Number(value);
          return { ...row, [field]: Number.isNaN(parsed) ? null : parsed };
        }
        return { ...row, [field]: value };
      })
    );
  };

  const addRow = () => {
    setRows((prev) => [
      ...prev,
      {
        raw_test_name: "",
        canonical_name: null,
        value_text: "",
        unit: "",
        reference_low: null,
        reference_high: null,
        reference_text: "",
        source_page: page,
        confidence: 1.0,
        status: "NEEDS_REVIEW",
        is_verified: false,
      },
    ]);
  };

  const removeRow = (idx: number) => {
    setRows((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleConfirm = async () => {
    if (!id) return;
    const nonEmptyRows = rows.filter((r) => r.raw_test_name.trim().length > 0);
    if (nonEmptyRows.length === 0) {
      setError("Please add at least one test row before confirming.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await apiFetch(`/reports/${id}/extraction/verify`, {
        method: "PUT",
        body: JSON.stringify({
          report_date: reportDate || null,
          report_type_detected: reportType,
          rows: nonEmptyRows,
        }),
      });
      navigate(`/reports/${id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save verified values.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Preparing side-by-side verification..." />;
  if (!data) {
    return (
      <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-4 text-rose-900">
        {error || "Extraction not found."}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
            Verify Extracted Values
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Compare the original report on the left with the table on the right. Edit any
            mistakes, add missing rows, and click <strong>Confirm &amp; Save</strong>.
          </p>
        </div>
        <button
          type="button"
          onClick={handleConfirm}
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
        >
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          {saving ? "Saving..." : "Confirm & Save Verified Values"}
        </button>
      </div>

      {data.unrecognized_report && (
        <div
          role="note"
          className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950"
        >
          <strong>Report type not recognized.</strong> Please select a report family below
          and verify or enter test rows manually.
        </div>
      )}

      {data.quality_metrics?.warnings && data.quality_metrics.warnings.length > 0 && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950">
          <strong className="font-semibold">Image quality notes:</strong>{" "}
          {data.quality_metrics.warnings.join(" ")}
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-sm text-rose-900">
          {error}
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Original document preview */}
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">
              Original Report (Page {page} of {data.page_count})
            </h2>
            {data.page_count > 1 && (
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-slate-300 px-2 py-1 text-xs font-medium disabled:opacity-40"
                >
                  Prev
                </button>
                <button
                  type="button"
                  disabled={page >= data.page_count}
                  onClick={() => setPage((p) => Math.min(data.page_count, p + 1))}
                  className="rounded border border-slate-300 px-2 py-1 text-xs font-medium disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            )}
          </div>
          <div className="overflow-auto rounded-lg border border-slate-200 bg-slate-100">
            {previewUrl ? (
              <img
                src={previewUrl}
                alt={`Uploaded lab report page ${page}`}
                className="mx-auto max-h-[640px] w-auto object-contain"
              />
            ) : (
              <div className="flex h-80 items-center justify-center text-sm text-slate-600">
                Preview unavailable for this file.
              </div>
            )}
          </div>
        </section>

        {/* Right: Editable verification table */}
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-7">
          <div className="mb-4 grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="verifyDate" className="block text-xs font-semibold text-slate-700">
                Report Date
              </label>
              <input
                id="verifyDate"
                type="date"
                value={reportDate}
                onChange={(e) => setReportDate(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="verifyType" className="block text-xs font-semibold text-slate-700">
                Report Type
              </label>
              <select
                id="verifyType"
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
              >
                {REPORT_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs sm:text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-slate-600">
                  <th className="py-2 pr-2 font-semibold">Test Name</th>
                  <th className="py-2 pr-2 font-semibold">Value</th>
                  <th className="py-2 pr-2 font-semibold">Unit</th>
                  <th className="py-2 pr-2 font-semibold">Printed Ref Low</th>
                  <th className="py-2 pr-2 font-semibold">Printed Ref High</th>
                  <th className="py-2 pr-2 font-semibold">Conf.</th>
                  <th className="py-2 pr-2 font-semibold">Status</th>
                  <th className="py-2 font-semibold">
                    <span className="sr-only">Remove</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((row, idx) => (
                  <tr key={row.id || `new-${idx}`}>
                    <td className="py-2 pr-2">
                      <input
                        aria-label={`Test name row ${idx + 1}`}
                        type="text"
                        value={row.raw_test_name}
                        onChange={(e) => updateRow(idx, "raw_test_name", e.target.value)}
                        className="w-36 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </td>
                    <td className="py-2 pr-2">
                      <input
                        aria-label={`Value row ${idx + 1}`}
                        type="text"
                        value={row.value_text ?? ""}
                        onChange={(e) => updateRow(idx, "value_text", e.target.value)}
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </td>
                    <td className="py-2 pr-2">
                      <input
                        aria-label={`Unit row ${idx + 1}`}
                        type="text"
                        value={row.unit ?? ""}
                        onChange={(e) => updateRow(idx, "unit", e.target.value)}
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </td>
                    <td className="py-2 pr-2">
                      <input
                        aria-label={`Reference low row ${idx + 1}`}
                        type="number"
                        step="any"
                        value={row.reference_low ?? ""}
                        onChange={(e) => updateRow(idx, "reference_low", e.target.value)}
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </td>
                    <td className="py-2 pr-2">
                      <input
                        aria-label={`Reference high row ${idx + 1}`}
                        type="number"
                        step="any"
                        value={row.reference_high ?? ""}
                        onChange={(e) => updateRow(idx, "reference_high", e.target.value)}
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </td>
                    <td className="py-2 pr-2 text-slate-700">
                      {Math.round((row.confidence || 0) * 100)}%
                    </td>
                    <td className="py-2 pr-2">
                      <StatusBadge status={row.status} />
                    </td>
                    <td className="py-2">
                      <button
                        type="button"
                        onClick={() => removeRow(idx)}
                        aria-label={`Delete row ${idx + 1}`}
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

          <button
            type="button"
            onClick={addRow}
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-100"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Add Row
          </button>
        </section>
      </div>
    </div>
  );
};
