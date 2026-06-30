"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { EquityPoint } from "@/lib/types";

interface EquityCurveChartProps {
  data: EquityPoint[];
}

export default function EquityCurveChart({ data }: EquityCurveChartProps) {
  if (!data.length) {
    return (
      <div className="empty-state">
        No equity curve data available for this experiment.
      </div>
    );
  }

  const chartData = data
    .filter((point) => point.time && point.balance != null)
    .map((point) => ({
      time: point.time as string,
      balance: point.balance as number,
      equity: point.equity ?? point.balance,
    }));

  if (!chartData.length) {
    return (
      <div className="empty-state">
        Equity data is present but contains no usable balance points.
      </div>
    );
  }

  return (
    <div className="card h-80">
      <h3 className="section-title mb-2">Equity Curve</h3>
      <ResponsiveContainer width="100%" height="90%">
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2d3a4f" />
          <XAxis
            dataKey="time"
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickFormatter={(value: string) => value.slice(0, 10)}
            minTickGap={40}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            domain={["auto", "auto"]}
            tickFormatter={(value: number) => `$${value.toFixed(0)}`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1a2332",
              border: "1px solid #2d3a4f",
              borderRadius: "8px",
            }}
            labelStyle={{ color: "#e2e8f0" }}
            formatter={(value: number) => [`$${value.toFixed(2)}`, "Balance"]}
          />
          <Line
            type="monotone"
            dataKey="balance"
            stroke="#3b82f6"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
