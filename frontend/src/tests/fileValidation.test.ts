import { describe, expect, it } from "vitest";
import { validateReportFileClient } from "../lib/fileValidation";

describe("validateReportFileClient", () => {
  it("accepts valid PDF, PNG, and JPG files", () => {
    const pdf = new File(["%PDF-1.4"], "cbc.pdf", { type: "application/pdf" });
    const png = new File(["png"], "kft.png", { type: "image/png" });
    const jpg = new File(["jpg"], "lft.jpeg", { type: "image/jpeg" });
    expect(validateReportFileClient(pdf).ok).toBe(true);
    expect(validateReportFileClient(png).ok).toBe(true);
    expect(validateReportFileClient(jpg).ok).toBe(true);
  });

  it("rejects unsupported extensions like .exe or .docx", () => {
    const doc = new File(["abc"], "report.docx", {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    });
    expect(validateReportFileClient(doc).ok).toBe(false);
  });

  it("rejects empty files", () => {
    const empty = new File([], "empty.pdf", { type: "application/pdf" });
    expect(validateReportFileClient(empty).ok).toBe(false);
  });
});
