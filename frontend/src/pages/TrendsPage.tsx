import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Area,
  ComposedChart,
  CartesianGrid,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { StatusBadge } from "../components/StatusBadge";
import { apiFetch } from "../lib/api";
import { AvailableTestItem, TrendResponse } from "../types/api";

export const TrendsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [tests, setTests] = useState<AvailableTestItem[]>([]);
  const [selectedTest, setSelectedTest] = useState<string>(searchParams.get("test") || "");
  const [trend, setTrend] = useState<TrendResponse | null>(null);
  const [loadingTests, setLoadingTests] = useState(true);
  const [loadingTrend, setLoadingTrend] = useState(false);

  useEffect(() => {
    apiFetch<{ tests: AvailableTestItem[] }>("/results/tests")
      .then((res) => {
        setTests(res.tests);
        if (!selectedTest && res.tests.length > 0) {
          setSelectedTest(res.tests[0].canonical_name);
        }
      })
      .finally(() => setLoadingTests(false));
  }, []);

  useEffect(() => {
    if (!selectedTest) {
      setTrend(null);
      return;
    }
    setLoadingTrend(true);
    setSearchParams({ test: selectedTest }, { replace: true });
    apiFetch<TrendResponse>(`/results/trends?test=${encodeURIComponent(selectedTest)}`)
      .then(setTrend)
      .finally(() => setLoadingTrend(false));
  }, [selectedTest, setSearchParams]);

  if (loadingTests) return <LoadingSpinner label="Loading available tests..." />;

  const chartData = (trend?.points || []).map((p) => ({
    date: p.report_date,
    value: p.value,
    band:
      p.reference_low !== null &&
      p.reference_low !== undefined &&
      p.reference_high !== null &&
      p.reference_high !== undefined
        ? [p.reference_low, p.reference_high]
        : null,
    outlier: p.is_outlier,
    unit: p.unit,
    rangeMessage: p.range_message,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Value History &amp; Trends</h1>
          <p className="mt-1 text-sm text-slate-600">
            Charts compare your confirmed reports using each report&apos;s own printed reference
            range. Missing reports leave a gap — values are never guessed or filled in.
          </p>
        </div>

        {tests.length > 0 && (
          <div>
            <label htmlFor="trendTestSelect" className="block text-xs font-semibold text-slate-700">
              Select test
            </label>
            <select
              id="trendTestSelect"
              value={selectedTest}
              onChange={(e) => setSelectedTest(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-900"
            >
              {tests.map((t) => (
                <option key={t.canonical_name} value={t.canonical_name}>
                  {t.display_name} ({t.confirmed_count})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {tests.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-slate-600">
          Confirm at least one uploaded report to view your test history and trends.
        </div>
      ) : loadingTrend ? (
        <LoadingSpinner label="Computing trend chart..." />
      ) : trend ? (
        <div className="space-y-5">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Change Indicator
              </p>
              <p className="mt-1 text-xl font-bold capitalize text-slate-900">
                {trend.trend_direction.replace("_", " ")}
              </p>
              <p className="mt-1 text-sm text-slate-600">{trend.change_message}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Confirmed Reports Used
              </p>
              <p className="mt-1 text-xl font-bold text-slate-900">{trend.point_count}</p>
              <p className="mt-1 text-sm text-slate-600">
                Unit: {trend.comparison_unit || "Not specified"}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Statistical Comparison (min {trend.min_outlier_samples} reports)
              </p>
              <p className="mt-1 text-sm font-semibold text-slate-900">{trend.outlier_message}</p>
              <p className="mt-1 text-xs text-slate-500">
                Relative ranking only — not a probability of illness.
              </p>
            </div>
          </div>

          {trend.unit_mismatch_detected && (
            <div
              role="alert"
              className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950"
            >
              <strong>UNIT_MISMATCH:</strong> {trend.unit_mismatch_message}
            </div>
          )}

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-3 text-lg font-bold text-slate-900">
              {trend.display_name} {trend.comparison_unit ? `(${trend.comparison_unit})` : ""}
            </h2>

            {!trend.has_enough_for_trend ? (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-6 text-center">
                <p className="text-base font-semibold text-slate-900">
                  Upload another report to see trends.
                </p>
                {trend.points[0] && (
                  <p className="mt-2 text-sm text-slate-700">
                    Latest confirmed value: <strong>{trend.points[0].raw_value_text}</strong>{" "}
                    {trend.points[0].unit} ({trend.points[0].report_date})
                  </p>
                )}
              </div>
            ) : (
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={chartData} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="band"
                      name="Printed reference range"
                      fill="#ccfbf1"
                      stroke="#5eead4"
                      fillOpacity={0.45}
                      connectNulls={false}
                    />
                    {/* connectNulls={false} ensures missing reports show a visible gap */}
                    <Line
                      type="monotone"
                      dataKey="value"
                      name="Your value"
                      stroke="#0f766e"
                      strokeWidth={3}
                      dot={{ r: 5 }}
                      connectNulls={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          <section className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                  <th className="px-4 py-3 font-semibold">Report Date</th>
                  <th className="px-4 py-3 font-semibold">Value</th>
                  <th className="px-4 py-3 font-semibold">Printed Ref Range</th>
                  <th className="px-4 py-3 font-semibold">Range Status</th>
                  <th className="px-4 py-3 font-semibold">Outlier Ranking</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {trend.points.map((pt) => (
                  <tr key={`${pt.upload_id}-${pt.report_date}`}>
                    <td className="px-4 py-3 text-slate-800">{pt.report_date}</td>
                    <td className="px-4 py-3 font-semibold text-slate-900">
                      {pt.value !== null ? `${pt.value} ${pt.unit || ""}` : "Absent / Unit mismatch"}
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {pt.reference_text || "Reference range not provided on this report"}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={pt.range_status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">
                      {pt.is_outlier === null || pt.is_outlier === undefined
                        ? "—"
                        : `${pt.outlier_label} (rank ${pt.outlier_rank_score?.toFixed(2)})`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
      ) : null}
    </div>
  );
};
