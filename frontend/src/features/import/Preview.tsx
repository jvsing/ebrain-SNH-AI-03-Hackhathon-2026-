import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import BudgetMeter from "./BudgetMeter";
import { importMessage } from "./messages";

const GROUPS: [string, string][] = [["new", "New"], ["confirmed", "Confirms what you have"], ["replaced", "Replaces older"],
  ["conflict", "Conflicts to settle"], ["rejected", "Will not be kept"]];

export default function Preview({ job, changed }: { job: Schema<"ImportJobView">; changed: () => Promise<unknown> }) {
  const [excluded, setExcluded] = useState<string[]>([]);
  const [page, setPage] = useState(1);
  const path = { import_id: job.id };
  const preview = useQuery({
    queryKey: ["import-preview", job.id, excluded, page], placeholderData: keepPreviousData, retry: false,
    staleTime: Infinity, refetchOnWindowFocus: false,
    queryFn: async ({ signal }) => responseData(await api.POST("/api/v1/imports/{import_id}/preview", {
      signal, params: { path }, body: { excluded, page },
    })),
  });
  const save = useMutation({
    mutationFn: async () => responseData(await api.POST("/api/v1/imports/{import_id}/save", {
      params: { path }, body: { excluded, page: 1 },
    })),
    onSuccess: changed,
  });
  const data = preview.data;
  const toggle = (key: string) => setExcluded((list) => list.includes(key) ? list.filter((k) => k !== key) : [...list, key]);
  return <section className="card stack" aria-labelledby="review-heading">
    <h2 id="review-heading">Review before saving</h2>
    {preview.isPending && <RequestPending label="Working out what would change" />}
    {preview.isError && <p role="alert">{importMessage(preview.error)}</p>}
    {data && data.total === 0 && <p>Your agent found nothing worth keeping. That is normal for everyday chat. Discard this import.</p>}
    {data && data.total > 0 && <>
      <ul className="count-list">{GROUPS.map(([key, name]) => <li key={key}><strong>{data.counts[key] ?? 0}</strong> {name}</li>)}</ul>
      <BudgetMeter before={data.before} after={data.after} />
      {!data.fits && <p role="alert">This does not fit. Untick items or forget older memories. Nothing is dropped without your choice.</p>}
      <ul className="preview-list">
        {data.items.map((item) => <li key={item.key} className="card">
          <label><input type="checkbox" checked={!excluded.includes(item.key)} onChange={() => toggle(item.key)} />{" "}
            <strong>{item.subject}</strong> · {item.predicate}: {item.value}</label>
          <blockquote>{item.quote}</blockquote>
          <p className="muted">{item.source_label} — <span className="chip">{GROUPS.find(([key]) => key === item.group)?.[1] ?? "Unticked"}</span>{" "}
            {item.explanation}</p>
        </li>)}
      </ul>
      {data.pages > 1 && <div className="actions">
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous page</button>
        <span>Page {data.page} of {data.pages}, {data.total} items</span>
        <button disabled={page >= data.pages} onClick={() => setPage(page + 1)}>Next page</button>
      </div>}
      <div><button className="primary" disabled={!data.fits || save.isPending || preview.isFetching}
        onClick={() => save.mutate()}>Save to memory</button></div>
    </>}
    {save.isPending && <RequestPending label="Saving" />}
    {save.isError && <p role="alert">{importMessage(save.error)}</p>}
  </section>;
}
