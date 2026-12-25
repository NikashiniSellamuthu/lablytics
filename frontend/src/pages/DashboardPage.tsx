import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, FileText, Upload } from "lucide-react";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { UploadSummary } from "../types/api";

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [reports, setReports] = useState<UploadSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: UploadSummary[] }>("/reports")
      .then((res) => setReports(res.items))
      .catch((err) => setError(err.message || "Could not load your reports."))
      .finally(() => setLoading(false));
  }, []);

  const verifiedCount = reports.filter((r) => r.status === "VERIFIED").length;
  const pendingVerification = reports.filter((r) => r.status === "NEEDS_VERIFICATION").length;
  const lastUpload = reports[0]?.created_at
    ? new Date(reports[0].created_at).toLocaleDateString()
    : "None yet";

  if (loading) return <LoadingSpinner label="Loading your dashboard..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">
            Welcome, {user?.full_name || "there"}
          </h1>
          <p className="mt-1 text-base text-slate-600">
            Review your uploaded lab reports and track printed values over time.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-800"
          >
            <Upload className="h-4 w-4" aria-hidden="true" />
            Upload Report
          </Link>
          <Link
            to="/trends"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-100"
          >
            <Activity className="h-4 w-4" aria-hidden="true" />
            View Trends
          </Link>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-rose-900">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Total Reports", value: reports.length },
          { label: "Verified Reports", value: verifiedCount },
          { label: "Awaiting Verification", value: pendingVerification },
          { label: "Last Upload", value: lastUpload },
        ].map((card) => (
          <div
            key={card.label}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <p className="text-sm font-medium text-slate-600">{card.label}</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{card.value}</p>
          </div>
        ))}
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900">Recent Reports</h2>
          <Link to="/reports" className="text-sm font-semibold text-teal-800 underline">
            See all reports
          </Link>
        </div>

        {reports.length === 0 ? (
          <div className="py-10 text-center text-slate-600">
            <FileText className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
            <p className="mt-2 text-base font-medium">No lab reports uploaded yet.</p>
            <Link
              to="/upload"
              className="mt-4 inline-block rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
            >
              Upload your first report
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-slate-600">
                  <th className="py-2.5 pr-4 font-semibold">Report</th>
                  <th className="py-2.5 pr-4 font-semibold">Type</th>
                  <th className="py-2.5 pr-4 font-semibold">Report Date</th>
                  <th className="py-2.5 pr-4 font-semibold">Status</th>
                  <th className="py-2.5 font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.slice(0, 5).map((r) => (
                  <tr key={r.id}>
                    <td className="py-3 pr-4 font-medium text-slate-900">
                      {r.original_filename}
                    </td>
                    <td className="py-3 pr-4 text-slate-700">
                      {r.report_type_detected || "Pending"}
                    </td>
                    <td className="py-3 pr-4 text-slate-700">
                      {r.report_date || new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="py-3">
                      {r.status === "NEEDS_VERIFICATION" ? (
                        <Link
                          to={`/reports/${r.id}/verify`}
                          className="font-semibold text-teal-800 underline"
                        >
                          Verify values
                        </Link>
                      ) : (
                        <Link
                          to={`/reports/${r.id}`}
                          className="font-semibold text-teal-800 underline"
                        >
                          Open report
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
};
