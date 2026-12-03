# E-brain — PAGE 08: Agent Bridge

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 08. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§3,5.1–5.2,7; A §1 Connected AI Agents.

**1. Purpose:** Agent ko selected workspace/project se safely connect karna.  
**2. Entry:** Optional setup from Home, sidebar or session import.  
**3. UI:** **Claude Code, Codex, Claude Web, ChatGPT Web** cards + **Other agent (import only)** card (Cursor, Hermes, OpenClaw etc. — sirf transcript import, live connection nahi). Har card: method, scope, per-project capture consent toggle, **connection state** aur **runtime activity** (alag fields), setup/import panel. Web cards plan/admin limitation aur fallback (context pack + transcript import) saaf batate hain. Connection ka matlab blanket recording permission nahi.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Agent Bridge | Refunds                                                           |
|                                                                                  |
| [ Claude Code ] [ Codex ] [ Claude Web ] [ ChatGPT Web ] [ Other (import only) ] |
| Selected agent: Claude Code | Project [ Refunds v ]                              |
| Capture consent (this project): [ ON / OFF ]  -> auto-processing after consent   |
| [ Confirm permission ]                                                           |
| [ Configure Claude Code ] [ Verify ]                                             |
| Connection: Disconnected / Connecting / Connected / Failed                       |
| Runtime:    Active now / Not active (last active 10:42)                          |
|                                                                                  |
| Web cards: connector if plan allows; else [ Copy context pack ] [ Import chat ]  |
| Other agent: [ Import session ]                                                  |
| [ Disconnect / Revoke ] (confirm if connected)                                   |
| [ Skip / Back ]                                                                  |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Agent + scope | Selected agent ka available connection ya import option dikhega; exact method abhi undecided hai. Refunds scope bind hota hai; unrelated repositories capture nahi hone chahiye. | Same |
| Confirm permission | Riya permitted prompts/results aur project review karke consent deti hai. Consent deny ho toh config/ingestion start nahi hota; Skip se normal app available. | Same |
| Configure Claude | Supported setup ki instructions dikhengi (exact method TBD). Riya apne Claude setup mein config apply karti hai; sirf button click se agent connected nahi maana jaata. | Same |
| Verify | Actual permitted connection verify hoti hai. Valid event → Connected; missing/invalid event → Failed/Disconnected with reason. | Same |
| Import session | Other agent (Cursor/Hermes/OpenClaw) ya web chat ka supported export (.md/.txt/.json/.jsonl) upload karke submit karne par scope aur file validity check, phir saved processing receipt. Import accepted ≠ live agent connected. | 12 |
| Copy context pack (web) | Claude Web / ChatGPT Web connector plan mein allowed nahi ho toh scoped context pack copy karke chat mein paste. Baad mein woh chat import ho toh pasted pack naya evidence nahi maana jaata. | Same |
| Capture consent | Project-level consent ON hone ke baad sessions automatically process hote hain; sirf validated claims Accepted bante hain. OFF karne par aage capture band, committed memory safe. | Same |
| Disconnect / Revoke | Confirm ke baad future connector access revoke hota hai; purane committed memories automatically delete nahi hote. | Same |
| Skip / Back | Setup optional hai; no permission granted ya auto-import. Workspace Home par manual Add/Ask still available. | 03 |

**4a. Owner decisions 3 Dec 2026 (SCR-008, SCR-009):**
- **CLI login (D-20):** a device code entered from the terminal. Riya approves it here, choosing the workspace and project scope. Each connection gets its own revocable credential (A-014).
- **Intelligence source panel (D-23, D-25, D-26):**
  - Shows the order: "Your API key (BYOK) → your agents (BYOI) → Pending".
  - **Add/replace key**: provider (Anthropic / OpenAI / OpenAI-compatible endpoint) and storage (session-only or encrypted saved).
  - The key is write-only. After saving, only a masked reference and probe status show, never the key.
  - Capability probe result: chat / structured output / embeddings.
  - **Delete key**: confirm, then the key stops at once.
  - A saved key processes Riya's jobs even when all agents are closed. Only Riya's own sources run Riya's jobs (D-18).
