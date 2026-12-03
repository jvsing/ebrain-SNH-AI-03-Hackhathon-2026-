# E-brain — PAGE 13: Organization Settings

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 13. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§1,5.1,6; membership/project grant records.

**1. Purpose:** Authorized owner/admin ko organization access manage karna.  
**2. Entry:** Organization workspace sidebar, only permitted roles.  
**3. UI:** Organization name, existing members/projects, **Add member by verified account identifier** (GitHub account ya provider-verified email; sirf already-registered verified users; koi email nahi bheja jaata), **Create project**, role (**Owner / Admin / Member**) and project Read / Read+Write grant editor, Save and Revoke confirmation. (SCR-005, D-03)

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Organization Settings | ShopCo | Authorized admin                                |
|                                                                                  |
| Member [ Riya v ]  Project [ Refunds v ]                                         |
| Current grant: Read + Write                                                      |
| Role [ Member v ]  (Owner / Admin / Member)   [ Add member: verified ID ]        |
| Grant [ Read ] [ Write ]                                                         |
|                                                                                  |
| [ Save ] [ Cancel ]                                                              |
| [ Revoke ] -> Confirm / Cancel                                                   |
|                                                                                  |
| Status: Current grant / saved receipt / permission denied                        |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Member / Project | Admin Riya aur Refunds choose karta hai; current role aur exact project grant load hota hai. Riya ka personal workspace kabhi nahi dikhta. | Same |
| Role / Read / Write | Admin Write uncheck karta hai; abhi draft hai. Role dropdown sirf grantable roles show karta hai; role name se extra access automatically nahi. | Same |
| Save | Admin permission aur latest grant verify hone ke baad; receipt ke baad Riya Read-only ho jaati hai. Add/Upload writes blocked, Ask allowed. Concurrent edit par refresh before resubmit. | Same |
| Revoke / Confirm | Refunds access revoke confirm karne par Riya ke scoped graph, results, sessions aur jobs inaccessible ho jaate hain. Agar current actor ka own scope lost, safe chooser/Home. | Same / 02 / 03 |
| Cancel | Grant draft discard; server par original grant unchanged. Revoke dialog cancel bhi no-op. | Same |

**5. Data:** Memberships, projects and access grants, role and acting-user permission authorized view mein.  
**6. States:** Initial list; loading; success grant receipt; empty no permitted records; error invalid/stale grant; disabled non-admin or ungrantable access; offline no edits.  
**7. Validation:** Must have authority to grant/revoke target permission; tenant-bound target; no privilege escalation. **Owner-lockout rule:** Org mein hamesha ≥ 1 Owner — last Owner ko remove/demote reject. Admin Owners ko change nahi kar sakta; sirf Owner promote/demote karta hai. Unverified identifier → refuse, koi placeholder account nahi. Stale (concurrent) grant edit → save reject, refresh required. Retract source aur Org export sirf Owner/Admin with project grant; Org Forget sirf Owner with project grant (D-12).  
**Project management (SCR-013):** Project list sirf granted projects dikhata hai (Owner/Admin ke liye bhi). Naya project creator ko Read+Write grant deta hai. Kisi project ke grants manage karne ke liye Owner/Admin ke paas us project par Read+Write hona chahiye. Last project manager (Owner/Admin with Read+Write) ko revoke/downgrade/demote/remove reject — pehle transfer; message mein project ka naam ya count nahi. **Member removal:** Owner kisi ko bhi remove kar sakta hai; Admin sirf Members ko. Removal us Organization ke grants aur agent connections turant khatam karta hai; Personal workspace aur dusri Organizations unaffected.  
**8. Navigation:** Direct access guarded; refresh rechecks admin grant; lost grant → safe permitted screen.  
**9. Edge cases:** Concurrent grant edit, revoked administrator, stale member list, CEO/CTO title without grant.  
**10. Acceptance:** Revoked access disappears from graph, Ask, sources and jobs; admin cannot inspect another person's private tenant.

**Automatic organization:** Projects/topics aur knowledge structure default mein automatically discover honge; admin ko manual category setup karna compulsory nahi. Optional correction, rename ya organization of categories Page 09 Review (authorized editor) mein hota hai. Category creation se access permission automatically nahi milti.

**Change log:** SCR-005 applied 2 Dec 2026 (roles, verified-identifier provisioning, project creation, owner lockout, retraction/export/forget authority). SCR-013 applied 3 Dec 2026 (creator grant, Read+Write to manage grants, last project manager, member removal).

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
