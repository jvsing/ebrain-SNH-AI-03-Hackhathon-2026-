# E-brain — PAGE 03: Workspace Home

**WHAT & WHY · Proposed frontend behavior · 2 December 2026**

Source: existing `02_frontendbehaviours_Spec_in_depth.md` (A = architecture.docx; B = architecture_explained.md), Page 03. ShopCo/Riya ka example fictional hai. Wireframe aur controls expected design hain, verified implementation nahi.

## Screen and user journey

**Original architecture reference:** A §1 Workspace UI; B §§2,3,5.2,10.

**1. Purpose:** Ek jagah se saare relevant features start karna.  
**2. Entry:** Workspace chosen, Home click or project change.  
**3. UI:** Shared shell, workspace/project label, recent scoped facts/sessions, pending jobs and connection status, graph preview if available. Cards use actual data; no invented totals.

```text
+----------------------------------------------------------------------------------+
| E-brain [Home] [Workspace v] [Project v] [Sign out]                              |
| Sidebar: Home | Ask | Add | Sources | Sessions | Agents | Map                    |
|          Conflicts | History | Jobs | Organization* | Privacy                    |
+----------------------------------------------------------------------------------+
| Workspace Home | ShopCo / Refunds                                                |
|                                                                                  |
| Recent: Refund policy document; Claude session #21                               |
| Graph preview: Refunds -- Refund window -- FAQ                                   |
| Jobs: 1 pending    | Claude Code: Connected · not active (last 10:42)            |
|                                                                                  |
| [ Ask ] [ Add ] [ Sources ] [ Sessions ] [ Agents ]                              |
| [ Map ] [ Conflicts ] [ History ] [ Jobs ]                                       |
| [ Organization ] (if admin)   [ Privacy ]                                        |
|                                                                                  |
| Recent records: [Policy document] [Session #21]                                  |
|                 [Refund window] [Job #42]                                        |
+----------------------------------------------------------------------------------+
| [Back] [Close detail] [Retry / Refresh] (where applicable)                       |
+----------------------------------------------------------------------------------+
```

**4. Interactions — kya hoga aur kyun?**

| Control / action | Real example aur expected behavior | Destination |
|---|---|---|
| Ask / Add | Riya ko refund limit poochni hai toh Ask; official change submit karna hai toh Add. Dono same workspace mein khulte hain; pehla read hai, doosra write. | 04 / 05 |
| Sources / Sessions / Agents | Policy PDF dekhne ke liye Sources; kal ki Claude work summary ke liye Sessions; Cursor session import ke liye Agents. Home par koi processing automatically start nahi hoti. | 06 / 07 / 08 |
| Map / Conflicts / History | Refunds ka relation graph Map mein, conflicting policy claims Conflicts mein, aur purani policy History mein inspect hoti hai. | 09 / 10 / 11 |
| Jobs / Organization / Privacy | Job #42 ka status Jobs mein; existing employee grant edit Organization mein (authorized admin only); selected facts share ya forget Privacy mein. | 12 / 13 / 14 |
| Recent record | Policy document click → usi source ka detail; Session #21 → usi summary; Refund window → selected map node; Job #42 → usi receipt. Scope validate hota hai; unavailable record safe error. | 06 / 07 / 09 / 12 |

**5. Data:** Allowed current claims, summaries, job status, connection state aur runtime activity (alag fields — "Connected" ka matlab "abhi process ho raha" nahi; SCR-002) and graph subset jo user ko dekhne ki permission hai. Intelligence source line (SCR-008): "Your key: OpenAI · ready" ya "No key · using your agents" ya "No source available — jobs pending"; key kabhi display nahi hoti.  
**6. States:** Initial overview; loading individual sections; success populated; empty first-use CTA; error affected section retry; disabled unauthorized actions; offline unavailable.  
**7. Validation:** Counts and cards scoped to grants; no hidden-data metadata.  
**8. Navigation:** Back → 02; reload committed overview on refresh/reopen.  
**9. Edge cases:** Processing unavailable but existing knowledge accessible; show pending status without blocking Ask.  
**10. Acceptance:** Every allowed sidebar entry has a matching screen; empty workspace can start manual ingestion without connecting agents.

## Common behavior (all pages)

- Personal aur Organization ki knowledge separate hai. My Work organization ke andar personal work perspective hai, third account nahi.
- Protected screen kholne, direct link, refresh aur back par current access check hona chahiye. Workspace switch/logout par purane scope ki private selections aur results clear honge.
- Loading mein wait status; empty mein honest message; failure mein safe reason aur Retry. Retry/refresh accepted write ko repeat nahi karega.
- Reopen par saved records available honge; unsaved draft MVP mein restore nahi hota (A-012, owner confirmed 3 Dec 2026).
- Shared sidebar ke page numbers original hi hain; Page 09 is ZIP mein intentionally nahi hai. Uski navigation links valid product requirements hain.

**HOW / implementation:** Not decided. Exact code, API contracts, storage, libraries, integration method aur runtime behavior is specification mein finalize nahi kiye gaye hain.
