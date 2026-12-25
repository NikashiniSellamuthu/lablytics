import React from "react";

export const LoadingSpinner: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex flex-col items-center justify-center py-12 text-slate-700" role="status">
    <div className="h-9 w-9 animate-spin rounded-full border-4 border-teal-200 border-t-teal-700" />
    <p className="mt-3 text-base font-medium">{label}</p>
  </div>
);
