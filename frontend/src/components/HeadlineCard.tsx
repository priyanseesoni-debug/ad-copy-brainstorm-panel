import { Award, ShieldAlert, ShieldCheck, Star } from "lucide-react";
import type { HeadlineResult } from "../types";

interface HeadlineCardProps {
  headline: HeadlineResult;
  onToggleFavourite: (id: number) => void;
  toggling?: boolean;
}

export function HeadlineCard({ headline, onToggleFavourite, toggling = false }: HeadlineCardProps) {
  const overLimit = headline.character_count > 30;
  const pct = Math.min(100, Math.round((headline.character_count / 30) * 100));
  const nonCompliant = headline.is_compliant === false;

  let containerClass = "border-slate-200 bg-white";
  if (nonCompliant) {
    containerClass = "border-rose-200 bg-rose-50/40";
  } else if (headline.is_shortlisted) {
    containerClass = "border-brand-300 bg-brand-50/25 ring-1 ring-brand-200";
  } else if (headline.is_favourite) {
    containerClass = "border-amber-300 bg-amber-50/25";
  }

  return (
    <article
      className={`flex flex-col justify-between rounded-2xl border p-4 shadow-sm transition hover:shadow-md ${containerClass}`}
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            {headline.is_shortlisted && (
              <span className="inline-flex items-center gap-1 rounded-full bg-brand-600 px-2.5 py-0.5 text-xs font-semibold text-white">
                <Award className="h-3 w-3" />
                AI Shortlist #{headline.shortlist_rank}
              </span>
            )}
            {headline.is_compliant === true && (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700 border border-emerald-200">
                <ShieldCheck className="h-3 w-3" />
                Compliant
              </span>
            )}
            {nonCompliant && (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-xs font-semibold text-rose-700 border border-rose-200">
                <ShieldAlert className="h-3 w-3" />
                Non-Compliant
              </span>
            )}
            {headline.is_favourite && (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800 border border-amber-200">
                Favourite
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={() => onToggleFavourite(headline.id)}
            disabled={toggling}
            title={headline.is_favourite ? "Remove from favourites" : "Star as favourite"}
            className={`shrink-0 rounded-lg p-1.5 transition ${
              headline.is_favourite
                ? "bg-amber-100 text-amber-500 hover:bg-amber-200"
                : "text-slate-400 hover:bg-slate-100 hover:text-amber-500"
            }`}
            aria-label={headline.is_favourite ? "Remove favourite" : "Add favourite"}
          >
            <Star className={`h-4 w-4 ${headline.is_favourite ? "fill-amber-400" : ""}`} />
          </button>
        </div>

        <h3 className="mt-3 text-base font-semibold leading-snug text-slate-900">
          {headline.headline_text}
        </h3>

        <div className="mt-2 flex items-center gap-2">
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full rounded-full ${
                overLimit ? "bg-rose-500" : headline.character_count >= 28 ? "bg-amber-500" : "bg-brand-500"
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
          <span
            className={`text-xs font-semibold tabular-nums ${
              overLimit ? "text-rose-600" : "text-slate-500"
            }`}
          >
            {headline.character_count}/30
          </span>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-2.5 text-center border border-slate-100">
          <div>
            <div className="text-[11px] font-medium text-slate-500">Customer</div>
            <div className="text-sm font-bold text-slate-900">
              {headline.customer_score ?? "—"}
              <span className="text-xs font-normal text-slate-400">/10</span>
            </div>
          </div>
          <div className="border-x border-slate-200">
            <div className="text-[11px] font-medium text-slate-500">Brand</div>
            <div className="text-sm font-bold text-slate-900">
              {headline.brand_score ?? "—"}
              <span className="text-xs font-normal text-slate-400">/10</span>
            </div>
          </div>
          <div>
            <div className="text-[11px] font-medium text-slate-500">Combined</div>
            <div className="text-sm font-bold text-brand-700">
              {headline.combined_score !== null ? headline.combined_score.toFixed(1) : "—"}
            </div>
          </div>
        </div>
      </div>

      <div className="mt-3 space-y-2 text-xs text-slate-600">
        {headline.customer_reason && (
          <div>
            <span className="font-semibold text-slate-800">Customer:</span> {headline.customer_reason}
          </div>
        )}
        {headline.brand_reason && (
          <div className={nonCompliant ? "text-rose-700" : ""}>
            <span className="font-semibold text-slate-800">Brand:</span> {headline.brand_reason}
          </div>
        )}
        {headline.is_shortlisted && headline.moderator_reason && (
          <div className="rounded-lg border border-brand-100 bg-brand-50/60 p-2 text-brand-900">
            <span className="font-semibold">Moderator:</span> {headline.moderator_reason}
          </div>
        )}
      </div>
    </article>
  );
}
