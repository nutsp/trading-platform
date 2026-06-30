"use client";

import { useState } from "react";
import type { ExperimentComparison } from "@/lib/types";
import { compareExperiments, formatNumber, formatPercent } from "@/lib/api";

export default function CompareExperiments() {
  const [input, setInput] = useState("EXP0001,EXP0003");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comparison, setComparison] = useState<ExperimentComparison | null>(
    null,
  );

  async function handleCompare(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);

    const ids = input
      .split(",")
      .map((id) => id.trim())
      .filter(Boolean);

    if (!ids.length) {
      setError("Enter at least one experiment ID.");
      setLoading(false);
      return;
    }

    try {
      const result = await compareExperiments(ids);
      setComparison(result);
    } catch (err) {
      setComparison(null);
      setError(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={handleCompare} className="card">
        <label htmlFor="exp-ids" className="block text-sm text-slate-400 mb-2">
          Experiment IDs (comma-separated)
        </label>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            id="exp-ids"
            type="text"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="EXP0001,EXP0007,EXP0012"
            className="flex-1 rounded-lg border border-surface-border bg-surface px-4 py-2 text-white placeholder:text-slate-500 focus:border-accent focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-accent px-6 py-2 font-medium text-white hover:bg-blue-500 disabled:opacity-50 transition-colors"
          >
            {loading ? "Comparing…" : "Compare"}
          </button>
        </div>
        {error && <p className="mt-3 text-sm text-negative">{error}</p>}
      </form>

      {comparison && (
        <div className="card overflow-x-auto">
          <h2 className="section-title">Comparison Results</h2>
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-surface-border text-slate-400">
                <th className="py-2 pr-4 font-medium">Metric</th>
                {comparison.summaries.map((summary) => (
                  <th key={summary.exp_id} className="py-2 pr-4 font-medium">
                    {summary.exp_id}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                {
                  label: "Type",
                  values: comparison.summaries.map((s) => s.experiment_type),
                },
                {
                  label: "Final Balance",
                  values: comparison.summaries.map(
                    (s) => `$${formatNumber(s.final_balance)}`,
                  ),
                },
                {
                  label: "Total Return",
                  values: comparison.summaries.map((s) =>
                    formatPercent(s.total_return_pct),
                  ),
                  colorize: true,
                  raw: comparison.summaries.map((s) => s.total_return_pct),
                },
                {
                  label: "Profit Factor",
                  values: comparison.summaries.map((s) =>
                    formatNumber(s.profit_factor),
                  ),
                },
                {
                  label: "Max Drawdown",
                  values: comparison.summaries.map((s) =>
                    formatPercent(s.max_drawdown_pct),
                  ),
                  negative: true,
                },
                {
                  label: "Win Rate",
                  values: comparison.summaries.map((s) =>
                    formatPercent(s.win_rate),
                  ),
                },
                {
                  label: "Total Trades",
                  values: comparison.summaries.map(
                    (s) => String(s.total_trades ?? "—"),
                  ),
                },
              ].map((row) => (
                <tr
                  key={row.label}
                  className="border-b border-surface-border/50"
                >
                  <td className="py-2 pr-4 text-slate-400">{row.label}</td>
                  {row.values.map((value, index) => {
                    let className = "py-2 pr-4 font-medium text-white";
                    if (row.colorize && row.raw) {
                      const num = row.raw[index];
                      className +=
                        num != null && num >= 0
                          ? " text-positive"
                          : " text-negative";
                    }
                    if (row.negative) {
                      className += " text-negative";
                    }
                    return (
                      <td key={index} className={className}>
                        {value}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
