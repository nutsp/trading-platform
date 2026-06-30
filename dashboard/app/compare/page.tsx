import CompareExperiments from "@/components/CompareExperiments";

export default function ComparePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white mb-2">
          Compare Experiments
        </h1>
        <p className="text-slate-400">
          Enter comma-separated experiment IDs to compare key performance
          metrics side by side.
        </p>
      </div>

      <CompareExperiments />
    </div>
  );
}
