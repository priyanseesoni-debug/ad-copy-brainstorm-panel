export type AgentName =
  | "copywriter"
  | "customer_persona"
  | "brand_manager"
  | "moderator";

export type BriefStatus = "draft" | "running" | "completed" | "failed";

export interface BriefCreatePayload {
  client_name: string;
  product_name: string;
  product_description: string;
  target_audience: string;
  audience_location: string;
  key_benefits: string;
  brand_voice: string;
  brand_rules: string;
}

export interface BriefSummary {
  id: number;
  client_name: string;
  product_name: string;
  audience_location: string;
  status: BriefStatus;
  failed_agent: string | null;
  error_message: string | null;
  created_at: string;
  headline_count: number;
  valid_headline_count: number;
  rejected_headline_count: number;
  shortlisted_count: number;
  favourite_count: number;
}

export interface BriefDetail {
  id: number;
  client_name: string;
  product_name: string;
  product_description: string;
  target_audience: string;
  audience_location: string;
  key_benefits: string;
  brand_voice: string;
  brand_rules: string;
  status: BriefStatus;
  failed_agent: string | null;
  error_message: string | null;
  customer_persona_profile: string | null;
  created_at: string;
}

export interface HeadlineResult {
  id: number;
  brief_id: number;
  headline_text: string;
  character_count: number;
  is_valid: boolean;
  validation_reason: string | null;
  is_favourite: boolean;
  created_at: string;
  customer_score: number | null;
  customer_reason: string | null;
  brand_score: number | null;
  brand_reason: string | null;
  is_compliant: boolean | null;
  combined_score: number | null;
  is_shortlisted: boolean;
  shortlist_rank: number | null;
  moderator_reason: string | null;
}

export interface AdDescription {
  id: number;
  brief_id: number;
  headline_id: number | null;
  description_text: string;
  character_count: number;
  is_valid: boolean;
  validation_reason: string | null;
  created_at: string;
}

export interface ShortlistItem {
  rank: number;
  headline_id: number;
  headline_text: string;
  character_count: number;
  customer_score: number | null;
  customer_reason: string | null;
  brand_score: number | null;
  brand_reason: string | null;
  combined_score: number | null;
  is_compliant: boolean | null;
  is_favourite: boolean;
  moderator_reason: string;
}

export interface PanelResults {
  brief: BriefDetail;
  headlines: HeadlineResult[];
  rejected_headlines: HeadlineResult[];
  descriptions: AdDescription[];
  rejected_descriptions: AdDescription[];
  shortlist: ShortlistItem[];
  favourites: HeadlineResult[];
}

export interface ValidateCheckResult {
  text: string;
  kind: "headline" | "description";
  character_count: number;
  max_length: number;
  is_valid: boolean;
  reason: string | null;
}

export type ExportScope = "all" | "shortlisted" | "favourites" | "descriptions";
