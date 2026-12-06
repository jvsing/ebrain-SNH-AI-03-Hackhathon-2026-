import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, ApiFailure, responseData } from "../../lib/api/client";

export default function PilotNotice({ onAcknowledged, onSignOut }: {
  onAcknowledged: () => Promise<void>;
  onSignOut: () => Promise<void>;
}) {
  const [consent, setConsent] = useState(false);
  const notice = useQuery({
    queryKey: ["notice"],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/notice", { signal })),
  });
  const ack = useMutation({
    mutationFn: async (version: string) => responseData(await api.POST("/api/v1/me/notice", { body: { version } })),
    onSuccess: onAcknowledged,
    onError: (error) => {
      setConsent(false);
      if (error instanceof ApiFailure && error.status === 409) void notice.refetch();
    },
  });
  const data = notice.data;
  return (
    <main className="gate card pilot-notice">
      <h1>E-BRAIN pilot notice</h1>
      {notice.isPending && <RequestPending label="Loading notice" />}
      {notice.isError && <RequestError error={notice.error} retry={() => void notice.refetch()} />}
      {data && <form onSubmit={(event) => {
        event.preventDefault();
        if (consent && !ack.isPending) ack.mutate(data.version);
      }}>
        {data.text.split("\n\n").map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
        <p className="muted">Version {data.version}</p>
        <p><label><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
          {" "}I have read and acknowledge this notice</label></p>
        <button className="primary" disabled={!consent || ack.isPending}>Acknowledge and continue</button>
      </form>}
      {ack.isPending && <RequestPending label="Saving acknowledgment" />}
      {ack.isError && <RequestError error={ack.error} message="The acknowledgment could not be saved." />}
      <p><button onClick={() => void onSignOut()}>Sign out</button></p>
    </main>
  );
}
