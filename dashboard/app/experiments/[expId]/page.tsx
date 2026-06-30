import Link from "next/link";
import { notFound } from "next/navigation";
import DrawdownChart from "@/components/DrawdownChart";
import EquityCurveChart from "@/components/EquityCurveChart";
import MetricCard from "@/components/MetricCard";
import OptimizationTable from "@/components/OptimizationTable";
import TradesTable from "@/components/TradesTable";
import ValidationPanel from "@/components/ValidationPanel";
import {
  computeDrawdown,
  formatDate,
  formatNumber,
  formatPercent,
  getApiBaseUrl,
  getEquity,
  getExperiment,
  getOptimization,
  getSummary,
  getTrades,
  getValidation,
} from "@/lib/api";

interface PageProps {
  params: Promise<{ expId: string }>;
}

export default async function ExperimentDetailPage({ params }: PageProps) {
  const { expId } = await params;
  const apiBase = getApiBaseUrl();

  let summary;
  let detail;
  try {
    [summary, detail] = await Promise.all([
      getSummary(expId),
      getExperiment(expId),
    ]);
  } catch {
    notFound();
  }

  const [equity, trades, optimization, validation] = await Promise.all([
    getEquity(expId).catch(() => []),
    getTrades(expId, 200).catch(() => []),
    getOptimization(expId).catch(() => []),
    getValidation(expId).catch(() => null),
  ]);

  const drawdown = computeDrawdown(equity);
  const createdAt =
    typeof detail.config.created_at === "string"
      ? detail.config.created_at
      : null;

  const returnPositive =
    summary.total_return_pct != null && summary.total_return_pct >= 0;

  const apiLinks = [
    { label: "Detail", href: `${apiBase}/experiments/${expId}` },
    { label: "Summary", href: `${apiBase}/experiments/${expId}/summary` },
    { label: "Trades", href: `${apiBase}/experiments/${expId}/trades` },
    { label: "Equity", href: `${apiBase}/experiments/${expId}/equity` },
    {
      label: "Optimization",
      href: `${apiBase}/experiments/${expId}/optimization`,
    },
    {
      label: "Validation",
      href: `${apiBase}/experiments/${expId}/validation`,
    },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <Link
            href="/experiments"
            className="text-sm text-slate-400 no-underline hover:text-accent"
          >
            ← Back to experiments
          </Link>
          <h1 className="text-3xl font-bold text-white mt-2">{expId}</h1>
          <p className="text-slate-400 mt-1">
            {summary.experiment_type}
            {createdAt && ` · Created ${formatDate(createdAt)}`}
          </p>
        </div>
        <Link
          href={`/compare?ids=${expId}`}
          className="rounded-lg border border-surface-border px-4 py-2 text-sm text-slate-200 no-underline hover:border-accent self-start"
        >
          Add to compare
        </Link>
      </div>

      <section className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard
          label="Final Balance"
          value={`$${formatNumber(summary.final_balance)}`}
        />
        <MetricCard
          label="Total Return"
          value={formatPercent(summary.total_return_pct)}
          variant={returnPositive ? "positive" : "negative"}
        />
        <MetricCard
          label="Profit Factor"
          value={formatNumber(summary.profit_factor)}
          variant={
            summary.profit_factor != null && summary.profit_factor >= 1
              ? "positive"
              : "warning"
          }
        />
        <MetricCard
          label="Max Drawdown"
          value={formatPercent(summary.max_drawdown_pct)}
          variant="negative"
        />
        <MetricCard
          label="Win Rate"
          value={formatPercent(summary.win_rate)}
        />
        <MetricCard
          label="Total Trades"
          value={String(summary.total_trades ?? "—")}
        />
      </section>

      <section className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <EquityCurveChart data={equity} />
        <DrawdownChart data={drawdown} />
      </section>

      <TradesTable trades={trades} />
      <OptimizationTable results={optimization} />
      <ValidationPanel validation={validation} />

      <section className="card">
        <h3 className="section-title">Raw API Endpoints</h3>
        <ul className="space-y-2 text-sm">
          {apiLinks.map((link) => (
            <li key={link.label}>
              <a
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                className="font-mono text-xs"
              >
                {link.href}
              </a>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
