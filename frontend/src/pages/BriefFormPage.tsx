import { FormEvent, useState } from "react";
import { Play, Save } from "lucide-react";
import { AgentProgress } from "../components/AgentProgress";
import type { BriefCreatePayload } from "../types";

interface BriefFormPageProps {
  onSubmitBrief: (payload: BriefCreatePayload, autoRun: boolean) => Promise<void>;
  onCancel: () => void;
  submitting: boolean;
  running: boolean;
  error: string | null;
}

const EMPTY_FORM: BriefCreatePayload = {
  client_name: "",
  product_name: "",
  product_description: "",
  target_audience: "",
  audience_location: "",
  key_benefits: "",
  brand_voice: "",
  brand_rules: "",
};

const EXAMPLE_BRIEF: BriefCreatePayload = {
  client_name: "UrbanNest Interiors",
  product_name: "Smart Home Interior Design",
  product_description:
    "End-to-end residential interior design for apartments and compact urban homes, including modular kitchens, storage solutions, lighting, and custom furniture.",
  target_audience: "Homeowners aged 28–45 seeking practical, modern upgrades for urban apartments.",
  audience_location: "Pune, India",
  key_benefits: "Space optimization, modern design, functional interiors.",
  brand_voice: "Modern, practical, trustworthy.",
  brand_rules:
    "No discounts. No superlatives. No guaranteed completion dates. Avoid aggressive sales language. Do not mention competitors.",
};

export function BriefFormPage({
  onSubmitBrief,
  onCancel,
  submitting,
  running,
  error,
}: BriefFormPageProps) {
  const [form, setForm] = useState<BriefCreatePayload>(EMPTY_FORM);
  const [validationError, setValidationError] = useState<string | null>(null);

  const update = (field: keyof BriefCreatePayload, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setValidationError(null);
  };

  const validate = (): boolean => {
    const missing = (Object.keys(form) as Array<keyof BriefCreatePayload>).filter(
      (k) => !form[k].trim()
    );
    if (missing.length > 0) {
      setValidationError("Please fill in all required campaign brief fields before running.");
      return false;
    }
    return true;
  };

  const handleSubmit = async (e: FormEvent, autoRun: boolean) => {
    e.preventDefault();
    if (!validate()) return;
    await onSubmitBrief(
      {
        client_name: form.client_name.trim(),
        product_name: form.product_name.trim(),
        product_description: form.product_description.trim(),
        target_audience: form.target_audience.trim(),
        audience_location: form.audience_location.trim(),
        key_benefits: form.key_benefits.trim(),
        brand_voice: form.brand_voice.trim(),
        brand_rules: form.brand_rules.trim(),
      },
      autoRun
    );
  };

  if (running) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <AgentProgress activeLabel={`Running AI Panel for ${form.client_name || "New Campaign"}`} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            New Campaign Brief
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Provide clear product facts and strict brand rules. All 4 AI agents will collaborate on this brief.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setForm(EXAMPLE_BRIEF);
            setValidationError(null);
          }}
          className="rounded-lg border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
        >
          Fill Example Brief
        </button>
      </div>

      {(validationError || error) && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {validationError || error}
        </div>
      )}

      <form
        onSubmit={(e) => handleSubmit(e, true)}
        className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid gap-5 sm:grid-cols-2">
          <Field
            label="Client Name"
            value={form.client_name}
            onChange={(v) => update("client_name", v)}
            placeholder="e.g., UrbanNest Interiors"
            required
          />
          <Field
            label="Product or Service Name"
            value={form.product_name}
            onChange={(v) => update("product_name", v)}
            placeholder="e.g., Smart Home Interior Design"
            required
          />
        </div>

        <TextAreaField
          label="Product Description"
          value={form.product_description}
          onChange={(v) => update("product_description", v)}
          placeholder="Describe what the product or service actually includes. Agents are instructed not to invent features."
          rows={3}
          required
        />

        <div className="grid gap-5 sm:grid-cols-2">
          <Field
            label="Target Audience"
            value={form.target_audience}
            onChange={(v) => update("target_audience", v)}
            placeholder="e.g., Homeowners aged 28–45 seeking practical upgrades"
            required
          />
          <Field
            label="Audience Location"
            value={form.audience_location}
            onChange={(v) => update("audience_location", v)}
            placeholder="e.g., Pune, India"
            required
          />
        </div>

        <TextAreaField
          label="Key Customer Benefits"
          value={form.key_benefits}
          onChange={(v) => update("key_benefits", v)}
          placeholder="e.g., Space optimization, modern design, functional interiors"
          rows={2}
          required
        />

        <Field
          label="Brand Voice"
          value={form.brand_voice}
          onChange={(v) => update("brand_voice", v)}
          placeholder="e.g., Modern, practical, trustworthy"
          required
        />

        <div>
          <TextAreaField
            label="Brand Restrictions / Rules"
            value={form.brand_rules}
            onChange={(v) => update("brand_rules", v)}
            placeholder="e.g., No discounts. No superlatives. No guaranteed results. Avoid aggressive sales language. Do not mention competitors."
            rows={3}
            required
          />
          <p className="mt-1.5 text-xs text-slate-500">
            Tip: Explicit rules like “No discounts”, “No guaranteed results”, or “Do not mention competitors” are strictly enforced by the Brand Manager and Moderator agents.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-3 border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={submitting}
            onClick={(e) => handleSubmit(e, false)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            Save Draft
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700 disabled:opacity-60"
          >
            <Play className="h-4 w-4" />
            Run AI Panel
          </button>
        </div>
      </form>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  required?: boolean;
}) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-800">
        {label} {required && <span className="text-rose-500">*</span>}
      </span>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        required={required}
        className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
      />
    </label>
  );
}

function TextAreaField({
  label,
  value,
  onChange,
  placeholder,
  rows,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  rows: number;
  required?: boolean;
}) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-800">
        {label} {required && <span className="text-rose-500">*</span>}
      </span>
      <textarea
        value={value}
        rows={rows}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        required={required}
        className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
      />
    </label>
  );
}
