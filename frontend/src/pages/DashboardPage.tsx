import { Award, Calendar, FileText, MapPin, Plus, RefreshCw, Sparkles, Star } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { ValidationTester } from "../components/ValidationTester";
import type { BriefSummary } from "../types";

interface DashboardPageProps {
  briefs: BriefSummary[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
  onNewCampaign: () => void;
  onOpenBrief: (briefId: number) => void;
}

export function DashboardPage({
  briefs,
  loading,
  error,
  onRefresh,
  onNewCampaign,
  onOpenBrief,
}: DashboardPageProps) {
  const totalHeadlines = briefs.reduce((acc, b) => acc + b.valid_headline_count, 0);
  const totalShortlisted = briefs.reduce((acc, b) => acc + b.shortlisted_count, 0);
  const totalFavourites = briefs.reduce((acc, b) => acc + b.favourite_count, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Campaign Workspace
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Brainstorm, evaluate, and shortlist Google Ads copy with four collaborating AI agents.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
          <button
            type="button"
            onClick={onNewCampaign}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            New Campaign
          </button>
        </div>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard icon={FileText} label="Campaign Briefs" value={briefs.length} />
        <StatCard icon={Sparkles} label="Valid Headlines" value={totalHeadlines} />
        <StatCard icon={Award} label="Shortlisted" value={totalShortlisted} accent />
        <StatCard icon={Star} label="Human Favourites" value={totalFavourites} amber />
      </div>

      {/* Briefs List */}
      <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-semibold text-slate-900">Recent Campaign Briefs</h2>
          <span className="text-xs font-medium text-slate-500">{briefs.length} total</span>
        </div>

        {loading && (
          <div className="p-8 text-center text-sm text-slate-500">
            Loading campaigns from PostgreSQL...
          </div>
        )}

        {error && !loading && (
          <div className="m-5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
            <div className="font-semibold">Unable to load campaigns</div>
            <p className="mt-1">{error}</p>
          </div>
        )}

        {!loading && !error && briefs.length === 0 && (
          <div className="p-10 text-center">
            <p className="text-sm font-medium text-slate-900">No campaign briefs yet</p>
            <p className="mt-1 text-sm text-slate-500">
              Create your first brief or run the seed script to populate the 5 sample clients.
            </p>
            <button
              type="button"
              onClick={onNewCampaign}
              className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
            >
              <Plus className="h-4 w-4" />
              Create Campaign Brief
            </button>
          </div>
        )}

        {!loading && !error && briefs.length > 0 && (
          <div className="divide-y divide-slate-100">
            {briefs.map((brief) => {
              const dateStr = new Date(brief.created_at).toLocaleDateString(undefined, {
                year: "numeric",
                month: "short",
                day: "numeric",
              });
              return (
                <div
                  key={brief.id}
                  className="flex flex-col justify-between gap-4 px-5 py-4 transition hover:bg-slate-50/70 md:flex-row md:items-center"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <h3 className="text-base font-semibold text-slate-900">
                        {brief.client_name}
                      </h3>
                      <StatusBadge status={brief.status} />
                    </div>
                    <p className="mt-0.5 text-sm font-medium text-slate-700">
                      {brief.product_name}
                    </p>
                    <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" />
                        {brief.audience_location}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5" />
                        {dateStr}
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-4">
                    <div className="flex items-center gap-4 text-center">
                      <div>
                        <div className="text-sm font-bold text-slate-900">
                          {brief.valid_headline_count}
                        </div>
                        <div className="text-[11px] text-slate-500">Headlines</div>
                      </div>
                      <div>
                        <div className="text-sm font-bold text-brand-700">
                          {brief.shortlisted_count}
                        </div>
                        <div className="text-[11px] text-slate-500">Shortlisted</div>
                      </div>
                      <div>
                        <div className="text-sm font-bold text-amber-600">
                          {brief.favourite_count}
                        </div>
                        <div className="text-[11px] text-slate-500">Favourites</div>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => onOpenBrief(brief.id)}
                      className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-800 shadow-sm transition hover:border-brand-300 hover:text-brand-700"
                    >
                      Open Campaign
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Live Python Validation Demo */}
      <ValidationTester />
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  accent,
  amber,
}: {
  icon: typeof FileText;
  label: string;
  value: number;
  accent?: boolean;
  amber?: boolean;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-500">{label}</span>
        <Icon
          className={`h-4 w-4 ${
            accent ? "text-brand-600" : amber ? "text-amber-500" : "text-slate-400"
          }`}
        />
      </div>
      <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value}</div>
    </div>
  );
}
