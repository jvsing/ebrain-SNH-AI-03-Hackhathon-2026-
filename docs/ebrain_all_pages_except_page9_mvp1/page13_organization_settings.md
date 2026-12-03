# E-brain — PAGE 13: Organization Settings

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 13. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** B §§1,5.1,6; membership/project grant records.

**1. Purpose:** Authorized owner/admin ko organization access manage karna.  
**2. Entry:** Organization workspace sidebar, only permitted roles.  
**3. UI:** Organization name, existing members/projects, **Invite by verified account identifier** (GitHub login ya email; koi email nahi bheja jaata; membership invitee ke accept karne par), pending invitations list with cancel, **Create project**, role (**Owner / Admin / Member**) and project Read / Read+Write grant editor, Save and Revoke confirmation. (SCR-005, D-03)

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
| Role [ Member v ]  (Owner / Admin / Member)   [ Invite: verified ID ]            |
| Grant [ Read ] [ Write ]     [ ] Recovery designee (Owner/Admin only)            |
|                              [ ] May raise to Read+Write on recovery             |
| [ Create project ]     Invitations: ka***le · Member · Pending [ Cancel ]        |
|                                                                                  |
| [ Save ] [ Cancel ]                                                              |
| [ Revoke project access ] -> Confirm / Cancel                                    |
| [ Remove member from organization ] -> Confirm / Cancel                          |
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
| Revoke project access / Confirm | Refunds access revoke confirm karne par Riya ke scoped graph, results, sessions aur jobs inaccessible ho jaate hain aur us project ke agent connections permanently revoke. Agar current actor ka own scope lost, safe chooser/Home. | Same / 02 / 03 |
| Invite | Admin GitHub login ya email daal kar invite karta hai; response mein one-time code ek baar dikhta hai jo inviter khud sahi vyakti ko deta hai (koi email nahi). Har identifier ke liye ek hi jawab: "Invitation recorded · pending" — account hai ya nahi, already member hai ya decline kiya, kuch pata nahi chalta. Admin sirf Member invite kar sakta hai; limits lage hain. | Same |
| Deletion requests (sirf Owner) | Sealed project ki verified lodged Forget request: sirf opaque reference, time aur revision. Project naam, content, log, counts kuch nahi. [ Approve deletion ] → "irreversible; aap nahi dekh paayenge kya hatega" confirm. Approve hote hi content block; "completed" sirf purge, verification aur mirror ke baad. Stale request → kuch nahi hota. Yeh sirf deletion authority hai, knowledge access nahi. | Same / 12 |
| Create project | Owner/Admin naam deta hai; project banta hai aur creator ko Read+Write milta hai. Double submit se ek hi project. Pehla project P02 se bhi banta hai, bina active project ke (SCR-022). | Same |
| Remove member / Confirm | Owner kisi ko (khud ko bhi), Admin sirf Member ko remove karta hai. Access turant khatam, immutable audit record banta hai. Confirm dialog ka static text: "Jis project ka koi manager nahi bachega woh lock ho jayega." Koi project naam ya count nahi dikhta, aur result hamesha same hota hai. | Same |
| Cancel | Grant draft discard; server par original grant unchanged. Revoke dialog cancel bhi no-op. | Same |

