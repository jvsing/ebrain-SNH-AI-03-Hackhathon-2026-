# E-brain — PAGE 11: Memory History

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 11. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §7.1, §§9–10, Phase 4 retroactive correction example.

**1. Purpose:** Kya kab true tha aur system ko kab pata tha, dono dekhna.  
**2. Entry:** Sidebar, Map, Ask or Conflict detail.  
**3. UI:** Fact/entity selector, independent Valid at and Known at date/time controls, Current reset, timeline/version list, evidence link, read-only indicator. Valid at = real-world date; Known at = recorded knowledge cutoff.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Memory History | Refunds | Read-only                                             |
|                                                                                  |
| Fact [ Refund window v ]                                                         |
| Valid at [ 18 Nov 2026 ]   Known at [ 21 Nov 2026 ]                              |
| [ Current reset ]                                                                |
|                                                                                  |
| Timeline: [ 7 days ] -> [ 14 days ] -> [ Date correction ]                       |
| Selected event: migration of policy date corrected                               |
| Effective: 20 Nov | Recorded: 22 Nov (illustrative)                              |
| Belief at selected clocks: 14 days (original report)                             |
| Latest corrected knowledge for 18 Nov: 7 days (if selected)                      |
|                                                                                  |
| [ Evidence ] [ Fact ]                                                            |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Fact / Valid at / Known at | Riya Refund window choose karti hai. Valid at 18 Nov, Known at 21 Nov par original report (effective 15 Nov) ke hisaab se 14 days. Known at 23 Nov karne par 22 Nov ki correction include hoti hai: effective 20 Nov, isliye 18 Nov ko 7 days. Dono clocks independent hain. | Same |
| Version / event | Date correction event click se original aur corrected dates, recorded time, reason aur permitted source dikhta hai. Yeh historical belief inspect karta hai; record edit nahi. | Same |
| Evidence / Fact | Selected event ka source ya graph fact open hota hai with same clocks; latest current fact galti se replace nahi hoti. | 06 / 09 |
| Current reset | Dono clocks latest par aate hain. Ab current online refund window 14 days; Fact link current Map kholta hai. | Same / 09 via Fact |

**5. Data:** Historical memory versions, change events, original evidence and selected time/context.  
**6. States:** Initial current; loading time query; success historical fact/belief; empty unknown at chosen date; error invalid clock/query; disabled historical mutation; offline unavailable.  
**7. Validation:** Dates parseable; valid/known independent; show timezone and interval bounds; future plan not observed fact; purged content always excluded.  
**8. Navigation:** Refresh revalidates dates and access; fresh reopen current default. Back returns matching authorized context.  
**9. Edge cases:** Late ingest, rollback with repeated value, retroactive correction, expiry, retraction, forgotten content. Don't merge distinct intervals.  
**10. Acceptance:** 18 Nov policy queried with Known at 21 Nov returns 14 days; Known at 23 Nov returns 7 days after correction; changing clocks never edits stored knowledge.

**Imported history (SCR-019, BR-032):** Bundle se import hui knowledge ka **local Known at** = yahan import hone ka time; usse pehle ke Known at query mein woh nahi dikhti. Original valid time, original known time aur source alag **Imported history** view mein read-only dikhte hain, label: "bundle ke mutabik, yahan verified nahi". Woh local truth ya confidence ko feed nahi karta. Bundle ke clocks aur source sirf daave hain, historical authenticity ka saboot nahi (SCR-021).

**Reliability status (SCR-022 Option A, BR-017/019):** pending dependent memory ki presentation `Needs review` / `Reevaluation pending` hai, visible aur hidden trigger dono ke liye identical. Triggering-event timestamps/sequences ya unhe reveal karne wale status-version fields public history mein nahi aate; restricted names, IDs, records, counts, edges, evidence, explanations aur diffs bhi nahi. Internal replay clocks safe rehte hain. Narrow indirect status-transition timing inference approved hai; stale dependent knowledge current Accepted truth nahi (EX-66). Baaki historical records par existing grants aur clock semantics apply hote hain.

**Latest history requirement:** Session History (kya hua), Knowledge History (kya kab valid tha), aur Structure History (categories/relationships kab change hue) alag meanings hain. Page 07 original sessions inspect karta hai; Page 09 historical structure visualize kar sakta hai. Evidence link se original answer-time memory inspect karte waqt latest memory silently substitute nahi hogi. Retention aur current permission apply hongi.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
