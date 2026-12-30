import { Award, ShieldCheck, Star } from "lucide-react";
import type { ShortlistItem } from "../types";

interface ShortlistPageProps {
  items: ShortlistItem[];
  onToggleFavourite: (headlineId: number) => void;
  togglingId: number | null;
}

export function ShortlistPage({ items, onToggleFavourite, togglingId }: ShortlistPageProps) {
  if (items.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <Award className="mx-auto h-10 w-10 text-slate-300" />
        <h3 className="mt-3 text-base font-semibold text-slate-900">
          No moderator shortlist yet
        </h3>
        <p className="mt-1 text-sm text-slate-500">
          Run the AI Panel to let the Moderator select the top 5 brand-compliant headlines.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-brand-200 bg-brand-50/70 p-4 text-sm text-brand-950">
        <div className="flex items-start gap-2.5">
          <Award className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
          <div>
            <div className="font-semibold">AI Recommendation — Human Approval Is Final</div>
            <p className="mt-0.5 text-brand-800">
              The Moderator Agent selected these {items.length} headlines considering Customer Persona
              appeal, Brand Manager compliance, and messaging diversity. Non-compliant headlines are
              never eligible. Starring a headline as your favourite does not overwrite the AI shortlist.
            </p>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {items.map((item) => (
          <article
            key={item.headline_id}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-brand-300"
          >
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
              <div className="flex items-start gap-3.5 min-w-0">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-base font-bold text-white shadow-sm">
                  #{item.rank}
                </div>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg font-bold text-slate-900">{item.headline_text}</h3>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 tabular-nums">
                      {item.character_count}/30 chars
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700 border border-emerald-200">
                      <ShieldCheck className="h-3 w-3" />
                      Compliant
                    </span>
                  </div>

                  <p className="mt-2 text-sm text-slate-700">
                    <span className="font-semibold text-slate-900">Moderator rationale:</span>{" "}
                    {item.moderator_reason}
                  </p>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-4">
                <div className="grid grid-cols-3 gap-3 rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2 text-center">
                  <div>
                    <div className="text-[11px] text-slate-500">Customer</div>
                    <div className="text-sm font-bold text-slate-900">
                      {item.customer_score ?? "—"}
                    </div>
                  </div>
                  <div className="border-x border-slate-200 px-3">
                    <div className="text-[11px] text-slate-500">Brand</div>
                    <div className="text-sm font-bold text-slate-900">
                      {item.brand_score ?? "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500">Avg</div>
                    <div className="text-sm font-bold text-brand-700">
                      {item.combined_score !== null ? item.combined_score.toFixed(1) : "—"}
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  disabled={togglingId === item.headline_id}
                  onClick={() => onToggleFavourite(item.headline_id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                    item.is_favourite
                      ? "border-amber-300 bg-amber-50 text-amber-700 hover:bg-amber-100"
                      : "border-slate-200 bg-white text-slate-600 hover:border-amber-300 hover:text-amber-600"
                  }`}
                >
                  <Star className={`h-4 w-4 ${item.is_favourite ? "fill-amber-400 text-amber-500" : ""}`} />
                  {item.is_favourite ? "Favourited" : "Star"}
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
