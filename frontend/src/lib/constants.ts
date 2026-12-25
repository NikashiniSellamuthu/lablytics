export const DISCLAIMER =
  "LABLYTICS only helps you read and track values printed on your lab report. " +
  "It does not diagnose conditions or recommend treatment. " +
  "Please consult a qualified doctor for interpretation.";

export const ALLOWED_EXTENSIONS = ["pdf", "png", "jpg", "jpeg"] as const;
export const ALLOWED_MIME_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/jpg",
] as const;
export const MAX_FILE_SIZE_MB = 10;

export const REPORT_TYPE_OPTIONS = [
  { value: "CBC", label: "CBC (Complete Blood Count)" },
  { value: "KFT", label: "KFT (Kidney Function Test)" },
  { value: "LFT", label: "LFT (Liver Function Test)" },
  { value: "LIPID", label: "Lipid Profile" },
  { value: "GENERIC", label: "Other / Unrecognized Report" },
] as const;
