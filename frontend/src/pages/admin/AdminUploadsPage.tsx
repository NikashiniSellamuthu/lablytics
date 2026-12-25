import React, { useEffect, useState } from "react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { StatusBadge } from "../../components/StatusBadge";
import { apiFetch } from "../../lib/api";

interface UploadMeta {
  id: string;
  user_id: string;
  file_extension: string;
  mime_type: string;
  file_size_bytes: number;
  page_count: number;
  status: string;
  error_code?: string | null;
  report_type_detected?: string | null;
  created_at: string;
}

export const AdminUploadsPage: React.FC = () => {
  const [items, setItems] = useState<UploadMeta[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<{ items: UploadMeta[] }>("/admin/uploads")
      .then((res) => setItems(res.items))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading upload queue metadata..." />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Upload Queue &amp; Failures</h1>
        <p className="mt-1 text-sm text-slate-600">
          Metadata only (type, size, pages, status, error code). Patient report content is
          hidden by default.
        </p>
      </div>
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
              <th className="px-4 py-3 font-semibold">Upload ID</th>
              <th className="px-4 py-3 font-semibold">Format</th>
              <th className="px-4 py-3 font-semibold">Size</th>
              <th className="px-4 py-3 font-semibold">Pages</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold">Error Code</th>
              <th className="px-4 py-3 font-semibold">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {items.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3 font-mono text-xs text-slate-700">{u.id.slice(0, 8)}...</td>
                <td className="px-4 py-3 uppercase text-slate-800">{u.file_extension}</td>
                <td className="px-4 py-3 text-slate-700">{(u.file_size_bytes / 1024).toFixed(1)} KB</td>
                <td className="px-4 py-3 text-slate-700">{u.page_count}</td>
                <td className="px-4 py-3">
                  <StatusBadge status={u.status} />
                </td>
                <td className="px-4 py-3 font-mono text-xs text-rose-700">{u.error_code || "—"}</td>
                <td className="px-4 py-3 text-slate-600">
                  {new Date(u.created_at).toLocaleString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
