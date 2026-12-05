# SCR-026: connect a coding agent with one command

Raised by: agent, from the owner's request     Status: Owner approved on 4 Dec 2026 (about 17:42 IST)

## Context

Setting up an agent needed developer work (download, Python, virtual environment, commands, config editing). The
owner holds that frictionless onboarding is part of E-BRAIN's value.

## Decisions

| ID | Decision |
|---|---|
| D-75 | The Agent setup page offers one command per system. It installs the tool (using `uv`, which brings its own Python), signs in and registers every agent found, through the new `ebrain connect`. Manual steps stay, folded away |
| D-76 | `/connect.ps1`, `/connect.sh` and the command-line package are public (no sign-in). They hold client code only. Amends D-62/D-63 only in how the tool is obtained and set up; each agent connection still signs in with its own session and acknowledges the notice |
| D-77 | The feature freeze for this item is 4 Dec 21:00 IST. The 06:00 deploy cutoff and the 08:00 deadline are unchanged |

## Accepted by the owner

A script from the E-BRAIN site runs on the user's computer and fetches `uv` (astral.sh, version pinned), Python and
libraries from third parties.

## Not done

A hosted (remote) agent server with its own OAuth sign-in, which would remove the terminal step. Roadmap.
