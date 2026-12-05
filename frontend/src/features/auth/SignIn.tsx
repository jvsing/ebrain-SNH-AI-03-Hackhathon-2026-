import { useQuery } from "@tanstack/react-query";
import { useLocation } from "react-router";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import { recordTarget } from "../../lib/links";

export const MESSAGES = {
  failed: "Sign-in failed. Start again from this page.",
  unavailable: "Sign-in is unavailable right now. Retry.",
  "not-eligible": "This account cannot use the pilot. It needs exactly one verified GitHub identity.",
  ended: "Your session is no longer active. Sign in again.",
};

export default function SignIn({ reason, message }: { reason?: "not-eligible" | "ended"; message?: string }) {
  const location = useLocation();
  const target = recordTarget(location.pathname, location.search);
  const query = target ? `?${target.kind}=${target.id}` : "";
  const code = new URLSearchParams(location.search).get("error");
  const error = reason ?? (code === "failed" || code === "unavailable" || code === "not-eligible" ? code : undefined);
  const ready = useQuery({
    queryKey: ["ready"],
    queryFn: async ({ signal }) => {
      const response = await api.GET("/api/ready", { signal });
      if (response.response.status === 503 && response.error && "sign_in" in response.error) return response.error;
      return responseData(response);
    },
  });
  const unavailable = ready.data?.sign_in === "not_configured";

  return (
    <main className="gate">
      <h1>◈ E-BRAIN</h1>
      <p className="muted">Private pilot: a personal memory with evidence.</p>
      {message && <p role="status" className="notice">{message}</p>}
      {error && <p role="alert" className="notice notice-error">{MESSAGES[error]}</p>}
      <p>
        <strong>Pilot notice.</strong> This pilot ends <strong>26 Dec 2026, 08:00 IST</strong> and its data is deleted on
        {" "}<strong>9 Jan 2027, 08:00 IST</strong>. Signing in with GitHub creates an account record at our
        authentication provider (Supabase). Do not store secrets or other people’s personal data.
      </p>
      {target && <div className="notice">
        <p>This link opens a stored record, and only for its owner. Signing in below returns to it. If it does not,
          paste the line below on the <strong>Evidence</strong> page.</p>
        <code>{query}</code>
      </div>}
      {unavailable
        ? <p className="notice" role="status">Sign-in is not configured on this deployment yet.</p>
        : <a className="button primary" href={`/auth/web/start${query}`}>Sign in with GitHub</a>}
      <p className="muted">The first visit after a quiet period can take up to a minute.</p>
      <p className="muted">A sign-in cookie lasts up to 7 days. The server holds the session in memory. You will need
        to sign in again when it sleeps, restarts or is redeployed.</p>
      <details>
        <summary>System status</summary>
        {ready.isPending && <RequestPending label="Checking system status" />}
        {ready.isError && <RequestError error={ready.error} retry={() => void ready.refetch()} message="The API did not answer." />}
        {ready.data && <p>Sign-in: {ready.data.sign_in} · Database: {ready.data.database}</p>}
      </details>
    </main>
  );
}
