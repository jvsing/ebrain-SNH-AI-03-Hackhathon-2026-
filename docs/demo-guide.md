# E-BRAIN: two demonstrations in four minutes

Two scenarios, two minutes each. All data is invented and labelled `SYNTHETIC`.

**What is proven.** The outcomes below are what the engine produced for the exact payloads in
[`demos/`](demos/), asserted by `tests/api/test_demo_scenarios.py` on a real PostgreSQL.
**What is not proven.** A live agent writes its own tool call. It may choose other names or hints. Rehearse once,
and use the fallback if an agent strays.

| Capability asked for | Shown in |
|---|---|
| Cross-agent continuity | A, B |
| Memory graph (3D Memory Mesh) | A, B |
| Contradiction engine, intentionally conflicting information | B |
| Replacement | A |
| Temporal reasoning (what was true then) | A |
| Dependency self-healing | A |
| Provenance (exact quotes, who submitted) | A, B |
| Context-aware retrieval (production and staging) | B |

## Before the clock starts (about 5 minutes, say that it was prepared)

1. Claude Code and Codex are connected: ask each to call `get_context` and check that it answers. If one says its
   stored session cannot be read, follow [onboarding](onboarding.md) first. Use normal (not administrator) windows.
2. Sign in to the React website and open **Mesh** once. A reload keeps the React session. A server sleep or restart
   requires another sign-in.
