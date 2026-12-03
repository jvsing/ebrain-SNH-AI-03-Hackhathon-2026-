# E-brain — PAGE 14: Privacy & Sharing

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 14. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §9 explicit sanitized sharing; Phase 5 deletion and retention; B §5.1.

**1. Purpose:** User selected knowledge share ya authorized content forget kar sake without exposing private sessions.  
**2. Entry:** Sidebar or selected memory in Map.  
**3. UI:** Selected permitted content, visibility/scope, Share selected facts and Forget panels, destination selector, safe preview, separate confirmations, status/receipt. Preview/approval UI is PROPOSED; exact implementation undecided.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Privacy & Sharing | Personal (illustrative)                                      |
|                                                                                  |
| Facts [x] Refund test strategy    [ ] Private debug note                         |
| Destination [ ShopCo / Refunds v ]                                               |
| [ Share preview ]                                                                |
| Safe preview: selected strategy + permitted provenance                           |
| [ Confirm share ] [ Cancel ]                                                     |
|                                                                                  |
| Forget target [ Private debug note v ]                                           |
| [ Forget preview ]                                                               |
| Impact: note, linked summary/extracts, index and history                         |
| [ Confirm forget ] (irreversible) [ Cancel ]                                     |
| Receipt: share / purge pending / completed                                       |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Select facts + destination | Riya personal session se sirf refund test strategy select karti hai, private debug note unchecked. ShopCo Refunds destination choose karti hai; both scopes must allow transfer. | Same |
| Share preview | Sanitized copy aur safe source reference dikhta hai; private transcript, unselected note aur private IDs excluded. Preview live destination mein kuch publish nahi karta. | Same |
| Confirm share | Explicit confirm par source/destination permissions aur latest selection recheck hoti hain; separate authorized copy/job receipt milta hai. Destination revoked ho toh blocked, no copy. | Same / 12 |
| Forget preview | Riya private debug note select karke impact dekhti hai: affected summary, claims, search results, summaries and history. Abhi delete nahi hua. | Same |
| Confirm forget | Irreversible confirm accepted hone par target retrieval block; removal job #43. Completion se pehle bhi old note query mein nahi aana chahiye; job failure par block remains. External exported copies recall guaranteed nahi. | 12 |
| Cancel | Preview close aur no mutation; current scope/revision change par old preview invalid. | Same / Origin |

**5. Data:** Selected claim/evidence IDs, source/destination grants, proposed safe preview, target revision, deletion scope, removal receipt.  
**6. States:** Initial policy/selection; loading preview/submit; success copy or purge receipt; empty no eligible content; error denied/stale preview/job failure; disabled without grant/confirmation; offline no changes.  
**7. Validation:** Explicit allowed source AND destination, safe content/provenance, selected target and current revision, confirmed irreversible forget; no implicit sharing or live cross-tenant edges. **Forget authority (D-12):** Organization content sirf Organization Owner jiske paas us project ka explicit grant ho; Personal content sirf Personal workspace owner. Agent share prepare kar sakta hai, lekin copy sirf yahan user ke confirm ke baad. Pilot retention: data 9 Jan 2027 08:00 IST ko delete; tab tak export available (FR-050). Saved BYOK keys bhi retention par purge hoti hain aur user P08 se kabhi bhi delete kar sakta hai (SCR-008). Forget impact mein semantic vectors bhi shamil hain; forget ek content-free ledger entry banata hai jo backup restore ke baad dobara apply hoti hai (SCR-009, D-32).  
**8. Navigation:** Refresh never repeats confirm; discard preview on scope/revision change; reopen durable deletion status.  
**9. Edge cases:** Destination revoked during preview; repeated confirmation; deletion incomplete (keep retrieval blocked); old summary/search result/history cannot resurrect purged content; exported copies not automatically recalled.  
**10. Acceptance:** Only chosen sanitized copy appears in destination; original private transcript remains private; forgotten content absent even in historical query after block/purge.

**Evidence verification links:** Link forward karne se private data access nahi milta. Current permission revoke ya authorized forget hone ke baad purana link bhi protected evidence expose nahi karega.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
