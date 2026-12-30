import { ArrowLeft, Plus, Sparkles } from "lucide-react";

interface HeaderProps {
  onGoHome: () => void;
  onNewCampaign: () => void;
  showBack?: boolean;
  subtitle?: string;
}

export function Header({ onGoHome, onNewCampaign, showBack = false, subtitle }: HeaderProps) {
  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <div className="flex items-center gap-3 min-w-0">
          {showBack && (
            <button
              type="button"
              onClick={onGoHome}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
              aria-label="Back to dashboard"
            >
              <ArrowLeft className="h-4 w-4" />
              <span className="hidden sm:inline">Dashboard</span>
            </button>
          )}
          <button
            type="button"
            onClick={onGoHome}
            className="flex items-center gap-2.5 text-left min-w-0"
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="truncate text-base font-semibold tracking-tight text-slate-900">
                Ad Copy Brainstorm Panel
              </div>
              <div className="truncate text-xs text-slate-500">
                {subtitle || "4-Agent Google Ads Copy Workspace"}
              </div>
            </div>
          </button>
        </div>

        <button
          type="button"
          onClick={onNewCampaign}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          <span>New Campaign</span>
        </button>
      </div>
    </header>
  );
}
