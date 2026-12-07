import { type FormEvent, useState } from "react";
import { api, responseData } from "../../lib/api/client";
import { importMessage } from "./messages";
import { batches, type ChatKind, ExportProblem, MAX_FILE, PARSER_VERSION, parseExport } from "./parsers";

type Source = ChatKind | "GITHUB";

export default function NewImport({ changed }: { changed: () => Promise<unknown> }) {
  const [source, setSource] = useState<Source>("CHATGPT");
  const [file, setFile] = useState<File>();
  const [repository, setRepository] = useState("");
  const [project, setProject] = useState("");
  const [progress, setProgress] = useState("");
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const github = source === "GITHUB";
  const fallback = github ? repository.split("/")[1] || "repository" : "chats";

  async function start(event: FormEvent) {
    event.preventDefault();
    setProblem("");
    setBusy(true);
    try {
      let parsed: ReturnType<typeof parseExport> | undefined;
      if (!github) {
        if (!file) throw new ExportProblem("Choose your conversations.json file first.");
        if (file.size > MAX_FILE) throw new ExportProblem("This file is over 200 MB. Ask for a shorter date range and export again.");
        setProgress("Reading the file in your browser");
        parsed = parseExport(source as ChatKind, await file.text());
      }
      const job = responseData(await api.POST("/api/v1/imports", {
        body: {
          kind: source, label: (github ? repository : file!.name).slice(0, 200),
          project: project.trim() || fallback, parser_version: github ? "github-1" : PARSER_VERSION[source as ChatKind],
        },
      }));
      const path = { import_id: job.id };
      if (github) {
        setProgress("Reading the repository from GitHub");
        responseData(await api.POST("/api/v1/imports/{import_id}/github", { params: { path }, body: { repository: repository.trim() } }));
      } else if (parsed) {
        let sent = 0;
        for (const group of batches(parsed.parts)) {
          setProgress(`Uploading text: ${sent} of ${parsed.parts.length} parts`);
          responseData(await api.POST("/api/v1/imports/{import_id}/parts", { params: { path }, body: { parts: group } }));
          sent += group.length;
        }
        responseData(await api.POST("/api/v1/imports/{import_id}/ready", { params: { path } }));
      }
    } catch (error) {
      setProblem(error instanceof ExportProblem ? error.message : importMessage(error));
    } finally {
      setProgress("");
      setBusy(false);
      await changed();
    }
  }

  return <form className="card stack" onSubmit={(event) => void start(event)} aria-labelledby="new-heading">
    <h2 id="new-heading">Bring in older knowledge</h2>
    <p className="muted">Optional. Nothing becomes memory until you have seen it and pressed Save.</p>
    <label>Where from?<select value={source} onChange={(event) => setSource(event.target.value as Source)}>
      <option value="CHATGPT">ChatGPT export (conversations.json)</option>
      <option value="CLAUDE_AI">Claude.ai export (conversations.json)</option>
      <option value="GITHUB">My public GitHub repository</option>
    </select></label>
    {github
      ? <label>Repository (owner/name)<input value={repository} onChange={(event) => setRepository(event.target.value)} required placeholder="your-name/your-project" /></label>
      : <label>conversations.json<input type="file" accept=".json,application/json" onChange={(event) => setFile(event.target.files?.[0])} /></label>}
    {!github && <p className="muted">The export email can take hours. Come back when it arrives, and unzip it first. The file is read in your
      browser; only its text is sent, and obvious secrets are removed on arrival. The newest conversations are taken, up to 200 parts.</p>}
    {github && <p className="muted">Public repositories your account owns, without forks. Only README, changelog and documentation text is read.</p>}
    <label>Project name for these memories<input value={project} maxLength={200} onChange={(event) => setProject(event.target.value)} placeholder={fallback} /></label>
    <p className="muted">Use the same name your agents use for this project, or “Unassigned”.</p>
    <div><button className="primary" disabled={busy}>Start import</button></div>
    <p role="status">{progress}</p>
    {problem && <p role="alert">{problem}</p>}
  </form>;
}
