# E-BRAIN: your first ten minutes

You need Claude Code or Codex (the command line or the VS Code
extension) and a GitHub account.

1. Open the React link from the owner and sign in with GitHub. The first visit after a quiet period can take up
   to a minute. A server sleep, restart or redeploy ends the web session.
2. Acknowledge the notice and open **Connect**. On Streamlit the menu entry is **Agent setup**.
3. Choose **Start fresh from today** (nothing old is read) or **Restore my previous knowledge** and a period.
4. Copy the command shown, paste it into a normal PowerShell window, not "as administrator" (Windows), or a terminal (macOS, Linux)
   and press Enter.
   Read the notice, type `yes`, and sign in with GitHub in the browser window that opens (once per agent).
5. When asked **Turn on automatic session capture?**, type `y` to turn it on or press Enter to leave it off.
6. Only if you chose restore: read the list of sessions and their size. Type `yes` to approve, anything else
   to cancel.
7. Restart Claude Code and Codex. If you approved a restore, tell one agent:
   `Restore my approved E-BRAIN history and save each part.`
8. In one agent (for example Codex), paste:
   `For our onboarding-demo-orchid project, remember that we selected OrchidDB (an invented database for this demo) because the demo shop needs orchid snapshots. Save this decision to E-BRAIN with its exact evidence.`
9. In the other agent, in a new chat, paste:
   `For the onboarding-demo-orchid project, which database did we select and why? Retrieve the decision using E-BRAIN and include its evidence link.`
10. Open the evidence link. On the website, open **Mesh** and find the `onboarding-demo-orchid` records. Use
    **Activity → Sources** to see the stored text. During the `/new/` preview, links from agents still open Streamlit.

## Three different things

| What you see | Meaning |
|---|---|
| A stored session | Its text is kept as evidence |
| Knowledge extracted | An agent or you proposed facts that quote that evidence |
| An accepted memory | E-BRAIN accepted it. Only this is current knowledge; disputed and rejected items are not |

## Removing the demonstration

In **Activity → Sources**, filter by `onboarding-demo-orchid`, open each session and choose **Forget this
whole session**. Forget is permanent, and E-BRAIN will refuse to store the same sentences again.

## If an agent says the stored session cannot be read

Run these in a normal PowerShell window (not as administrator), then restart the agent. Use `codex` for Codex.

```powershell
$eb = "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe"      # or: "$(uv tool dir)\ebrain\Scripts\python.exe"
& $eb -P -m ebrain.cli logout --agent claude-code
& $eb -P -m ebrain.cli login --server https://ebrain-uplb.onrender.com --agent claude-code
```

## If an agent says nothing is stored

That is normal for a new workspace or project. Knowledge is filed under a project label, normally the
repository's name. Ask the agent to call `get_context` without a project to see everything accepted.

The installer was tested on Windows desktop. macOS end-to-end use is unverified. Linux installation is partly
verified. Phones and tablets are unsupported. [Compatibility](compatibility.md) · [Mentor guide](mentor-guide.md)
