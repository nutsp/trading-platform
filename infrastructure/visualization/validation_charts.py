from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd


class ValidationChartGenerator:
    def plot_walk_forward(self, walk_forward_df: pd.DataFrame, output_path: str | Path) -> None:
        if walk_forward_df.empty:
            return

        fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

        axes[0].bar(
            walk_forward_df["iteration"],
            walk_forward_df["test_return_pct"],
            color="steelblue",
            alpha=0.8,
        )
        axes[0].axhline(0, color="black", linewidth=0.8)
        axes[0].set_ylabel("Test Return %")
        axes[0].set_title("Walk-Forward Test Returns")
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(
            walk_forward_df["iteration"],
            walk_forward_df["test_profit_factor"],
            marker="o",
            color="darkgreen",
        )
        axes[1].axhline(1.0, color="red", linestyle="--", linewidth=0.8, label="PF = 1.0")
        axes[1].set_xlabel("Iteration")
        axes[1].set_ylabel("Test Profit Factor")
        axes[1].set_title("Walk-Forward Test Profit Factor")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()

    def plot_equity_compare(
        self,
        in_sample_equity: list[dict[str, Any]],
        out_of_sample_equity: list[dict[str, Any]],
        output_path: str | Path,
    ) -> None:
        fig, ax = plt.subplots(figsize=(12, 6))

        if in_sample_equity:
            train_df = pd.DataFrame(in_sample_equity)
            train_df["time"] = pd.to_datetime(train_df["time"])
            ax.plot(train_df["time"], train_df["balance"], label="In-Sample (Train)", color="steelblue")

        if out_of_sample_equity:
            test_df = pd.DataFrame(out_of_sample_equity)
            test_df["time"] = pd.to_datetime(test_df["time"])
            ax.plot(test_df["time"], test_df["balance"], label="Out-of-Sample (Test)", color="darkorange")

        ax.set_title("Equity Curve: In-Sample vs Out-of-Sample")
        ax.set_xlabel("Time")
        ax.set_ylabel("Balance")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()

    def plot_drawdown_compare(
        self,
        in_sample_equity: list[dict[str, Any]],
        out_of_sample_equity: list[dict[str, Any]],
        output_path: str | Path,
    ) -> None:
        fig, ax = plt.subplots(figsize=(12, 6))

        for equity, label, color in [
            (in_sample_equity, "In-Sample (Train)", "steelblue"),
            (out_of_sample_equity, "Out-of-Sample (Test)", "darkorange"),
        ]:
            if not equity:
                continue
            df = pd.DataFrame(equity)
            df["time"] = pd.to_datetime(df["time"])
            df["peak"] = df["balance"].cummax()
            df["drawdown_pct"] = (df["balance"] - df["peak"]) / df["peak"] * 100
            ax.plot(df["time"], df["drawdown_pct"], label=label, color=color)

        ax.set_title("Drawdown Comparison")
        ax.set_xlabel("Time")
        ax.set_ylabel("Drawdown %")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()

    def plot_monte_carlo_distribution(
        self,
        monte_carlo_df: pd.DataFrame,
        output_path: str | Path,
    ) -> None:
        if monte_carlo_df.empty:
            return

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        axes[0].hist(monte_carlo_df["return_pct"], bins=40, color="steelblue", alpha=0.8)
        axes[0].axvline(
            monte_carlo_df["return_pct"].mean(),
            color="red",
            linestyle="--",
            label="Expected Return",
        )
        axes[0].set_title("Monte Carlo Return Distribution")
        axes[0].set_xlabel("Return %")
        axes[0].set_ylabel("Frequency")
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        axes[1].hist(monte_carlo_df["max_drawdown_pct"], bins=40, color="darkorange", alpha=0.8)
        axes[1].axvline(
            monte_carlo_df["max_drawdown_pct"].min(),
            color="red",
            linestyle="--",
            label="Worst Drawdown",
        )
        axes[1].set_title("Monte Carlo Drawdown Distribution")
        axes[1].set_xlabel("Max Drawdown %")
        axes[1].set_ylabel("Frequency")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
