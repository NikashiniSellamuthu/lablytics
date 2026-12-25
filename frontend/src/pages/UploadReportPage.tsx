import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Lock, UploadCloud } from "lucide-react";
import { ApiError, apiFetch } from "../lib/api";
import { validateReportFileClient } from "../lib/fileValidation";
import { UploadSummary } from "../types/api";

export const UploadReportPage: React.FC = () => {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [reportDate, setReportDate] = useState("");
  const [labName, setLabName] = useState("");
  const [pdfPassword, setPdfPassword] = useState("");
  const [passwordRequired, setPasswordRequired] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);

  const handleSelectFile = (file: File | null) => {
    setError(null);
    setPasswordRequired(false);
    setPdfPassword("");
    if (!file) {
      setSelectedFile(null);
      return;
    }
    const validation = validateReportFileClient(file);
    if (!validation.ok) {
      setSelectedFile(null);
      setError(validation.error || "Invalid file.");
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const f = e.dataTransfer.files?.[0] || null;
    handleSelectFile(f);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please choose a PDF, PNG, or JPG/JPEG lab report first.");
      return;
    }
    setError(null);
    setUploading(true);
    setProgress(25);

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("run_sync", "true");
    if (reportDate) formData.append("report_date", reportDate);
    if (labName.trim()) formData.append("lab_name", labName.trim());
    if (pdfPassword) formData.append("pdf_password", pdfPassword);

    try {
      setProgress(60);
      const res = await apiFetch<{ upload: UploadSummary }>("/reports", {
        method: "POST",
        body: formData,
      });
      setProgress(100);
      // Clear password from component state immediately after single upload
      setPdfPassword("");
      navigate(`/reports/${res.upload.id}/verify`);
    } catch (err) {
      setProgress(0);
      if (err instanceof ApiError && err.code === "PASSWORD_REQUIRED") {
        setPasswordRequired(true);
        setError(err.message);
      } else {
        setError(err instanceof ApiError ? err.message : "Upload failed. Please try again.");
      }
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Upload a Lab Report</h1>
        <p className="mt-1 text-base text-slate-600">
          Accepted formats only: <strong>PDF, PNG, JPG/JPEG</strong> (maximum 10 MB, up to 10 pages).
          Files are checked for format integrity and encrypted immediately.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={`rounded-xl border-2 border-dashed p-8 text-center transition ${
            dragActive
              ? "border-teal-600 bg-teal-50"
              : "border-slate-300 bg-slate-50 hover:border-teal-500"
          }`}
        >
          <UploadCloud className="mx-auto h-10 w-10 text-teal-700" aria-hidden="true" />
          <p className="mt-3 text-base font-semibold text-slate-900">
            Drag and drop your lab report here
          </p>
          <p className="mt-1 text-sm text-slate-600">or choose a file from your device</p>
          <label className="mt-4 inline-block cursor-pointer rounded-lg bg-white px-4 py-2 text-sm font-semibold text-teal-800 shadow-sm ring-1 ring-teal-700 hover:bg-teal-50">
            Browse File
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
              onChange={(e) => handleSelectFile(e.target.files?.[0] || null)}
              className="sr-only"
            />
          </label>
          {selectedFile && (
            <p className="mt-3 text-sm font-medium text-emerald-800">
              Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
            </p>
          )}
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="reportDate" className="block text-sm font-semibold text-slate-800">
              Report date (optional)
            </label>
            <input
              id="reportDate"
              type="date"
              value={reportDate}
              onChange={(e) => setReportDate(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
            />
          </div>
          <div>
            <label htmlFor="labName" className="block text-sm font-semibold text-slate-800">
              Lab name (optional)
            </label>
            <input
              id="labName"
              type="text"
              placeholder="e.g., City Diagnostics"
              value={labName}
              onChange={(e) => setLabName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
            />
          </div>
        </div>

        {passwordRequired && (
          <div className="rounded-lg border border-amber-300 bg-amber-50 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-amber-950">
              <Lock className="h-4 w-4" aria-hidden="true" />
              Password-Protected PDF Detected
            </div>
            <p className="mt-1 text-sm text-amber-900">
              Enter the password to unlock this PDF for this single upload. LABLYTICS never
              stores your PDF password.
            </p>
            <input
              type="password"
              aria-label="PDF password"
              value={pdfPassword}
              onChange={(e) => setPdfPassword(e.target.value)}
              placeholder="Enter PDF password"
              className="mt-2 w-full rounded-lg border border-amber-400 bg-white px-3 py-2 text-base"
            />
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-rose-300 bg-rose-50 px-4 py-3 text-sm text-rose-900"
          >
            {error}
          </div>
        )}

        {uploading && (
          <div aria-live="polite" className="space-y-1">
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full bg-teal-700 transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="text-sm text-slate-600">
              Encrypting and reading report values...
            </p>
          </div>
        )}

        <button
          type="submit"
          disabled={uploading || !selectedFile}
          className="w-full rounded-lg bg-teal-700 px-4 py-3 text-base font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
        >
          {uploading ? "Uploading & extracting..." : "Upload & Extract Values"}
        </button>
      </form>
    </div>
  );
};
