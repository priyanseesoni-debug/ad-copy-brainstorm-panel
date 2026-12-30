import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Download,
  FileText,
  Play,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { AgentProgress } from "../components/AgentProgress";
import { HeadlineCard } from "../components/HeadlineCard";
import { StatusBadge } from "../components/StatusBadge";
import { getExportCsvUrl } from "../services/api";
import type { AgentName, ExportScope, PanelResults } from "../types";
import { ShortlistPage } from "./ShortlistPage";

type FilterMode = "all" | "shortlisted" | "favourites" | "compliant" | "highest";
type ViewTab = "results" | "shortlist";

interface ResultsBoardPageProps {
  results: PanelResults;
  running: boolean;
  retryingAgent: AgentName | null;
  error: string | null;
  successMessage: string | null;
  onRunPanel: () => void;
  onRetryAgent: (agent: AgentName) => void;
  onToggleFavourite: (headlineId: number) => void;
  togglingId: number | null;
}

export function ResultsBoardPage({
  results,
  running,
  retryingAgent,
  error,
  successMessage,
  onRunPanel,
  onRetryAgent,
  onToggleFavourite,
  togglingId,
}: ResultsBoardPageProps) {
  const { brief, headlines, rejected_headlines, descriptions, rejected_descriptions, shortlist } =
    results;

  const [tab, setTab] = useState<ViewTab>("results");
  const [filter, setFilter] = useState<FilterMode>("all");
  const [sortByScore, setSortByScore] = useState<boolean>(false);
  const [showExportMenu, setShowExportMenu] = useState<boolean>(false);

  const filteredHeadlines = useMemo(() => {
    let list = [...headlines];
    if (filter === "shortlisted") {
      list = list.filter((h) => h.is_shortlisted);
    } else if (filter === "favourites") {
      list = list.filter((h) => h.is_favourite);
    } else if (filter === "compliant") {
      list = list.filter((h) => h.is_compliant === true);
    } else if (filter === "highest") {
      list = [...list].sort((a, b) => (b.combined_score ?? -1) - (a.combined_score ?? -1));
    }

    if (sortByScore && filter !== "highest") {
      list.sort((a, b) => (b.combined_score ?? -1) - (a.combined_score ?? -1));
    }
    return list;
  }, [headlines, filter, sortByScore]);

  const handleExport = (scope: ExportScope) => {
    const url = getExportCsvUrl(brief.id, scope);
    window.open(url, "_blank", "noopener,noreferrer");
    setShowExportMenu(false);
  };

  if (running || retryingAgent) {
    return (
      <div className="mx-auto max-w-4xl">
        <AgentProgress
          activeLabel={
            retryingAgent
              ? `Retrying ${retryingAgent.replace("_", " ")} agent...`
              : `Running AI Panel for ${brief.client_name}`
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Campaign Header */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                {brief.client_name}
              </h1>
              <StatusBadge status={brief.status} />
            </div>
            <p className="text-sm font-medium text-slate-700">
              {brief.product_name} · {brief.audience_location}
            </p>
            <p className="text-xs text-slate-500">
              <span className="font-semibold text-slate-700">Voice:</span> {brief.brand_voice} |{" "}
              <span className="font-semibold text-slate-700">Rules:</span> {brief.brand_rules}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={onRunPanel}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
            >
              <Play className="h-4 w-4" />
              {headlines.length > 0 ? "Re-run AI Panel" : "Run AI Panel"}
            </button>

            {headlines.length > 0 && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setShowExportMenu((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-800 shadow-sm hover:bg-slate-50"
                >
                  <Download className="h-4 w-4" />
                  Export CSV
                </button>
                {showExportMenu && (
                  <div className="absolute right-0 z-30 mt-2 w-52 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg">
                    {(
                      [
                        { scope: "all", label: "All valid headlines" },
                        { scope: "shortlisted", label: "Shortlisted (Top 5)" },
                        { scope: "favourites", label: "Favourite headlines" },
                        { scope: "descriptions", label: "Descriptions only" },
                      ] as const
                    ).map((opt) => (
                      <button
                        key={opt.scope}
                        type="button"
                        onClick={() => handleExport(opt.scope)}
                        className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm text-slate-700 hover:bg-brand-50 hover:text-brand-700"
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {brief.customer_persona_profile && (
          <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-slate-100 bg-slate-50 p-3 text-sm text-slate-700">
            <UserCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
            <div>
              <span className="font-semibold text-slate-900">Generated Customer Persona:</span>{" "}
              {brief.customer_persona_profile}
            </div>
          </div>
        )}
      </section>

      {/* Banners */}
      {successMessage && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
          {successMessage}
        </div>
      )}

      {(error || brief.status === "failed") && (
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900 sm:flex-row sm:items-center">
          <div className="flex items-start gap-2.5">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
            <div>
              <div className="font-semibold">
                Agent failed{brief.failed_agent ? `: ${brief.failed_agent.replace("_", " ")}` : ""}
              </div>
              <p className="mt-0.5 text-rose-800">
                {error || brief.error_message || "An error occurred during AI panel execution."}
              </p>
            </div>
          </div>
          {brief.failed_agent && (
            <button
              type="button"
              onClick={() => onRetryAgent(brief.failed_agent as AgentName)}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Retry {brief.failed_agent.replace("_", " ")}
            </button>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setTab("results")}
            className={`inline-flex items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-semibold transition ${
              tab === "results"
                ? "border-brand-600 text-brand-700"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <Sparkles className="h-4 w-4" />
            Results Board ({headlines.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("shortlist")}
            className={`inline-flex items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-semibold transition ${
              tab === "shortlist"
                ? "border-brand-600 text-brand-700"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <Award className="h-4 w-4" />
            Moderator Shortlist ({shortlist.length})
          </button>
        </div>

        <div className="text-xs text-slate-500 pb-2">
          {rejected_headlines.length > 0 && (
            <span className="font-medium text-rose-600">
              {rejected_headlines.length} rejected by Python validation
            </span>
          )}
        </div>
      </div>

      {tab === "shortlist" ? (
        <ShortlistPage
          items={shortlist}
          onToggleFavourite={onToggleFavourite}
          togglingId={togglingId}
        />
      ) : (
        <div className="space-y-6">
          {/* Empty State */}
          {headlines.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
              <Sparkles className="mx-auto h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-base font-semibold text-slate-900">
                No generated ad copy yet
              </h3>
              <p className="mt-1 text-sm text-slate-500">
                Click &ldquo;Run AI Panel&rdquo; to generate headlines, descriptions, critic scores, and the top 5 shortlist.
              </p>
              <button
                type="button"
                onClick={onRunPanel}
                className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
              >
                <Play className="h-4 w-4" />
                Run AI Panel
              </button>
            </div>
          ) : (
            <>
              {/* Filters & Sort */}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-1.5">
                  {(
                    [
                      { key: "all", label: `All (${headlines.length})` },
                      { key: "shortlisted", label: `Shortlisted (${shortlist.length})` },
                      {
                        key: "favourites",
                        label: `Favourites (${headlines.filter((h) => h.is_favourite).length})`,
                      },
                      {
                        key: "compliant",
                        label: `Brand compliant (${headlines.filter((h) => h.is_compliant === true).length})`,
                      },
                      { key: "highest", label: "Highest scoring" },
                    ] as const
                  ).map((f) => (
                    <button
                      key={f.key}
                      type="button"
                      onClick={() => setFilter(f.key)}
                      className={`rounded-full px-3 py-1.5 text-xs font-medium transition ${
                        filter === f.key
                          ? "bg-slate-900 text-white"
                          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>

                <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600">
                  <input
                    type="checkbox"
                    checked={sortByScore || filter === "highest"}
                    onChange={(e) => setSortByScore(e.target.checked)}
                    className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
                  />
                  Sort by combined score
                </label>
              </div>

              {/* Valid Headline Cards */}
              {filteredHeadlines.length === 0 ? (
                <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
                  No headlines match the selected filter.
                </div>
              ) : (
                <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                  {filteredHeadlines.map((h) => (
                    <HeadlineCard
                      key={h.id}
                      headline={h}
                      onToggleFavourite={onToggleFavourite}
                      toggling={togglingId === h.id}
                    />
                  ))}
                </div>
              )}

              {/* Ad Descriptions (Stretch Goal 1) */}
              {descriptions.length > 0 && (
                <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center gap-2">
                    <FileText className="h-5 w-5 text-brand-600" />
                    <h2 className="text-base font-semibold text-slate-900">
                      Validated Ad Descriptions ({descriptions.length})
                    </h2>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Maximum 90 characters, validated in Python and included in CSV exports.
                  </p>
                  <div className="mt-4 grid gap-3 md:grid-cols-2">
                    {descriptions.map((d) => (
                      <div
                        key={d.id}
                        className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                      >
                        <p className="text-sm text-slate-800">{d.description_text}</p>
                        <div className="mt-2 flex items-center justify-between text-xs">
                          <span className="font-medium text-emerald-700">Valid</span>
                          <span className="font-semibold text-slate-500 tabular-nums">
                            {d.character_count}/90
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {/* Rejected Headlines & Descriptions */}
              {(rejected_headlines.length > 0 || rejected_descriptions.length > 0) && (
                <section className="rounded-2xl border border-rose-200 bg-rose-50/50 p-5">
                  <div className="flex items-center gap-2 text-rose-800">
                    <AlertTriangle className="h-5 w-5" />
                    <h2 className="text-base font-semibold">
                      Rejected by Python Validation (Not Truncated, Not Exported)
                    </h2>
                  </div>
                  <div className="mt-3 space-y-2">
                    {rejected_headlines.map((rh) => (
                      <div
                        key={`rh-${rh.id}`}
                        className="flex flex-col justify-between gap-1 rounded-xl border border-rose-200 bg-white px-4 py-2.5 text-sm sm:flex-row sm:items-center"
                      >
                        <div>
                          <span className="font-medium text-slate-900">{rh.headline_text}</span>
                          <div className="text-xs text-rose-600">{rh.validation_reason}</div>
                        </div>
                        <span className="shrink-0 rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-700 tabular-nums">
                          {rh.character_count}/30
                        </span>
                      </div>
                    ))}
                    {rejected_descriptions.map((rd) => (
                      <div
                        key={`rd-${rd.id}`}
                        className="flex flex-col justify-between gap-1 rounded-xl border border-rose-200 bg-white px-4 py-2.5 text-sm sm:flex-row sm:items-center"
                      >
                        <div>
                          <span className="font-medium text-slate-900">{rd.description_text}</span>
                          <div className="text-xs text-rose-600">{rd.validation_reason}</div>
                        </div>
                        <span className="shrink-0 rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-700 tabular-nums">
                          {rd.character_count}/90
                        </span>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
