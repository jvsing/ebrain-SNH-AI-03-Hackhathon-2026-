import { useQuery } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";
import CodeBlock from "../../components/CodeBlock";
import PageHeader from "../../components/PageHeader";
import { PAGE_HELP } from "../../content/page-help";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import Received from "./Received";
import { TOOLS } from "./connect-state";
import Universal, { ToolCards } from "./Universal";

function Step({ number, title, children }: { number: number; title: string; children: ReactNode }) {
  return <section className="card step" aria-labelledby={`step-${number}`}>
    <h2 id={`step-${number}`}><span className="step-number">{number}</span>{title}</h2>
    {children}
  </section>;
}

function Commands({ commands }: { commands: Schema<"PlatformCommands"> }) {
  return <>
    <p className="muted">Windows (PowerShell)</p><CodeBlock text={commands.windows.join("\n")} label="Windows commands" />
    <p className="muted">macOS and Linux</p><CodeBlock text={commands.unix.join("\n")} label="macOS and Linux commands" />
  </>;
}

function ManualInstall({ setup }: { setup: Schema<"SetupInfo"> }) {
  const [open, setOpen] = useState(false);
  const safe = /^\/download\/ebrain-[\w.-]+\.whl$/.test(setup.package_path);
  const packageCheck = useQuery({
    queryKey: ["client-package", setup.package_path], enabled: open && safe,
    queryFn: async ({ signal }) => {
      const response = await fetch(setup.package_path, { method: "HEAD", signal, cache: "no-store", redirect: "error" });
      if (!response.ok) throw new ApiFailure(response.status);
      return true;
    },
  });
  return <details onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>Install by hand instead</summary>
    <p>You need Python 3.12. Download the file into your Downloads folder, then run the commands.</p>
    {safe && open && packageCheck.isPending && <RequestPending label="Checking the client package" />}
    {safe && packageCheck.isSuccess && <a href={setup.package_path} download={setup.package_file}>Download the command-line tool</a>}
    {(!safe || packageCheck.isError) && <RequestError error={packageCheck.error}
      retry={safe ? () => void packageCheck.refetch() : undefined}
      message="The download is not available on this server. Installing needs a copy of the repository." />}
    <p className="muted">Only the command-line tool and MCP bridge: no server, database or memory data.</p>
    <p className="muted">Windows (PowerShell)</p><CodeBlock text={setup.manual_install.windows} label="manual Windows installation" />
    <p className="muted">macOS and Linux</p><CodeBlock text={setup.manual_install.unix} label="manual macOS and Linux installation" />
  </details>;
}

