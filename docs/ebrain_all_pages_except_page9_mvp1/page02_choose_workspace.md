# E-brain — PAGE 02: Choose Workspace

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 02. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§1–2,5.1, Workspace, memberships, projects and access grants.

**1. Purpose:** Personal aur Organization memory separate rakhna.  
**2. Entry:** Login success, app reopen or workspace switch.  
**3. UI:** Personal card, allowed organization cards/list, allowed project picker, Continue, Sign out. No private-data preview.

```text
+----------------------------------------------------------------------------------+
|                      Choose your workspace                                       |
|                                                                                  |
| [ Personal ]          [ ShopCo (Organization) ]                                  |
|                                                                                  |
| Selected: ShopCo                                                                 |
| Project [ Refunds v ]  (only granted projects)                                   |
|                                                                                  |
| [ Continue ]                                  [ Sign out ]                       |
| Status: Choose a permitted workspace and project                                 |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Personal | Click par Riya ka private workspace select hota hai; company projects hide ho jaate hain. Abhi active scope change nahi hota, Continue ka wait hota hai. | Same |
| Organization | ShopCo select karne par Riya ki membership aur permitted projects dikhte hain. Finance access nahi hai toh Finance ka naam bhi list mein nahi dikhega. | Same |
| Project | Refunds choose karne par request ka proposed scope set hota hai; dusre project ki data preview nahi aati. | Same |
| Continue | Membership aur Refunds access dobara verify hota hai; valid hone par workspace activate hota hai. Agar grant revoke hua ho toh selection clear aur safe message. | 03 / Same |
| Sign out | Session clear; selected workspace discard; login screen. | 01 |

**5. Data:** Authenticated identity, memberships, allowed projects and read/write rights jo user ko dekhne ki permission hai.  
**6. States:** Initial picker; loading memberships; success active scope; empty no org membership (Personal workspace hamesha available — first sign-in par auto-created, SCR-001); error cannot load; disabled Continue until scope valid; offline unavailable.  
**7. Validation:** Selected tenant/project must be authorized; organization-wide scope only if granted.  
**8. Navigation:** Back to previous workspace only if still allowed. Refresh rechecks grants.  
**9. Edge cases:** Membership revoked after selection; stale project list; same-named entities in two tenants never merge.  
**10. Acceptance:** Personal selection cannot show org claims, org admin cannot open private personal memories.

**Latest clarification:** Personal aur Organization actual workspaces hain. My Work, Organization ke andar Riya ke authorized assignments aur activity ka filtered perspective hai. Private home sessions company ko automatically share nahi hote.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
