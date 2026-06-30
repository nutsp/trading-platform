def position_risk_amount(entry: float, stop_loss: float, size: float) -> float:
    return abs(entry - stop_loss) * size


def calculate_portfolio_position_size(
    balance: float,
    entry: float,
    stop_loss: float,
    max_symbol_risk_pct: float,
    max_total_risk_pct: float,
    current_total_risk: float,
    current_symbol_risk: float,
) -> float:
    if balance <= 0:
        return 0.0

    risk_per_unit = abs(entry - stop_loss)
    if risk_per_unit == 0:
        return 0.0

    symbol_budget = balance * max_symbol_risk_pct
    portfolio_budget = balance * max_total_risk_pct

    available_symbol_risk = symbol_budget - current_symbol_risk
    available_portfolio_risk = portfolio_budget - current_total_risk
    risk_amount = min(symbol_budget, available_symbol_risk, available_portfolio_risk)

    if risk_amount <= 0:
        return 0.0

    return risk_amount / risk_per_unit
