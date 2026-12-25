import React, { useCallback, useEffect, useState } from "react";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { apiFetch } from "../../lib/api";

interface AdminUserRow {
  id: string;
  email: string;
  full_name: string;
  role: "USER" | "ADMIN";
  is_active: boolean;
  upload_count: number;
  created_at: string;
}

export const AdminUsersPage: React.FC = () => {
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    const qs = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : "";
    apiFetch<{ items: AdminUserRow[] }>(`/admin/users${qs}`)
      .then((res) => setUsers(res.items))
      .finally(() => setLoading(false));
  }, [search]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleActive = async (u: AdminUserRow) => {
    await apiFetch(`/admin/users/${u.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !u.is_active }),
    });
    setMsg(`Updated account status for ${u.email}.`);
    load();
  };

  const toggleRole = async (u: AdminUserRow) => {
    const nextRole = u.role === "ADMIN" ? "USER" : "ADMIN";
    if (!window.confirm(`Change role for ${u.email} to ${nextRole}?`)) return;
    await apiFetch(`/admin/users/${u.id}`, {
      method: "PATCH",
      body: JSON.stringify({ role: nextRole }),
    });
    setMsg(`Changed role for ${u.email} to ${nextRole}.`);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-bold text-slate-900">User Management</h1>
        <input
          type="search"
          aria-label="Search users"
          placeholder="Search email or name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
      </div>
      {msg && (
        <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
          {msg}
        </div>
      )}
      {loading ? (
        <LoadingSpinner label="Loading users..." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                <th className="px-4 py-3 font-semibold">Email</th>
                <th className="px-4 py-3 font-semibold">Name</th>
                <th className="px-4 py-3 font-semibold">Role</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Uploads</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">{u.email}</td>
                  <td className="px-4 py-3 text-slate-700">{u.full_name}</td>
                  <td className="px-4 py-3 font-semibold text-indigo-800">{u.role}</td>
                  <td className="px-4 py-3">
                    {u.is_active ? (
                      <span className="text-emerald-800 font-semibold">Active</span>
                    ) : (
                      <span className="text-rose-800 font-semibold">Inactive</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{u.upload_count}</td>
                  <td className="flex gap-2 px-4 py-3">
                    <button
                      type="button"
                      onClick={() => toggleActive(u)}
                      className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold hover:bg-slate-100"
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleRole(u)}
                      className="rounded border border-indigo-300 px-2.5 py-1 text-xs font-semibold text-indigo-800 hover:bg-indigo-50"
                    >
                      Set {u.role === "ADMIN" ? "USER" : "ADMIN"}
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
