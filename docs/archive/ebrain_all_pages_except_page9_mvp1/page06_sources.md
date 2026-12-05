# E-brain — PAGE 06: Sources

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 06. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§4,5.2,6,7.1,9, Phase 5.

**1. Purpose:** Facts ka original source dekhna aur new evidence dena.  
**2. Entry:** Sidebar, answer citations or graph inspector.  
**3. UI:** Source list; document upload or event import form for permitted writer; source detail with safe content/reference, source type, observation/ingestion times, related claims, independent/derived/retracted labels; authorized Retract dialog.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Sources | Refunds                                                                |
|                                                                                  |
| [ Policy memo REF-27 ]     [ Customer FAQ v1 ]                                   |
| [ Upload document ] [ Event import form ] [ Submit ]                               |
|                                                                                  |
| Selected: REF-27 | Official policy memo                                          |
| Observed/effective: 20 Nov | Received: 22 Nov                                    |
| Safe reference: REF-27 | Independent evidence                                    |
| Related claim: [ Refund window ]                                                 |
|                                                                                  |
| [ Retract ]  (authorized only)                                                   |
| Confirm retraction: [ reason ] [ Confirm ] [ Cancel ]                            |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Source row | REF-27 click se original allowed memo/reference, effective date, receive date aur lineage khulti hai. Agar memo FAQ mein copy hua hai toh derived label, independent confirmation nahi. | Same |
| Upload / event record / Submit | Riya supported policy document choose karti hai ya approved event record bharti hai. Submit par format, size aur permission check; durable receipt milta hai. Unsupported file par error, no job. | Same / 12 via receipt |
| Related claim | Refund window link se Knowledge Map usi fact ko select karta hai; source aur claim ka connection samajh aata hai. | 09 |
| Retract / reason / Confirm | Admin ko pata chala REF-27 galat issue hua tha. Reason enter karke confirm karne par authorized retraction job banta hai; affected memories dobara evaluate hoti hain. Delete aur retraction same nahi hain. | 12 |
| Cancel | Retraction dialog band; memo aur fact unchanged. | Same |

**5. Data:** Source records, original events, evidence, origin/derivation links, claim links, permissions authorized view mein. Supported formats .md/.txt (docs), transcripts .md/.txt/.json/.jsonl; ≤ 5 MB per file (D-06). **Retract sirf Owner/Admin jinke paas us project ka write grant hai** (SCR-005, D-03); Member ko Retract dikhta hi nahi.  
**6. States:** Initial list; loading detail/upload; success receipt; empty no sources; error invalid/unsupported file or unavailable evidence; disabled unauthorized retract/upload; offline unavailable.  
**7. Validation:** Supported format/size (TBD), authorized source and project, retraction reason and target revision; no arbitrary source impersonation.  
**8. Navigation:** Back → origin; refresh reloads source status; lost selection if removed.  
**9. Edge cases:** Duplicate import; echo is not independent evidence; deletion ≠ explicit retraction; unavailable quote cannot be reconstructed from model.  
**10. Acceptance:** Source lineage visible only if permitted; retraction recomputes impacted claims, preserves historical belief unless purged.

**Upload aur event record (FR-054, SCR-019):** Yeh dono P06 ke apne actions hain aur Read+Write chahiye. Document: .md/.txt, ≤ 5 MB. Event record: source reference, text, event time, context, optional effective date. Har ek se ek evidence item aur ek job receipt; double submit se ek hi job. Secret filter, Forget exclusion aur injection screening lagte hain. Portable bundle import FR-008 ka hai (CLI · P08 · P14), P06 ka nahi.
**Acceptance:** Read-only user ke liye disabled/refused; unsupported ya badi file se koi job nahi; event record ki date, context aur source reference pending mein bhi safe.

**Retraction reason (SCR-016):** User ka likha reason authorized, purgeable content ki tarah alag save hota hai; event mein sirf safe reason code.

**Pilot shutdown (SCR-020, BR-046):** 26 Dec 2026 08:00 IST ke baad upload, event record aur import band; **Retract chalu rehta hai** (Owner/Admin with write) aur uske dependents ka deterministic re-evaluation bhi. Sealed project par Retract band.

**Evidence on Demand:** External agent ya Ask se evidence link aaye toh exactly referenced source aur original record/version open ho; related source se substitute na ho. Deleted, restricted ya missing record unavailable dikhana hai. Supporting aur opposing evidence dono relevant hone par visible honge.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