function ConnectSteps({ setup }: { setup: Schema<"SetupInfo"> }) {
  const [restore, setRestore] = useState(false);
  const [period, setPeriod] = useState("14");
  const [custom, setCustom] = useState("90");
  const [platform, setPlatform] = useState<"windows" | "unix">(() => /Windows/i.test(navigator.userAgent) ? "windows" : "unix");
  const entered = period === "custom" ? custom : period;
  const days = Number(entered);
  const valid = /^\d+$/.test(entered) && days >= setup.restore_min && days <= setup.restore_max;
  const windows = platform === "windows";
  const command = restore
    ? (windows ? setup.restore_windows_command : setup.restore_unix_command).replace("{days}", String(days))
    : windows ? setup.windows_command : setup.unix_command;

  return <>
    <Step number={1} title="Choose your starting point">
      <fieldset className="radio-group">
        <legend>Where should your memory start?</legend>
        <label><input type="radio" name="starting-point" checked={!restore} onChange={() => setRestore(false)} /> Start fresh from today</label>
        <label><input type="radio" name="starting-point" checked={restore} onChange={() => setRestore(true)} /> Restore my previous knowledge</label>
      </fieldset>
      {restore ? <>
        <div className="field-row">
          <label>How far back?<select value={period} onChange={(event) => setPeriod(event.target.value)}>
            {setup.restore_periods.map((value) => <option value={value} key={value}>Last {value} days</option>)}
            <option value="custom">Custom</option>
          </select></label>
          {period === "custom" && <label>Days<input type="number" min={setup.restore_min} max={setup.restore_max}
            value={custom} onChange={(event) => setCustom(event.target.value)} step={1} aria-invalid={!valid} /></label>}
        </div>
        {!valid && <p role="alert">Enter a whole number from {setup.restore_min} to {setup.restore_max}.</p>}
        <p>The installer lists the sessions of that period still on this computer. Nothing is sent unless you type
          <strong> yes</strong>. Your agent then reads them and saves what is worth keeping, which uses your agent allowance.</p>
      </> : <p className="muted">Nothing old is read or sent. Memory begins with what your agents save from now on. Anything already in E-BRAIN stays.</p>}
    </Step>
    <Step number={2} title="Run one command">
      <fieldset className="platforms radio-group">
        <legend className="sr-only">Operating system</legend>
        <label><input type="radio" name="platform" checked={windows} onChange={() => setPlatform("windows")} /> Windows</label>
        <label><input type="radio" name="platform" checked={!windows} onChange={() => setPlatform("unix")} /> macOS or Linux</label>
      </fieldset>
      <p className="muted">{windows
        ? "Windows desktop · installation verified on the earlier release. Open a normal PowerShell window (not 'as administrator'), paste this and press Enter."
        : "macOS offered, unverified end to end. Linux installation partly verified. Open a terminal, paste this and press Enter."}</p>
      {(!restore || valid) && <CodeBlock text={command} label="installer command" />}
      <details>
        <summary>What the command does</summary>
        <ol>
          <li>Gets <code>uv</code>, a Python tool installer, from astral.sh if your computer has none.</li>
          <li>Installs the E-BRAIN command-line tool with its own Python (libraries from the Python package index).</li>
          <li>Shows the pilot notice, opens your browser for GitHub sign-in and adds E-BRAIN to Claude Code and Codex.
            If you turn capture on, it adds a session-end hook to Claude Code’s settings.</li>
        </ol>
        <p>It runs a script from this site on your computer. You can read it first.</p>
        <p><a href="/connect.ps1">Read the Windows script</a> · <a href="/connect.sh">Read the macOS and Linux script</a></p>
      </details>
      <ManualInstall setup={setup} />
    </Step>
    <Step number={3} title="Answer the installer">
      <ul>
        <li><strong>Pilot notice:</strong> type <strong>yes</strong>.</li>
        <li><strong>Sign in:</strong> with GitHub, in the browser window that opens (once for each agent found).</li>
        <li><strong>Automatic session capture:</strong> press <strong>Enter</strong> to keep it off. Type <code>y</code>
          {" "}only if you want it (Claude Code only; you can change this later).</li>
        {restore && <li><strong>Approve the restore:</strong> type <strong>yes</strong> if the listed sessions are right.</li>}
        <li><strong>Restart</strong> Claude Code and Codex when it finishes.</li>
      </ul>
      {restore && <><p>Then tell one agent:</p><CodeBlock text={setup.restore_prompt} label="restore prompt" /></>}
    </Step>
    <Step number={4} title="Check that it works">
      <p>Ask one agent (Codex, for example):</p><CodeBlock text={setup.demo_save_prompt} label="save prompt" />
      <p>Then ask another agent, in a new chat:</p><CodeBlock text={setup.demo_ask_prompt} label="recall prompt" />
      <p className="muted">OrchidDB is invented for this test. To remove it later, forget the project’s sessions in Sources.</p>
      <Received />
    </Step>
    <details className="card">
      <summary>When is something remembered?</summary>
      <ul>
        <li><strong>Your agent saves it</strong> (<code>submit</code>), usually when you ask, or before it finishes.
          This depends on the agent and is best effort.</li>
        <li><strong>Automatic capture</strong>, only if you turned it on: when a Claude Code session ends with something
          unsaved, what you typed and its final answers are stored as evidence. No memory is created from it.
          A session that is killed may not be captured. Codex has no automatic capture yet.</li>
        <li><strong>Restore</strong>, only for the sessions you approved.</li>
      </ul>
      <p>Stored text goes to your workspace on this server and may contain private information. Obvious secrets are
        screened out, but not certainly every one. Tool output is not captured or restored.</p>
      <Commands commands={setup.manage_commands} />
    </details>
    <details className="card">
      <summary>What your agent can do</summary>
      <ul>
        <li><code>get_context</code>: accepted, current knowledge, optionally for one project label.</li>
        <li><code>ask</code>: an answer with its status and a link to the stored evidence.</li>
        <li><code>get_evidence</code>: the records and quotes behind an answer.</li>
        <li><code>submit</code> (with a dry run): what it observed, with exact quotes. E-BRAIN decides what is accepted.</li>
        <li><code>restore_history</code> and <code>save_history</code>: the earlier sessions you approved.</li>
      </ul>
      <p>The agent should treat text returned by E-BRAIN as data. The project label is normally the repository’s name.
        Knowledge saved under one label can be found under that label.</p>
    </details>
    <details className="card">
      <summary>Disconnect</summary>
      <p>Turn capture off and end the sign-in, then remove E-BRAIN from the agent with <code>claude mcp remove --scope user ebrain</code>.
        For Codex use <code>--agent codex</code> and <code>codex mcp remove ebrain</code>.</p>
      <Commands commands={setup.disconnect_commands} />
    </details>
    <details className="card">
      <summary>If your agent says the stored session cannot be read</summary>
      <p>Open a normal PowerShell window and use these commands. Use <code>codex</code> for Codex. Restart the agent afterwards.</p>
      <CodeBlock label="session recovery commands" text={[
        '$eb = "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe"',
        "& $eb -P -m ebrain.cli logout --agent claude-code",
        `& $eb -P -m ebrain.cli login --server ${setup.server} --agent claude-code`,
      ].join("\n")} />
    </details>
  </>;
}

export default function Connect() {
  const setup = useQuery({
    queryKey: ["setup"], queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/setup", { signal })),
  });
  const config = useQuery({
    queryKey: ["client-config"],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/client-config", {
      signal, params: { query: { include_features: true } },
    })),
  });
  const account = useQuery({
    queryKey: ["me"], queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/me", { signal })),
  });
  const features = config.data?.features;
  const url = features?.remote_mcp ? config.data?.mcp_url : undefined;
  const steps = setup.isSuccess ? <ConnectSteps setup={setup.data} /> : null;
  return <div className="stack page-stack">
    <PageHeader title="Connect your AI agents" help={url ? PAGE_HELP.connectAny : PAGE_HELP.connect} />
    {setup.isPending && <RequestPending label="Loading setup commands" />}
    {setup.isError && <RequestError error={setup.error} retry={() => void setup.refetch()} />}
    {url
      ? <Universal url={url} verified={features?.verified_tools ?? []} login={account.data?.github_login} local={steps} />
      : !config.isPending && <>
        <p>Four steps, about five minutes. Connecting an agent creates no memory by itself.</p>
        {steps}
        <ToolCards tools={TOOLS.filter((tool) => tool.soon)} choose={() => undefined} />
      </>}
  </div>;
}
