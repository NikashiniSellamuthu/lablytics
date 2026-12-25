import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatusBadge } from "../components/StatusBadge";

describe("StatusBadge", () => {
  it("uses allowed non-diagnostic range wording", () => {
    render(<StatusBadge status="NO_REFERENCE_RANGE" />);
    expect(screen.getByText("No range on report")).toBeInTheDocument();
  });

  it("renders review status cleanly", () => {
    render(<StatusBadge status="NEEDS_REVIEW" />);
    expect(screen.getByText("Needs review")).toBeInTheDocument();
  });
});
