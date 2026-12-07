# React release: your manual, gate by gate

Written 6 Dec 2026 for the owner. Release: [PR #25](https://github.com/jvsing/ebrain/pull/25). Live today:
https://ebrain-uplb.onrender.com runs `2c6abae` (Streamlit). Nothing below has been done yet.

**Rules.** Do the steps in order. Answer every check **YES** or **NO**. On a **NO**, stop and report the step.
Each gate needs your yes before it starts. Use **normal** PowerShell windows, never "as administrator". Do not paste
secrets, tokens, sign-in addresses or database details into any chat.

Time needed (estimate): G1 20 min, G2 20 min, G3–G4 30 min, G5 60–90 min, G6–G7 20 min, G8 10 min.

```powershell
cd C:\Users\jaiva\OneDrive\Desktop\memorymesh          # in every window used below
```

## G0 · Approve the candidate

| Check | Expected | YES/NO |
|---|---|---|
| PR #25 shows all checks green | `checks`, `frontend`, `image`, `secrets`, GitGuardian | |
| You read [release evidence](release-evidence.md), including "Still to verify" | | |

## G1 · Prepare your computer and protect your data

**1. Repair Claude Code sign-in** (close Claude Code and VS Code's Claude panel first):

```powershell
$eb = "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe"
& $eb -P -m ebrain.cli logout --agent claude-code      # removes the unreadable session from this computer
& $eb -P -m ebrain.cli login --server https://ebrain-uplb.onrender.com --agent claude-code   # type yes, sign in yourself
& $eb -P -m ebrain.cli capture off                     # also rewrites the unreadable capture setting
& $eb -P -m ebrain.cli whoami
& $eb -P -m ebrain.cli capture status
```

| Expected | YES/NO |
|---|---|
| `whoami` shows your GitHub name for `claude-code` and `codex` | |
| `Claude Code: capture off` | |
| In a new Claude Code chat, "Use E-BRAIN get_context" answers without an error | |

**2. Database password.** Reset it in Supabase (Project Settings → Database) if you have not. E-BRAIN does not use it.
Done: YES/NO

**3. Backup** (recommended; the free plan has no automatic backup you can rely on): use the `pg_dump` commands in
[release evidence](release-evidence.md#owner-actions-after-g0). Done / skipped: ______

**4. Record your records** (IDs only, no content):

```powershell
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\before-react.json"
```

Expected: a line of counts. YES/NO

## G2 · Real GitHub sign-in on your computer, before merging

This uses your real database, so the memory is protected: the line `-e EBRAIN_FINGERPRINT_KEY=` leaves the Forget
key empty, which makes the server refuse every submission and Forget. Do not remove that line. A different key here
could weaken earlier Forgets. (One thing is still stored, as on the live site: a Mesh Find keeps an evidence
snapshot of your own question.)

1. Supabase → Authentication → URL Configuration → add redirect `http://127.0.0.1:10000/**`. Save.
2. Start Docker Desktop, then:

```powershell
git switch frontend/react-release
docker build -t ebrain:release .
docker run --rm -p 127.0.0.1:10000:10000 --memory=512m --cpus=0.1 --env-file "$env:USERPROFILE\.ebrain\ebrain.env" -e EBRAIN_ENV=local -e APP_URL=http://127.0.0.1:10000 -e PORT=10000 -e EBRAIN_UI=react -e EBRAIN_FINGERPRINT_KEY= ebrain:release
```

If it stops with a configuration error, a value in `ebrain.env` is probably wrapped in quotes: Docker keeps them.
Report the message (it contains no values).

3. In Chrome or Edge open http://127.0.0.1:10000 (the first load is slow under these limits).

| Do | Expected | YES/NO |
|---|---|---|
| Sign in with GitHub (you, by hand) | Home opens | |
| Press F5 | Still signed in | |
| Open Activity → Sources, Conflicts, History; open one record | Your real records, with quotes | |
| Open Mesh; type words from a memory in Find | Records light up with quotes | |
| Open Connect | Four steps; commands name `127.0.0.1:10000` (do **not** run them) | |
| Try Forget on any record and press confirm only if offered | It is refused as not configured; nothing changes | |
| Account → **Sign out** (not "everywhere") | "Signed out."; Back shows nothing private | |

4. Press Ctrl+C in the window, then **remove** the redirect `http://127.0.0.1:10000/**` in Supabase. Removed: YES/NO

## G3 · Merge and deploy (say "G3 approved")

The agent marks PR #25 ready and merges it with a merge commit **without** `[skip render]`. This also puts PR #24
live for the first time. `EBRAIN_UI` stays unset, so the main address keeps Streamlit and React appears at `/new/`.
Do not start while someone is using the site: a deploy signs everyone out.

**Rollback:** Render → your service → Events → the deploy of `2c6abae` → Rollback (this can switch auto-deploy off;
switching it on again is your decision). Then the agent reverts the merge on `main` with your approval.

## BG4 review

G4 stays paused. Review the sign-in, light and dark workspace, and conflict states at both desktop sizes after the PR checks pass. Approve the screenshots, then approve the merge and a new deployment window separately. The earlier window has passed. [PR #26](https://github.com/jvsing/ebrain/pull/26) · [Screenshot review](before_g4/screenshots/README.md)

Before the window, run the affected walkthrough below on the local React build with synthetic records and stand-in auth. The owner completes real GitHub sign-in by hand in the live walkthrough. Approve the affected G4 re-checks before resuming the gate.

## G4 · Verify the deploy (say "G4 approved")

The agent checks the deployed commit, preflight, headers, anonymous refusal, installer scripts and package.

Repeat the affected checks on the updated deployment after BG4 review and the approved window. The earlier 27/27 read-only checks and 17 owner-reported browser checks apply to `9cb09b6`.

| You do | Expected | YES/NO |
|---|---|---|
| Open https://ebrain-uplb.onrender.com | Streamlit, now with the newer pages | |
| Open https://ebrain-uplb.onrender.com/new/ and sign in with GitHub by hand. If the account has already acknowledged the notice, use an approved eligible test account for the notice gate | Pre-sign-in notice and dates visible. The acknowledgement gate appears when required. Home opens afterward | |
| Press F5, then open Home, Connect and Mesh | Reload keeps you signed in. Home shows the light default and the Account theme choice persists. Connect retains all steps. Find in Mesh opens evidence | |
| Open Sources, Conflicts, History and Evidence | Sources shows quotes. Conflicts exposes the values and recorded reasons. History shows earlier versions. Evidence links show the corresponding records | |
| Open a memory and answer-snapshot deep link, including through sign-in | Each link restores the intended record for its owner | |
| Sign out, then use Back and reopen a private link | The signed-out screen appears and private content stays hidden | |
| Sources → open a session → "Add a memory from a quote in this session" → **Preview** only | Decisions shown, nothing stored | |

Then, with your separate yes (it writes synthetic data and forgets only its own):

```powershell
.\.venv\Scripts\python.exe tests\local\live_acceptance.py --agent claude-code      # expect 84 passed, 0 failed
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\after-react.json" --compare "$env:USERPROFILE\.ebrain\before-react.json"
```

Expected: `Identical by ID.` (revision numbers move; IDs must not). YES/NO

## G5 · A second person, from nothing (say "G5 approved")

Use a **separate Windows account or another computer** with its own Claude Code or Codex, and a **second GitHub
account** with a verified e-mail. Never run the installer for them in your own Windows account: it replaces your
agent registrations. Follow [mentor guide](../mentor-guide.md) there, using the address ending in `/new/`.

| # | Do (as the second person) | Expected | YES/NO |
|---|---|---|---|
| 1 | Sign in at `/new/`, acknowledge the notice | Empty setup-first Home | |
| 2 | Connect → start fresh → paste the Windows command; type `yes`; sign in; press Enter at capture | "Setup finished"; capture off | |
| 3 | Restart the agent; save a real, non-sensitive decision with your exact words | ACCEPT reported | |
| 4 | Keep Connect open | That agent changes to "Received" | |
| 5 | New chat (or the other agent): recall it with the evidence link | Same value, your quote. The link opens Streamlit until G6; sign in there | |
| 6 | Save a different answer, same project, subject, property and scope, no date or change hint | DISPUTE; Activity → Conflicts shows both quotes, no winner button | |
| 7 | History, Mesh (Find), Evidence | Both visible with provenance | |
| 8 | Account → Sign out everywhere | The agent then asks for `ebrain login`; run login again if needed | |
| 9 | Forget that user's own test record | Gone from Sources, Mesh and the agent's answer | |
| 10 | Restore: choose "Restore my previous knowledge", 7 days, run the command, read the list | Nothing is sent unless `yes` is typed; try once with Enter, once with `yes` if wanted | |
| 11 | Capture: `capture on`, one short `claude -p` chat, `capture status`, then `capture off` | One captured session, "no memory"; ends off | |
| 12 | Disconnect as the guide says | Agent no longer lists E-BRAIN | |
| 13 | **Isolation:** search each account for the other's words, and open the other's record link | Nothing; "Unavailable." both ways | |

Then repeat your [eight tests](../testing-manual.md) on `/new/` in your own account, and rehearse both
demonstrations below with `--suffix r1`.

## G6 · Switch production to React (say "G6 approved")

Only when G4 and G5 are all YES. In Render → Environment add `EBRAIN_UI` = `react`, save (it redeploys). Note the time.

| Check | Expected | YES/NO |
|---|---|---|
| Main address | React; sign-in works | |
| `/new/connect` | Redirects to `/connect` | |
| An agent's evidence link (`/?memory=…`) opened signed out | Sign in, then that record | |
| One agent saves, another recalls; Mesh shows it | Works | |

**Fallback:** set `EBRAIN_UI` = `streamlit`, save.

## G7 · Rehearse rollback and roll-forward (say "G7 approved")

Time each from pressing Save until the check passes. Do it outside the mentor's time.

| Switch | Check | Seconds | YES/NO |
|---|---|---|---|
| `EBRAIN_UI` = `streamlit` | Main address shows Streamlit, sign-in works | | |
| `EBRAIN_UI` = `react` | Main address shows React, sign-in works | | |

## G8 · Handover (say "G8 approved")

`capture status` shows off on your computer. The agent records the deployed commit, who checked what, and GO or
NO-GO. Send the mentor the main address and the [mentor guide](../mentor-guide.md). No deploys while they test.
On the morning of their session, open the site two minutes early, and check in Supabase that the project is active
and in Render that free instance hours remain.

## The two demonstrations (4 minutes together, after setup)

Full prompts, clicks, narration and fallbacks: [demo guide](../demo-guide.md). Seed before the clock:
`python scripts\submit_demo.py A1 --save` and `B1 --save`. Run them after G6 so record links open React.

| Step | Agent or page | Expected | YES/NO |
|---|---|---|---|
| A1 (0:00–0:55) | Codex: read Kestrel, save the upgrade | Answers VaultaDB 4.2; then Replace, and the export flagged Needs review | |
| A2 (0:55–1:15) | Activity → Conflicts | One "Needs review": Kestrel settlement export | |
| A3 (1:15–1:35) | History, valid at 2026-06-01, then Reset | 4.2 historical, then 7.1 accepted | |
| A4 (1:35–2:00) | Mesh: `Kestrel ledger database version`, Focus | 7.1, "Replaced: … 4.2", quote | |
| B1 (2:00–2:50) | Codex: second region, then ask | Dispute; production unknown; staging accepted | |
| B2 (2:50–3:05) | Activity → Conflicts | Two quotes, no winner button | |
| B3 (3:05–3:40) | Claude Code: signed runbook | Corroborate; basalt-east-5 accepted High; quartz-north-2 quarantined | |
| B4 (3:40–4:00) | Mesh: `Borealis payments failover region`, choose production | Shared centre, quotes from both agents | |

The engine outcomes are proven by tests with the exact payloads. A live agent has **not** run these scripts.

## Pilot data deletion on 9 Jan 2027

If Phase 1 has deployed, disable remote MCP at pilot shutdown and revoke the tool credentials. At pilot data
deletion, removing the approved `ebrain.user_profile` rows also removes their `mcp_grant`, `mcp_token`,
`import_job`, `import_part` and `import_seen` rows through database cascades. For the approved pilot-wide purge,
also run `delete from ebrain.mcp_client;` for the global registrations. Verify the affected tables are empty.
Complete the existing pilot procedure for the memory tables and the sign-in accounts. The pilot schedule stays
26 Dec 2026 for shutdown and 9 Jan 2027 at 08:00 IST for deletion.
