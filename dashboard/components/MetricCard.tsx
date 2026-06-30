interface MetricCardProps {
  label: string;
  value: string;
  variant?: "default" | "positive" | "negative" | "warning" | "accent";
  sublabel?: string;
}

const variantClasses: Record<NonNullable<MetricCardProps["variant"]>, string> = {
  default: "text-white",
  positive: "text-positive",
  negative: "text-negative",
  warning: "text-warning",
  accent: "text-accent",
};

export default function MetricCard({
  label,
  value,
  variant = "default",
  sublabel,
}: MetricCardProps) {
  return (
    <div className="card">
      <p className="text-xs uppercase tracking-wide text-slate-400 mb-1">
        {label}
      </p>
      <p className={`text-2xl font-bold ${variantClasses[variant]}`}>{value}</p>
      {sublabel && (
        <p className="text-xs text-slate-500 mt-1">{sublabel}</p>
      )}
    </div>
  );
}
