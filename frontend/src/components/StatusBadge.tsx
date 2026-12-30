import { CheckCircle2, Loader2, ShieldAlert } from "lucide-react";
import type { BriefStatus } from "../types";

const STYLES: Record<BriefStatus, { label: string; className: string }> = {
  draft: {
    label: "Draft",
    className: "bg-slate-100 text-slate-700 border-slate-200",
  },
  running: {
    label: "Running",
    className: "bg-brand-50 text-brand-700 border-brand-100",
  },
  completed: {
    label: "Completed",
    className: "bg-emerald-50 text-emerald-700 border-emerald-200",
  },
  failed: {
    label: "Failed",
    className: "bg-rose-50 text-rose-700 border-rose-200",
  },
};

export function StatusBadge({ status }: { status: BriefStatus }) {
  const cfg = STYLES[status] || STYLES.draft;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.className}`}
    >
      {status === "running" && <Loader2 className="h-3 w-3 animate-spin" />}
      {status === "completed" && <CheckCircle2 className="h-3 w-3" />}
      {status === "failed" && <ShieldAlert className="h-3 w-3" />}
      {cfg.label}
    </span>
  );
}
