import type {
  AgentName,
  BriefCreatePayload,
  BriefDetail,
  BriefSummary,
  ExportScope,
  PanelResults,
  ValidateCheckResult,
} from "../types";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  agent?: string;

  constructor(message: string, status: number, agent?: string) {
    super(message);
    this.status = status;
    this.agent = agent;
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed with status ${res.status}`;
    let agent: string | undefined;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (body?.detail && typeof body.detail === "object") {
        message = body.detail.message || message;
        agent = body.detail.agent;
      }
    } catch {
      // Fallback to default message
    }
    throw new ApiError(message, res.status, agent);
  }
  return res.json() as Promise<T>;
}

export async function fetchBriefs(): Promise<BriefSummary[]> {
  const res = await fetch(`${API_BASE_URL}/api/briefs`);
  return handleResponse<BriefSummary[]>(res);
}

export async function createBrief(payload: BriefCreatePayload): Promise<BriefDetail> {
  const res = await fetch(`${API_BASE_URL}/api/briefs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<BriefDetail>(res);
}

export async function fetchBriefResults(briefId: number): Promise<PanelResults> {
  const res = await fetch(`${API_BASE_URL}/api/briefs/${briefId}/results`);
  return handleResponse<PanelResults>(res);
}

export async function runPanel(briefId: number): Promise<PanelResults> {
  const res = await fetch(`${API_BASE_URL}/api/briefs/${briefId}/run`, {
    method: "POST",
  });
  return handleResponse<PanelResults>(res);
}

export async function retryAgent(briefId: number, agent: AgentName): Promise<PanelResults> {
  const res = await fetch(`${API_BASE_URL}/api/briefs/${briefId}/retry-agent`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ agent }),
  });
  return handleResponse<PanelResults>(res);
}

export async function toggleFavourite(
  headlineId: number
): Promise<{ id: number; brief_id: number; headline_text: string; is_favourite: boolean }> {
  const res = await fetch(`${API_BASE_URL}/api/headlines/${headlineId}/favourite`, {
    method: "PATCH",
  });
  return handleResponse(res);
}

export function getExportCsvUrl(briefId: number, scope: ExportScope): string {
  return `${API_BASE_URL}/api/briefs/${briefId}/export?scope=${scope}`;
}

export async function validateCopyLive(
  text: string,
  kind: "headline" | "description"
): Promise<ValidateCheckResult> {
  const res = await fetch(`${API_BASE_URL}/api/validate-check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, kind }),
  });
  return handleResponse<ValidateCheckResult>(res);
}
