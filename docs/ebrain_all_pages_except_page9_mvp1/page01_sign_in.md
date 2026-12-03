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
| Pilot notice (version shown): pilot ends 26 Dec 2026 08:00 IST;                  |
| capture, AI, agent links stop, saved API keys deleted; view/export/Forget till   |
| deletion on 9 Jan 2027 08:00 IST. Sign-in creates an account record.             |
| After first sign-in: [ ] I have read this notice  [ Acknowledge and continue ]   |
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

**5. Data:** Verified provider identity (GitHub ya Google) aur session validity (auth server se confirm, sirf token signature nahi; SCR-023). Password store nahi hota.  
**6. States:** Initial; redirecting; success redirect; error sign-in failed/cancelled/service; disabled while redirecting; offline retry.  
**7. Validation:** Sirf provider-verified identity accept; unverified identity refuse — koi account ya workspace nahi banta.  
**8. Navigation:** Valid existing session → 02. Protected deep links pehle sign-in maangte hain, phir sirf allowed ho toh target.  
**9. Edge cases:** Expired, signed-out, revoked ya disabled session, duplicate click, provider cancel/failure, service unavailable, unverified identity, kisi aur browser mein copy kiya hua sign-in callback ("Sign in failed", koi session nahi).  
**10. Acceptance:** Verified GitHub/Google user 02 tak pahunchta hai aur notice dekh chuka hota hai; failure kabhi workspace data expose nahi karta. (PRD FR-001, FR-050)

**Notice acknowledgment (SCR-019, BR-045):** First sign-in ke baad (ya notice ka naya version aane par) user current notice version acknowledge karta hai; tabhi account data aur Personal workspace banta hai. Sign-in se sirf auth provider ka zaroori account record banta hai (managed-auth metadata, application data nahi) — notice yeh batata hai. Acknowledge na kare toh kuch provision nahi hota. Pilot shutdown (26 Dec) ke baad naya account nahi banta (auth provider par naye sign-up bhi band); purane users view/export/retraction/Forget ke liye sign in kar sakte hain. Saved provider API keys shutdown par delete ho jaati hain. External GitHub/Google account delete karne ka koi daawa nahi.

**Sign-in security (SCR-023):** Sign-in usi browser mein poora hota hai jahan shuru hua (PKCE, one-time). Callback link dusre browser mein kholne se login nahi hota (EX-67). Session confirm na ho paaye toh safe error + Retry, koi data nahi (EX-68). Email/password login nahi hai (EX-69). Account par koi unverified identity ho toh access band: safe "account needs recovery" message, koi data nahi; recovery operator ke audited process se, data apne aap delete nahi hota (EX-73).

**Change log:** SCR-023 applied 3 Dec 2026. SCR-001 applied 2 Dec 2026 (D-02, D-11, D-13). SCR-019 applied 3 Dec 2026 (versioned acknowledgment, pilot end). SCR-020 applied 3 Dec 2026 (pilot shutdown).

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
