import ExperimentCard from "@/components/ExperimentCard";
import { getExperimentsWithCreatedAt } from "@/lib/api";

export default async function ExperimentsPage() {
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

  const sorted = [...experiments].sort((a, b) =>
    b.exp_id.localeCompare(a.exp_id),
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white mb-2">Experiments</h1>
        <p className="text-slate-400">
          {sorted.length} experiment{sorted.length === 1 ? "" : "s"} found
        </p>
      </div>

      {error && (
        <div className="card border-negative/50 bg-red-950/20 text-red-300">
          <p className="font-medium">API unavailable</p>
          <p className="text-sm mt-1">{error}</p>
        </div>
      )}

      {!error && sorted.length === 0 && (
        <div className="empty-state">
          No experiments found. Run a backtest or optimization first.
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {sorted.map((experiment) => (
          <ExperimentCard key={experiment.exp_id} experiment={experiment} />
        ))}
      </div>
    </div>
  );
}
