# Connector testing manual

Test one tool at a time. About 5 minutes each, plus one 20-minute wait. Security tests are **deferred, not passed**
([DR-13](decision-register.md)), so only the owner's account may connect remotely.

**Address for every tool:** `https://ebrain-uplb.onrender.com/mcp`

## Before you start

1. Sign in at `https://ebrain-uplb.onrender.com` and keep that tab open. The server sleeps after 15 idle minutes,
   and a sleep ends remote connections.
2. Open **Connect**. Click a tool's card to see its address and steps.

## Add the tool

| Order | Tool | How to add it |
|---|---|---|
| 1 | Claude.ai | claude.ai → **Customize** → **Connectors** → **Add custom connector** → name `E-BRAIN`, paste the address → **Connect** |
| 2 | ChatGPT | chatgpt.com → **Settings** → **Apps** (or **Plugins**) → create custom, OAuth, paste the address. Needs developer mode; saving may need a Business plan |
| 3 | Claude Code | Terminal: `claude mcp add --transport http ebrain-remote https://ebrain-uplb.onrender.com/mcp`, start `claude`, type `/mcp`, pick `ebrain-remote`, authenticate |
| 4 | Codex | `codex mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp` then `codex mcp login ebrain-remote` |
| 5 | Cursor | **Settings** → **MCP** → add a server with the address, then sign in when asked |
| 6 | Hermes | `hermes mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp --auth oauth` |

If a tool is not installed or your plan does not allow it, write **not tested**. That is not a failure.

## The same five checks for each tool

| # | Check | Do | Pass when |
|---|---|---|---|
| 1 | Sign-in and consent | add the tool | an E-BRAIN page names the tool and your GitHub name; you press **Allow** |
| 2 | Tools found | look at the tool's list | six tools |
| 3 | Read | `Using E-BRAIN, call get_context.` | it answers with your memories |
| 4 | Save | `Save this in E-BRAIN for the project spike-test: we decided the spike uses <TOOL NAME>. Quote my words.` | it says saved; **Connect** shows **Working** |
| 5 | Source name | **Activity** → **Sources** | the new session shows the tool's name |

In Claude Code, say `Using the ebrain-remote connection, ...`, because your older local `ebrain` connection has the
same tool names.

After each tool, tell your agent `tested <tool>`. It checks the connection state and the source name from the
server, so you need not copy anything.

## Reconnection and disconnect (once, with a tool that passed)

1. Close the E-BRAIN tab and use nothing for 20 minutes. Repeat check 3. **Expect:** the tool asks you to sign in
   and **Allow** again. This is the accepted pilot behaviour.
2. On **Connect**, press **Disconnect** on that tool. Repeat check 3. **Expect:** refused.

## If something fails

| You see | Meaning | Do |
|---|---|---|
| "Remote connections are not open to this account yet" | signed in as an account not on the list | use your own account; check `EBRAIN_REMOTE_ALLOW` in Render |
| The tool cannot find or add the server | the tool or plan may not support remote MCP with OAuth | write fail, with the message, and go on |
| Sign-in page loops or expires | the server was asleep | open the site, wait a minute, start again |
| Anything shows another person's data | **serious** | set `EBRAIN_REMOTE_MCP=off` in Render and report at once |

## Results

| Tool | 1 | 2 | 3 | 4 | 5 | Note |
|---|---|---|---|---|---|---|
| Claude.ai | | | | | | |
| ChatGPT | | | | | | |
| Claude Code | | | | | | |
| Codex | | | | | | |
| Cursor | | | | | | |
| Hermes | | | | | | |

Only tools that pass all five go into `EBRAIN_VERIFIED_TOOLS`, using:
`claude,chatgpt,claude-code,codex,cursor,hermes`.

## Other people

Anyone can sign in to the website today and connect **Claude Code or Codex** with the installer on the Connect page.
Claude.ai, ChatGPT, Cursor, Hermes and other remote tools stay closed to them until the deferred security tests
([release manual](universal-connect-release-manual.md), section 5) pass and `EBRAIN_REMOTE_ALLOW` is set to `*`.
