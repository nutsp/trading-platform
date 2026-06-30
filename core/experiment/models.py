from pydantic import BaseModel, Field


class ExperimentSummary(BaseModel):
    exp_id: str
    experiment_type: str = "unknown"
    initial_balance: float | None = None
    final_balance: float | None = None
    total_return_pct: float | None = None
    total_trades: int | None = None
    win_rate: float | None = None
    profit_factor: float | None = None
    max_drawdown_pct: float | None = None
    validation_score: int | None = None
    verdict: str | None = None
    assessment: str | None = None
    files: list[str] = Field(default_factory=list)


class ExperimentDetail(BaseModel):
    exp_id: str
    experiment_type: str = "unknown"
    config: dict = Field(default_factory=dict)
    summary: dict = Field(default_factory=dict)
    files: list[str] = Field(default_factory=list)


class TradeRecord(BaseModel):
    symbol: str | None = None
    entry_time: str | None = None
    exit_time: str | None = None
    side: str | None = None
    entry_price: float | None = None
    exit_price: float | None = None
    pnl: float | None = None
    result: str | None = None


class EquityPoint(BaseModel):
    time: str | None = None
    balance: float | None = None
    equity: float | None = None


class OptimizationResult(BaseModel):
    config_name: str | None = None
    total_return_pct: float | None = None
    max_drawdown_pct: float | None = None
    profit_factor: float | None = None
    win_rate: float | None = None
    total_trades: int | None = None
    final_balance: float | None = None


class ValidationResult(BaseModel):
    walk_forward_pf: float | None = None
    walk_forward_return: float | None = None
    out_of_sample_pf: float | None = None
    out_of_sample_return: float | None = None
    monte_carlo_probability_of_ruin: float | None = None
    validation_score: int | None = None
    verdict: str | None = None
    assessment: str | None = None
    score_breakdown: dict = Field(default_factory=dict)


class ExperimentComparison(BaseModel):
    exp_ids: list[str]
    summaries: list[ExperimentSummary]
