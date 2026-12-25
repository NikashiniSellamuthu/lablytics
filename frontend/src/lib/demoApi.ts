/**
 * Browser-only Demo Mode backend simulator backed by localStorage.
 *
 * CRITICAL SAFETY PRINCIPLE:
 * - 100% synthetic, fake demonstration data only.
 * - Strictly non-diagnostic wording + mandatory disclaimer on every response & export.
 * - Never sends data to any external server.
 */
import { DISCLAIMER } from "./constants";

const STORE_KEY = "lablytics_static_demo_store_v1";

interface DemoUser {
  id: string;
  email: string;
  password: string;
  full_name: string;
  role: "USER" | "ADMIN";
  is_active: boolean;
  email_verified: boolean;
  preferred_language: "en" | "ta";
  created_at: string;
}

interface DemoResult {
  id: string;
  canonical_name: string | null;
  raw_test_name: string;
  value_text: string | null;
  value_numeric: number | null;
  unit: string | null;
  reference_low: number | null;
  reference_high: number | null;
  reference_text: string | null;
  specimen: string | null;
  method: string | null;
  source_page: number | null;
  confidence: number;
  status: string;
  is_verified: boolean;
  verified_at: string | null;
}

interface DemoUpload {
  id: string;
  user_id: string;
  original_filename: string;
  mime_type: string;
  file_extension: string;
  file_size_bytes: number;
  page_count: number;
  status: string;
  error_code: string | null;
  error_message: string | null;
  report_date: string | null;
  report_type_detected: string | null;
  patient_age_display: string | null;
  patient_sex_display: string | null;
  lab_name_display: string | null;
  is_synthetic: boolean;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
  preview_data_url?: string | null;
  results: DemoResult[];
}

interface DemoAuditLog {
  id: string;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  reason: string | null;
  ip_address: string | null;
  event_metadata: Record<string, unknown>;
  created_at: string;
}

interface DemoParser {
  id: string;
  code: string;
  display_name: string;
  parser_version: string;
  is_active: boolean;
  updated_at: string;
  tests: {
    id: string;
    canonical_name: string;
    display_name: string;
    default_unit: string;
    synonyms: { id: string; synonym: string; source: string }[];
  }[];
}

interface DemoStore {
  users: DemoUser[];
  uploads: DemoUpload[];
  auditLogs: DemoAuditLog[];
  parsers: DemoParser[];
  models: {
    id: string;
    model_name: string;
    version: string;
    algorithm: string;
    training_data_source: string;
    model_card_path: string;
    is_active: boolean;
    created_at: string;
  }[];
  settings: { key: string; value: unknown; description: string }[];
  activeUserId: string | null;
}

function uid(prefix: string): string {
  return `${prefix}-${Math.random().toString(36).slice(2, 10)}`;
}

function nowIso(): string {
  return new Date().toISOString();
}

function evaluateRange(val: number | null, low: number | null, high: number | null) {
  if (val === null || Number.isNaN(val)) {
    return {
      range_status: "NON_NUMERIC",
      range_message: "Value is non-numeric or missing; range comparison not performed.",
    };
  }
  if (low === null && high === null) {
    return {
      range_status: "NO_REFERENCE_RANGE",
      range_message: "Reference range not provided on this report",
    };
  }
  if (low !== null && val < low) {
    return {
      range_status: "OUTSIDE_LOW",
      range_message: "Below lower bound — value is outside the reference range printed on your report.",
    };
  }
  if (high !== null && val > high) {
    return {
      range_status: "OUTSIDE_HIGH",
      range_message: "Above upper bound — value is outside the reference range printed on your report.",
    };
  }
  return {
    range_status: "WITHIN_RANGE",
    range_message: "Value is within the reference range printed on your report.",
  };
}

function makeResult(
  cname: string | null,
  rawName: string,
  val: number | string | null,
  unit: string | null,
  low: number | null,
  high: number | null,
  verified: boolean,
  confidence = 0.96,
  status?: string
): DemoResult {
  const num = typeof val === "number" ? val : val !== null && !Number.isNaN(Number(val)) ? Number(val) : null;
  const refText =
    low !== null && high !== null
      ? `${low} - ${high}`
      : high !== null
      ? `< ${high}`
      : low !== null
      ? `> ${low}`
      : null;
  const rowStatus =
    status || (!val || !unit || !refText ? "MISSING" : confidence < 0.75 ? "NEEDS_REVIEW" : "OK");
  return {
    id: uid("res"),
    canonical_name: cname,
    raw_test_name: rawName,
    value_text: val === null ? null : String(val),
    value_numeric: num,
    unit,
    reference_low: low,
    reference_high: high,
    reference_text: refText,
    specimen: null,
    method: null,
    source_page: 1,
    confidence,
    status: rowStatus,
    is_verified: verified,
    verified_at: verified ? nowIso() : null,
  };
}

