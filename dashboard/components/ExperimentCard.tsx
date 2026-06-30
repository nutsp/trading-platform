import Link from "next/link";
import type { EnrichedExperiment } from "@/lib/types";
import { formatDate, formatNumber, formatPercent } from "@/lib/api";

interface ExperimentCardProps {
  experiment: EnrichedExperiment;
}

function typeBadgeClass(type: string): string {
  const key = type.replace(/-/g, "_");
  const map: Record<string, string> = {
    backtest: "badge-backtest",
    optimization: "badge-optimization",
    validation: "badge-validation",
    portfolio: "badge-portfolio",
    paper: "badge-paper",
    live_paper: "badge-live_paper",
  };
  return map[key] ?? "badge-unknown";
}

export default function ExperimentCard({ experiment }: ExperimentCardProps) {
  const returnPositive =
    experiment.total_return_pct != null && experiment.total_return_pct >= 0;

  return (
    <Link href={`/experiments/${experiment.exp_id}`} className="no-underline">
      <article className="card hover:border-accent/50 transition-colors h-full">
        <div className="flex items-start justify-between gap-3 mb-4">
          <h2 className="text-xl font-bold text-white">{experiment.exp_id}</h2>
          <span className={`badge ${typeBadgeClass(experiment.experiment_type)}`}>
            {experiment.experiment_type}
          </span>
        </div>

        <dl className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <dt className="text-slate-400">Final Balance</dt>
            <dd className="font-medium text-white">
              ${formatNumber(experiment.final_balance)}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Return</dt>
            <dd
              className={`font-medium ${
                returnPositive ? "text-positive" : "text-negative"
              }`}
            >
              {formatPercent(experiment.total_return_pct)}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Profit Factor</dt>
            <dd className="font-medium text-white">
              {formatNumber(experiment.profit_factor)}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Max Drawdown</dt>
            <dd className="font-medium text-negative">
              {formatPercent(experiment.max_drawdown_pct)}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Trades</dt>
            <dd className="font-medium text-white">
              {experiment.total_trades ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Created</dt>
            <dd className="font-medium text-slate-300 text-xs">
              {formatDate(experiment.created_at)}
            </dd>
          </div>
        </dl>
      </article>
    </Link>
  );
}
