export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "USER" | "ADMIN";
  is_active: boolean;
  email_verified: boolean;
  preferred_language: "en" | "ta";
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface UploadSummary {
  id: string;
  original_filename: string;
  mime_type: string;
  file_extension: string;
  file_size_bytes: number;
  page_count: number;
  status: string;
  error_code?: string | null;
  error_message?: string | null;
  report_date?: string | null;
  report_type_detected?: string | null;
  patient_age_display?: string | null;
  patient_sex_display?: string | null;
  lab_name_display?: string | null;
  is_synthetic: boolean;
  verified_at?: string | null;
  created_at: string;
}

export interface ReportResultView {
  id: string;
  canonical_name?: string | null;
  raw_test_name: string;
  value_text?: string | null;
  value_numeric?: number | null;
  unit?: string | null;
  reference_low?: number | null;
  reference_high?: number | null;
  reference_text?: string | null;
  specimen?: string | null;
  method?: string | null;
  source_page?: number | null;
  confidence: number;
  status: "OK" | "NEEDS_REVIEW" | "MISSING" | string;
  range_status: string;
  range_message: string;
  is_verified: boolean;
  verified_at?: string | null;
}

export interface ReportDetailResponse {
  upload: UploadSummary;
  results: ReportResultView[];
  disclaimer: string;
  unrecognized_warning?: string | null;
}

export interface ExtractionRowDTO {
  id?: string | null;
  canonical_name?: string | null;
  raw_test_name: string;
  value_text?: string | null;
  value_numeric?: number | null;
  unit?: string | null;
  reference_low?: number | null;
  reference_high?: number | null;
  reference_text?: string | null;
  specimen?: string | null;
  method?: string | null;
  source_page?: number | null;
  confidence: number;
  status: string;
  is_verified: boolean;
}

export interface ExtractionDetailResponse {
  upload_id: string;
  upload_status: string;
  page_count: number;
  report_date?: string | null;
  report_type_detected?: string | null;
  patient_age_display?: string | null;
  patient_sex_display?: string | null;
  lab_name_display?: string | null;
  parser_name?: string | null;
  parser_version?: string | null;
  extraction_method?: string | null;
  quality_metrics: {
    has_blur_warning?: boolean;
    warnings?: string[];
    method?: string;
  };
  overall_confidence: number;
  unrecognized_report: boolean;
  rows: ExtractionRowDTO[];
  disclaimer: string;
}

export interface AvailableTestItem {
  canonical_name: string;
  display_name: string;
  report_type_code?: string | null;
  confirmed_count: number;
  latest_unit?: string | null;
}

export interface TrendPoint {
  upload_id: string;
  report_date: string;
  value: number | null;
  raw_value_text?: string | null;
  unit?: string | null;
  original_unit?: string | null;
  converted: boolean;
  unit_mismatch: boolean;
  reference_low?: number | null;
  reference_high?: number | null;
  reference_text?: string | null;
  range_status: string;
  range_message: string;
  is_outlier?: boolean | null;
  outlier_rank_score?: number | null;
  outlier_label?: string | null;
}

export interface TrendResponse {
  canonical_name: string;
  display_name: string;
  comparison_unit?: string | null;
  point_count: number;
  has_enough_for_trend: boolean;
  trend_direction: "increased" | "decreased" | "stable" | "insufficient_data";
  percent_change?: number | null;
  change_message: string;
  unit_mismatch_detected: boolean;
  unit_mismatch_message?: string | null;
  outlier_status: string;
  outlier_message: string;
  min_outlier_samples: number;
  points: TrendPoint[];
  disclaimer: string;
}

export interface AdminDashboardStats {
  total_users: number;
  active_users: number;
  total_uploads: number;
  uploads_today: number;
  ocr_success_rate: number;
  needs_review_rate: number;
  failed_upload_reasons: Record<string, number>;
  uploads_by_day: { date: string; count: number }[];
  disclaimer: string;
}