function buildInitialStore(): DemoStore {
  const demoUserId = "user-demo-001";
  const demoAdminId = "user-admin-001";
  const today = new Date();
  const daysAgo = (d: number) => new Date(today.getTime() - d * 86400000).toISOString();

  const uploads: DemoUpload[] = [
    {
      id: "rpt-cbc-001",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_jan.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 28400,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-01-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-01-10T10:00:00.000Z",
      created_at: daysAgo(12),
      updated_at: daysAgo(12),
      results: [
        makeResult("hemoglobin", "Hemoglobin", 13.4, "g/dL", 12.0, 16.0, true),
        makeResult("rbc_count", "RBC Count", 4.6, "million/uL", 4.2, 5.8, true),
        makeResult("wbc_count", "WBC Count", 6400, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 242000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-cbc-002",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_feb.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 29100,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-02-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-02-10T10:00:00.000Z",
      created_at: daysAgo(9),
      updated_at: daysAgo(9),
      results: [
        makeResult("hemoglobin", "Hemoglobin", 13.6, "g/dL", 12.0, 16.0, true),
        makeResult("rbc_count", "RBC Count", 4.7, "million/uL", 4.2, 5.8, true),
        makeResult("wbc_count", "WBC Count", 6700, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 251000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-cbc-003",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_mar_partial.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 26300,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-03-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-03-10T10:00:00.000Z",
      created_at: daysAgo(7),
      updated_at: daysAgo(7),
      // Hemoglobin intentionally absent here to demonstrate trend-line gap preservation.
      results: [
        makeResult("wbc_count", "WBC Count", 6900, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 238000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-cbc-004",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_apr.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 28750,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-04-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-04-10T10:00:00.000Z",
      created_at: daysAgo(5),
      updated_at: daysAgo(5),
      results: [
        makeResult("hemoglobin", "Hemoglobin", 13.5, "g/dL", 12.0, 16.0, true),
        makeResult("rbc_count", "RBC Count", 4.65, "million/uL", 4.2, 5.8, true),
        makeResult("wbc_count", "WBC Count", 6600, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 249000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-cbc-005",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_may.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 28900,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-05-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-05-10T10:00:00.000Z",
      created_at: daysAgo(3),
      updated_at: daysAgo(3),
      results: [
        makeResult("hemoglobin", "Hemoglobin", 13.7, "g/dL", 12.0, 16.0, true),
        makeResult("rbc_count", "RBC Count", 4.72, "million/uL", 4.2, 5.8, true),
        makeResult("wbc_count", "WBC Count", 6850, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 254000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-cbc-006",
      user_id: demoUserId,
      original_filename: "synthetic_cbc_jun_outlier.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 29400,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-06-10",
      report_type_detected: "CBC",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-06-10T10:00:00.000Z",
      created_at: daysAgo(1),
      updated_at: daysAgo(1),
      results: [
        makeResult("hemoglobin", "Hemoglobin", 16.8, "g/dL", 12.0, 16.0, true),
        makeResult("rbc_count", "RBC Count", 4.9, "million/uL", 4.2, 5.8, true),
        makeResult("wbc_count", "WBC Count", 7100, "/uL", 4000, 11000, true),
        makeResult("platelet_count", "Platelet Count", 260000, "/uL", 150000, 450000, true),
      ],
    },
    {
      id: "rpt-kft-001",
      user_id: demoUserId,
      original_filename: "synthetic_kft_sample.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 24100,
      page_count: 1,
      status: "VERIFIED",
      error_code: null,
      error_message: null,
      report_date: "2026-06-12",
      report_type_detected: "KFT",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: "2026-06-12T09:00:00.000Z",
      created_at: daysAgo(1),
      updated_at: daysAgo(1),
      results: [
        makeResult("creatinine", "Serum Creatinine", 0.9, "mg/dL", 0.6, 1.2, true),
        makeResult("urea", "Blood Urea", 26, "mg/dL", 15, 45, true),
        // Missing printed reference range demo
        makeResult("uric_acid", "Uric Acid", 5.2, "mg/dL", null, null, true, 0.94, "OK"),
      ],
    },
    {
      id: "rpt-lipid-pending",
      user_id: demoUserId,
      original_filename: "synthetic_lipid_needs_verify.pdf",
      mime_type: "application/pdf",
      file_extension: "pdf",
      file_size_bytes: 25600,
      page_count: 1,
      status: "NEEDS_VERIFICATION",
      error_code: null,
      error_message: null,
      report_date: "2026-06-20",
      report_type_detected: "LIPID",
      patient_age_display: "30 yrs",
      patient_sex_display: "Not specified",
      lab_name_display: "Synthetic Fixture Lab",
      is_synthetic: true,
      verified_at: null,
      created_at: nowIso(),
      updated_at: nowIso(),
      results: [
        makeResult("total_cholesterol", "Total Cholesterol", 184, "mg/dL", 125, 200, false, 0.96, "OK"),
        makeResult("triglycerides", "Triglycerides", 122, "mg/dL", 50, 150, false, 0.69, "NEEDS_REVIEW"),
        makeResult("hdl_cholesterol", "HDL Cholesterol", 52, "mg/dL", 40, 80, false, 0.92, "OK"),
        makeResult("ldl_cholesterol", "LDL Cholesterol", 108, "mg/dL", null, null, false, 0.88, "MISSING"),
      ],
    },
  ];

  const parsers: DemoParser[] = [
    {
      id: "p-cbc",
      code: "CBC",
      display_name: "Complete Blood Count",
      parser_version: "1.0.0",
      is_active: true,
      updated_at: nowIso(),
      tests: [
        {
          id: "t-hb",
          canonical_name: "hemoglobin",
          display_name: "Hemoglobin",
          default_unit: "g/dL",
          synonyms: [
            { id: "s1", synonym: "Hb", source: "config" },
            { id: "s2", synonym: "HGB", source: "config" },
            { id: "s3", synonym: "Haemoglobin", source: "config" },
          ],
        },
        {
          id: "t-plt",
          canonical_name: "platelet_count",
          display_name: "Platelet Count",
          default_unit: "/uL",
          synonyms: [
            { id: "s4", synonym: "PLT", source: "config" },
            { id: "s5", synonym: "Platelets", source: "config" },
          ],
        },
      ],
    },
    {
      id: "p-kft",
      code: "KFT",
      display_name: "Kidney Function Test",
      parser_version: "1.0.0",
      is_active: true,
      updated_at: nowIso(),
      tests: [
        {
          id: "t-creat",
          canonical_name: "creatinine",
          display_name: "Serum Creatinine",
          default_unit: "mg/dL",
          synonyms: [{ id: "s6", synonym: "S. Creatinine", source: "config" }],
        },
      ],
    },
    {
      id: "p-lft",
      code: "LFT",
      display_name: "Liver Function Test",
      parser_version: "1.0.0",
      is_active: true,
      updated_at: nowIso(),
      tests: [
        {
          id: "t-alt",
          canonical_name: "alt",
          display_name: "ALT (SGPT)",
          default_unit: "U/L",
          synonyms: [{ id: "s7", synonym: "SGPT", source: "config" }],
        },
      ],
    },
    {
      id: "p-lipid",
      code: "LIPID",
      display_name: "Lipid Profile",
      parser_version: "1.0.0",
      is_active: true,
      updated_at: nowIso(),
      tests: [
        {
          id: "t-tc",
          canonical_name: "total_cholesterol",
          display_name: "Total Cholesterol",
          default_unit: "mg/dL",
          synonyms: [{ id: "s8", synonym: "TC", source: "config" }],
        },
      ],
    },
  ];

  return {
    users: [
      {
        id: demoUserId,
        email: "demo@example.com",
        password: "DemoUser123!",
        full_name: "Synthetic Demo User",
        role: "USER",
        is_active: true,
        email_verified: true,
        preferred_language: "en",
        created_at: daysAgo(15),
      },
      {
        id: demoAdminId,
        email: "admin@example.com",
        password: "DemoAdmin123!",
        full_name: "Synthetic Demo Admin",
        role: "ADMIN",
        is_active: true,
        email_verified: true,
        preferred_language: "en",
        created_at: daysAgo(15),
      },
    ],
    uploads,
    auditLogs: [
      {
        id: uid("aud"),
        actor_user_id: demoUserId,
        action: "DEMO_DATA_INITIALIZED",
        resource_type: "system",
        resource_id: "static-demo",
        reason: "Browser-only synthetic dataset seeded for preview.",
        ip_address: "local-browser",
        event_metadata: {},
        created_at: nowIso(),
      },
    ],
    parsers,
    models: [
      {
        id: "mdl-1",
        model_name: "per_user_isolation_forest",
        version: "1.0.0",
        algorithm: "IsolationForest (browser demo ranking)",
        training_data_source: "SYNTHETIC",
        model_card_path: "ml/model_card.md",
        is_active: true,
        created_at: daysAgo(10),
      },
    ],
    settings: [
      { key: "max_upload_size_mb", value: 10, description: "Maximum upload size in MB" },
      { key: "max_pdf_pages", value: 10, description: "Maximum PDF pages per report" },
      { key: "ocr_confidence_threshold", value: 0.75, description: "Confidence threshold before NEEDS_REVIEW" },
      { key: "allowed_formats", value: ["pdf", "png", "jpg", "jpeg"], description: "Allowed file formats" },
      { key: "trend_stability_threshold_pct", value: 5.0, description: "Percent threshold labeled stable" },
      { key: "min_outlier_samples", value: 5, description: "Minimum confirmed reports for outlier comparison" },
    ],
    activeUserId: null,
  };
}

function loadStore(): DemoStore {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (raw) return JSON.parse(raw) as DemoStore;
  } catch {
    // Re-seed below if storage is malformed
  }
  const initial = buildInitialStore();
  saveStore(initial);
  return initial;
}

function saveStore(store: DemoStore): void {
  localStorage.setItem(STORE_KEY, JSON.stringify(store));
}

function sanitizeUser(u: DemoUser) {
  return {
    id: u.id,
    email: u.email,
    full_name: u.full_name,
    role: u.role,
    is_active: u.is_active,
    email_verified: u.email_verified,
    preferred_language: u.preferred_language,
    created_at: u.created_at,
  };
}

function toSummary(u: DemoUpload) {
  const { results: _r, preview_data_url: _p, ...rest } = u;
  return rest;
}

function makePreviewSvgDataUrl(title: string, rows: DemoResult[]): string {
  const lines = rows
    .map(
      (r, idx) =>
        `<text x="28" y="${120 + idx * 28}" font-family="sans-serif" font-size="13" fill="#0f172a">${r.raw_test_name}: ${r.value_text ?? "—"} ${r.unit ?? ""}  (Ref: ${r.reference_text ?? "Not provided"})</text>`
    )
    .join("");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="520" height="360" viewBox="0 0 520 360">
    <rect width="520" height="360" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>
    <text x="28" y="38" font-family="sans-serif" font-size="16" font-weight="bold" fill="#b91c1c">SYNTHETIC - NOT A REAL REPORT</text>
    <text x="28" y="72" font-family="sans-serif" font-size="18" font-weight="bold" fill="#0f766e">${title}</text>
    <line x1="28" y1="88" x2="492" y2="88" stroke="#94a3b8"/>
    ${lines}
    <text x="28" y="330" font-family="sans-serif" font-size="11" fill="#64748b">Browser-only demo preview — LABLYTICS Static Mode</text>
  </svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

function buildMinimalPdfBlob(title: string, lines: string[]): Blob {
  const escapePdf = (s: string) => s.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
  const contentParts = [
    "BT",
    "/F1 14 Tf",
    "48 780 Td",
    `(${escapePdf(title)}) Tj`,
    "/F1 10 Tf",
    "0 -22 Td",
  ];
  for (const line of lines.slice(0, 32)) {
    contentParts.push(`(${escapePdf(line.slice(0, 95))}) Tj`);
    contentParts.push("0 -16 Td");
  }
  contentParts.push("ET");
  const stream = contentParts.join("\n");
  const objects = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
    `4 0 obj << /Length ${stream.length} >> stream\n${stream}\nendstream endobj\n`,
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [0];
  for (const obj of objects) {
    offsets.push(pdf.length);
    pdf += obj;
  }
  const xrefPos = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (let i = 1; i <= objects.length; i++) {
    pdf += `${String(offsets[i]).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer << /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefPos}\n%%EOF`;
  return new Blob([pdf], { type: "application/pdf" });
}

function logAudit(store: DemoStore, actorId: string | null, action: string, resourceType: string, resourceId: string | null, reason: string | null = null) {
  store.auditLogs.unshift({
    id: uid("aud"),
    actor_user_id: actorId,
    action,
    resource_type: resourceType,
    resource_id: resourceId,
    reason,
    ip_address: "local-browser",
    event_metadata: {},
    created_at: nowIso(),
  });
}

function currentUser(store: DemoStore): DemoUser | null {
  if (!store.activeUserId) return null;
  return store.users.find((u) => u.id === store.activeUserId) || null;
}

export async function demoApiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const store = loadStore();
  const method = (options.method || "GET").toUpperCase();
  const [pathname, queryString] = path.split("?");
  const params = new URLSearchParams(queryString || "");
  const bodyObj =
    options.body && typeof options.body === "string"
      ? (JSON.parse(options.body) as Record<string, unknown>)
      : null;

  const fail = (message: string, status: number, code?: string): never => {
    const err = new Error(message) as Error & { status: number; code?: string };
    err.status = status;
    err.code = code;
    throw err;
  };

  // Auth routes
  if (pathname === "/auth/login" && method === "POST") {
    const email = String(bodyObj?.email || "").toLowerCase().trim();
    const password = String(bodyObj?.password || "");
    const user = store.users.find((u) => u.email === email && u.password === password);
    if (!user) fail("Incorrect email or password. Try demo@example.com / DemoUser123!", 401);
    if (!user!.is_active) fail("This account has been deactivated.", 403);
    store.activeUserId = user!.id;
    logAudit(store, user!.id, "USER_LOGIN", "user", user!.id);
    saveStore(store);
    return {
      access_token: `demo-access-${user!.id}`,
      refresh_token: `demo-refresh-${user!.id}`,
      token_type: "bearer",
      expires_in: 3600,
      user: sanitizeUser(user!),
    } as T;
  }

  if (pathname === "/auth/register" && method === "POST") {
    const email = String(bodyObj?.email || "").toLowerCase().trim();
    if (store.users.some((u) => u.email === email)) {
      fail("An account with this email already exists in this browser.", 409);
    }
    const newUser: DemoUser = {
      id: uid("usr"),
      email,
      password: String(bodyObj?.password || ""),
      full_name: String(bodyObj?.full_name || "Demo User"),
      role: "USER",
      is_active: true,
      email_verified: true,
      preferred_language: "en",
      created_at: nowIso(),
    };
    store.users.push(newUser);
    store.activeUserId = newUser.id;
    logAudit(store, newUser.id, "USER_REGISTER", "user", newUser.id);
    saveStore(store);
    return {
      access_token: `demo-access-${newUser.id}`,
      refresh_token: `demo-refresh-${newUser.id}`,
      token_type: "bearer",
      expires_in: 3600,
      user: sanitizeUser(newUser),
    } as T;
  }

  if (pathname === "/auth/logout" && method === "POST") {
    store.activeUserId = null;
    saveStore(store);
    return { message: "Logged out.", disclaimer: DISCLAIMER } as T;
  }

  const user = currentUser(store);
  if (!user) fail("Authentication required", 401);

  if (pathname === "/me" && method === "GET") return sanitizeUser(user!) as T;

  if (pathname === "/me/preferences" && method === "PATCH") {
    user!.preferred_language = (bodyObj?.preferred_language as "en" | "ta") || "en";
    if (bodyObj?.full_name) user!.full_name = String(bodyObj.full_name);
    saveStore(store);
    return sanitizeUser(user!) as T;
  }

  if (pathname === "/me/change-password" && method === "POST") {
    if (user!.password !== String(bodyObj?.current_password || "")) {
      fail("Current password is incorrect.", 400);
    }
    user!.password = String(bodyObj?.new_password || "");
    logAudit(store, user!.id, "PASSWORD_CHANGED", "user", user!.id);
    saveStore(store);
    return { message: "Password updated (browser demo storage).", disclaimer: DISCLAIMER } as T;
  }

  // Reports
  if (pathname === "/reports" && method === "GET") {
    let items = store.uploads.filter((u) => u.user_id === user!.id);
    const search = (params.get("search") || "").toLowerCase().trim();
    const rType = (params.get("report_type") || "").toUpperCase();
    const dateFrom = params.get("date_from") || "";
    if (rType) items = items.filter((u) => u.report_type_detected === rType);
    if (dateFrom) items = items.filter((u) => (u.report_date || "") >= dateFrom);
    if (search) {
      items = items.filter(
        (u) =>
          u.original_filename.toLowerCase().includes(search) ||
          (u.report_type_detected || "").toLowerCase().includes(search)
      );
    }
    items.sort((a, b) => (b.report_date || b.created_at).localeCompare(a.report_date || a.created_at));
    return { items: items.map(toSummary), total: items.length, disclaimer: DISCLAIMER } as T;
  }

  if (pathname === "/reports" && method === "POST") {
    const fd = options.body instanceof FormData ? options.body : null;
    const file = fd?.get("file") as File | null;
    const reportDate = (fd?.get("report_date") as string) || new Date().toISOString().slice(0, 10);
    const labName = (fd?.get("lab_name") as string) || "Demo Browser Upload";
    const fname = file?.name || "synthetic_upload.pdf";
    const ext = fname.split(".").pop()?.toLowerCase() || "pdf";

    let previewUrl: string | null = null;
    if (file && file.type.startsWith("image/")) {
      previewUrl = await new Promise<string | null>((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(typeof reader.result === "string" ? reader.result : null);
        reader.onerror = () => resolve(null);
        reader.readAsDataURL(file);
      });
    }

    const newUpload: DemoUpload = {
      id: uid("rpt"),
      user_id: user!.id,
      original_filename: fname,
      mime_type: file?.type || "application/pdf",
      file_extension: ext,
      file_size_bytes: file?.size || 1024,
      page_count: 1,
      status: "NEEDS_VERIFICATION",
      error_code: null,
      error_message: null,
      report_date: reportDate,
      report_type_detected: "CBC",
      patient_age_display: null,
      patient_sex_display: null,
      lab_name_display: labName,
      is_synthetic: true,
      verified_at: null,
      created_at: nowIso(),
      updated_at: nowIso(),
      preview_data_url: previewUrl,
      results: [
        makeResult("hemoglobin", "Hemoglobin", 14.1, "g/dL", 12.0, 16.0, false, 0.91, "NEEDS_REVIEW"),
        makeResult("wbc_count", "WBC Count", 6750, "/uL", 4000, 11000, false, 0.72, "NEEDS_REVIEW"),
        makeResult("platelet_count", "Platelet Count", 248000, "/uL", null, null, false, 0.85, "MISSING"),
      ],
    };
    store.uploads.unshift(newUpload);
    logAudit(store, user!.id, "REPORT_UPLOAD", "upload", newUpload.id, "Browser-only demo upload");
    saveStore(store);
    return {
      upload: toSummary(newUpload),
      message: "Demo mode: sample extracted rows created locally for verification.",
      disclaimer: DISCLAIMER,
    } as T;
  }

  const reportMatch = pathname.match(/^\/reports\/([^/]+)$/);
  if (reportMatch) {
    const id = reportMatch[1];
    const idx = store.uploads.findIndex((u) => u.id === id && u.user_id === user!.id);
    if (idx === -1) fail("Report not found.", 404);
    if (method === "DELETE") {
      store.uploads.splice(idx, 1);
      logAudit(store, user!.id, "REPORT_DELETE", "upload", id);
      saveStore(store);
      return { message: "Report deleted from browser storage.", disclaimer: DISCLAIMER } as T;
    }
    const rpt = store.uploads[idx];
    return {
      upload: toSummary(rpt),
      results: rpt.results.map((r) => ({
        ...r,
        ...evaluateRange(r.value_numeric, r.reference_low, r.reference_high),
      })),
      disclaimer: DISCLAIMER,
      unrecognized_warning:
        rpt.report_type_detected === "GENERIC"
          ? "Report type not recognized. Please verify or enter values manually."
          : null,
    } as T;
  }

  const extractMatch = pathname.match(/^\/reports\/([^/]+)\/extraction$/);
  if (extractMatch && method === "GET") {
    const rpt = store.uploads.find((u) => u.id === extractMatch[1] && u.user_id === user!.id);
    if (!rpt) fail("Report not found.", 404);
    return {
      upload_id: rpt!.id,
      upload_status: rpt!.status,
      page_count: rpt!.page_count,
      report_date: rpt!.report_date,
      report_type_detected: rpt!.report_type_detected,
      patient_age_display: rpt!.patient_age_display,
      patient_sex_display: rpt!.patient_sex_display,
      lab_name_display: rpt!.lab_name_display,
      parser_name: "demo_browser_parser",
      parser_version: "1.0.0",
      extraction_method: "demo_synthetic",
      quality_metrics: {
        has_blur_warning: false,
        warnings: ["Static Demo Mode: real server-side OCR requires a backend server."],
        method: "demo_synthetic",
      },
      overall_confidence: 0.88,
      unrecognized_report: rpt!.report_type_detected === "GENERIC",
      rows: rpt!.results,
      disclaimer: DISCLAIMER,
    } as T;
  }

  const verifyMatch = pathname.match(/^\/reports\/([^/]+)\/extraction\/verify$/);
  if (verifyMatch && method === "PUT") {
    const rpt = store.uploads.find((u) => u.id === verifyMatch[1] && u.user_id === user!.id);
    if (!rpt) fail("Report not found.", 404);
    const rows = (bodyObj?.rows as Partial<DemoResult>[]) || [];
    const now = nowIso();
    if (bodyObj?.report_date) rpt!.report_date = String(bodyObj.report_date);
    if (bodyObj?.report_type_detected) rpt!.report_type_detected = String(bodyObj.report_type_detected);
    rpt!.results = rows.map((r) => {
      const low = r.reference_low ?? null;
      const high = r.reference_high ?? null;
      return makeResult(
        r.canonical_name ?? null,
        r.raw_test_name || "Unnamed Test",
        r.value_text ?? null,
        r.unit ?? null,
        low,
        high,
        true,
        1.0,
        r.value_text && r.unit ? "OK" : "MISSING"
      );
    });
    rpt!.status = "VERIFIED";
    rpt!.verified_at = now;
    rpt!.updated_at = now;
    logAudit(store, user!.id, "EXTRACTION_VERIFIED", "upload", rpt!.id);
    saveStore(store);
    return {
      upload_id: rpt!.id,
      status: "VERIFIED",
      verified_at: now,
      verified_row_count: rpt!.results.length,
      message: "Verified values saved in browser storage.",
      disclaimer: DISCLAIMER,
    } as T;
  }

  // Results & Trends
  if (pathname === "/results/tests" && method === "GET") {
    const verified = store.uploads.filter((u) => u.user_id === user!.id && u.status === "VERIFIED");
    const agg: Record<string, { canonical_name: string; display_name: string; report_type_code: string | null; confirmed_count: number; latest_unit: string | null }> = {};
    for (const u of verified) {
      for (const r of u.results) {
        if (!r.canonical_name) continue;
        if (!agg[r.canonical_name]) {
          agg[r.canonical_name] = {
            canonical_name: r.canonical_name,
            display_name: r.raw_test_name,
            report_type_code: u.report_type_detected,
            confirmed_count: 0,
            latest_unit: r.unit,
          };
        }
        agg[r.canonical_name].confirmed_count += 1;
      }
    }
    return { tests: Object.values(agg), disclaimer: DISCLAIMER } as T;
  }

  if (pathname === "/results/trends" && method === "GET") {
    const cname = (params.get("test") || "").toLowerCase();
    const verified = store.uploads
      .filter((u) => u.user_id === user!.id && u.status === "VERIFIED")
      .sort((a, b) => (a.report_date || a.created_at).localeCompare(b.report_date || b.created_at));
    const firstIdx = verified.findIndex((u) => u.results.some((r) => r.canonical_name === cname));
    let lastIdx = -1;
    for (let i = verified.length - 1; i >= 0; i--) {
      if (verified[i].results.some((r) => r.canonical_name === cname)) {
        lastIdx = i;
        break;
      }
    }
    if (firstIdx === -1) {
      return {
        canonical_name: cname,
        display_name: cname.replace(/_/g, " "),
        comparison_unit: null,
        point_count: 0,
        has_enough_for_trend: false,
        trend_direction: "insufficient_data",
        percent_change: null,
        change_message: "Upload another report to see trends.",
        unit_mismatch_detected: false,
        outlier_status: "INSUFFICIENT_DATA",
        outlier_message: "Not enough data for statistical comparison.",
        min_outlier_samples: 5,
        points: [],
        disclaimer: DISCLAIMER,
      } as T;
    }

    const slice = verified.slice(firstIdx, lastIdx + 1);
    const points = slice.map((u) => {
      const r = u.results.find((item) => item.canonical_name === cname);
      if (!r) {
        return {
          upload_id: u.id,
          report_date: u.report_date || u.created_at.slice(0, 10),
          value: null,
          raw_value_text: null,
          unit: null,
          original_unit: null,
          converted: false,
          unit_mismatch: false,
          reference_low: null,
          reference_high: null,
          reference_text: null,
          range_status: "MISSING_IN_REPORT",
          range_message: "Test absent from this report.",
          is_outlier: null,
          outlier_rank_score: null,
          outlier_label: null,
        };
      }
      const ev = evaluateRange(r.value_numeric, r.reference_low, r.reference_high);
      return {
        upload_id: u.id,
        report_date: u.report_date || u.created_at.slice(0, 10),
        value: r.value_numeric,
        raw_value_text: r.value_text,
        unit: r.unit,
        original_unit: r.unit,
        converted: false,
        unit_mismatch: false,
        reference_low: r.reference_low,
        reference_high: r.reference_high,
        reference_text: r.reference_text,
        ...ev,
        is_outlier: null as boolean | null,
        outlier_rank_score: null as number | null,
        outlier_label: null as string | null,
      };
    });

    const numericPts = points.filter((p) => p.value !== null);
    const comparisonUnit = numericPts[numericPts.length - 1]?.unit || null;
    const hasEnough = numericPts.length >= 2;
    let dir = "insufficient_data";
    let pct: number | null = null;
    let changeMsg = "Upload another report to see trends.";
    if (hasEnough) {
      const prev = numericPts[numericPts.length - 2].value!;
      const curr = numericPts[numericPts.length - 1].value!;
      pct = prev !== 0 ? Math.round(((curr - prev) / Math.abs(prev)) * 10000) / 100 : null;
      if (pct === null || Math.abs(pct) <= 5) {
        dir = "stable";
        changeMsg = "Latest value is stable compared with your previous report (within ±5%).";
      } else if (pct > 0) {
        dir = "increased";
        changeMsg = `Latest value differs from your previous reports (increased by ${Math.abs(pct)}%).`;
      } else {
        dir = "decreased";
        changeMsg = `Latest value differs from your previous reports (decreased by ${Math.abs(pct)}%).`;
      }
    }

    let outlierStatus = "INSUFFICIENT_DATA";
    let outlierMsg = "Not enough data for statistical comparison.";
    if (numericPts.length >= 5) {
      outlierStatus = "OK";
      const vals = numericPts.map((p) => p.value!);
      const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
      const sd = Math.sqrt(vals.reduce((a, b) => a + (b - mean) ** 2, 0) / vals.length) || 1;
      const zs = vals.map((v) => Math.abs(v - mean) / sd);
      const maxZ = Math.max(...zs);
      let anyOut = false;
      numericPts.forEach((pt, i) => {
        const isOut = zs[i] > 1.75;
        if (isOut) anyOut = true;
        pt.is_outlier = isOut;
        pt.outlier_rank_score = Math.round((zs[i] / (maxZ || 1)) * 1000) / 1000;
        pt.outlier_label = isOut
          ? "Statistical outlier compared with your previous values."
          : "Within typical variation of your previous values.";
      });
      outlierMsg = anyOut
        ? "Statistical outlier compared with your previous values."
        : "Within typical variation of your previous values.";
    }

    const displayName =
      verified
        .flatMap((u) => u.results)
        .find((r) => r.canonical_name === cname)?.raw_test_name || cname.replace(/_/g, " ");

    return {
      canonical_name: cname,
      display_name: displayName,
      comparison_unit: comparisonUnit,
      point_count: numericPts.length,
      has_enough_for_trend: hasEnough,
      trend_direction: dir,
      percent_change: pct,
      change_message: changeMsg,
      unit_mismatch_detected: false,
      unit_mismatch_message: null,
      outlier_status: outlierStatus,
      outlier_message: outlierMsg,
      min_outlier_samples: 5,
      points,
      disclaimer: DISCLAIMER,
    } as T;
  }

  // Admin routes
  if (pathname.startsWith("/admin")) {
    if (user!.role !== "ADMIN") fail("Admin permission required.", 403);
    if (pathname === "/admin/stats") {
      const processed = store.uploads.filter((u) => u.status !== "QUEUED");
      const allResults = store.uploads.flatMap((u) => u.results);
      const needsReview = allResults.filter((r) => r.status === "NEEDS_REVIEW").length;
      const byDayMap: Record<string, number> = {};
      for (let i = 13; i >= 0; i--) {
        const d = new Date(Date.now() - i * 86400000).toISOString().slice(0, 10);
        byDayMap[d] = 0;
      }
      for (const u of store.uploads) {
        const d = u.created_at.slice(0, 10);
        if (d in byDayMap) byDayMap[d] += 1;
      }
      return {
        total_users: store.users.length,
        active_users: store.users.filter((u) => u.is_active).length,
        total_uploads: store.uploads.length,
        uploads_today: store.uploads.filter(
          (u) => u.created_at.slice(0, 10) === new Date().toISOString().slice(0, 10)
        ).length,
        ocr_success_rate: processed.length ? 100 : 100,
        needs_review_rate: allResults.length
          ? Math.round((needsReview / allResults.length) * 1000) / 10
          : 0,
        failed_upload_reasons: {},
        uploads_by_day: Object.entries(byDayMap).map(([date, count]) => ({ date, count })),
        disclaimer: DISCLAIMER,
      } as T;
    }

    if (pathname === "/admin/users" && method === "GET") {
      const q = (params.get("search") || "").toLowerCase();
      const items = store.users
        .filter((u) => !q || u.email.includes(q) || u.full_name.toLowerCase().includes(q))
        .map((u) => ({
          ...sanitizeUser(u),
          upload_count: store.uploads.filter((up) => up.user_id === u.id).length,
        }));
      return { items, total: items.length, disclaimer: DISCLAIMER } as T;
    }

    const userPatch = pathname.match(/^\/admin\/users\/([^/]+)$/);
    if (userPatch && method === "PATCH") {
      const target = store.users.find((u) => u.id === userPatch[1]);
      if (!target) fail("User not found.", 404);
      if (typeof bodyObj?.is_active === "boolean") target!.is_active = bodyObj.is_active;
      if (bodyObj?.role === "USER" || bodyObj?.role === "ADMIN") target!.role = bodyObj.role;
      logAudit(store, user!.id, "ADMIN_UPDATE_USER", "user", target!.id);
      saveStore(store);
      return { message: "User updated.", disclaimer: DISCLAIMER } as T;
    }

    if (pathname === "/admin/uploads") {
      return {
        items: store.uploads.map((u) => ({
          id: u.id,
          user_id: u.user_id,
          file_extension: u.file_extension,
          mime_type: u.mime_type,
          file_size_bytes: u.file_size_bytes,
          page_count: u.page_count,
          status: u.status,
          error_code: u.error_code,
          report_type_detected: u.report_type_detected,
          created_at: u.created_at,
          updated_at: u.updated_at,
        })),
        total: store.uploads.length,
        disclaimer: DISCLAIMER,
      } as T;
    }

    if (pathname === "/admin/parsers" && method === "GET") {
      return { parsers: store.parsers, history: [], disclaimer: DISCLAIMER } as T;
    }

    const synMatch = pathname.match(/^\/admin\/parsers\/tests\/([^/]+)\/synonyms$/);
    if (synMatch && method === "POST") {
      for (const p of store.parsers) {
        const t = p.tests.find((item) => item.id === synMatch[1]);
        if (t) {
          t.synonyms.push({ id: uid("syn"), synonym: String(bodyObj?.synonym || ""), source: "admin" });
          logAudit(store, user!.id, "SYNONYM_ADDED", "canonical_test", t.canonical_name);
          saveStore(store);
          return { message: "Synonym added.", disclaimer: DISCLAIMER } as T;
        }
      }
      fail("Canonical test not found.", 404);
    }

    if (pathname === "/admin/models" && method === "GET") {
      return {
        models: store.models,
        model_card_markdown:
          "# Model Card (Static Demo Mode)\n\n" +
          "- Statistical-only comparison (demonstration mode running in browser).\n" +
          "- Uses only synthetic data; minimum 5 confirmed reports.\n" +
          "- Relative ranking only — NOT a probability of illness.\n" +
          `- ${DISCLAIMER}`,
        disclaimer: DISCLAIMER,
      } as T;
    }

    if (pathname === "/admin/models/retrain" && method === "POST") {
      const version = `1.0.${store.models.length}`;
      store.models.unshift({
        id: uid("mdl"),
        model_name: "synthetic_cohort_demo",
        version,
        algorithm: "IsolationForest (simulated in static demo)",
        training_data_source: "SYNTHETIC",
        model_card_path: "ml/model_card.md",
        is_active: true,
        created_at: nowIso(),
      });
      logAudit(store, user!.id, "ML_MODEL_RETRAINED", "ml_model", version);
      saveStore(store);
      return { message: `Simulated retrain complete (v${version}).`, disclaimer: DISCLAIMER } as T;
    }

    if (pathname === "/admin/audit-logs") {
      const action = params.get("action") || "";
      const items = action ? store.auditLogs.filter((l) => l.action.includes(action)) : store.auditLogs;
      return { items, disclaimer: DISCLAIMER } as T;
    }

    if (pathname === "/admin/settings" && method === "GET") {
      return { items: store.settings, disclaimer: DISCLAIMER } as T;
    }

    const setMatch = pathname.match(/^\/admin\/settings\/([^/]+)$/);
    if (setMatch && method === "PUT") {
      const s = store.settings.find((item) => item.key === setMatch[1]);
      if (s) s.value = bodyObj?.value;
      saveStore(store);
      return { message: `Setting '${setMatch[1]}' updated.`, disclaimer: DISCLAIMER } as T;
    }
  }

  return fail(`Endpoint not implemented in static demo mode: ${pathname}`, 404);
}

export async function demoApiFetchBlob(path: string): Promise<Blob> {
  const store = loadStore();
  const [pathname] = path.split("?");

  const fileMatch = pathname.match(/^\/reports\/([^/]+)\/file$/);
  if (fileMatch) {
    const rpt = store.uploads.find((u) => u.id === fileMatch[1]);
    if (rpt?.preview_data_url) {
      const res = await fetch(rpt.preview_data_url);
      return res.blob();
    }
    const url = makePreviewSvgDataUrl(
      `${rpt?.report_type_detected || "LAB"} REPORT PREVIEW`,
      rpt?.results || []
    );
    const res = await fetch(url);
    return res.blob();
  }

  const pdfMatch = pathname.match(/^\/reports\/([^/]+)\/export\/pdf$/);
  if (pdfMatch) {
    const rpt = store.uploads.find((u) => u.id === pdfMatch[1]);
    const lines = [
      "SYNTHETIC DEMO MODE - NOT A REAL REPORT",
      `Notice: ${DISCLAIMER}`,
      `Report Date: ${rpt?.report_date || "Not specified"} | Type: ${rpt?.report_type_detected || "GENERIC"}`,
      "",
      ...(rpt?.results || []).map(
        (r) =>
          `${r.raw_test_name}: ${r.value_text ?? "-"} ${r.unit ?? ""} | Ref: ${r.reference_text ?? "Not provided on report"}`
      ),
    ];
    return buildMinimalPdfBlob("LABLYTICS - Verified Report Summary", lines);
  }

  if (pathname === "/me/export/csv") {
    const rows = [
      `"DISCLAIMER","${DISCLAIMER}"`,
      "Report Date,Type,Test,Value,Unit,Printed Ref Range",
    ];
    for (const u of store.uploads.filter((item) => item.status === "VERIFIED")) {
      for (const r of u.results) {
        rows.push(
          `"${u.report_date || ""}","${u.report_type_detected || ""}","${r.raw_test_name}","${r.value_text || ""}","${r.unit || ""}","${r.reference_text || ""}"`
        );
      }
    }
    return new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8" });
  }

  if (pathname === "/admin/audit-logs/export") {
    const rows = ["Timestamp,Action,Resource,Actor,Reason"];
    for (const l of store.auditLogs) {
      rows.push(`"${l.created_at}","${l.action}","${l.resource_type}","${l.actor_user_id || ""}","${l.reason || ""}"`);
    }
    return new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8" });
  }

  throw new Error(`Demo blob unavailable for ${pathname}`);
}
