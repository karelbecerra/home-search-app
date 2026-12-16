import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { type ReactNode, isValidElement } from "react";
import { describe, expect, it, vi } from "vitest";

import { SearchAssistantPreview } from "./SearchAssistantPreview";

/** Every prop name in the element tree the component returns (it is a plain function). */
function propNames(node: ReactNode, out = new Set<string>()): Set<string> {
  if (Array.isArray(node)) node.forEach((child) => propNames(child, out));
  else if (isValidElement<Record<string, unknown>>(node)) {
    Object.keys(node.props).forEach((key) => out.add(key));
    propNames(node.props.children as ReactNode, out);
  }
  return out;
}

describe("SearchAssistantPreview (Phase 2, preview only)", () => {
  it("shows the badge, explanation and example prompt", () => {
    render(<SearchAssistantPreview />);
    expect(screen.getByRole("region", { name: "Search Assistant" })).toBeInTheDocument();
    expect(screen.getByText("Coming in Phase 2")).toBeInTheDocument();
    expect(
      screen.getByText(/Find me a 3-bedroom home in Vienna under \$500,000 near Metro\./),
    ).toBeInTheDocument();
  });

  it("has a disabled input and Send button, announced as unavailable", () => {
    render(<SearchAssistantPreview />);
    const input = screen.getByRole("textbox", { name: "Message to the Search Assistant" });
    const send = screen.getByRole("button", { name: "Send" });
    expect(input).toBeDisabled();
    expect(send).toBeDisabled();
    expect(screen.getByRole("group")).toHaveAccessibleDescription("Coming in Phase 2");
  });

  it("does nothing when clicked, typed into or submitted", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    render(<SearchAssistantPreview />);
    const input = screen.getByRole("textbox", { name: "Message to the Search Assistant" });
    await user.click(input);
    await user.keyboard("3 bedrooms{Enter}");
    await user.click(screen.getByRole("button", { name: "Send" }));
    expect(input).toHaveValue("");
    expect(input).not.toHaveFocus();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("has no form and no event handlers", () => {
    const { container } = render(<SearchAssistantPreview />);
    expect(container.querySelector("form")).toBeNull();
    const handlers = [...propNames(SearchAssistantPreview())].filter((name) => /^on[A-Z]/.test(name));
    expect(handlers).toEqual([]);
  });

  it("is a server component without state", () => {
    const source = readFileSync(join(__dirname, "SearchAssistantPreview.tsx"), "utf8");
    expect(source).not.toMatch(/["']use client["']/);
    expect(source).not.toMatch(/\buse(State|Effect|Reducer|Ref|Transition|ActionState)\b/);
  });

  it("has no assistant API: the only routes are listings and cities", () => {
    const apiDir = join(__dirname, "..", "app", "api");
    expect(readdirSync(apiDir).sort()).toEqual(["cities", "listings"]);
  });
});
