import { useEffect, useState } from "react";
import { Award, CheckCircle2, Loader2, PenLine, ShieldCheck, Users } from "lucide-react";

const AGENTS = [
  {
    key: "copywriter",
    title: "Copywriter Agent",
    desc: "Generating 20 headlines & 5 descriptions (higher temp for variety)",
    icon: PenLine,
  },
  {
    key: "customer_persona",
    title: "Customer Persona Agent",
    desc: "Scoring relevance, clarity & appeal from target customer viewpoint",
    icon: Users,
  },
  {
    key: "brand_manager",
    title: "Brand Manager Agent",
    desc: "Checking voice, tone & strict brand compliance rules",
    icon: ShieldCheck,
  },
  {
    key: "moderator",
    title: "Moderator Agent",
    desc: "Selecting top 5 balanced, compliant headlines with rationale",
    icon: Award,
  },
];

export function AgentProgress({ activeLabel }: { activeLabel?: string }) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const timers = [
      window.setTimeout(() => setStep(1), 4500),
      window.setTimeout(() => setStep(2), 9500),
      window.setTimeout(() => setStep(3), 14500),
    ];
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, []);

  return (
    <div className="rounded-2xl border border-brand-100 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
        <div>
          <h3 className="text-base font-semibold text-slate-900">
            {activeLabel || "Running Multi-Agent AI Panel"}
          </h3>
          <p className="text-sm text-slate-500">
            Sequential orchestration in progress. This typically takes 15–40 seconds.
          </p>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {AGENTS.map((agent, idx) => {
          const Icon = agent.icon;
          const isDone = idx < step;
          const isActive = idx === step;
          return (
            <div
              key={agent.key}
              className={`flex items-start gap-3 rounded-xl border p-3.5 transition ${
                isActive
                  ? "border-brand-500 bg-brand-50/60"
                  : isDone
                    ? "border-emerald-200 bg-emerald-50/40"
                    : "border-slate-200 bg-slate-50/60 opacity-70"
              }`}
            >
              <div
                className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                  isDone
                    ? "bg-emerald-100 text-emerald-700"
                    : isActive
                      ? "bg-brand-600 text-white"
                      : "bg-slate-200 text-slate-500"
                }`}
              >
                {isDone ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : isActive ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Icon className="h-4 w-4" />
                )}
              </div>
              <div className="min-w-0">
                <div className="text-sm font-semibold text-slate-900">{agent.title}</div>
                <div className="text-xs text-slate-600">{agent.desc}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
