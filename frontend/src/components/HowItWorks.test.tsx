// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { PAGE_HELP } from "../content/page-help";
import HowItWorks from "./HowItWorks";

afterEach(cleanup);

it("links the native keyboard-focusable button to its initially hidden help", () => {
  render(<HowItWorks help={PAGE_HELP.conflicts} />);
  const button = screen.getByRole("button", { name: "How it works" });
  button.focus();
  const panel = document.getElementById(button.getAttribute("aria-controls")!);
  expect(document.activeElement).toBe(button);
  expect(button.getAttribute("aria-expanded")).toBe("false");
  expect(panel?.hidden).toBe(true);
  // jsdom does not synthesize click from Enter or Space; the browser test uses both keys.
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("true");
  expect(panel?.hidden).toBe(false);
  expect(panel?.textContent).toContain("What results mean");
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("false");
});
