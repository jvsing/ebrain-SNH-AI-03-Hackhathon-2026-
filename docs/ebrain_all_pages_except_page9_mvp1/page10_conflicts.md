# E-brain — PAGE 10: Conflicts

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 10. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §7.1 Evaluate Rules / Semantic Review / Plan Decision; B §§9–10.

**1. Purpose:** Genuine contradictory claims aur unka reason samajhna.  
**2. Entry:** Sidebar, map contradiction edge or job result.  
**3. UI:** Conflict list with open/resolved state, side-by-side competing claims, scope/times, supporting/opposing evidence, source authority, score and reason if supplied, add evidence action.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Conflicts | Refunds                                                              |
|                                                                                  |
| [ Open / resolved conflict rows ]                                                |
| [ Refund window: 14 days vs 30 days ]                                            |
|                                                                                  |
| Approved policy memo        | Support chat claim                                 |
| 14 days | supported         | 30 days | quarantined                              |
| Scope: Online orders        | Same scope                                         |
| Reason: stronger evidence   | Independent roots: as supplied                     |
|                                                                                  |
| [ Fact ] [ Source ] [ Add evidence: Memory / Source ]                            |
| [ History ] [ Refresh ]                                                          |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Conflict row | Refund window 14 vs 30 days select karne par dono competing claims, effective dates, source aur system decision dikhti hai. Equal evidence ho toh DISPUTED, koi random winner nahi. | Same |
| Fact / source link | 14-day fact select → Map; chat claim ka allowed original evidence → Sources. Restricted original quote ho toh safe reference ya unavailable, not fabricated text. | 09 / 06 |
| Add evidence | New signed policy aayi ho toh Add Memory ya source upload choose karo. Selected conflict/scope carried; job process hone ke baad conflict ka result reevaluate hota hai. Yahan direct “pick winner” button nahi. | 05 / 06 |
| History | Previous rulings aur kab system ne 7/14-day policy accept ki dekho; record overwrite nahi hota. | 11 |
| Refresh | Naya evidence job complete hua toh revised conflict status fetch hota hai; refresh reprocessing ya manual resolution trigger nahi karta. | Same |

**5. Data:** Conflict records, candidate/current claim IDs, source/evidence summaries, reason code, affected memories and current revision.  
**6. States:** Initial list; loading comparison; success resolved/open; empty no visible conflicts; error missing claim; disabled write controls without grants; offline unavailable.  
**7. Validation:** Match identity, scope and time before treating claims as incompatible; UI does not choose winner.  
**8. Navigation:** Back → origin; refresh preserves only valid conflict selection; revoked access clears it.  
**9. Edge cases:** Different environments coexist; copied source no independent boost; equal authority remains disputed; earlier claim may have been false, not historical truth.  
**10. Acceptance:** 14 vs 30 days same-scope refund window shows supported/quarantined or disputed as evidence evaluation determines; new evidence updates same record after evaluation.

**Status vocabulary (SCR-006):** Quarantined = kamzor/unverified claim jo kabhi accepted nahi hua (answer mein nahi aata). Retracted = pehle maana gaya belief jo galat sabit hua — "historical truth" nahi. Disputed = barabar standing, dono sides. Labels Page 09 §7 ke saath same hain.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
