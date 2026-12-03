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
| Select facts + destination | Riya personal session se sirf refund test strategy select karti hai, private debug note unchecked. ShopCo Refunds destination choose karti hai; authority BR-041 ke hisaab se dono taraf check hoti hai. | Same |
| Share preview | Sanitized copy aur safe source reference dikhta hai; private transcript, unselected note aur private IDs excluded. Preview live destination mein kuch publish nahi karta. | Same |
| Confirm share | Explicit confirm par source/destination permissions aur latest selection recheck hoti hain; separate authorized copy/job receipt milta hai. Destination revoked ho toh blocked, no copy. | Same / 12 |
| Forget preview | Riya private debug note select karke impact dekhti hai: affected summary, claims, search results, summaries and history. Abhi delete nahi hua. | Same |
| Confirm forget | Irreversible confirm accepted hone par target retrieval block; removal job #43. Completion se pehle bhi old note query mein nahi aana chahiye; job failure par block remains. External exported copies recall guaranteed nahi. | 12 |
| Cancel | Preview close aur no mutation; current scope/revision change par old preview invalid. | Same / Origin |

**5. Data:** Selected claim/evidence IDs, source/destination grants, proposed safe preview, target revision, deletion scope, removal receipt.  
**6. States:** Initial policy/selection; loading preview/submit; success copy or purge receipt; empty no eligible content; error denied/stale preview/job failure; disabled without grant/confirmation; offline no changes.  
**7. Validation:** Explicit allowed source AND destination, safe content/provenance, selected target and current revision, confirmed irreversible forget; no implicit sharing or live cross-tenant edges. **Forget authority (D-12):** Organization content sirf Organization Owner jiske paas us project ka explicit grant ho; Personal content sirf Personal workspace owner. (Sealed project ke liye extra deletion-only raaste: BR-052, neeche.) Agent share prepare kar sakta hai, lekin copy sirf yahan user ke confirm ke baad. Pilot retention: data 9 Jan 2027 08:00 IST ko delete; tab tak export available (FR-050). Saved BYOK keys pilot shutdown (26 Dec) par hi purge hoti hain aur user P08 se kabhi bhi delete kar sakta hai (SCR-008). Forget impact mein semantic vectors bhi shamil hain; forget ek content-free ledger entry banata hai jo backup restore ke baad dobara apply hoti hai (SCR-009, D-32).  
**8. Navigation:** Refresh never repeats confirm; discard preview on scope/revision change; reopen durable deletion status.  
**9. Edge cases:** Destination revoked during preview; repeated confirmation; deletion incomplete (keep retrieval blocked); old summary/search result/history cannot resurrect purged content; exported copies not automatically recalled.  
**10. Acceptance:** Only chosen sanitized copy appears in destination; original private transcript remains private; forgotten content absent even in historical query after block/purge.

**Share authority (SCR-018, BR-041):** Personal → Organization: sirf Personal owner, destination par Read+Write ke saath. Organization → Organization: source Org ka Owner/Admin jiske paas source aur destination dono par Read+Write ho. **Organization → Personal MVP mein allowed nahi**, na Personal → Personal. Sealed project source ya destination nahi. Bundle sirf usi tarah ke workspace mein import hota hai jahan se nikla.

**Forget aur Share confirm (SCR-017):** Confirm par authority aur preview revision dobara check; stale preview reject, kuch nahi badalta. Forget confirm hote hi saara affected content ek saath har jagah se block; purge job complete hone tak tracked rehta hai. Receipt "completed" sirf deletion evidence par: purge, verification pass aur external ledger mirror teeno confirm; tab tak "pending". Completed ka matlab backups mit gaye, yeh daawa nahi. Preview saaf batata hai: usi origin ke naye versions, same session aur matching content/segments dobara import nahi honge; paraphrase ya badla hua text pakadne ki guarantee nahi; independent records bache rehte hain (same-project matches preview mein listed, user chahe toh add kare).

**Sealed project (SCR-020, BR-051):** Sealing se Forget nahi rukta. Forget authority wala (Org Owner with grant) normal preview → confirm chalata hai; preview mein sirf identifiers, kinds, dates aur counts, content nahi; project ka aur kuch nahi khulta. Bina authority wala grant holder **Forget request** lodge kar sakta hai: pending rehti hai, kuch delete nahi hota, "completed" kabhi nahi dikhta; managers aur authority wale ko dikhti hai. **Approval (SCR-021, BR-052):** koi bhi Organization Owner bina grant ke verified lodged request approve kar sakta hai (P13) — yeh sirf deletion authority hai. Koi grant holder hi na bacha ho toh restricted compliance process: requester apne account se confirm kare; system sirf unke author/submit kiye records chunta hai; operator content nahi dekhta aur kuch apni marzi se delete nahi karta. Authority establish na ho toh request unresolved rehti hai, success nahi dikhta, content retention par delete hota hai.

**Pilot shutdown (BR-046):** 26 Dec 2026 08:00 IST ke baad Share band; saved BYOK keys usi waqt purge; website view, **export**, retraction aur Forget 9 Jan 2027 tak chalu. Sealed project ka content recovery ke baad hi export ho sakta hai.

**Evidence verification links:** Link forward karne se private data access nahi milta. Current permission revoke ya authorized forget hone ke baad purana link bhi protected evidence expose nahi karega.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
