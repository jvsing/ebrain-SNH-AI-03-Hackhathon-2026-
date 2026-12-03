# E-brain — PAGE 05: Add Memory

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 05. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§2,5.2,7.1; A §2 Extract Claims / Commit & Publish.

**1. Purpose:** Nayi information ya correction evidence ke saath submit karna.  
**2. Entry:** Home/sidebar, Map correction, Conflict add evidence.  
**3. UI:** Text field, selected project/context, source/reference, occurred/effective date (if known), optional existing claim link for correction, Submit, Cancel, receipt panel.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Add Memory | Refunds                                                             |
|                                                                                  |
| Text [ Online orders refund window now 14 days.              ]                   |
| Source [ Approved policy memo REF-27                         ]                   |
| Context [ Online orders v ]  Effective [ 20 Nov 2026 ]                           |
| Existing fact [ Refund window / optional correction v ]                          |
|                                                                                  |
| [ Submit ] [ Cancel ]                                                            |
|                                                                                  |
| Receipt: Job #42 | PENDING (queued / waiting for active runtime) | Not accepted   |
| [ View job ] (after acceptance)                                                  |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Text / source / date / scope | Riya exact approved memo ka change likhti hai, source REF-27 aur online orders scope choose karti hai. Effective date unknown ho toh blank; system upload date ko effective date nahi maanta. | Same |
| Existing fact | Map se Correct aaya ho toh refund window link prefilled hai; Riya target check karti hai. Isse correction ka target clear rehta hai; overwrite force nahi hota. | Same |
| Submit | Click par validation ke baad original information aur processing receipt save hote hain. Receipt #42 PENDING aata hai, “14 days accepted” nahi. Evidence, conflict aur date evaluate hone ke baad hi accepted knowledge badlegi. | Same |
| View job | Receipt #42 click par Processing Jobs exact job select karta hai; commit ke baad hi new fact inspect ki ja sakti hai. | 12 |
| Cancel | Unsaved draft ho toh discard confirmation; confirm par origin/Home, cancel confirmation par draft safe. Existing submitted job cancel nahi hota. | 03 / Origin |

**5. Data:** Authorized actor/tenant/project, event ID, original text, source, occurrence time, context; receipt and job ID for the submitted record.  
**6. States:** Initial draft; loading submitting; success Accepted/Pending; empty text error; service error; disabled no write grant/submitting; offline no submission.  
**7. Validation:** Required text and source, valid date if supplied, allowed scope, redact secrets before processing. Source authority determined by evidence evaluation, not UI trust slider.  
**8. Navigation:** Refresh no auto-write; accepted job recover via 12; draft may be lost.  
**9. Edge cases:** Duplicate delivery returns same job; similar claim may later support the same existing memory; low-trust claim may quarantine; acceptance not factual approval.  
**10. Acceptance:** New info creates one durable job; committed decision appears in Map/History only after processing. Submitter ka eligible execution source na ho toh receipt "PENDING — waiting for active runtime — action required" dikhata hai. Order: Riya ki saved/session BYOK key pehle, phir Riya ke apne running agents (BYOI); kisi aur member ka agent/key nahi (SCR-008, D-18). Commit ke baad receipt batata hai kis source ne process kiya (e.g. "Processed via your OpenAI key" / "via your Claude Code"). Low-trust claim **Quarantined** hota hai, Accepted nahi (SCR-006).

**Stage 1.6 (SCR-016, SCR-019):** Source reference, context, effective date (timezone ke saath) aur correction target submit karte hi save hote hain aur job PENDING rehne tak unchanged rehte hain. Injection-flagged input extraction tak pahunchta hi nahi (job FAILED, safe reason `INPUT_BLOCKED`). Forget-excluded content store nahi hota. Pilot end ke baad Submit disabled, reason ke saath.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
