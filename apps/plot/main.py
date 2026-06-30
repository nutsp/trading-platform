import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.visualization.equity_plot import EquityCurvePlotter


def find_latest_equity_csv(experiments_root: Path) -> Path | None:
    candidates: list[Path] = []
    if not experiments_root.exists():
        return None

    for experiment_dir in sorted(experiments_root.iterdir(), reverse=True):
        equity_file = experiment_dir / "equity.csv"
        if equity_file.exists():
            candidates.append(equity_file)

    return candidates[0] if candidates else None


def main() -> None:
    experiments_root = ROOT / "research" / "experiments"
    equity_csv = find_latest_equity_csv(experiments_root)

    if equity_csv is None:
        reports_equity = ROOT / "reports" / "equity.csv"
        if reports_equity.exists():
            equity_csv = reports_equity
        else:
            raise FileNotFoundError(
                "No equity.csv found. Run `make backtest` or `make optimize` first."
            )

    output_path = equity_csv.parent / "equity.png"
    EquityCurvePlotter().plot(
        equity_csv_path=str(equity_csv),
        output_path=str(output_path),
        title=f"Equity Curve — {equity_csv.parent.name}",
    )

    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
