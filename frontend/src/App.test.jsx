
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App";

describe("VeriDoc application", () => {
  it("renders the application heading", () => {
    render(<App />);

    expect(
      screen.getByTestId("app-heading")
    ).toHaveTextContent("Document processing you can trust.");
  });

  it("displays the core product capabilities", () => {
    render(<App />);

    expect(screen.getByText("Evidence-grounded AI")).toBeInTheDocument();
    expect(screen.getByText("Deterministic validation")).toBeInTheDocument();
    expect(screen.getByText("Human review")).toBeInTheDocument();
  });
});
