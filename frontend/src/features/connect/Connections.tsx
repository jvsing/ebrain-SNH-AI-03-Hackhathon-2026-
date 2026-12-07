import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import Modal from "../../components/Modal";
import { RequestError } from "../../components/RequestState";
import { api, ApiFailure } from "../../lib/api/client";
import { fmtTime } from "../../lib/format";
import { onePerTool, type Connection } from "./connect-state";

const WORDS: Record<Connection["state"], string> = {
  connected: "Connected, nothing saved yet",
  working: "Working",
  reconnect: "Needs reconnect",
  disconnected: "Disconnected",
};

export default function Connections({ items, reconnect }: { items: Connection[]; reconnect: (label: string) => void }) {
  const queries = useQueryClient();
  const [ending, setEnding] = useState<Connection>();
  const disconnect = useMutation({
    mutationFn: async (id: string) => {
      const { response } = await api.DELETE("/api/v1/connections/{grant_id}", { params: { path: { grant_id: id } } });
      if (!response.ok) throw new ApiFailure(response.status);
    },
    onSettled: () => queries.invalidateQueries({ queryKey: ["connections"] }),
  });
  const shown = onePerTool(items);
  return <section className="card" aria-labelledby="connected-heading">
    <h2 id="connected-heading">Your connected tools</h2>
    {shown.length === 0 && <p className="muted">No tool has connected yet.</p>}
    <ul className="connection-list">
      {shown.map((item) => <li key={item.id} className="row">
        <div>
          <strong>{item.label}</strong> <span className="chip">{WORDS[item.state]}</span>
          <p className="muted">{item.last_used_at ? `Last used ${fmtTime(item.last_used_at)}` : "Not used yet"}</p>
        </div>
        {item.state === "connected" || item.state === "working"
          ? <button onClick={() => setEnding(item)} aria-label={`Disconnect ${item.label}`}>Disconnect</button>
          : <button onClick={() => reconnect(item.label)} aria-label={`Reconnect ${item.label}`}>Reconnect</button>}
      </li>)}
    </ul>
    {disconnect.isError && <RequestError error={disconnect.error} message="The tool could not be disconnected. Try again." />}
    {ending && <Modal title={`Disconnect ${ending.label}?`} onClose={() => setEnding(undefined)}>
      <p>The tool can no longer read or save. Your memory stays. You can forget its sessions in Sources.</p>
      <div className="actions">
        <button autoFocus onClick={() => setEnding(undefined)}>Cancel</button>
        <button className="primary" onClick={() => { disconnect.mutate(ending.id); setEnding(undefined); }}>Disconnect</button>
      </div>
    </Modal>}
  </section>;
}
