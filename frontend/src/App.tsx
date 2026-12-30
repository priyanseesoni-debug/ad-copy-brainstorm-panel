import { useState } from "react";
import { Header } from "./components/Header";
import { useBriefs } from "./hooks/useBriefs";
import { BriefFormPage } from "./pages/BriefFormPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ResultsBoardPage } from "./pages/ResultsBoardPage";
import {
  ApiError,
  createBrief,
  fetchBriefResults,
  retryAgent,
  runPanel,
  toggleFavourite,
} from "./services/api";
import type { AgentName, BriefCreatePayload, PanelResults } from "./types";

type Page = "dashboard" | "new" | "campaign";

export function App() {
  const { briefs, loading, error: briefsError, refresh } = useBriefs();

  const [page, setPage] = useState<Page>("dashboard");
  const [activeResults, setActiveResults] = useState<PanelResults | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [running, setRunning] = useState(false);
  const [retryingAgent, setRetryingAgent] = useState<AgentName | null>(null);
  const [togglingId, setTogglingId] = useState<number | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const goDashboard = () => {
    setPage("dashboard");
    setActionError(null);
    setSuccessMessage(null);
    void refresh();
  };

  const goNewCampaign = () => {
    setActionError(null);
    setSuccessMessage(null);
    setPage("new");
  };

  const openBrief = async (briefId: number) => {
    setActionError(null);
    setSuccessMessage(null);
    try {
      const data = await fetchBriefResults(briefId);
      setActiveResults(data);
      setPage("campaign");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to open campaign.");
    }
  };

  const handleSubmitBrief = async (payload: BriefCreatePayload, autoRun: boolean) => {
    setSubmitting(true);
    setActionError(null);
    setSuccessMessage(null);
    try {
      const created = await createBrief(payload);
      if (autoRun) {
        setRunning(true);
        try {
          const results = await runPanel(created.id);
          setActiveResults(results);
          setSuccessMessage(
            `Generated ${results.headlines.length} valid headlines and shortlisted the top ${results.shortlist.length}.`
          );
          setPage("campaign");
        } catch (err) {
          // Even if the LLM fails, open the saved brief so the user sees the failure & retry button
          const fallback = await fetchBriefResults(created.id);
          setActiveResults(fallback);
          setActionError(
            err instanceof ApiError ? err.message : "AI panel execution failed."
          );
          setPage("campaign");
        } finally {
          setRunning(false);
        }
      } else {
        const results = await fetchBriefResults(created.id);
        setActiveResults(results);
        setSuccessMessage("Campaign brief saved as draft.");
        setPage("campaign");
      }
      void refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to save brief.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRunPanel = async () => {
    if (!activeResults) return;
    setRunning(true);
    setActionError(null);
    setSuccessMessage(null);
    try {
      const updated = await runPanel(activeResults.brief.id);
      setActiveResults(updated);
      setSuccessMessage(
        `AI panel complete: ${updated.headlines.length} valid headlines, ${updated.shortlist.length} shortlisted, ${updated.descriptions.length} descriptions.`
      );
      void refresh();
    } catch (err) {
      const message = err instanceof Error ? err.message : "AI panel failed.";
      setActionError(message);
      try {
        const latest = await fetchBriefResults(activeResults.brief.id);
        setActiveResults(latest);
      } catch {
        // ignore secondary fetch error
      }
    } finally {
      setRunning(false);
    }
  };

  const handleRetryAgent = async (agent: AgentName) => {
    if (!activeResults) return;
    setRetryingAgent(agent);
    setActionError(null);
    setSuccessMessage(null);
    try {
      const updated = await retryAgent(activeResults.brief.id, agent);
      setActiveResults(updated);
      setSuccessMessage(`Successfully retried ${agent.replace("_", " ")} agent.`);
      void refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Retry failed.");
      try {
        const latest = await fetchBriefResults(activeResults.brief.id);
        setActiveResults(latest);
      } catch {
        // ignore secondary fetch error
      }
    } finally {
      setRetryingAgent(null);
    }
  };

  const handleToggleFavourite = async (headlineId: number) => {
    if (!activeResults) return;
    setTogglingId(headlineId);
    try {
      await toggleFavourite(headlineId);
      const updated = await fetchBriefResults(activeResults.brief.id);
      setActiveResults(updated);
      void refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to update favourite.");
    } finally {
      setTogglingId(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header
        onGoHome={goDashboard}
        onNewCampaign={goNewCampaign}
        showBack={page !== "dashboard"}
        subtitle={
          page === "campaign" && activeResults
            ? `${activeResults.brief.client_name} · ${activeResults.brief.product_name}`
            : undefined
        }
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 sm:py-8">
        {page === "dashboard" && (
          <DashboardPage
            briefs={briefs}
            loading={loading}
            error={briefsError || actionError}
            onRefresh={() => void refresh()}
            onNewCampaign={goNewCampaign}
            onOpenBrief={(id) => void openBrief(id)}
          />
        )}

        {page === "new" && (
          <BriefFormPage
            onSubmitBrief={handleSubmitBrief}
            onCancel={goDashboard}
            submitting={submitting}
            running={running}
            error={actionError}
          />
        )}

        {page === "campaign" && activeResults && (
          <ResultsBoardPage
            results={activeResults}
            running={running}
            retryingAgent={retryingAgent}
            error={actionError}
            successMessage={successMessage}
            onRunPanel={() => void handleRunPanel()}
            onRetryAgent={(agent) => void handleRetryAgent(agent)}
            onToggleFavourite={(hid) => void handleToggleFavourite(hid)}
            togglingId={togglingId}
          />
        )}
      </main>
    </div>
  );
}

export default App;
