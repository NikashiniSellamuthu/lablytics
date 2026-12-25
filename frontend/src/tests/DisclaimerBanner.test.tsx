import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { I18nProvider } from "../i18n";

describe("DisclaimerBanner", () => {
  it("renders the required non-diagnostic disclaimer text", () => {
    render(
      <I18nProvider>
        <DisclaimerBanner />
      </I18nProvider>
    );
    expect(
      screen.getByText(/LABLYTICS only helps you read and track values printed on your lab report/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/does not diagnose conditions or recommend treatment/i)).toBeInTheDocument();
  });
});
