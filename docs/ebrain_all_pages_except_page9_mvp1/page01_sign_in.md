# E-brain — PAGE 01: Sign In

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 01. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §5.1, Workspace Guard. Public screen; no sidebar.

**1. Purpose:** User kaun hai identify karna — bina password ke, verified identity se.  
**2. Entry:** First open, sign out, session invalid/expired.  
**3. UI:** E-brain heading, **Sign in with GitHub** (primary), **Continue with Google** (verified fallback), pilot retention notice, error area. E-brain koi password nahi rakhta.

```text
+----------------------------------------------------------------------------------+
|                            E-brain                                               |
|                          Welcome                                                 |
|                                                                                  |
| [ Sign in with GitHub ]          (primary)                                       |
| [ Continue with Google ]         (verified fallback)                             |
|                                                                                  |
| Pilot notice: data kept until 26 Dec 2026 08:00 IST + 14 days;                   |
| deleted on 9 Jan 2027 08:00 IST. Export available until then.                    |
|                                                                                  |
| [ Retry ] (service unavailable only)                                             |
| Status: Redirecting / Sign in failed / Ready                                     |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Sign in with GitHub | Riya GitHub par sign in karti hai. Verified identity milne par session banta hai. Pehli baar ho toh account + Personal workspace apne aap banta hai (open sign-up). | 02 |
| Continue with Google | Jinke paas GitHub nahi, ya GitHub flow fail ho — Google ki verified identity se same behavior. Identity verification kabhi disable nahi hota. | 02 |
| Retention notice | Pehle use se pehle dikhta hai: pilot kab khatam, data kab delete, export kab tak. | Same |
| Retry | Service unavailable ho toh Retry service ko dobara check karta hai, login repeat nahi karta. | Same |

**5. Data:** Verified provider identity (GitHub ya Google) aur session validity. Password store nahi hota.  
**6. States:** Initial; redirecting; success redirect; error sign-in failed/cancelled/service; disabled while redirecting; offline retry.  
**7. Validation:** Sirf provider-verified identity accept; unverified identity refuse — koi account ya workspace nahi banta.  
**8. Navigation:** Valid existing session → 02. Protected deep links pehle sign-in maangte hain, phir sirf allowed ho toh target.  
**9. Edge cases:** Expired session, duplicate click, provider cancel/failure, service unavailable, unverified identity.  
**10. Acceptance:** Verified GitHub/Google user 02 tak pahunchta hai aur notice dekh chuka hota hai; failure kabhi workspace data expose nahi karta. (PRD FR-001, FR-050)

**Change log:** SCR-001 applied 2 Dec 2026 (D-02, D-11, D-13).

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
