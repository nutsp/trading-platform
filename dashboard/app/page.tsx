import Link from "next/link";
import MetricCard from "@/components/MetricCard";
import {
  expIdNumber,
  formatDate,
  formatNumber,
  formatPercent,
  getExperimentsWithCreatedAt,
} from "@/lib/api";
import type { ExperimentSummary } from "@/lib/types";

function pickBest(
  experiments: ExperimentSummary[],
  key: keyof ExperimentSummary,
  higherIsBetter = true,
): ExperimentSummary | null {
  const withValue = experiments.filter(
    (exp) => exp[key] != null && typeof exp[key] === "number",
  );
  if (!withValue.length) {
    return null;
  }
  return withValue.reduce((best, current) => {
    const bestVal = best[key] as number;
    const currentVal = current[key] as number;
    return higherIsBetter
      ? currentVal > bestVal
        ? current
        : best
      : currentVal < bestVal
        ? current
        : best;
  });
}

export default async function HomePage() {
  let experiments: Awaited<ReturnType<typeof getExperimentsWithCreatedAt>> = [];
  let error: string | null = null;

  try {
    experiments = await getExperimentsWithCreatedAt();
  } catch (err) {
    error =
      err instanceof Error
        ? err.message
        : "Could not connect to the experiment API.";
  }

  const latest = [...experiments].sort(
    (a, b) => expIdNumber(b.exp_id) - expIdNumber(a.exp_id),
  )[0];

  const bestPf = pickBest(experiments, "profit_factor", true);
  const bestReturn = pickBest(experiments, "total_return_pct", true);
  const worstDd = pickBest(experiments, "max_drawdown_pct", false);

  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-3xl font-bold text-white mb-2">
          Trading Research Dashboard
        </h1>
        <p className="text-slate-400 max-w-2xl">
          Read-only experiment inspection for backtests, optimization runs,
          validation studies, portfolio tests, and paper trading replays.
        </p>
      </section>

      {error && (
        <div className="card border-negative/50 bg-red-950/20 text-red-300">
          <p className="font-medium">API unavailable</p>
          <p className="text-sm mt-1">{error}</p>
          <p className="text-sm mt-2 text-slate-400">
            Start the API with <code className="text-slate-200">make api</code>
          </p>
        </div>
      )}

      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Total Experiments"
          value={String(experiments.length)}
          variant="accent"
        />
        <MetricCard
          label="Latest Experiment"
          value={latest?.exp_id ?? "—"}
          sublabel={latest ? formatDate(latest.created_at) : undefined}
        />
        <MetricCard
          label="Best Profit Factor"
          value={
            bestPf
              ? `${bestPf.exp_id} (${formatNumber(bestPf.profit_factor)})`
              : "—"
          }
          variant="positive"
        />
        <MetricCard
          label="Best Return"
          value={
            bestReturn
              ? `${bestReturn.exp_id} (${formatPercent(bestReturn.total_return_pct)})`
              : "—"
          }
          variant="positive"
        />
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <MetricCard
          label="Worst Drawdown"
          value={
            worstDd
              ? `${worstDd.exp_id} (${formatPercent(worstDd.max_drawdown_pct)})`
              : "—"
          }
          variant="negative"
        />
        <div className="card flex flex-col justify-center gap-3">
          <p className="text-sm text-slate-400">Quick links</p>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/experiments"
              className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white no-underline hover:bg-blue-500"
            >
              Browse Experiments
            </Link>
            <Link
              href="/compare"
              className="rounded-lg border border-surface-border px-4 py-2 text-sm font-medium text-slate-200 no-underline hover:border-accent"
            >
              Compare Runs
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
