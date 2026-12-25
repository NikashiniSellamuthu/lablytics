import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch, apiFetchBlob } from "../../lib/api";

interface AuditRow {
  id: string;
  actor_user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  reason?: string | null;
  ip_address?: string | null;
  created_at: string;
}

export const AdminAuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditRow[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const qs = actionFilter ? `?action=${encodeURIComponent(actionFilter)}` : "";
    apiFetch<{ items: AuditRow[] }>(`/admin/audit-logs${qs}`)
      .then((res) => setLogs(res.items))
      .finally(() => setLoading(false));
  }, [actionFilter]);

  const handleExport = async () => {
    const blob = await apiFetchBlob("/admin/audit-logs/export");
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "lablytics_audit_logs.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-bold text-slate-900">Audit Logs (Read-Only)</h1>
        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Filter by action..."
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold hover:bg-slate-100"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Export CSV
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading audit logs..." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                <th className="px-4 py-3 font-semibold">Timestamp</th>
                <th className="px-4 py-3 font-semibold">Action</th>
                <th className="px-4 py-3 font-semibold">Resource</th>
                <th className="px-4 py-3 font-semibold">Actor</th>
                <th className="px-4 py-3 font-semibold">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-600">
                    {new Date(l.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs font-semibold text-indigo-800">
                    {l.action}
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">
                    {l.resource_type} {l.resource_id ? `(${l.resource_id.slice(0, 8)}...)` : ""}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-600">
                    {l.actor_user_id ? `${l.actor_user_id.slice(0, 8)}...` : "system"}
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">{l.reason || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
