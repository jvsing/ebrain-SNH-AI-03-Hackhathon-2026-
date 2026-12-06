import { useQueryClient } from "@tanstack/react-query";
import { useMemo, useRef, useState } from "react";
import DecisionExplainer from "../../components/DecisionExplainer";
import PageHeader from "../../components/PageHeader";
import { RequestError, RequestPending } from "../../components/RequestState";
import { PAGE_HELP } from "../../content/page-help";
import { type Prefill, useAddContext } from "../../lib/add-context";
import { api, ApiFailure, responseData, safeMessage } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { SOURCE_LABELS, words } from "../../lib/format";
import { buildSubmission, type ClaimDraft, type Draft, MAX_CONTENT, MAX_FORM_CLAIMS, newClaim, newDraft,
  randomHex, saveKey, submissionIdentity } from "../../lib/submission";

const POLARITIES = ["POSITIVE", "NEGATIVE"] as const;
const MODALITIES = ["STATEMENT", "DECISION", "PLAN", "PROPOSAL", "REJECTED", "HEDGED"] as const;
const LAYERS = ["BASE", "OVERRIDE"] as const;
const HINTS = ["", "SUPERSEDES", "REFINES", "CORRECTS"] as const;

function Choice<T extends string>({ label, options, value, change }: {
  label: string; options: readonly T[]; value: T; change: (value: T) => void;
}) {
  return <label className="field">{label}<select value={value} onChange={(event) => change(event.target.value as T)}>
    {options.map((option) => <option value={option} key={option}>{option ? words(option) : "None"}</option>)}
  </select></label>;
}

function ClaimFields({ claim, index, update }: { claim: ClaimDraft; index: number; update: (values: Partial<ClaimDraft>) => void }) {
  return <fieldset className="card stack">
    <legend>Claim {index + 1}</legend>
    <div className="two-columns">
      <label className="field">Subject *<input maxLength={400} value={claim.subject}
        onChange={(event) => update({ subject: event.target.value })} /></label>
      <label className="field">Property *<input maxLength={400} value={claim.predicate}
        onChange={(event) => update({ predicate: event.target.value })} /></label>
    </div>
    <label className="field">Value *<textarea rows={2} maxLength={4000} value={claim.value}
      onChange={(event) => update({ value: event.target.value })} /></label>
    <label className="field">Exact quote from the source text (empty = the whole text)<textarea rows={2} maxLength={4000}
      value={claim.excerpt} onChange={(event) => update({ excerpt: event.target.value })} /></label>
    <label className="field">Scope, one key=value per line (optional)<textarea rows={2} value={claim.scope}
      onChange={(event) => update({ scope: event.target.value })} /></label>
    <p className="muted">Dates are optional. An unknown date stays blank; the upload time is never used instead.</p>
    <div className="two-columns">
      <label className="field">Valid from: date<input type="date" value={claim.fromDay} onChange={(event) => update({ fromDay: event.target.value })} /></label>
      <label className="field">Valid from: time, IST<input type="time" value={claim.fromTime} onChange={(event) => update({ fromTime: event.target.value })} /></label>
      <label className="field">Valid to: date<input type="date" value={claim.toDay} onChange={(event) => update({ toDay: event.target.value })} /></label>
      <label className="field">Valid to: time, IST<input type="time" value={claim.toTime} onChange={(event) => update({ toTime: event.target.value })} /></label>
    </div>
    <details>
      <summary>More options</summary>
      <div className="stack">
        <label className="field">Other names of the subject, comma separated<input value={claim.aliases}
          onChange={(event) => update({ aliases: event.target.value })} /></label>
        <div className="two-columns">
          <Choice label="Polarity" options={POLARITIES} value={claim.polarity} change={(polarity) => update({ polarity })} />
          <Choice label="Kind of statement" options={MODALITIES} value={claim.modality} change={(modality) => update({ modality })} />
          <Choice label="Time layer" options={LAYERS} value={claim.temporal_kind} change={(temporal_kind) => update({ temporal_kind })} />
          <Choice label="Change hint" options={HINTS} value={claim.change_hint} change={(change_hint) => update({ change_hint })} />
        </div>
        <p className="muted">An override applies only inside a bounded valid range, so it needs both dates.</p>
        <p className="muted">A hint says what you believe this does to an existing memory. E-BRAIN decides the outcome.</p>
        <label className="field">Depends on, one per line: subject | property | key=value; key=value<textarea rows={2}
          value={claim.depends_on} onChange={(event) => update({ depends_on: event.target.value })} /></label>
      </div>
    </details>
  </fieldset>;
}

