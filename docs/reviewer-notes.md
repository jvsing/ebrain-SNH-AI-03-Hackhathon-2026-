# E-BRAIN: notes for reviewers

React release walkthrough, prepared on 5 Dec 2026 (IST). Use the React link shared by the owner. The preview route
is `/new/` once the release is deployed. Live deployment status is recorded in [PROGRESS.md](../PROGRESS.md).

E-BRAIN is a private memory shared between coding agents. It stores what you or your agent submit, with the exact
quote behind it, decides what is accepted, and keeps history. It is a pilot.

## Before you start

- Sign in with a GitHub account that has a verified e-mail address.
- The free server sleeps when idle. The first page can take about a minute (not measured).
- A reload keeps the React session. Sleep, restart or a redeploy signs you out.
- Do not enter real secrets or personal data. Whoever operates the server can read what is stored.
- The pilot ends 26 Dec 2026, 08:00 IST. Its data is deleted on 9 Jan 2027, 08:00 IST.

## What to try, in order

### 1. Load the demonstration data

On **Home** of a new workspace, under **Get started** (later under **Workspace tools**), tick **I understand this
data is synthetic** and press **Load demonstration data**. Every record of it is invented and labelled synthetic.

### 2. Memory Mesh

With only the demonstration data the picture is small: one cluster and a handful of memories. Nothing is added to
make it look fuller. Sources get their own clusters (Claude Code, Codex, documents and notes), and a memory
supported by more than one source moves to a **Shared** centre.

| Do this | Expected |
|---|---|
| Wait, drag, scroll | Slow rotation; dragging turns it; scrolling zooms and reveals names, then memories |
| Point at a cluster's large dot and click it | It lights up, the camera flies in and a panel opens |
| Type `python version of Server A` and press Enter | Records light up; the panel shows **3.12, Accepted** with its quote, and 3.9 as Quarantined |
| Click the 3.12 title, then **Evidence view** | Quotes and history; around the memory, the value it replaced and its evidence |
| Press Esc, then **Focus**, then Esc | Everything unrelated fades, then returns |
| Type `payments queue region` and press Enter | "No accepted memory answers this…" and "Sources disagree. E-BRAIN does not pick a winner." |
| Click **Evidence** under an answer | The record opens and you stay signed in |

**The search is keyword search.** It finds and shows stored records. It does not reason or write explanations.
Use words that appear in the memory.

### 3. The other pages

- **Home**: **Add Memory** and **Ask Memory** are locked ("Coming soon") with copyable prompts for your agent.
- **Conflicts**: the two queue regions. E-BRAIN does not pick a winner. **Add evidence about this** opens the
  submission form for that subject.
- **History**: choose 1 June 2026 to see Server A on Python 3.10.
- **Activity → Sources**, **Evidence**: open a session, then **Add a memory from a quote in this session**.
- **Forget** (on a record or session): it shows the effect first. Afterwards the content no longer appears anywhere
  in the app, and sending it again is refused.

### 4. Connect your coding agent (optional)

For questions that need reasoning, ask an agent connected to E-BRAIN. You need Claude Code or Codex on your
computer; nothing else.

1. Open **Connect** and copy the one command for your system.
2. Paste it into PowerShell (Windows) or a terminal (macOS, Linux) and press Enter.
3. Read the pilot notice, type `yes`, and sign in with GitHub in the browser window that opens (once for each
   agent found).
4. Restart the agent and ask, for example: *"Using E-BRAIN, what Python version does Server A run in production,
   and what depends on it?"*

The command runs a script from this site, which fetches `uv` (astral.sh), Python and libraries. The page lets you
read the script first.

The agent reads records through the same keyword search; its explanation is its own reasoning and can be wrong.
A cloud agent receives whatever it reads from your memory.

## Known limits

| Area | Limit |
|---|---|
| Security | Unbanning a banned account makes sessions issued before the ban work again |
| Retention | Deleting the sign-in account does not delete its stored data; it stays until the pilot deletion |
| Memory rules | Values are compared as text (`PostgreSQL` and `PostgreSQL 17` differ). A change sent without a hint or date becomes a dispute. Reworded E-BRAIN content that an agent does not mark as an echo counts as new support. Dependencies exist only when an agent declares them |
| Search | Keyword only: a question sharing no word with a memory finds nothing |
| Mesh | A view holds at most 1,000 records (about 250 to 300 memories with their evidence). An open page shows what it loaded until it reruns (**Refresh**) |
| Mesh speed | On the one test laptop, about 60 frames per second at 1,000 synthetic records, with occasional brief stutters (single frames up to about 0.3 s in some runs). Accepted for this release |
| Coming soon | The 2D knowledge map and the features on the **Coming soon** page are not built |

The project owner has the full record of the security, retention and memory limits.

## What was checked

| Check | Result |
|---|---|
| Automated tests from a fresh clone with PostgreSQL, real-browser tests included (5 Dec) | 580 passed |
| API acceptance run against a local disposable service, invented data (5 Dec) | 84 of 84 passed |
| Deployed service (`2c6abae`): automated acceptance run (4 Dec, 23:25) | 84 of 84 passed; sign-in checks passed |
| Eight manual acceptance tests on the deployed service, by the project owner | Reported passed |
| Real Claude Code and Codex, each reading a fact the other had saved (4 Dec) | Both passed |
| Isolation between two accounts, ban and deletion (4 Dec, earlier version) | Passed, with the two limits above |

Two prepared walkthroughs, four minutes together: [demo-guide.md](demo-guide.md).

React release candidate `600be53` (6 Dec, local and GitHub only, not deployed): 672 automated tests passed from a fresh clone and local acceptance passed 84 of 84. Windows is the only desktop system tested end to end, and on the earlier release; macOS is not verified.

The table above describes the earlier Streamlit release. See [platform verification](compatibility.md) for the
current React checks and [the mentor guide](mentor-guide.md) for independent onboarding.

## Not verified

- A complete first sign-in through the one command by a second person; the command on macOS.
- Browsers other than Chromium-based ones, phones and touch screens, screen readers.
- Startup time after the server sleeps, server memory use, and rolling a release back.
- Codex's interactive panel (Codex was run from its command line).
