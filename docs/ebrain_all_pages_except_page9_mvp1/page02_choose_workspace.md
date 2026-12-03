# E-brain — PAGE 02: Choose Workspace

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 02. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§1–2,5.1, Workspace, memberships, projects and access grants.

**1. Purpose:** Personal aur Organization memory separate rakhna.  
**2. Entry:** Login success, app reopen or workspace switch.  
**3. UI:** Personal card, allowed organization cards/list, Create Organization, authorized Create project, allowed project picker, Continue, Sign out. Creation works before an active project is selected (SCR-022); no private-data preview.

```text
+----------------------------------------------------------------------------------+
|                      Choose your workspace                                       |
|                                                                                  |
| [ Personal ]          [ ShopCo (Organization) ]                                  |
| [ Create Organization ]   [ Create project ] (selected workspace authority)     |
|                                                                                  |
| Selected: ShopCo                                                                 |
| Project [ Refunds v ]  (only granted projects)                                   |
|                                                                                  |
| [ Continue ]                                  [ Sign out ]                       |
| Invitations (1): ShopCo as Member, from Owner   [ Accept ] [ Decline ]           |
| Status: Choose a permitted workspace and project                                 |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Personal | Click par Riya ka private workspace select hota hai; company projects hide ho jaate hain. Abhi active scope change nahi hota, Continue ka wait hota hai. | Same |
| Organization | ShopCo select karne par Riya ki membership aur permitted projects dikhte hain. Finance access nahi hai toh Finance ka naam bhi list mein nahi dikhega. | Same |
| Create Organization | Bootstrapped user naam dekar explicit create karta hai, bina active project ke. Creator Owner banta hai; naya Org select hota hai, lekin koi default project nahi banta. Existing idempotency rules; lost-membership replay se naya Org ya membership nahi banti (SCR-022). | Same |
| Create project | Selected Personal ka owner ya selected Org ka Owner/Admin naam dekar first ya next project banata hai; active project zaroori nahi. Creator ko usi transaction mein Read+Write milta hai; created project select karke Continue kar sakta hai. Member ko us Org mein Create project action nahi milta. | Same |
| Project | Refunds choose karne par request ka proposed scope set hota hai; dusre project ki data preview nahi aati. | Same |
| Continue | Membership aur Refunds access dobara verify hota hai; valid hone par workspace activate hota hai. Agar grant revoke hua ho toh selection clear aur safe message. | 03 / Same |
| Sign out | Session clear; selected workspace discard; login screen. | 01 |

**5. Data:** Authenticated identity, memberships, allowed projects and read/write rights jo user ko dekhne ki permission hai.  
**6. States:** Initial picker; loading memberships; success active scope; empty no org membership (Personal hamesha available after bootstrap); zero projects → authorized Create project, no placeholder/default project; Org Member without grants → honest empty state and wait for a grant, no hidden names/counts; disabled Continue until granted unsealed project selected; service error with idempotent Retry; offline unavailable. Pilot shutdown par creation disabled (SCR-022).

**7. Validation:** Selected tenant/project must be authorized; organization-wide scope only if granted.  
**8. Navigation:** Back to previous workspace only if still allowed. Refresh rechecks grants.  
**9. Edge cases:** Membership revoked after selection; stale project list; same-named entities in two tenants never merge.  
**10. Acceptance:** Personal selection cannot show org claims, org admin cannot open private personal memories. Fresh bootstrap → P02 explicit Personal project creation → Continue; Org creation and its first project need no prior project. Member cannot create an Org project, creation retries do not duplicate, and shutdown refuses provisioning (EX-64, SCR-022).

**Sealed project (SCR-015, SCR-020, BR-040):** Member removal ya demotion se jis project ka koi manager (Owner/Admin with Read+Write) nahi bacha, woh sirf uske grant holders ko "Locked (sealed)" dikhta hai; normal operations band, Continue disabled. Baaki sabko, Owners samet, kuch nahi dikhta.
- **Recovery (explicit):** [ Accept recovery ] sirf eligible ko: (a) Owner/Admin jiske paas us project par pehle se Read+Write hai (jaise Owner ne Read+Write member ko promote kiya), ya (b) recovery designee jisne designation accept ki. Promote karne se apne aap unseal nahi hota. Confirm dialog saaf bolta hai ki aap manager ban rahe hain; (b) mein Read grant sirf tab Read+Write banta hai jab manager ne designation ke waqt yeh saaf authorize kiya ho **aur** aap recovery ke waqt alag se [x] "main Read+Write access accept karta/karti hoon" tick karein; warna recover nahi hota.
- **Designation:** flagged Owner/Admin ko [ Accept designee ] / [ Decline ] dikhta hai, aur yeh bhi ki recovery par Read+Write authorize hai ya nahi; isse abhi koi access ya authority nahi milti. Decision displayed grant version ke saath bheja jaata hai; designation badal gayi ho toh stale decision reject, kuch nahi badalta, refresh ke baad dobara decision chahiye (SCR-022, EX-63).
- **Forget band nahi hota (BR-051):** Forget authority wale ko [ Forget ] (P14 flow, preview mein content nahi); baaki grant holders ko [ Request Forget ] — specific records chunni hoti hain (apni submissions ki ID, type, date dikhte hain, content nahi; ya pehle se pata ID); request pending rehti hai aur Organization Owner approve kar sakta hai (P13, BR-052).

**Invitations (SCR-020, BR-050):** Mere verified GitHub login/email par aayi invitations yahan dikhti hain. [ Accept ] se pehle likha hota hai ki inviting Organization ko pata chalega ki aap join hue. [ Decline ] inviter ko nahi dikhta. Accept ke liye invite karne wale se mila one-time code aur fresh sign-in chahiye; sirf matching GitHub username ya email kaafi nahi. Accept karne par membership milti hai, koi project access nahi.

**Latest clarification:** Personal aur Organization actual workspaces hain. My Work, Organization ke andar Riya ke authorized assignments aur activity ka filtered perspective hai. Private home sessions company ko automatically share nahi hote.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
