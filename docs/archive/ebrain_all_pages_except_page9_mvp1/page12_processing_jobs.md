# E-brain — PAGE 12: Processing Jobs

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 12. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§5.2,6–7,7.1; A §2 failure route.

**1. Purpose:** User ko pata chale information save hui hai, process ho rahi hai ya fail hui.  
**2. Entry:** Ingestion receipt, privacy maintenance action or sidebar.  
**3. UI:** Job list with ID/type/status/time, attempt/retry information if available, detail with safe error, decision operations and links to committed results. Refresh button. No claimed exact completion time.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Processing Jobs | Refunds                                                        |
|                                                                                  |
| [ #42 | Add memory | RUNNING ]                                                   |
| [ #41 | Claude session | COMPLETED ]                                             |
| [ #40 | Source upload | FAILED ]                                                 |
|                                                                                  |
| Selected: #42 | Attempt: as supplied                                             |
| Status: processing evidence / no committed result yet                            |
| Safe error or retry status: if returned                                          |
|                                                                                  |
| [ Refresh ]  [ Back ]   [ Reprocess ] (eligible FAILED job, original submitter)  |
| Results (enabled after commit): [ Session ] [ Source ] [ Fact ]                  |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Job row | Job #42 click → saved status aur attempts. #40 failed ho toh safe reason e.g. unsupported extraction response; no fake accepted claim. | Same |
| Refresh | Latest status dikhta hai. #42 complete hone par decision e.g. previous value replaced (history retained) aur output refs dikhte hain; same input dobara submit nahi hota. | Same |
| Result / related detail | Completed session → Sessions, committed source → Sources, accepted/affected claim → Map. Running job mein result controls disabled, taaki uncommitted info truth na lage. | 07 / 06 / 09 |
| Back | Original Add Memory/Source screen ya Home. Job independently continue hota hai, page close se cancel nahi. | Origin / 03 |

**5. Data:** Processing records, job type, attempt/status, revision, safe errors, output refs, audit receipt, **execution source** (BYOK provider/model or BYOI agent; never the key) once claimed (SCR-008). Sirf submitter ke apne sources job claim kar sakte hain (D-18). BYOK saved key ho toh agents band hone par bhi job chal sakta hai; free service so rahi ho toh "waiting for service to wake" status, progress nahi (D-28).  
**6. States:** Initial list; loading status; PENDING (reason: queued / **waiting for active runtime — action required**)/RUNNING (exactly one claimant; claimant lost → wapas PENDING, no partial commit); success COMPLETED (validated commit ke baad hi); empty no jobs; error final failure; disabled results before commit; offline status unknown. Retry scheduled shown separately when supplied. (SCR-006)  
**7. Validation:** Job scope matches actor grants; failure never represented as completed; pending/running job ka manual retry ya cancel nahi.  
**7a. Stage 1.6 (SCR-017, SCR-019):** **Reprocess** (BR-048) sirf `ATTEMPTS_EXHAUSTED`, `CAP_EXCEEDED`, `PROVIDER_ERROR` ya `VALIDATION_REJECTED` ke baad, original submitter ke liye jiske paas abhi Read+Write ho; confirm ke baad same evidence par naya linked job — evidence duplicate nahi. Forgotten, retracted, blocked, revoked ya sealed input kabhi eligible nahi; attempts bounded. **Purge job** (Forget) kabhi FAILED nahi hota; complete hone tak "blocked · purge pending" dikhta hai, aur purge, verification pass aur ledger mirror teeno confirm hone ke baad hi COMPLETED. Pilot shutdown par pending AI jobs `FAILED / PILOT_ENDED`; Forget aur retraction ke deterministic jobs chalte rehte hain.  
**8. Navigation:** Refresh/reopen fetch durable state by ID; closing page does not cancel job.  
**9. Edge cases:** Interrupted processing, invalid processing result, outdated information, partial search availability; pending invalidation means affected claims not confidently active.  
**10. Acceptance:** Duplicate request one job; interrupted processing recovery visible; final error visible without fake results; successful commit shows current knowledge and relevant decision links.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
