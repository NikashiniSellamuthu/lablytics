import React from "react";
import { Info } from "lucide-react";
import { useI18n } from "../i18n";

interface DisclaimerBannerProps {
  compact?: boolean;
}

export const DisclaimerBanner: React.FC<DisclaimerBannerProps> = ({ compact = false }) => {
  const { t } = useI18n();
  return (
    <aside
      role="note"
      aria-label="Important non-diagnostic disclaimer"
      className={`rounded-lg border border-amber-300 bg-amber-50 text-amber-950 ${
        compact ? "px-3 py-2 text-sm" : "px-4 py-3 text-sm md:text-base"
      }`}
    >
      <div className="flex items-start gap-2.5">
        <Info className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
        <p className="leading-relaxed">
          <strong className="font-semibold">Important Notice: </strong>
          {t("disclaimer")}
        </p>
      </div>
    </aside>
  );
};
