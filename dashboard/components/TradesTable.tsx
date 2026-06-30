import type { TradeRecord } from "@/lib/types";
import { formatNumber } from "@/lib/api";

interface TradesTableProps {
  trades: TradeRecord[];
}

export default function TradesTable({ trades }: TradesTableProps) {
  if (!trades.length) {
    return (
      <div className="empty-state">
        No trade records available for this experiment.
      </div>
    );
  }

  return (
    <div className="card overflow-x-auto">
      <h3 className="section-title">Trades</h3>
      <table className="w-full text-sm text-left">
        <thead>
          <tr className="border-b border-surface-border text-slate-400">
            <th className="py-2 pr-4 font-medium">Entry</th>
            <th className="py-2 pr-4 font-medium">Exit</th>
            <th className="py-2 pr-4 font-medium">Side</th>
            <th className="py-2 pr-4 font-medium">Entry $</th>
            <th className="py-2 pr-4 font-medium">Exit $</th>
            <th className="py-2 pr-4 font-medium">PnL</th>
            <th className="py-2 font-medium">Result</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((trade, index) => {
            const isWin = trade.result === "WIN";
            const isLoss = trade.result === "LOSS";
            return (
              <tr
                key={`${trade.entry_time}-${index}`}
                className="border-b border-surface-border/50 hover:bg-surface/50"
              >
                <td className="py-2 pr-4 text-slate-300 whitespace-nowrap">
                  {trade.entry_time ?? "—"}
                </td>
                <td className="py-2 pr-4 text-slate-300 whitespace-nowrap">
                  {trade.exit_time ?? "—"}
                </td>
                <td className="py-2 pr-4">{trade.side ?? "—"}</td>
                <td className="py-2 pr-4">{formatNumber(trade.entry_price)}</td>
                <td className="py-2 pr-4">{formatNumber(trade.exit_price)}</td>
                <td
                  className={`py-2 pr-4 font-medium ${
                    isWin
                      ? "text-positive"
                      : isLoss
                        ? "text-negative"
                        : "text-slate-300"
                  }`}
                >
                  {formatNumber(trade.pnl)}
                </td>
                <td className="py-2">
                  <span
                    className={`badge ${
                      isWin
                        ? "bg-green-900/40 text-positive"
                        : isLoss
                          ? "bg-red-900/40 text-negative"
                          : "badge-unknown"
                    }`}
                  >
                    {trade.result ?? "—"}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
