import { useState } from "react";
import { AlertTriangle, CheckCircle2, ShieldCheck } from "lucide-react";
import { validateCopyLive } from "../services/api";
import type { ValidateCheckResult } from "../types";

export function ValidationTester() {
  const [kind, setKind] = useState<"headline" | "description">("headline");
  const [text, setText] = useState("Modern Apartment Interiors Pune!");
  const [result, setResult] = useState<ValidateCheckResult | null>(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const maxLen = kind === "headline" ? 30 : 90;
  const currentLen = text.trim().length;
  const overLimit = currentLen > maxLen;

  const handleCheck = async () => {
    setChecking(true);
    setError(null);
    try {
      const res = await validateCopyLive(text, kind);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation request failed.");
    } finally {
      setChecking(false);
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-brand-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Python Character Validation Demo
          </h2>
        </div>
        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-medium">
          <button
            type="button"
            onClick={() => {
              setKind("headline");
              setResult(null);
            }}
            className={`rounded-md px-2.5 py-1 transition ${
              kind === "headline" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
            }`}
          >
            Headline (30)
          </button>
          <button
            type="button"
            onClick={() => {
              setKind("description");
              setResult(null);
            }}
            className={`rounded-md px-2.5 py-1 transition ${
              kind === "description" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
            }`}
          >
            Description (90)
          </button>
        </div>
      </div>

      <p className="mt-1 text-xs text-slate-500">
        Test any copy against the backend Python validator (<code>POST /api/validate-check</code>).
        The pre-filled headline is 32 characters to demonstrate rejection without truncation.
      </p>

      <div className="mt-3 flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <input
            type="text"
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setResult(null);
            }}
            placeholder={kind === "headline" ? "Enter a Google Ads headline..." : "Enter a description..."}
            className={`w-full rounded-lg border px-3 py-2 pr-16 text-sm outline-none transition ${
              overLimit
                ? "border-rose-300 bg-rose-50/40 focus:border-rose-500"
                : "border-slate-300 focus:border-brand-500"
            }`}
          />
          <span
            className={`absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold ${
              overLimit ? "text-rose-600" : "text-slate-500"
            }`}
          >
            {currentLen}/{maxLen}
          </span>
        </div>
        <button
          type="button"
          onClick={handleCheck}
          disabled={checking}
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:opacity-60"
        >
          {checking ? "Checking..." : "Validate in Python"}
        </button>
      </div>

      {error && (
        <p className="mt-2 text-xs text-rose-600">{error}</p>
      )}

      {result && (
        <div
          className={`mt-3 flex items-start gap-2.5 rounded-xl border p-3 text-sm ${
            result.is_valid
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-rose-200 bg-rose-50 text-rose-800"
          }`}
        >
          {result.is_valid ? (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          ) : (
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          )}
          <div>
            <span className="font-semibold">
              {result.is_valid ? "Accepted" : "Rejected by Python validator"}
            </span>{" "}
            ({result.character_count}/{result.max_length} characters)
            {result.reason ? ` — ${result.reason}` : ""}
          </div>
        </div>
      )}
    </section>
  );
}
