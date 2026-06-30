export interface ExperimentSummary {
  exp_id: string;
  experiment_type: string;
  initial_balance: number | null;
  final_balance: number | null;
  total_return_pct: number | null;
  total_trades: number | null;
  win_rate: number | null;
  profit_factor: number | null;
  max_drawdown_pct: number | null;
  validation_score: number | null;
  verdict: string | null;
  assessment: string | null;
  files: string[];
}

export interface ExperimentDetail {
  exp_id: string;
  experiment_type: string;
  config: Record<string, unknown>;
  summary: Record<string, unknown>;
  files: string[];
}

export interface TradeRecord {
  symbol: string | null;
  entry_time: string | null;
  exit_time: string | null;
  side: string | null;
  entry_price: number | null;
  exit_price: number | null;
  pnl: number | null;
  result: string | null;
}

export interface EquityPoint {
  time: string | null;
  balance: number | null;
  equity: number | null;
}

export interface OptimizationResult {
  config_name: string | null;
  total_return_pct: number | null;
  max_drawdown_pct: number | null;
  profit_factor: number | null;
  win_rate: number | null;
  total_trades: number | null;
  final_balance: number | null;
}

export interface ValidationResult {
  walk_forward_pf: number | null;
  walk_forward_return: number | null;
  out_of_sample_pf: number | null;
  out_of_sample_return: number | null;
  monte_carlo_probability_of_ruin: number | null;
  validation_score: number | null;
  verdict: string | null;
  assessment: string | null;
  score_breakdown: Record<string, number>;
}

export interface ExperimentComparison {
  exp_ids: string[];
  summaries: ExperimentSummary[];
}

export interface DrawdownPoint {
  time: string;
  drawdown_pct: number;
  balance: number;
}

export interface EnrichedExperiment extends ExperimentSummary {
  created_at?: string | null;
}
