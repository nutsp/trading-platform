import type {
  EquityPoint,
  ExperimentComparison,
  ExperimentDetail,
  ExperimentSummary,
  OptimizationResult,
  TradeRecord,
  ValidationResult,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`API ${path} failed (${response.status}): ${detail}`);
  }

  return response.json() as Promise<T>;
}

export function getApiBaseUrl(): string {
  return API_BASE;
}

export async function getExperiments(): Promise<ExperimentSummary[]> {
  return fetchJson<ExperimentSummary[]>("/experiments");
}

export async function getExperiment(expId: string): Promise<ExperimentDetail> {
  return fetchJson<ExperimentDetail>(`/experiments/${expId}`);
}

export async function getSummary(expId: string): Promise<ExperimentSummary> {
  return fetchJson<ExperimentSummary>(`/experiments/${expId}/summary`);
}

export async function getTrades(
  expId: string,
  limit = 100,
): Promise<TradeRecord[]> {
  return fetchJson<TradeRecord[]>(
    `/experiments/${expId}/trades?limit=${limit}`,
  );
}

export async function getEquity(expId: string): Promise<EquityPoint[]> {
  return fetchJson<EquityPoint[]>(`/experiments/${expId}/equity`);
}

export async function getOptimization(
  expId: string,
): Promise<OptimizationResult[]> {
  const data = await fetchJson<
    OptimizationResult[] | { message?: string; results?: OptimizationResult[] }
  >(`/experiments/${expId}/optimization`);

  if (Array.isArray(data)) {
    return data;
  }

  return data.results ?? [];
}

export async function getValidation(
  expId: string,
): Promise<ValidationResult | null> {
  const data = await fetchJson<
    ValidationResult | { message?: string; result?: ValidationResult }
  >(`/experiments/${expId}/validation`);

  if ("walk_forward_pf" in data || "validation_score" in data) {
    const result = data as ValidationResult;
    if (result.validation_score == null && !result.verdict) {
      return null;
    }
    return result;
  }

  return data.result ?? null;
}

export async function compareExperiments(
  expIds: string[],
): Promise<ExperimentComparison> {
  const query = expIds.join(",");
  return fetchJson<ExperimentComparison>(`/compare?exp_ids=${query}`);
}

export function computeDrawdown(equity: EquityPoint[]): {
  time: string;
  drawdown_pct: number;
  balance: number;
}[] {
  let peak = 0;
  return equity
    .filter((point) => point.balance != null && point.time)
    .map((point) => {
      const balance = point.balance as number;
      peak = Math.max(peak, balance);
      const drawdownPct = peak > 0 ? ((balance - peak) / peak) * 100 : 0;
      return {
        time: point.time as string,
        drawdown_pct: drawdownPct,
        balance,
      };
    });
}

export function formatNumber(
  value: number | null | undefined,
  digits = 2,
): string {
  if (value == null || Number.isNaN(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

export function formatPercent(
  value: number | null | undefined,
  digits = 2,
): string {
  if (value == null || Number.isNaN(value)) {
    return "—";
  }
  return `${value.toFixed(digits)}%`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}

export function expIdNumber(expId: string): number {
  const match = expId.match(/EXP(\d+)/);
  return match ? parseInt(match[1], 10) : 0;
}

export async function getExperimentsWithCreatedAt() {
  const experiments = await getExperiments();
  const enriched = await Promise.all(
    experiments.map(async (experiment) => {
      try {
        const detail = await getExperiment(experiment.exp_id);
        const createdAt = detail.config.created_at;
        return {
          ...experiment,
          created_at:
            typeof createdAt === "string" ? createdAt : null,
        };
      } catch {
        return { ...experiment, created_at: null };
      }
    }),
  );
  return enriched;
}
