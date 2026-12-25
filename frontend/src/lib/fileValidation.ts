import { ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES, MAX_FILE_SIZE_MB } from "./constants";

export interface ClientValidationResult {
  ok: boolean;
  error?: string;
}

export function validateReportFileClient(
  file: File,
  maxSizeMb: number = MAX_FILE_SIZE_MB
): ClientValidationResult {
  const parts = file.name.split(".");
  const ext = parts.length > 1 ? parts[parts.length - 1].toLowerCase() : "";

  if (!ALLOWED_EXTENSIONS.includes(ext as (typeof ALLOWED_EXTENSIONS)[number])) {
    return {
      ok: false,
      error: `Unsupported file format '.${ext || "unknown"}'. Please upload a PDF, PNG, or JPG/JPEG lab report.`,
    };
  }

  if (
    file.type &&
    !ALLOWED_MIME_TYPES.includes(file.type as (typeof ALLOWED_MIME_TYPES)[number])
  ) {
    return {
      ok: false,
      error: `Unsupported file type '${file.type}'. Only PDF, PNG, and JPG/JPEG lab reports are accepted.`,
    };
  }

  if (file.size === 0) {
    return {
      ok: false,
      error: "The selected file is empty. Please choose another file.",
    };
  }

  if (file.size > maxSizeMb * 1024 * 1024) {
    return {
      ok: false,
      error: `File size exceeds the ${maxSizeMb} MB limit.`,
    };
  }

  return { ok: true };
}