**5. Data:** Memberships, projects and access grants, role and acting-user permission authorized view mein.  
**6. States:** Initial list; loading; success grant receipt; empty no permitted records; error invalid/stale grant; disabled non-admin or ungrantable access; offline no edits.  
**7. Validation:** Must have authority to grant/revoke target permission; tenant-bound target; no privilege escalation. **Owner-lockout rule:** Org mein hamesha ≥ 1 Owner — last Owner ko remove/demote reject. Admin Owners ko change nahi kar sakta; sirf Owner promote/demote karta hai. Invite par koi "account nahi mila" error nahi; koi placeholder account nahi (BR-050). Stale (concurrent) grant edit → save reject, refresh required. Retract source aur Org export sirf Owner/Admin with project grant; Org Forget sirf Owner with project grant (D-12).  
**Project management (SCR-013, SCR-015):** Project list sirf granted projects dikhata hai (Owner/Admin ke liye bhi). Naya project creator ko Read+Write grant deta hai. Kisi project ke grants manage karne ke liye Owner/Admin ke paas us project par Read+Write hona chahiye. **Grant change** se last project manager (Owner/Admin with Read+Write) hat raha ho toh revoke/downgrade reject — pehle transfer; message mein project ka naam ya count nahi. **Member removal aur role demotion (khud ka bhi) is wajah se kabhi block nahi hote:** bina manager wala project **seal** ho jaata hai (normal operations band, connections revoked; Forget band nahi), aur yeh immutable audit mein record hota hai. Koi access ya manager privilege apne aap transfer nahi hota. **Recovery process:** (a) project ke Read+Write member ko Owner promote kare, phir woh member P02 par **explicitly Accept recovery** kare; ya (b) pehle se flagged aur accepted recovery designee Accept recovery kare. Promotion se apne aap unseal nahi hota. Warna retention deletion tak sealed. Recovery designee flag sirf Owner/Admin ke existing grant par; accept hone tak "pending acceptance" dikhta hai. Read grant wale designee ko recovery par Read+Write tabhi mil sakta hai jab "May raise to Read+Write" saaf tick ho (badalne par dobara acceptance). Admin khud ko demote ya remove nahi kar sakta (role matrix); Owner ka self-demotion last-Owner rule ke andar allowed hai. Admin manager kisi Owner ko access de ya badha sakta hai, lekin ghata ya revoke nahi kar sakta. **Member removal:** Owner kisi ko bhi remove kar sakta hai; Admin sirf Members ko. Removal us Organization ke grants aur agent connections turant khatam karta hai; Personal workspace aur dusri Organizations unaffected.  
**7b. Acceptance (FR-004, BR-004, BR-037…BR-040):** project creation, role change, member removal, last-Owner reject, last-manager grant reject, seal aur recovery — `acceptance-scenarios.md` EX-23…EX-30, EX-32, EX-54. Pilot shutdown (26 Dec) ke baad naye project aur invitations band; existing members ke grants, removal aur recovery chalu.  
**SCR-022:** designation ya uski write authorization badalne se designee ki nayi acceptance zaroori; purani displayed grant version par aaya Accept/Decline atomically reject hota hai (EX-63). P02 ke first-use creation entry points EX-64 mein covered hain. Final owner Option A approval ne R2-01 ka bounded generic reliability-status presentation authorize kiya (EX-66); restricted metadata ya triggering-event timestamps disclose nahi hote. Canonical audit: [foundation-audit.md](../foundation-audit.md); specification gate PASS, runtime unverified.
**8. Navigation:** Direct access guarded; refresh rechecks admin grant; lost grant → safe permitted screen.  
**9. Edge cases:** Concurrent grant edit, revoked administrator, stale member list, CEO/CTO title without grant.  
**10. Acceptance:** Revoked access disappears from graph, Ask, sources and jobs; admin cannot inspect another person's private tenant.

**Automatic organization:** Projects/topics aur knowledge structure default mein automatically discover honge; admin ko manual category setup karna compulsory nahi. Optional correction, rename ya organization of categories Page 09 Review (authorized editor) mein hota hai. Category creation se access permission automatically nahi milti.

**Change log:** SCR-005 applied 2 Dec 2026 (roles, verified-identifier provisioning, project creation, owner lockout, retraction/export/forget authority). SCR-013 applied 3 Dec 2026 (creator grant, Read+Write to manage grants, last project manager, member removal). SCR-015 applied 3 Dec 2026 (remove-member control, sealing, recovery designee, Admin-to-Owner grants). SCR-020 applied 3 Dec 2026 (invitations replace direct add; explicit recovery). SCR-021 applied 3 Dec 2026 (invitation code, blind deletion approval, authorized recovery write).

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
