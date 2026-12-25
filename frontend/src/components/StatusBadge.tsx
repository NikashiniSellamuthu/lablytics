import React from "react";

interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  OK: "bg-emerald-100 text-emerald-900 border-emerald-300",
  VERIFIED: "bg-emerald-100 text-emerald-900 border-emerald-300",
  WITHIN_RANGE: "bg-emerald-100 text-emerald-900 border-emerald-300",
  NEEDS_REVIEW: "bg-amber-100 text-amber-950 border-amber-300",
  NEEDS_VERIFICATION: "bg-amber-100 text-amber-950 border-amber-300",
  PASSWORD_REQUIRED: "bg-amber-100 text-amber-950 border-amber-300",
  MISSING: "bg-rose-100 text-rose-900 border-rose-300",
  FAILED: "bg-rose-100 text-rose-900 border-rose-300",
  OUTSIDE_HIGH: "bg-orange-100 text-orange-950 border-orange-300",
  OUTSIDE_LOW: "bg-orange-100 text-orange-950 border-orange-300",
  NO_REFERENCE_RANGE: "bg-slate-100 text-slate-800 border-slate-300",
  NON_NUMERIC: "bg-slate-100 text-slate-800 border-slate-300",
  PROCESSING: "bg-sky-100 text-sky-900 border-sky-300",
  QUEUED: "bg-sky-100 text-sky-900 border-sky-300",
};

const LABEL_MAP: Record<string, string> = {
  OK: "OK",
  VERIFIED: "Verified",
  WITHIN_RANGE: "Within report range",
  OUTSIDE_HIGH: "Above report range",
  OUTSIDE_LOW: "Below report range",
  NO_REFERENCE_RANGE: "No range on report",
  NEEDS_REVIEW: "Needs review",
  NEEDS_VERIFICATION: "Awaiting verification",
  PASSWORD_REQUIRED: "Password needed",
  MISSING: "Missing",
  FAILED: "Failed",
  PROCESSING: "Reading file",
  QUEUED: "Queued",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const classes = STYLE_MAP[status] || "bg-slate-100 text-slate-800 border-slate-300";
  const label = LABEL_MAP[status] || status.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${classes}`}
    >
      {label}
    </span>
  );
};