- **Local embeddings (D-27, D-29):** a status line: "Local embedding runtime: installed / not installed · profile all-MiniLM-L6-v2 · N records pending embedding". When it is missing, Ask uses keyword search. Nothing is blocked.

**4b. Stage 1.6 (SCR-016, SCR-018, SCR-019):**
- **Device approval:** code daalo → [ Check code ] requesting agent, transport, connection label, time aur scope (ek project, capture off) dikhata hai, warning ke saath: "sirf apna shuru kiya login approve karein" → retention notice acknowledge → project chuno → [ Approve ]. Unknown/expired code kuch nahi dikhata; attempts rate limited.
- **Onboarding notice (BR-045):** `ebrain login`, agent skill / web connector setup, context pack / transcript import aur capture consent ON karne se pehle current notice dikhta hai; CLI login aur capture ke liye version acknowledgment zaroori.
- **Access lifecycle (BR-006):** project grant remove, member removal ya project seal hone par connection permanently revoke; dobara grant milne par naya login. Read+Write → Read par capture consent apne aap OFF.
- **Failed state:** sirf safe reason code, provider ka raw text kabhi nahi.
- **Custom endpoint (BR-042):** sirf HTTPS public endpoint (port 443); private/local/internal address, redirect ya unsafe URL refuse; key sirf approved endpoint ko jaati hai; endpoint badalne par key dobara aur naya probe. Safety deployed stack par verify hone tak sirf allow-listed endpoints.
- **Pilot shutdown (BR-046):** saare agent connection credentials revoke, pending device codes discard, naya connection aur capture band. Saved BYOK keys Vault se purge, session keys invalid, nayi key band. CLI export bhi band; **website export (P08/P14) deletion tak chalu rehna zaroori** (Org: Owner/Admin with grant; Personal: owner). View aur revoke status dikhte hain.
- **Bundle import (BR-041, SCR-020):** doosre workspace kind (ya bina declared kind) ka bundle saaf reason ke saath reject; kuch store nahi hota. Bundle untrusted input hai: unknown format/version, schema/size/reference fail ya bina quoted evidence wala claim — poora bundle reject. Bundle ke daave (kind, source, author, dates) se koi authority ya trust nahi milta; ek import ke saare records ek hi unverified source maane jaate hain.

**5. Data:** Agent connection records, connector method, scoped agent identity, permission, last verified activity, saved session progress, job ID. Exact connection and import method undecided.  
**6. States:** Initial disconnected; connecting/verifying; success verified connection or import accepted (distinct); empty no connections; error connection ya import failure; disabled missing permission; offline disconnected/unknown with Retry.  
**7. Validation:** Explicit consent, valid scope, permitted capture fields, valid session export; secrets never displayed in logs or restored from form.  
**8. Navigation:** Refresh status via service; no auto-connect or re-import. Reopen committed connection config if allowed.  
**9. Edge cases:** Denial, loss of connection, duplicate event, restart, revoked connection permission, wrong branch; import success is not native live connection.  
**10. Acceptance:** Real verification ke baad hi Connected status; denied/revoked connector cannot ingest; session import ka alag receipt milta hai; old tenant is not changed on scope switch.

## Cross-agent continuity and Evidence on Demand

Riya Codex ki usage limit ke baad Claude Code par switch karti hai (aur ulta bhi — dono directions test hongi). Connected aur authorized agent ko relevant project memory milni chahiye; full context manually repeat na karna pade. "Connected" ka matlab agent abhi chal raha hai, yeh nahi; AI kaam sirf active runtime karta hai.

**Change log:** SCR-002 applied 2 Dec 2026 (agent set, connection vs runtime fields, per-project capture consent). SCR-008/009 applied 3 Dec 2026 (device-code approval, BYOK key panel with Vault storage and probe, source order, local embedding status). Normal answer aur “Show me the evidence” alag operations hain: doosre mein actual answer-time source records aur Page 09 verification link milna chahiye. Agent connection khud evidence accuracy ya tool usage guarantee nahi karti. Exact agent integration aur supported automation HOW phase mein decide honge.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
