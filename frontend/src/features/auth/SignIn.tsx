import { useQuery } from "@tanstack/react-query";
import { useHref, useLocation } from "react-router";
import { RequestError, RequestPending } from "../../components/RequestState";
import Logo from "../../components/Logo";
import SignInMedia from "../../components/SignInMedia";
import { getReadiness } from "../../lib/api/client";
import { recordTarget } from "../../lib/links";
import { SIGNIN_MEDIA } from "../../lib/signin-media";

export const MESSAGES = {
  failed: "Sign-in failed. Start again from this page.",
  unavailable: "Sign-in is unavailable right now. Retry.",
  "not-eligible": "This account cannot use the pilot. It needs exactly one verified GitHub identity.",
  ended: "Your session is no longer active. Sign in again.",
};

export default function SignIn({ reason, message }: { reason?: "not-eligible" | "ended"; message?: string }) {
  const location = useLocation();
  const preview = useHref("/") === "/new";
  const target = recordTarget(location.pathname, location.search);
  const query = target ? `?${target.kind}=${target.id}` : "";
  const code = new URLSearchParams(location.search).get("error");
  const error = reason ?? (code === "failed" || code === "unavailable" || code === "not-eligible" ? code : undefined);
  const ready = useQuery({
    queryKey: ["ready"],
    queryFn: ({ signal }) => getReadiness(signal),
  });
  const unavailable = ready.data?.sign_in === "not_configured";

  return (
    <main className={preview ? "signin signin-layout signin-preview" : "signin signin-layout"}>
      <header className="signin-hero">
        <Logo />
        {message && <p role="status" className="notice">{message}</p>}
        {error && <p role="alert" className="notice notice-error">{MESSAGES[error]}</p>}
        <h1>Your knowledge.<br /> Across every agent.</h1>
        {preview && <p className="signin-intro">A persistent memory layer for your AI agents, without requiring a separate API key.</p>}
        <p className="muted">Private pilot · a personal memory with evidence. Currently supported integrations:
          Claude Code and Codex.</p>
      </header>
      <div className="signin-left">
        <div className="signin-content">
          <section className="signin-card" aria-labelledby="signin-notice">
            <h2 className="eyebrow" id="signin-notice">Pilot notice</h2>
            <p>
              This pilot ends <strong>26 Dec 2026, 08:00 IST</strong> and its data is deleted on
              {" "}<strong>9 Jan 2027, 08:00 IST</strong>. This build offers no export. Signing in with GitHub creates an account record at our
              authentication provider (Supabase). Do not store secrets or other people’s personal data.
            </p>
            <p className="muted">The full notice appears after sign-in, and you acknowledge it before continuing.</p>
            {target && <div className="notice">
              <p>This link opens a stored record, and only for its owner. Signing in below returns to it. If it does not,
                paste the line below on the <strong>Evidence</strong> page.</p>
              <code>{query}</code>
            </div>}
            {unavailable
              ? <p className="notice" role="status">Sign-in is not configured on this deployment yet.</p>
              : <a className="button primary signin-action" href={`/auth/web/start${query}`}>
                <svg viewBox="0 0 16 16" width="20" height="20" fill="currentColor" aria-hidden="true" focusable="false">
                  <path d="M8 0C3.58 0 0 3.58 0 8a8 8 0 0 0 5.47 7.59c.4.07.55-.17.55-.38l-.01-1.49c-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.66 7.66 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48l-.01 2.2c0 .21.15.46.55.38A8 8 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
                </svg> Sign in with GitHub
              </a>}
            <p className="muted">The first visit after a quiet period can take up to a minute.</p>
            <p className="muted">A sign-in cookie lasts up to 7 days. The server holds the session in memory. You will need
              to sign in again when it sleeps, restarts or is redeployed.</p>
          </section>
        </div>
      </div>
      <SignInMedia {...SIGNIN_MEDIA} />
      <details className="signin-status">
          <summary>System status</summary>
          {ready.isPending && <RequestPending label="Checking system status" />}
          {ready.isError && <RequestError error={ready.error} retry={() => void ready.refetch()} message="The API did not answer." />}
          {ready.data && <p>Sign-in: {ready.data.sign_in} · Database: {ready.data.database}</p>}
        </details>
    </main>
  );
}
