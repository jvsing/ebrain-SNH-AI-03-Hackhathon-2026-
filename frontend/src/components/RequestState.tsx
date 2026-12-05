import { useEffect, useState } from "react";
import { ApiFailure, safeMessage } from "../lib/api/client";

export function RequestPending({ label = "Loading" }: { label?: string }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), 4000);
    return () => window.clearTimeout(timer);
  }, []);
  return <p role="status" className="loading-state">{slow ? "Still working. The free server may be waking up." : `${label}…`}</p>;
}

export function RequestError({ error, retry, message }: {
  error?: unknown;
  retry?: () => void;
  message?: string;
}) {
  const failure = error instanceof ApiFailure ? error : undefined;
  return (
    <div className="notice notice-error" role="alert">
      <p>{message ?? safeMessage(error)}</p>
      <p>Reference {failure?.code ?? "REQUEST_UNAVAILABLE"}{failure?.reference && ` · ${failure.reference}`}</p>
      {retry && <button onClick={retry}>Retry</button>}
    </div>
  );
}
