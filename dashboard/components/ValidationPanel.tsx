import type { ValidationResult } from "@/lib/types";
import { formatNumber, formatPercent } from "@/lib/api";

interface ValidationPanelProps {
  validation: ValidationResult | null;
}

export default function ValidationPanel({ validation }: ValidationPanelProps) {
  if (!validation) {
    return (
      <div className="empty-state">
        No validation results available for this experiment.
      </div>
    );
  }

  const passed = validation.verdict === "PASS";

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="section-title mb-0">Validation</h3>
        <span
          className={`badge ${
            passed
              ? "bg-green-900/40 text-positive"
              : "bg-red-900/40 text-negative"
          }`}
        >
          {validation.verdict ?? "N/A"}
        </span>
      </div>

      <p className="text-slate-300 mb-4">{validation.assessment ?? "—"}</p>

      <dl className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
        <div>
          <dt className="text-slate-400">Validation Score</dt>
          <dd className="text-xl font-bold text-white">
            {validation.validation_score ?? "—"}
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">Walk-Forward PF</dt>
          <dd className="font-medium text-white">
            {formatNumber(validation.walk_forward_pf)}
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">Walk-Forward Return</dt>
          <dd className="font-medium text-white">
            {formatPercent(validation.walk_forward_return)}
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">OOS PF</dt>
          <dd className="font-medium text-white">
            {formatNumber(validation.out_of_sample_pf)}
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">OOS Return</dt>
          <dd className="font-medium text-white">
            {formatPercent(validation.out_of_sample_return)}
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">MC Ruin Prob.</dt>
          <dd className="font-medium text-warning">
            {formatPercent(
              validation.monte_carlo_probability_of_ruin != null
                ? validation.monte_carlo_probability_of_ruin * 100
                : null,
            )}
          </dd>
        </div>
      </dl>

      {Object.keys(validation.score_breakdown).length > 0 && (
        <div className="mt-4 pt-4 border-t border-surface-border">
          <p className="text-xs uppercase tracking-wide text-slate-400 mb-2">
            Score Breakdown
          </p>
          <div className="flex flex-wrap gap-2">
            {Object.entries(validation.score_breakdown).map(([key, value]) => (
              <span
                key={key}
                className="badge badge-unknown"
              >
                {key}: {value}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
