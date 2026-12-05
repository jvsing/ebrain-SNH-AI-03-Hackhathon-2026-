import { createContext, type ReactNode, useCallback, useContext, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { api, ApiFailure, clearSessionListener, configureSession, responseData } from "../lib/api/client";
import type { components } from "../lib/api/schema";
import { clearPrivateData } from "../lib/session";

type Session = components["schemas"]["SessionView"];
type SessionView =
  | { kind: "loading" }
  | { kind: "unconfirmed"; error?: unknown }
  | { kind: "signed-out"; reason?: "not-eligible" | "ended"; message?: string }
  | { kind: "active"; session: Session };
type TabEvent = "signed-out" | "not-eligible" | "unconfirmed" | "forget" | "session-updated";
export type ForgetOutcome = { receipt: components["schemas"]["ForgetReceipt"] } | { error: unknown };

const SessionContext = createContext<{
  view: SessionView;
  check: () => Promise<void>;
  signOut: (everywhere: boolean) => Promise<void>;
  clearForgottenData: (outcome: ForgetOutcome) => void;
  privateVersion: number;
  forgetOutcome: ForgetOutcome | undefined;
  dismissForgetOutcome: () => void;
  csrfRejected: boolean;
  dismissCsrf: () => void;
} | null>(null);

export function useSession() {
  const session = useContext(SessionContext);
  if (!session) throw new Error("Session provider is missing");
  return session;
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [view, setView] = useState<SessionView>({ kind: "loading" });
  const [privateVersion, setPrivateVersion] = useState(0);
  const [forgetOutcome, setForgetOutcome] = useState<ForgetOutcome>();
  const [csrfRejected, setCsrfRejected] = useState(false);
  const current = useRef(view);
  const epoch = useRef({ version: 0 }).current;
  const announcedSession = useRef(false);
  const channel = useRef<BroadcastChannel | null>(null);

  const show = useCallback((value: SessionView) => {
    current.current = value;
    setView(value);
  }, []);

  const reset = useCallback((value: SessionView) => {
    epoch.version++;
    setForgetOutcome(undefined);
    setCsrfRejected(false);
    configureSession("");
    clearPrivateData();
    show(value);
  }, [epoch, show]);

  const check = useCallback(async () => {
    const version = ++epoch.version;
    if (current.current.kind !== "active") show({ kind: "loading" });
    try {
      const session = responseData(await api.GET("/api/v1/session"));
      if (version !== epoch.version) return;
      const previous = current.current;
      if (previous.kind === "active" && previous.session.me.user_id !== session.me.user_id) {
        clearPrivateData();
        setForgetOutcome(undefined);
        setCsrfRejected(false);
      }
      configureSession(session.csrf_token);
      show({ kind: "active", session });
      if (!announcedSession.current) {
        announcedSession.current = true;
        channel.current?.postMessage("session-updated");
      }
    } catch (error) {
      if (version !== epoch.version) return;
      if (error instanceof ApiFailure && (error.status === 401 || error.status === 403)) {
        const previous = current.current;
        const reason = error.status === 403 ? "not-eligible" : previous.kind === "active" ? "ended" : undefined;
        reset({ kind: "signed-out", reason });
        if (previous.kind === "active") channel.current?.postMessage(reason === "not-eligible" ? reason : "signed-out");
      } else {
        const wasActive = current.current.kind === "active";
        reset({ kind: "unconfirmed", error });
        if (wasActive) channel.current?.postMessage("unconfirmed");
      }
    }
  }, [epoch, reset, show]);

  const userId = view.kind === "active" ? view.session.me.user_id : undefined;
  const clearForgottenData = useCallback((outcome: ForgetOutcome) => {
    clearPrivateData();
    if (current.current.kind === "active" && current.current.session.me.user_id === userId) {
      setForgetOutcome(outcome);
      setPrivateVersion((version) => version + 1);
    }
    channel.current?.postMessage("forget");
  }, [userId]);

  const signOut = useCallback(async (everywhere: boolean) => {
    const path = everywhere ? "/api/v1/session/logout-all" : "/api/v1/session/logout";
    const before = current.current;
    if (before.kind !== "active") return;
    const response = api.POST(path, { headers: { "X-CSRF-Token": before.session.csrf_token } });
    reset({ kind: "signed-out", message: "Signing out…" });
    channel.current?.postMessage("signed-out");
    const version = epoch.version;
    let message: string;
    try {
      const { confirmed } = responseData(await response);
      message = everywhere
        ? confirmed
          ? "Signed out everywhere. Connected agents need ebrain login again."
          : "All browser sessions of this website are ended, but connected agents may still be signed in. Sign in and try again."
        : confirmed
          ? "Signed out."
          : "Signed out of this browser. The sign-out could not be confirmed with the sign-in service.";
    } catch {
      message = "This page was cleared. The sign-out could not be confirmed. Your browser and agents may still be signed in.";
    }
    if (version === epoch.version) show({ kind: "signed-out", message });
  }, [epoch, reset, show]);

  useEffect(() => {
    const broadcast = typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("ebrain");
    channel.current = broadcast;
    if (broadcast) {
      broadcast.onmessage = ({ data }: MessageEvent<TabEvent>) => {
        if (data === "forget") {
          reset({ kind: "loading" });
          void check();
        } else if (data === "unconfirmed") {
          reset({ kind: "unconfirmed" });
        } else if (data === "signed-out" || data === "not-eligible") {
          reset({ kind: "signed-out", reason: data === "not-eligible" ? data : "ended" });
        } else if (data === "session-updated" && current.current.kind === "active") {
          void check();
        }
      };
    }
    configureSession("", (event) => {
      if (event === "notice" || event === "csrf") {
        reset({ kind: "loading" });
        if (event === "csrf") {
          setCsrfRejected(true);
          broadcast?.postMessage("forget");
        }
        void check();
      } else if (event === "unconfirmed") {
        reset({ kind: "unconfirmed" });
        broadcast?.postMessage(event);
      } else {
        reset({ kind: "signed-out", reason: event === "not-eligible" ? event : "ended" });
        broadcast?.postMessage(event);
      }
    });
    void check();
    const focus = () => { if (current.current.kind === "active") void check(); };
    const pagehide = () => flushSync(() => reset({ kind: "loading" }));
    const pageshow = (event: PageTransitionEvent) => { if (event.persisted) void check(); };
    window.addEventListener("focus", focus);
    window.addEventListener("pagehide", pagehide);
    window.addEventListener("pageshow", pageshow);
    return () => {
      epoch.version++;
      clearSessionListener();
      broadcast?.close();
      channel.current = null;
      window.removeEventListener("focus", focus);
      window.removeEventListener("pagehide", pagehide);
      window.removeEventListener("pageshow", pageshow);
    };
  }, [check, epoch, reset]);

  return <SessionContext.Provider value={{
    view, check, signOut, clearForgottenData, privateVersion, forgetOutcome,
    dismissForgetOutcome: () => setForgetOutcome(undefined), csrfRejected, dismissCsrf: () => setCsrfRejected(false),
  }}>{children}</SessionContext.Provider>;
}