3. Seed one record per demonstration, with the script (it files each under the named agent's own sign-in):

   ```powershell
   python scripts/submit_demo.py A1 --save
   python scripts/submit_demo.py B1 --save
   ```

   Expected: `A1` → ACCEPT, ACCEPT. `B1` → ACCEPT, COEXIST (production and staging both stand).
   The script needs the repository, `pip install --require-hashes -r requirements-dev.lock`, and `ebrain login`
   for `claude-code` and `codex` using the same Windows user.
4. Open new, empty chats in Codex and Claude Code. Allow the E-BRAIN tools in advance if the agent asks.

**Rehearsing.** Add `--suffix r1` to the script and `-r1` to the project name in the prompts. The real run then
starts clean. Each project label works once: sending the same statement again changes nothing. Do not Forget demo
data you may want to show again: Forget permanently refuses the same sentences.

---

## Demonstration A: a database upgrade seen by two agents (2:00)

**Scenario.** A payments team's ledger, "Kestrel", runs the invented database VaultaDB 4.2. A settlement export
is built on that version. An upgrade happens. A second agent must learn it, history must survive, and everything
that relied on the old version must be flagged.

### Narration (opening, 10 s)

"Claude Code recorded our ledger's database last week. I'm now in Codex, a different tool, with no shared chat."

### Step 1 · Codex, new chat (0:10–0:55)

```text
Using E-BRAIN, call get_context for project synthetic-demo-kestrel and tell me what the Kestrel ledger runs in production.

Then save this to the same project as a deployment LOG, reusing the existing subject, predicate and scope names, with change_hint SUPERSEDES and valid_from 2026-11-20T00:00:00Z:
"SYNTHETIC deployment log, 20 November 2026: Kestrel ledger production was upgraded to VaultaDB 7.1, replacing the earlier version."

Report every decision E-BRAIN returns, including any other memory it affected.
```

**Expected.** First answer: VaultaDB 4.2, and the export's `vdb4` driver. Then two decisions:
**Replace** (`SUPERSEDES_EARLIER`), and a second one for the dependent record, shown as held with reason
`REEVAL_STILL_NEEDS_REVIEW`: the export now **needs review**. Nobody asked for that: E-BRAIN did it because the
export was declared to depend on the version.

### Step 2 · website, Conflicts (0:55–1:15)

Open **Activity → Conflicts**. One entry **Needs review**: `Kestrel settlement export · wire driver`.
Say: "The old driver is not silently still true, and not silently deleted."

### Step 3 · website, History (1:15–1:35)

Open **Activity → History**. Search words `Kestrel ledger`. **Valid at: date** `2026-06-01`.
**Expected:** VaultaDB **4.2**, marked historical. Press **Reset to current**: VaultaDB **7.1**, accepted.

### Step 4 · website, Memory Mesh (1:35–2:00)

Open **Mesh**, press **Refresh**, type `Kestrel ledger database version` in **Find in your memory**, Enter.
**Highlight:** the answer 7.1 (accepted), the line "Replaced: … 4.2 (Historical)", the exact quote with
"SYNTHETIC deployment log" and Codex. Press **Focus**: only the related records stay bright.

Say: "Every line is a stored record. The quote is the proof."

### Acceptance (answer YES or NO)

| # | Check |
|---|---|
| A-1 | Codex, in a fresh chat, reported VaultaDB 4.2 saved from Claude Code |
| A-2 | The upgrade was a Replace, not a dispute |
| A-3 | The settlement export shows Needs review |
| A-4 | History on 1 June 2026 shows 4.2; current shows 7.1 |
| A-5 | The Mesh answer shows 7.1, the replaced 4.2 and the quote |

### Fallback

If Codex records a dispute or new names, or stalls for more than 30 seconds, say "I'll send the exact record"
and run `python scripts/submit_demo.py A2 --save`. Continue at step 2. A-2 then shows the engine, not the agent.
If a stray memory from the agent appears, leave it: it is labelled with its own source.

---

## Demonstration B: conflicting incident information (2:00)

**Scenario.** During an incident, two people name different failover regions for the "Borealis" payments system.
Failing over to the wrong one is expensive. E-BRAIN must refuse to guess, keep both accounts, and change its mind
only when stronger evidence arrives. Staging has a different region and must not be confused with production.

Already stored (Claude Code, prepared): platform lead, production `quartz-north-2`; staging `mica-south-1`.

### Narration (opening, 10 s)

"The platform lead told us one region. Now the network lead says another."

### Step 1 · Codex, new chat (0:10–0:50)

```text
Project synthetic-demo-borealis. First call get_context. Then save this to E-BRAIN as a USER_STATEMENT. It is a separate account, not an announced change, so set no change_hint and no date. Use subject "Borealis payments", predicate "failover region", scope environment=production.
"SYNTHETIC network lead: the Borealis payments production failover region is basalt-east-5."

Then ask E-BRAIN which region production fails over to. Report the status and do not pick a winner yourself.
```

**Expected.** Decision **Dispute** (`DISPUTED_EQUAL_STANDING`). The answer is unknown for production: both regions
are **Disputed**. Staging stays accepted.

### Step 2 · website, Conflicts (0:50–1:05)

**Conflicts**: the two production regions side by side. Open **Evidence for this side** on each.
**Highlight:** two quotes, two submitters, no "pick winner" button anywhere.

### Step 3 · Claude Code, new chat (1:05–1:40)

```text
Project synthetic-demo-borealis. Save this to E-BRAIN as an authoritative DOCUMENT, with no change_hint. Use subject "Borealis payments", predicate "failover region", scope environment=production.
"SYNTHETIC signed disaster recovery runbook, 1 December 2026: the Borealis payments production failover region is basalt-east-5."

Then call get_context for the project and list the current failover region for each environment with its status.
```

**Expected.** Decision **Corroborate** (`CONFLICT_RESOLVED_BY_EVIDENCE`). Production: `basalt-east-5`, accepted,
**High** confidence. Staging: `mica-south-1`. The platform lead's `quartz-north-2` is not deleted: it is
**Quarantined** as outranked.

### Step 4 · website, Memory Mesh (1:40–2:00)

**Mesh** → **Refresh** → Find `Borealis payments failover region`.
**Expected:** E-BRAIN asks which context: `environment=production` or `environment=staging`. Choose production.
**Highlight:** `basalt-east-5` accepted, with quotes from both Codex and Claude Code; the record sits in the
**Shared** centre because two sources support it, once, not twice. Click the title, then **Evidence view**.

Say: "It disagreed with us until the evidence was good enough, and it can show why."

### Acceptance (answer YES or NO)

| # | Check |
|---|---|
| B-1 | The second account produced a dispute and no region was claimed for production |
| B-2 | Conflicts showed both quotes and offered no way to pick a winner |
| B-3 | The runbook resolved it: basalt-east-5 accepted, High |
| B-4 | quartz-north-2 is still visible as quarantined, not erased |
| B-5 | The Mesh asked for the environment and answered production only |
| B-6 | The accepted record shows both agents as sources and appears once, in Shared |

### Fallback

Step 1: `python scripts/submit_demo.py B2 --save`. Step 3: `python scripts/submit_demo.py B3 --save`.
Both are filed under the same agent's sign-in; say that you used the script.

---

## If something else goes wrong

| Symptom | Do |
|---|---|
| First page takes long | The free server sleeps. Open the site 2 minutes before you start |
| Signed out | A server sleep, restart or deploy ends the session. Sign in again; evidence links return you to the record |
| Mesh does not show the new record | Press **Refresh** below the Mesh |
| An agent says nothing is stored | Check the project label in its call; it must match exactly |
| Find shows nothing | Find is keyword search: use words from the record |

## Honest limits to state if asked

- Agents save only when asked or when they decide to; saving is not automatic. Automatic capture is off.
- Values are compared as text; a change without a hint or date becomes a dispute.
- Dependencies are tracked only when an agent declares them.
- Mesh Find is keyword search. Reasoning happens in your agent.
