# E-brain — PAGE 07: Sessions & Memories

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 07. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§3,6–8,10.1; A §2 Summarize Session / Extract Claims.

**1. Purpose:** Previous AI session ka story, decisions, accepted facts aur pending work dekhna.  
**2. Entry:** Sidebar, completed session job or Ask link.  
**3. UI:** Session list with agent, project, date and processing status; detail tabs Summary / Facts / Pending work; evidence links, authorized visibility, Import session shortcut.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Sessions & Memories | Refunds                                                    |
|                                                                                  |
| [ Claude #21 | 22 Nov | Completed ]                                              |
| [ Cursor #22 | 23 Nov | Processing ]                                             |
| [ Import session ]                                                               |
|                                                                                  |
| Selected: Claude #21                                                             |
| [ Summary ] [ Facts ] [ Pending work ]                                           |
| Summary: Refund form updated; 3 tests pending                                    |
| Facts: [ Refund form implemented ] [ Evidence ]                                  |
| Pending work: Run three remaining tests                                          |
|                                                                                  |
| [ Ask about work ]                                                               |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Session row | Claude #21 select karte hi committed summary fetch hoti hai. Cursor #22 still processing hai toh “Summary pending”, fabricated result nahi. | Same |
| Summary / Facts / Pending work | Summary batati hai kal kya hua; Facts verified implementation dikhata hai; Pending work mein 3 remaining tests. Tabs sirf view change karte hain, summary regenerate nahi hoti. | Same |
| Fact / Evidence | Refund form implemented link se graph fact; Evidence se test output/diff ka permitted reference. Agent ka “done” message actual passing tests ke equal nahi maana jaata. | 09 / 06 |
| Ask about work | Click par “Refunds mein remaining work kya hai?” scoped draft Ask Memory mein aata hai. Riya Ask dabakar query execute karti hai. | 04 |
| Import session | Cursor ka previous session import karna ho toh Agent Bridge khulta hai; yahan sirf stored sessions read hote hain. | 08 |

**5. Data:** Individual sessions, original session activity, summaries, claim versions, evidence links, job status; pending work derived only if supported by session evidence.  
**6. States:** Initial list; loading detail; success summary; empty no session; pending processing (no fake summary); error failed job → 12; disabled absent grants; offline unavailable.  
**7. Validation:** Session belongs to tenant/project and viewer has grant; original transcript access separately authorized.  
**8. Navigation:** Refresh reads committed summary version; no summarization triggered by opening page. Reopen saved sessions.  
**9. Edge cases:** Crash before end → previous checkpoint survives; repeat import no duplicate; proposal is not verified implementation; session summary isn't rewritten into a false historical record.  
**10. Acceptance:** Claude captured/imported session shows summary and verified facts; later Cursor can recall relevant committed context without complete transcript.

**Summary storage (SCR-016):** Committed summary apne execution source ke saath saved record hai, "Summary" label ke saath; yeh evidence nahi aur corroboration nahi. Replay ise padhta hai, dobara generate nahi karta. Kisi input ka Forget hote hi summary hat jaati hai. Ek session ke checkpoints aur final transcript ek hi source maane jaate hain (BR-047).

**Session isolation:** Claude Code/Codex ki captured session aur Cursor, Hermes ya other agents/web chats ki imported session — har ek independent historical record rahegi (SCR-002: other agents import-only). Consolidated current knowledge multiple sessions se ban sakti hai, lekin original session ka transcript, date aur decision history overwrite nahi honge. Evidence on Demand mein permitted original session aur relevant excerpt inspect kar sakte hain.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
