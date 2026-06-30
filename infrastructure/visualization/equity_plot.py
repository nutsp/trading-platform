import pandas as pd
import matplotlib.pyplot as plt


class EquityCurvePlotter:
    def plot(self, equity_csv_path: str, output_path: str, title: str = "Equity Curve") -> None:
        df = pd.read_csv(equity_csv_path)
        df["time"] = pd.to_datetime(df["time"])

        plt.figure(figsize=(12, 6))
        plt.plot(df["time"], df["balance"])
        plt.title(title)
        plt.xlabel("Time")
        plt.ylabel("Balance")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
