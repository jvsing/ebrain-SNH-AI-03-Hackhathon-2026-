# E-brain — PAGE 04: Ask Memory

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 04. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §10 Fast Retrieval, §10.1; A §1 read path.

**1. Purpose:** Correct, scoped current/historical answer jaldi nikalna.  
**2. Entry:** Home/sidebar or contextual link from Map/Sessions.  
**3. UI:** Question field, context picker (project/entity/environment/repo/worker as applicable), optional Valid at / Known at, Ask, answer card, source links, pending/stale/disputed badges.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Ask Memory | Refunds                                                             |
|                                                                                  |
| Question [ What is the refund request window?                ]                   |
| Context  [ Refunds v ] [ Online orders v ]                                       |
| Valid at [ Current v ]      Known at [ Current v ]                               |
| [ Ask ]                                                                          |
|                                                                                  |
| Result: 14 days (supported; illustrative)                                        |
| [ Clarify context: Online orders / Store orders ] (if needed)                    |
| [ Evidence ] [ Fact ] [ Session ] [ History ]
| Evidence detail: [ Verify in Knowledge Map ]                                                                         |
| Pending/stale/disputed notices appear here when applicable                       |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Question / context / clocks | Riya online order ka refund window poochti hai. Valid at = 10 Nov aur Known at = 20 Nov select karne par request un dates ka answer maangegi; typing ya date selection koi memory edit nahi karti. | Same |
| Ask | Click par Sirf selected scope ki accepted knowledge retrieve hoti hai. Current verified policy 14 din hai toh answer, source aur status aate hain; simple answer ke liye unnecessary processing ka wait nahi hoga. Pending correction ho toh warning aati hai. | Same |
| Clarify context | Agar online aur store orders ki policies alag hain, system authorized options deta hai. Online select karke Riya Ask dobara dabati hai; system guess nahi karta. | Same |
| Evidence / Fact / Session | Evidence se signed policy ka source, Fact se refund window node, Session se uska authorized discussion khulta hai. Original scope aur clocks carry hote hain, taaki wrong version na dikhe. | 06 / 09 / 07 |
| History | 14 din kab se apply hua aur us waqt E-brain ko kya pata tha inspect karne ke liye timeline kholti hai. | 11 |

**5. Data:** Question, authorized context, dates, accepted/disputed/stale facts, evidence refs, knowledge revision, relevant pending updates; Required answer information.  
**5a. Retrieval mode (SCR-009):** Answer card par mode label: **Keyword** (PostgreSQL full-text + aliases; hamesha available) ya **Hybrid** (keyword + semantic, sirf jab user ka authorized embedding API configured ho; agent/CLI Ask local embedding runtime use karta hai). E-BRAIN cloud koi embedding model nahi chalata. Semantic match kabhi permission/scope bypass nahi karta.  
**6. States:** Initial empty query; loading search; success supported/disputed/stale/needs-context; empty unknown/no eligible fact; error query failure; disabled blank query/invalid scope; offline unavailable. Search limited ho toh limitation clearly show ho.  
**7. Validation:** Nonblank question, permitted scope, parseable clocks; no invented entity/date; future planned vs observed distinguished.  
**8. Navigation:** Refresh doesn't auto-submit; result belongs to original scope/revision and is cleared on workspace change.  
**9. Edge cases:** Equal trust → both alternatives; stale/expired ≠ opposite fact; pending update → show current committed answer + warning. Simple recall unnecessary processing se block nahi hona chahiye.  
**10. Acceptance:** 14-day refund window current, 7-day historical; ambiguous query asks context; forbidden content never appears. Answer aur evidence retrieval fast hona chahiye; exact target TBD.

## Evidence on Demand — latest agreed requirement

Riya normal answer mein 14-day refund policy dekhti hai. “Show me the evidence” par usi answer ke time par use hui memory versions, original supporting/opposing records, decisions aur related sessions milenge. Source absent ho toh “Evidence unavailable”, invented quote nahi. “You can verify this yourself in the Knowledge Map” link Page 09 par exact query aur record selection kholega. Nayi knowledge aayi ho toh original answer aur latest state alag dikhni chahiye. Focus Mode Page 09 ka visual feature hai.

**Snapshot visibility (SCR-017, BR-043):** Saved question aur summary sirf tab dikhte hain jab viewer saara contributing content abhi dekh sakta ho. Warna woh dono hide, hidden items omit, aur sirf ek generic "Unavailable" notice — hidden items ka count, role ya position kabhi nahi. Forget confirm hote hi affected content turant Ask aur evidence se band.

**Pending dependency reevaluation (SCR-022 Option A, BR-017/019):** already-authorized memory ke liye sirf `Needs review` status aur `Reevaluation pending` reason; visible aur hidden triggering change ki presentation identical. Koi hidden-specific `Unavailable` reason, restricted names/IDs/records/counts/edges/evidence/explanation/diff ya triggering-event timestamp nahi. Sirf status transition se narrow indirect timing inference approved hai; stale dependent knowledge kabhi Accepted current truth nahi (EX-66). Snapshot unavailability ka alag rule upar unchanged hai.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
