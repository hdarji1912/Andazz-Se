import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import AndazMeter from "../components/AndazMeter";

describe("AndazMeter", () => {
  it("renders explicit, estimated, and unspecified counts without fake percentages", () => {
    const ingredients = [
      {
        name: "Wheat flour",
        quantity: "2",
        unit: "cups",
        status: "explicit",
        original_phrase: "be cup lot",
        needs_confirmation: false,
      },
      {
        name: "Besan",
        quantity: "2",
        unit: "mutthi",
        status: "estimated",
        original_phrase: "do mutthi besan",
        needs_confirmation: true,
      },
      {
        name: "Turmeric",
        quantity: null,
        unit: null,
        status: "not_specified",
        original_phrase: "thodu haldar",
        needs_confirmation: true,
      },
    ];

    render(<AndazMeter ingredients={ingredients} />);

    expect(screen.getByText(/Andaz Meter • Information Completeness/i)).toBeInTheDocument();
    expect(screen.getByText("2 items need confirmation")).toBeInTheDocument();
    expect(screen.getByText("Explicitly Stated")).toBeInTheDocument();
    expect(screen.getByText("Traditional / Estimated")).toBeInTheDocument();
    expect(screen.getByText("Unspecified (Andaaz)")).toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();
  });
});
