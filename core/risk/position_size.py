def calculate_position_size(
    balance: float,
    entry: float,
    stop_loss: float,
    risk_per_trade: float = 0.01,
) -> float:
    risk_amount = balance * risk_per_trade
    risk_per_unit = abs(entry - stop_loss)

    if risk_per_unit == 0:
        return 0.0

    return risk_amount / risk_per_unit
