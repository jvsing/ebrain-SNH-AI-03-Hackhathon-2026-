// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import SignInMedia from "./SignInMedia";

function videoIn(container: HTMLElement) {
  const media = container.querySelector("video");
  if (!media) throw new Error("Expected a video element");
  return media;
}

describe("SignInMedia", () => {
  beforeEach(() => vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: false }))));
  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("uses the graph without a source", () => {
    const { container } = render(<SignInMedia />);
    expect(container.querySelector(".graph-art")).not.toBeNull();
    expect(container.querySelector("video")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("returns to the graph when the source errors", () => {
    const { container } = render(<SignInMedia video="/hero.mp4" />);
    fireEvent.error(container.querySelector("source")!);
    expect(container.querySelector(".graph-art")).not.toBeNull();
    expect(container.querySelector("video")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("drops an unready source after eight seconds", () => {
    vi.useFakeTimers();
    const { container } = render(<SignInMedia video="/hero.mp4" />);
    fireEvent.stalled(videoIn(container));
    vi.advanceTimersByTime(7999);
    expect(container.querySelector("video")).not.toBeNull();
    act(() => { vi.advanceTimersByTime(1); });
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("keeps the poster paused when motion is reduced", () => {
    vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: true })));
    const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue(undefined);
    const { container } = render(<SignInMedia video="/hero.mp4" poster="/poster.jpg" />);
    const media = videoIn(container);
    fireEvent.canPlay(media);
    expect(media.getAttribute("poster")).toBe("/poster.jpg");
    expect(play).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Play video" }).getAttribute("aria-pressed")).toBe("false");
  });

  it("moves from play to pause and back when the user operates the control", () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue(undefined);
    const pause = vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
    const { container } = render(<SignInMedia video="/hero.mp4" />);
    const media = videoIn(container);
    fireEvent.click(screen.getByRole("button", { name: "Play video" }));
    expect(play).toHaveBeenCalledOnce();
    fireEvent.play(media);
    const control = screen.getByRole("button", { name: "Pause video" });
    expect(control.getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(control);
    expect(pause).toHaveBeenCalledOnce();
    fireEvent.pause(media);
    expect(screen.getByRole("button", { name: "Play video" }).getAttribute("aria-pressed")).toBe("false");
  });

  it("leaves controls usable when autoplay is refused", async () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockRejectedValue(new Error("Autoplay refused"));
    const { container } = render(<SignInMedia video="/hero.mp4" />);
    fireEvent.canPlay(videoIn(container));
    await Promise.resolve();
    expect(play).toHaveBeenCalledOnce();
    expect(screen.getByRole("button", { name: "Play video" })).toBeTruthy();
  });
});
