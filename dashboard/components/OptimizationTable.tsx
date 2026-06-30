import type { OptimizationResult } from "@/lib/types";
import { formatNumber, formatPercent } from "@/lib/api";

interface OptimizationTableProps {
  results: OptimizationResult[];
}

export default function OptimizationTable({ results }: OptimizationTableProps) {
  if (!results.length) {
    return (
      <div className="empty-state">
        No optimization results available for this experiment.
      </div>
    );
  }

  const topResults = results.slice(0, 20);

  return (
    <div className="card overflow-x-auto">
      <h3 className="section-title">
        Optimization Results
        <span className="ml-2 text-sm font-normal text-slate-400">
          (top {topResults.length} of {results.length})
        </span>
      </h3>
      <table className="w-full text-sm text-left">
        <thead>
          <tr className="border-b border-surface-border text-slate-400">
            <th className="py-2 pr-4 font-medium">Config</th>
            <th className="py-2 pr-4 font-medium">Return</th>
            <th className="py-2 pr-4 font-medium">PF</th>
            <th className="py-2 pr-4 font-medium">Win Rate</th>
            <th className="py-2 pr-4 font-medium">Drawdown</th>
            <th className="py-2 pr-4 font-medium">Trades</th>
            <th className="py-2 font-medium">Final Balance</th>
          </tr>
        </thead>
        <tbody>
          {topResults.map((row, index) => (
            <tr
              key={`${row.config_name}-${index}`}
              className="border-b border-surface-border/50 hover:bg-surface/50"
            >
              <td className="py-2 pr-4 text-slate-200 font-mono text-xs max-w-xs truncate">
                {row.config_name ?? "—"}
              </td>
              <td
                className={`py-2 pr-4 font-medium ${
                  (row.total_return_pct ?? 0) >= 0
                    ? "text-positive"
                    : "text-negative"
                }`}
              >
                {formatPercent(row.total_return_pct)}
              </td>
              <td className="py-2 pr-4">{formatNumber(row.profit_factor)}</td>
              <td className="py-2 pr-4">{formatPercent(row.win_rate)}</td>
              <td className="py-2 pr-4 text-negative">
                {formatPercent(row.max_drawdown_pct)}
              </td>
              <td className="py-2 pr-4">{row.total_trades ?? "—"}</td>
              <td className="py-2">${formatNumber(row.final_balance)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