type Result = Schema<"SubmissionResult">;

function SubmissionNotices({ items }: { items: Schema<"SubmissionNotice">[] }) {
  return <>{items.map((item, index) => <p key={index}>⚠ Notice: {item.code}
    {item.candidate_index != null && ` · claim ${item.candidate_index + 1}`}{item.evidence_ref && ` · ${item.evidence_ref}`}</p>)}</>;
}

function DraftForm({ prefill }: { prefill: Prefill }) {
  const [draft, setDraft] = useState(() => newDraft(prefill));
  const [nonce, setNonce] = useState(() => randomHex(8));
  const [errors, setErrors] = useState<string[]>([]);
  const [failure, setFailure] = useState<{ error?: unknown; text: string }>();
  const [pending, setPending] = useState<"preview" | "save">();
  const [preview, setPreview] = useState<{ identity: string; result: Result }>();
  const [receipt, setReceipt] = useState<Result>();
  const [saved, setSaved] = useState<string>();
  const busy = useRef(false);
  const queryClient = useQueryClient();
  const probe = useMemo(() => buildSubmission(draft, nonce, "probe-key-only", true), [draft, nonce]);
  const identity = probe.data ? submissionIdentity(probe.data) : undefined;
  const alreadySaved = identity !== undefined && identity === saved;
  const update = (values: Partial<Draft>) => setDraft((before) => ({ ...before, ...values }));

  async function submit(dryRun: boolean) {
    if (busy.current || (!dryRun && alreadySaved)) return;
    setFailure(undefined);
    setErrors(probe.errors ?? []);
    if (!identity || !probe.data) return;
    busy.current = true;
    setPending(dryRun ? "preview" : "save");
    if (dryRun) setPreview(undefined);
    else setReceipt(undefined);
    let sent = false;
    try {
      const key = dryRun ? `web-preview-${randomHex(12)}` : await saveKey(nonce, identity);
      sent = true;
      const result = responseData(await api.POST("/api/v1/submissions", {
        body: { ...probe.data, idempotency_key: key, dry_run: dryRun },
      }));
      if (dryRun) {
        if (result.dry_run) setPreview({ identity, result });
        else setFailure({ text: "The server did not treat this as a preview. Check Sources and sessions." });
      } else if (!result.dry_run && result.session_id) {
        setSaved(identity);
        setReceipt(result);
        setNonce(randomHex(8));
        setPreview(undefined);
        for (const name of ["memories", "sessions", "conflicts", "graph", "agent-status"]) {
          void queryClient.invalidateQueries({ queryKey: [name] });
        }
      } else setFailure({ text: "The server’s answer does not confirm a save. Check Sources and sessions." });
    } catch (error) {
      const uncertain = sent && (!(error instanceof ApiFailure) || error.status >= 500);
      const text = !sent ? "Nothing was sent." : dryRun ? safeMessage(error)
        : uncertain ? "The outcome is unknown. Saving this unchanged draft again sends the same idempotency key, so it is not stored twice."
          : safeMessage(error);
      setFailure({ error, text });
    } finally { busy.current = false; setPending(undefined); }
  }

  function reset() {
    setDraft(newDraft()); setNonce(randomHex(8)); setSaved(undefined); setPreview(undefined); setReceipt(undefined);
    setErrors([]); setFailure(undefined);
  }

  return <>
    <p>Submit a source and the claims it supports. E-BRAIN validates and decides: submitting is not the same as being
      accepted. Unsaved drafts are lost when you leave or reload this page.</p>
    <fieldset className="stack" disabled={!!pending}>
      <div className="two-columns">
        <label className="field">Project label<input maxLength={400} value={draft.project} onChange={(event) => update({ project: event.target.value })} /></label>
        <label className="field">Title (optional)<input maxLength={400} value={draft.title} onChange={(event) => update({ title: event.target.value })} /></label>
      </div>
      <section className="card stack">
        <h2>Source</h2>
        <label className="field">Kind of source<select value={draft.source_kind}
          onChange={(event) => update({ source_kind: event.target.value as Schema<"SourceKind"> })}>
          {Object.entries(SOURCE_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select></label>
        <label className="field">Source name or reference *<input maxLength={400} value={draft.source_label}
          onChange={(event) => update({ source_label: event.target.value })} /></label>
        <label className="field">Source text *<textarea rows={6} maxLength={MAX_CONTENT * 2} value={draft.content}
          onChange={(event) => update({ content: event.target.value })} /></label>
        <p className="muted">Do not paste secrets or other people’s personal data.</p>
        <label className="field">Origin: file, commit or address (optional)<input maxLength={400} value={draft.origin_ref}
          onChange={(event) => update({ origin_ref: event.target.value })} /></label>
        <label className="field">Author, if it is not you (optional)<input maxLength={400} value={draft.author}
          onChange={(event) => update({ author: event.target.value })} /></label>
        <label><input type="checkbox" checked={draft.unverified} onChange={(event) => update({ unverified: event.target.checked })} /> Treat this source as unverified (can only lower its trust)</label>
        <label><input type="checkbox" checked={draft.echo} onChange={(event) => update({ echo: event.target.checked })} /> This text came from E-BRAIN itself (it will never count as support)</label>
      </section>
      <section className="stack">
        <h2>Claims</h2>
        <label className="field">Number of claims<input type="number" min={0} max={MAX_FORM_CLAIMS} step={1} value={draft.claims.length}
          onChange={(event) => {
            const size = Math.max(0, Math.min(MAX_FORM_CLAIMS, Math.trunc(Number(event.target.value))));
            update({ claims: Array.from({ length: size }, (_, index) => draft.claims[index] ?? newClaim()) });
          }} /></label>
        {!draft.claims.length && <p className="muted">With no claims, only the source is submitted; no memory is proposed.</p>}
        {draft.claims.map((claim, index) => <ClaimFields key={index} claim={claim} index={index} update={(values) => update({
          claims: draft.claims.map((old, number) => number === index ? { ...old, ...values } : old),
        })} />)}
      </section>
      <div className="actions">
        <button onClick={() => void submit(true)}>Preview (stores nothing)</button>
        <button className="primary" disabled={alreadySaved} onClick={() => void submit(false)}>Save to memory</button>
        <button onClick={reset}>Start a new entry</button>
      </div>
    </fieldset>
    {alreadySaved && <p className="muted">This exact draft was already saved. Change it or start a new entry.</p>}
    {errors.length > 0 && <div role="alert" className="notice notice-error"><strong>Fix these before sending. Nothing was sent.</strong>
      <ul>{errors.map((error, index) => <li key={index}>{error}</li>)}</ul></div>}
    {pending && <RequestPending label={pending === "preview" ? "Previewing" : "Saving"} />}
    {failure && <RequestError error={failure.error} message={failure.text} />}
    {preview && <section className="stack">
      <h2>Preview: nothing has been stored</h2>
      {preview.identity === identity ? <>
        <DecisionExplainer items={preview.result.decisions} /><SubmissionNotices items={preview.result.notices} />
      </> : <p className="notice">The draft changed since this preview. Preview again.</p>}
    </section>}
    {receipt && <section className="stack">
      <h2>Last saved submission</h2>
      <p role="status"><strong>Submitted.</strong> The decisions below say what E-BRAIN did with each claim.</p>
      <p>Session ID: {receipt.session_id} · knowledge revision {receipt.revision}</p>
      <DecisionExplainer items={receipt.decisions} links /><SubmissionNotices items={receipt.notices} />
    </section>}
  </>;
}

export default function AddMemory() {
  const { prefill } = useAddContext();
  return <div className="stack page-stack">
    <PageHeader title="Add Memory" help={PAGE_HELP.add} />
    {prefill ? <DraftForm prefill={prefill} /> : <p>Ask your connected agent to save memory with the <code>submit</code> tool.
      Open a conflict or a stored session to add evidence on the website.</p>}
  </div>;
}
