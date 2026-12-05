# E-BRAIN: test the critical features yourself

For the owner. The owner reports all eight tests passed on Streamlit (`2c6abae`). Repeat them on the React link
at the approved release gates. Use invented data for this checklist and a separate account or computer for an
independent installation. Commands are for Windows PowerShell. [Demonstrations](demo-guide.md)

## 0. Update your local client

Close Claude Code and Codex (close VS Code), open a new PowerShell window, then:

```powershell
$eb = "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe"
& $eb -m pip install --no-deps --force-reinstall https://ebrain-uplb.onrender.com/download/ebrain-0.1.0-py3-none-any.whl
& $eb -P -m ebrain.cli whoami
& $eb -P -m ebrain.cli capture status
```

Pass: both agents show `jvsing ... (notice acknowledged)` and `Claude Code: capture off`.
Keep this window: the later commands use `$eb`.

## 1. Sign-in and Connect

1. Open the React site, sign in with GitHub, acknowledge the notice and open **Connect**.
2. Switch between **Start fresh from today** and **Restore my previous knowledge**.

Pass: a period list appears only for Restore, and the command then starts with `$env:EBRAIN_HISTORY_DAYS=`.
Under **What E-BRAIN has received**, each agent shows waiting, previously received, or received just now.

Do not paste the page's command for this test: on your computer it would move both agents to a second
installation.

## 2. One agent saves, the other retrieves

1. Open VS Code. In **Codex**, new chat:
   `For our onboarding-demo-orchid project, remember that we selected OrchidDB (an invented database for this demo) because the demo shop needs orchid snapshots. Save this decision to E-BRAIN with its exact evidence.`
2. In **Claude Code**, new chat:
   `For the onboarding-demo-orchid project, which database did we select and why? Retrieve the decision using E-BRAIN and include its evidence link.`

Pass: Claude answers OrchidDB, gives the reason and a link. The link shows your sentence as evidence.

## 3. Website evidence and Memory Mesh

1. Open the link from test 2.
2. Open **Mesh** (Refresh if it was already open), search `OrchidDB`, open the record.
3. Open **Activity → Sources**, filter `onboarding-demo-orchid`.

Pass: the same decision, its quote and its Codex session appear in all three places.

## 4. A changed decision

In either agent:
`For the onboarding-demo-orchid project, we replaced OrchidDB with FernDB (also invented). Save this change to E-BRAIN.`
Then in the other agent, new chat: `Using E-BRAIN, which database does onboarding-demo-orchid use now?`

Pass: FernDB is current and OrchidDB is shown as earlier in **Activity → History**. If it appears in **Conflicts**
instead, the agent did not mark the change as a replacement: note it.

## 5. An empty project is explained

Ask an agent: `Use E-BRAIN get_context for the project synthetic-never-used.`

Pass: it says nothing is stored there and names projects that do hold knowledge.

## 6. Automatic capture (Claude Code)

This adds one hook to your Claude Code settings; a copy is kept as `settings.json.bak-ebrain`.

```powershell
& $eb -P -m ebrain.cli capture on
mkdir $HOME\synthetic-capture-test -Force | Out-Null; cd $HOME\synthetic-capture-test
claude -p "In this test project the invented log retention is 11 days. Reply in one sentence. Do not call any tool."
Start-Sleep 20
& $eb -P -m ebrain.cli capture status
```

Pass: the last line says a session of `synthetic-capture-test` was captured, `no memory`. On the website,
**Activity → Sources** shows it; an agent asked about it does not report it as accepted knowledge.

Optional, not yet tried by anyone: have a short chat in the **VS Code panel** (new chat, one message), close
it, wait 20 seconds, run `capture status` again. Note what happens.

While capture is on, every Claude Code session that ends with unsaved content is stored, your real work
included. Turn it off after testing unless you want that:

```powershell
& $eb -P -m ebrain.cli capture off
```

## 7. Restore an earlier session

```powershell
& $eb -P -m ebrain.cli history preview --days 1 --project synthetic-capture-test
& $eb -P -m ebrain.cli history approve --days 1 --project synthetic-capture-test
```

Type `yes`. In Claude Code (restart it first): `Restore my approved E-BRAIN history and save each part.`
It may ask you to allow the two E-BRAIN tools.

```powershell
& $eb -P -m ebrain.cli history status
```

Pass: `complete` equals `approved`. The agent may rightly decide an invented test sentence is not worth a
memory. To check that nothing is sent without approval, run `approve` again and press Enter instead.

Your real sessions: preview first and restore one project or a short period. Seven days here held about
460,000 characters, which costs agent allowance.

## 8. Sign-out

On the website, sign out, then open a record link. Pass: you must sign in again before anything is shown.

## Cleaning up

Forget (Sources, open a session, **Forget this whole session**) is permanent, and E-BRAIN then refuses the
same distinctive sentences and values for good. Invented names such as OrchidDB are safe to forget. Think
first about test data containing real words (the `onboarding-demo-shop` project holds "PostgreSQL 17").

## If something fails

Note the test number, what you typed and the exact message. `& $eb -P -m ebrain.cli capture off` stops
capture at once.
