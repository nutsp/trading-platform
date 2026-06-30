import pandas as pd


def compute_correlation_matrix(close_series_by_symbol: dict[str, pd.Series]) -> pd.DataFrame:
    if not close_series_by_symbol:
        return pd.DataFrame()

    aligned = pd.DataFrame(close_series_by_symbol)
    aligned = aligned.dropna(how="any")
    if aligned.empty or len(aligned.columns) < 2:
        symbols = list(close_series_by_symbol.keys())
        return pd.DataFrame(1.0, index=symbols, columns=symbols)

    return aligned.corr().round(4)
