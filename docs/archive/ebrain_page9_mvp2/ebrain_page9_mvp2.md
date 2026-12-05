# E-brain — PAGE 09: Knowledge Map
 
**WHAT + WHY only · Page 09 ka single source of truth**
**Status:** Proposed design. Abhi kaise banega (HOW), woh backend discussion mein decide hoga.
**Scope:** Sirf Page 09. Baaki pages aur Personal/Organization ki privacy boundaries apni jagah same hain.
 
> **Page ka asli kaam:** Jai ko ek jagah par samajh aaye ki E-brain kya jaanta hai, ye knowledge kahan se aayi, pehle kya pata tha, ab kya pata hai, aur kaunsi baat kis baat se judi hai.
> Hazaaron random dots dikhana purpose nahi hai. Aur page dekh kar user thake nahi — knowledge saamne ho, buttons kam.
 
---
 
## 0. Ek nazar mein
 
| Cheez | Decision |
|---|---|
| **Memory Mesh** | **Abhi yahi banega aur yahi main view hai.** Page isi mein khulega. |
| **Structured Knowledge Map** | Screen par dikhega, lekin click karne par **🔒 Locked · Coming soon**. Future mein serious investigation ka main view banega. |
| **Buttons** | Sirf **8 permanent + 1 contextual**. |
| **Baaki capabilities** | Alag buttons nahi. **Find**, node click, line click aur Inspector ke links se milengi. |
| **Clusters, nodes, lines** | Koi fixed category nahi. E-brain khud decide karega — lekin sirf **asli saved records** ke basis par. |
| **Evidence on Demand** | Connected AI agent (Claude Code, Codex, Claude Web / ChatGPT Web via connector ya context pack) se "Show me the evidence" → link → Page 09 par exact records highlight. Cursor/Hermes jaise agents ke sessions import ke through evidence ban sakte hain (SCR-002). |
 
---
 
## 1. Main screen — Memory Mesh (Level 1)
 
```text
+-------------------------------------------------------------------------------------------+
| E-BRAIN   [Home]   Workspace [Redrob v]                        Jai | Member   [Sign out]  |
+------------------+------------------------------------------------------------------------+
| Home             | KNOWLEDGE MAP                                                          |
| Ask Memory       | #1 [Workspace: Organization v]   #2 [Memory Mesh *] [Structured Map 🔒] |
| Add Memory       | #3 [ Find — search, jump, evidence, history, actions...           ]   |
| Sources          | #4 Path: Redrob (Universe)                                             |
| Sessions         +-------------------------------------------------+----------------------+
| Agent Bridge     | #5 MEMORY MESH  (3D space, dheere ghoom raha)    | #6 INSPECTOR         |
| > Knowledge Map  |                                                  | Projects (cluster)   |
| Conflicts        |        ( People )             ( Decisions )      | Ye kya hai: Redrob   |
| Memory History   |             \  ~12 links~      /                 |  ke 10 projects      |
| Processing Jobs  |  ( Sessions ) ===== (( PROJECTS )) ===== ( Knowledge )| Kyun important:  |
| Organization*    |             /   hover = glow    \                |  sabse zyada links   |
| Privacy & Sharing|     ( Operations )       ( Sources / Activity )  | Related: People,     |
|                  |              ·  ( Research Labs )  ·             |  Sessions            |
|                  |                                                  | Aage kya: click =    |
|                  |                                                  |  andar jao           |
|                  |                                                  | ⚠ 1 disputed, 2 review|
|                  | #7 [Auto-rotate: ON]  #8 [ - ====o==== + ]  #9 [Reset]  #10 [Expand detail] |
+------------------+-------------------------------------------------+----------------------+
|                  | ⟳ 1 new session processing… purani confirmed knowledge same rahegi    |
+------------------+------------------------------------------------------------------------+
  Focus Mode (#11) sirf tab dikhega jab koi memory ya evidence path select ho.
```
 
| # | Kya hai | Kyun |
|---|---|---|
| 1 | Workspace | Ghar ki aur company ki knowledge kabhi mix na ho |
| 2 | View switch | Mesh abhi kaam karta hai; Structured Map future dikhata hai, confuse nahi karta |
| 3 | Find | 20 buttons yaad rakhne ke bajaye ek jagah sab kuch |
| 4 | Path | User ko hamesha pata ho woh kahan hai; kisi bhi upar wale naam par click = wahan wapas |
| 5 | Canvas | Buttons ke bajaye knowledge ko seedha chhoo kar explore karo |
| 6 | Inspector | Selected cheez ka simple matlab, bina tabs ke |
| 7–10 | Mesh controls | Ghoomna, zoom, safe wapsi, dense area ko readable banana |
| 11 | Focus Mode | Sirf zaroorat par — verify karte waqt distraction kam |
 
Neeche ki processing line button nahi hai — bas batati hai ki nayi info aa rahi hai, taaki purana answer chupchaap "latest" na maana jaaye. Error aaye tabhi wahan **Retry** dikhega.
 
 
## 2. Do views
 
### A. Memory Mesh — abhi ka main view ✅
 
Poore permitted brain ka ek **3D space**. Isme 100% saved aur allowed knowledge shamil hai: facts, decisions, tasks, people, relationships, purane versions, sources aur alag-alag sessions.
 
- Har record ek saath nahi banta; **bade clusters apne andar ka saara content represent karte hain**. Koi chhupa cutoff nahi — bache records ka count dikhega aur woh khul sakte hain.
- Counts hamesha asli allowed counts; diagram ke numbers sirf example.
- Drag = ghumao · scroll/pinch = zoom · cluster click karne par baaki clusters gayab nahi hote.
**Readable kaise rahega? (research se do ideas):**
1. **Folding** — bade group ko ek cluster bana do, andar ki knowledge safe rahe (yFiles graph folding se idea).
2. **Lines ko bundle karna** — bahut saari related lines ko ek saaf moti line mein jodo (Holten — Hierarchical Edge Bundling se idea).
**Kyun:** Poore brain ka feel bhi rahe aur 50,000 dots ki bheed bhi na ho.
 
### B. Structured Knowledge Map — 🔒 Locked · Coming soon
 
**Abhi:** Click → saaf locked screen. Mesh mein jo select tha, woh waise hi rahega.
```text
+-----------------------------------------------------------+
|                         🔒                                 |
|          Structured Knowledge Map — Coming soon           |
|   Detailed investigation, project comparison, dependency  |
|   tracing aur evidence verification ke liye aa raha hai.  |
|                                                           |
|              [ Go back to Memory Mesh ]                    |
+-----------------------------------------------------------+
```
 
**Future mein kya hoga:**
- Saaf **boxes ke andar boxes** (nested containers) — project ke andar API/Web, unke andar topics.
- Group par click → wahi branch **usi screen par khulegi**, page replace nahi hoga. Pehle khuli branches khuli rahengi. Dobara click = band.
- Ek hi screen par kai branches compare (jaise `rr-jobs-api > Auth integration` aur `rr-common_aut-api > Token expiry`).
- Zoom out = poora chart chhota · zoom in = bada, details zyada.
- Ye "Show me the evidence" ke liye sabse aaram wala view banega.
- **View switch par selected record, workspace, history date, evidence query aur Focus state same rahenge.**
**Kyun locked dikhana?** Future direction visible rahe, lekin user adhoori cheez se confuse na ho.
 
---
 
## 3. Memory Mesh ke 4 levels
 
Levels **fixed** hain, lekin har level par kya dikhega woh **E-brain khud decide karega**. "Four levels" ka matlab ye nahi ki knowledge sirf 4 layer gehri ho sakti hai — Level 2 ke andar kai sub-clusters khul sakte hain.
 
| Level | Node (gola) kya hai | Line kya hai | Kyun |
|---|---|---|---|
| **1 — Poora memory universe** | Khud pehchane gaye major clusters | Do clusters ke beech kai asli connections ki ek combined line (count ke saath) | Hazaaron memories dekhe bina poore brain ka overview |
| **2 — Cluster ke andar** | Us cluster ke andar ke entities, topics, chhote groups, hotspots | Unke beech ke asli connections ka summary | Selected area aur uske hisse samajhna |
| **3 — Memory network** | Individual memories, facts, decisions, sessions, evidence | Exact rishta: contradiction, dependency, supporting evidence, purani value ki jagah nayi | E-brain kya jaanta hai aur kaise juda hai |
| **4 — Ek memory** | Ek selected memory + uske jude records | Exact evidence, history aur dependency links | Ek memory ko poori tarah samajhna aur verify karna |
 
**Major clusters kaise chune jaate hain?** Hard-coded list nahi. E-brain dekhega: kis type ki knowledge sabse zyada hai, kin cheezon ke aaspaas sabse zyada rishte bante hain, workspace kis tarah ka hai, aur kaunse groups sabse useful overview dete hain.
 
**Example (Redrob):**
- **L1:** Projects · People · Sessions · Knowledge · Decisions · Operations · Research Labs · Sources/Activity
- **L2:** `Projects` → rr-jobs · rr-skills · rr-kaabil · rr-common_aut · "6 other projects"
- **L3:** `rr-jobs > Duplicate prevention` → "Unique constraint chosen" · "Redis lock proposed — rejected" · "PR #480 merged" · "Production not verified yet" · "Depends on auth rules"
- **L4 card:**
```text
+--------------------------------------------------------------+
| rr-common_aut-api · Production                                |
| Token expiry: 15 minutes                 ● Currently accepted |
|--------------------------------------------------------------|
| Supporting evidence : Deployment verification                 |
|                       Cursor implementation session           |
| Previous value      : 30 minutes (historical)                 |
| Staging             : 60 minutes (alag environment)           |
| Connected knowledge : rr-jobs-web refresh logic               |
+--------------------------------------------------------------+
```
 
Level 4 par: **memory kya hai · kyun important · kis context ki · evidence · kis memory se judi hai.**
 
---
 
## 4. Lines (connections) ke rules
 
- **Grouping aur asli rishta alag cheez hain.** `rr-jobs-api` rr-jobs ke *andar* hai (grouping). `rr-jobs-api` Common Auth ko *use* karta hai (asli connection). Dono alag style mein dikhenge.
- **Dono groups band** → ek line, count ke saath ("2 links").
- **Ek group khula** → khule item se band group tak line.
- **Dono khule** → exact endpoints.
- Group band karne se koi asli rishta delete nahi hota. A.1.0 aur B.1.1.2 ka rishta kisi bhi zoom par kho nahi jaata.
- **Line click** → rishte ka matlab, type, From/To ka poora path, supporting source.
- **Destination click** → seedha wahan jump; Path asli location dikhayega, Back wapas origin par.
- Ek insaan ya cheez kai jagah dikh sakti hai, lekin uski **copy ya double count nahi** banegi.
- Lines kabhi access nahi detin. Koi imaginary line sirf graph ko sundar dikhane ke liye nahi banegi.
---
 
## 5. Controls — sirf zaroori wale
 
| # | Control | Click / use par kya hoga | Kyun zaroori |
|---|---|---|---|
| 1 | **Workspace** | Personal / My Work / Organization switch | Private aur company knowledge mix na ho |
| 2 | **View** | Memory Mesh (current) / Structured Map (🔒) | Current view aur future direction dono saaf |
| 3 | **Find** | Search, quick jump, evidence, history, sessions, actions | Saari chhupi capabilities ka ek darwaza |
| 4 | **Path / Overview** | Current level; upar wale naam par click = wapas; root = overview | User kabhi lost na ho |
| 5 | **Auto-rotate** | ON = dheere ghoomna, OFF = ruka hua | Space zinda lage; padhte waqt rok sako |
| 6 | **Zoom slider / + / −** | Level 1 se 2/3/4 tak aana-jaana | Gehraai mein jaana aasaan |
| 7 | **Reset** | Mesh default state mein; evidence mode mein original query wapas | Lost ho jao toh safe wapsi — memory nahi badalti |
| 8 | **Expand detail** | Selected area ki details aur saaf | Dense mesh readable bane |
| 9 | **Focus Mode** *(contextual)* | Selected path sharp, baaki **90% dim + blur** | Verify karte waqt distraction kam |
 
**Inke alag buttons nahi honge:** Expand, Collapse, Load more, Open group, Refresh, Status filter, Relation filter, Perspective tabs, Current/Historical, Evidence, Impact, Ask, Correct, Privacy, Knowledge health. **Ye sab kaam phir bhi hote hain** — Find, clicks ya Inspector se.
 
**Seedhe click (bina button):** hover → glow tez · click → select + Inspector · dobara click ya zoom → andar jao · line click → connection details · "+128 more" jaisa count → baaki records.
 
---
 
## 6. Find aur Inspector
 
### Find — ek entry point, saari capabilities
 
Find kholte hi current selection ke hisaab se kuch useful suggestions milenge. Results par saaf label: knowledge · group · session · source · filter · view · action. Keyboard se bhi search/select/back.
 
| Jai kya likhe / chune | Kya hoga |
|---|---|
| `duplicate applications`, `rr-jobs-api` | Fact, session, project ya topic; chuno → exact path khulega |
| `People`, `Jai`, `Topics`, `Sources & Activity` | Same knowledge ko insaan-, topic- ya activity-wise dekho (copy nahi banti) |
| `unresolved conflicts`, `needs review`, `active memories` | Status filter; sirf important issues dikhenge |
| `dependencies`, `show only grouping`, `trace impact of token expiry` | Rishton ka filter; cross-links chhupao/dikhao; kya-kya affect ho sakta hai |
| `history of token expiry`, `sessions on 25 Nov`, `structure history` | Purana view (section 7) |
| `evidence for this fact`, `open original source` | Supporting / opposing / missing evidence; original Page 06 ya 07 |
| `ask about this`, `correct this memory`, `privacy of this record` | Page 04 / 05 / 14 mein context ke saath — submit, share, delete apne aap nahi |
| `open conflict`, `open history` | Page 10 / Page 11 |
| `show unclassified`, `review AI Research` | Naye ya unclear groups ka review (section 9) |
| `refresh`, `retry`, `show more`, `reset view` | Latest allowed view, failed load dobara, baaki records, default view |
 
**Rules:** Koi match nahi → seedha "no result" + suggestions, kabhi fake result nahi. Data badalne wale actions bina review aur confirmation ke kabhi nahi chalenge.
 
### Inspector — 4 simple sawaal, koi tab bar nahi
 
1. **Ye kya hai** — value, status, context (jaise main branch / production)
2. **Kyun important hai** — kab se valid, last checked, confidence (na pata ho toh "Unknown")
3. **Iske related kya hai** — sessions, sources, connected knowledge, purane versions (rows par click = exact detail)
4. **Aage kya khol sakte ho** — related pages:
| Link | Kahan jaata hai |
|---|---|
| Open session | Page 07 — Sessions (allowed transcript) |
| Evidence / Original source | Page 06 — Sources |
| Conflict | Page 10 (conflict na ho toh saaf empty state) |
| History | Page 11 — Memory History |
| Ask | Page 04, question prefilled — Jai khud submit karega |
| Correct | Page 05, prefilled — historical view mein disabled |
| Privacy action | Page 14 — sirf preview, share/delete confirmation ke baad |
 
**Impact** sirf asli, evidence wali dependencies dikhata hai. "Review needed" ka matlab "code toota hua" nahi.
 
---
 
## 7. Status, history aur sach bolna
 
### Har label ka matlab alag
 
| Label | Matlab |
|---|---|
| Accepted / Active | Abhi ka maana hua fact |
| Proposal | Suggestion tha, kaam hua nahi |
| Rejected | Socha gaya, mana kiya gaya — **ye conflict nahi hai** (jaise Redis) |
| Disputed | Do allowed records aapas mein takra rahe hain — dono sides dikhengi |
| Stale / Needs review | Purana ya bina verify |
| Historical | Pehle sach tha, ab nahi |
| Quarantined | Kamzor / unverified / ambiguous claim — kabhi accepted nahi hua, answer mein nahi aayega. Injection-flagged content se koi claim banta hi nahi; woh extraction se pehle block hota hai (SCR-019) |
| Retracted | Galat maana gaya belief (jaise galat server ka log) — kabhi "pehle sach tha" nahi dikhega |
| Pending | Process ho raha hai — accepted nahi dikhega; active runtime na ho toh "waiting for active runtime" |

*SCR-006 applied 2 Dec 2026: Quarantined aur Retracted labels joda; Stale aur Needs review ek hi family hai. SCR-022 Option A: pending dependency reevaluation par exact generic `Needs review` status aur `Reevaluation pending` reason dikhta hai, visible aur hidden triggering changes ke liye identical; cause-specific reason nahi.*

**SCR-022 privacy boundary (BR-017/019, EX-66):** sirf pehle se authorized memory ka reliability-status transition aur usse narrow indirect timing inference permitted hai. Restricted project names, IDs, records, counts, edges, evidence, explanations, diffs ya triggering-event timestamps/sequences Inspector, Find, graph/history, evidence ya export mein disclose nahi hote; internal status-version clocks bhi cause expose nahi karte. Stale dependent knowledge kabhi Accepted current truth nahi. Baaki grants aur tenant isolation unchanged; snapshot ka generic Unavailable rule apni jagah apply hota hai.
 
**Merged ≠ deployed.** "Main branch mein merge" aur "production mein chal raha" alag baatein hain. Confidence na ho toh "Unknown", kabhi banaya hua number nahi.
 
### Time travel — purani knowledge dekhna
 
Find mein `token expiry on 25 Nov, known on 29 Nov` likho → **read-only** historical view.
 
- **Valid at** = us din asal mein kya laagu tha.
- **Known at** = us din tak E-brain ko kya pata tha.
- Example: 27 Nov ko deploy hua, record 29 Nov 14:00 IST ko mila. Valid 28 / Known 28 → 15 min abhi confirmed nahi. Known 29 Nov 15:00 (ya Known 30) → 15 min dikhega. Sirf date likhne ka matlab us din ka 00:00, displayed timezone mein (D-15) — isliye "Known 29" (00:00) par yeh record abhi nahi dikhega.
- Production 30 min (purana) → 15 min (abhi), staging 60 min — **teeno contradiction nahi**, kyunki date aur environment alag hain.
- Teen alag history: **knowledge history** (value kab badli) · **session history** (kisne kab kya kiya — S201 Claude, S202 Cursor; deployment alag event) · **structure history** (groups kab bane/badle).
- Date badalne se sirf view badalta hai, record nahi. Correct disabled. `Current knowledge` → normal view.
- Delete hua ya access hata hua record history mein bhi wapas nahi aayega.
---
 
## 8. Evidence on Demand — kisi bhi AI agent × E-brain
 
### Scenario
 
Jai teen din se **Cursor** ke saath kaam kar raha tha (Cursor sessions import-only path se E-brain mein aaye — SCR-002). Usage limit khatam → **Claude** par switch. E-brain mein project context pehle se hai, toh Claude **Retrieval Knowledge Layer** se context le leta hai — Jai ko dobara kuch samjhana nahi padta.
 
Jai poochta hai: **"How did we solve duplicate job applications?"**
Claude (E-brain se): "Database unique constraint lagi, Redis wala idea reject hua, merge confirmed hai. Production deployment verify nahi hua."
 
Jai: **"Show me the evidence."**
Ab Claude sirf answer repeat nahi karta. Woh E-brain se poora supporting context laata hai — conversations, decisions, implementation history, relationships — aur jo missing hai, woh bhi bolta hai.
 
| Record | Kya prove karta hai |
|---|---|
| E001 — Cursor S101 | Concurrent submissions ki problem mili |
| E002 — Cursor S102 | Unique constraint chuni, Redis reject |
| E003 — Schema diff | Database mein uniqueness ka asli code change |
| E004 — PR #480 | Main mein merge — **production ka proof nahi** |
| E005 — Test run | 14 pass, 2 pending |
| ❌ Missing | Production deployment confirmation |
 
End mein clickable: **"You can verify this yourself in the Knowledge Map →"**
 
### Link click karne par — Evidence View
 
```text
+---------------------------------------------------------------------------------------------+
| EVIDENCE VIEW · Redrob / rr-jobs-api                                    [Exit evidence view] |
| Question: How did we solve duplicate job applications?                                       |
| Answer-time: 26 Nov 2026            [As answered *]  [Current knowledge]                     |
| Evidence: 5 supporting | 0 opposing | 1 missing                                              |
+----------------------------------------------------------+----------------------------------+
|                                                          | RECORD: PR #480                  |
|  (Cursor S101) ----\                                     | Type: GitHub merge · 26 Nov      |
|   investigation     \                                    | Prove karta hai: main mein merge |
|                      (( Unique constraint )) ACCEPTED    | NAHI prove karta: production     |
|  (Cursor S102) -----/     |          |          \        | [Open original source]           |
|   decision, Redis ✗    (Schema)  (PR #480)  (Test run)   |----------------------------------|
|                          diff    SELECTED   14 ✓ 2 wait  | ❌ MISSING                       |
|                                                          | Production deployment proof —    |
|  ░░ rr-skills ░░  ░░ other topics ░░  ░░ People ░░       | retrieved records mein nahi hai  |
|      (90% dim + blur)                                    |                                  |
|  [Focus Mode: ON]                                        |                                  |
+----------------------------------------------------------+----------------------------------+
```
 
| Action | Kya hoga | Kyun |
|---|---|---|
| Link click | Page 09 same question, answer-time, project aur exact records ke saath khulega. Sign-in chahiye toh sign-in → permission check → wahi view | Dobara type ya search na karna pade |
| As answered | Claude ne jo versions aur records use kiye, wahi | Baad ki knowledge ko purane answer ka saboot banana galat hai |
| Current knowledge | Aaj ki latest state alag se; original snapshot safe | Baad ka change bhi samajh aaye |
| Evidence node click | Record kya prove karta hai **aur kya nahi** | Har node ek asli saved record ho |
| Line click | Fact aur source ke beech asli recorded rishta | Koi nakli line nahi |
| Open original source | Page 06 / 07; na mile toh saaf reason, koi banaya hua quote nahi | Khud verify kar sake |
| Focus Mode ON | Evidence chain sharp, baaki allowed graph 90% dim + blur; navigation readable | Bina distraction verify |
| Focus Mode OFF | Aas-paas ki knowledge wapas, evidence highlight bana rahe | Context bhi, selection bhi |
| Reset | Original linked query ka highlight wapas | Ghoomne ke baad wapas start |
| Exit evidence view | Normal Knowledge Map | Verify ho gaya, normal browsing |
 
**Abhi** link Memory Mesh mein khulega (Structured Map locked hai). Structured Map aane par same evidence dono views mein same dikhega.
 
### Core requirement — kabhi tootna nahi chahiye
 
- AI agent ko **"knowledge se answer dena"** aur **"verify hone wala evidence dikhana"** — dono alag samajhna hoga.
- Har claim asli E-brain record tak trace ho. **Kuch invent, assume ya fabricate nahi.**
- Summary original proof nahi hai — sirf summary ho toh "Summary" label lagega. Source nahi hai toh saaf bolo.
- Opposing evidence ho toh dikhana zaroori. Answer ke khilaaf evidence mile toh woh bhi dikhe.
- Missing deployment missing hi rahega — successful jaisa nahi dikhega.
- Map exact records aur rishte dikhayega — **haath se banaya ya curated graph nahi**. Grouping path sirf raasta hai, saboot nahi.
- Baad ke updates purane proof ko chupchaap replace nahi karenge.
- Forward kiya gaya link access nahi deta. Private, deleted ya hata hua content blur karke bhi nahi dikhega.
- External agent galti kar sakta hai — isliye E-brain ka independent evidence view hi verification ka raasta hai.
---
 
## 9. Automatic organization — nodes aur lines dynamic
 
### Rule
 
E-brain khud decide karega: clusters, sub-clusters, nodes, lines, hierarchy aur har level par kitna dikhana hai. Koi business-specific category ya fixed node type hard-code nahi hoga.
 
**Lekin:** system knowledge ko **organize kar sakta hai, invent nahi**. Har rishta asli stored records par based ho. Combined line ke peeche asli rishte hone chahiye. Nayi knowledge aane par structure badlega, lekin purane structures, sessions, evidence aur valid rishte safe rahenge. Manual setup optional hai.
 
### Kya fixed, kya dynamic
 
| Fixed | Dynamic / automatic |
|---|---|
| 4 visualization levels | Cluster naam aur ginti |
| Personal / Organization privacy | Sub-cluster naam aur gehraai |
| Evidence ke rules | Har level par node types aur rishton ke types |
| Automatic organization = default | Node position, kitni lines dikhein |
| Manual organization = optional | — |
 
### Same mechanism, alag workspace
 
| Workspace | Level 1 example clusters |
|---|---|
| Redrob (software) | Projects · Engineering · People · Decisions · Sessions |
| Personal | Voice assistant · Learning · Home projects |
| Food company | Factories · Suppliers · Ingredient batches · Quality inspection |
 
*Ye sirf example hain. Universal grouping ka matlab perfect domain understanding nahi.*
 
### Teen intelligent kaam
 
| Intelligence | Kaunsa sawaal solve karti hai |
|---|---|
| Knowledge Formation | E-brain ko kya pata hona chahiye? |
| Automatic Knowledge Organization | Us knowledge ko kis structure mein rakhein? |
| Adaptive Visualization | Kis level par kaunse nodes aur lines dikhayein? (Frontend sirf fixed categories ka graph nahi) |
 
### Knowledge kaise banti hai
- Agent sessions, notes, documents, GitHub events, test results → meaningful facts, decisions, tasks, uncertainty. Raw messages ka dump nahi.
- **Har original session aur source alag safe rahega.** Kai sessions ek fact ko support kar sakte hain.
- Har agent ka session company folder mein andha-dhundh mix nahi hoga. Source/workspace unclear ya unbound → capture **reject** hoga (SCR-012). **Unclassified** sirf granted project ke andar authorized lekin abhi unplaced knowledge ke liye hai; project permissions bypass nahi hote.
### Review (optional, sirf authorized editor)
 
Find mein `show unclassified` ya `review AI Research` → naye/unclear groups aur unke peeche ka evidence.
 
| Action | Kya hoga |
|---|---|
| View supporting knowledge | Group kyun suggest hua |
| Accept | Permission check + confirmation ke baad stable |
| Rename / Move / Merge / Split | Preview + confirm; facts duplicate nahi |
| Pin | Auto-grouping ise chupchaap nahi hilayegi |
| Dismiss | Suggestion hatao — facts aur sessions rahenge |
| Cancel | Unsaved change discard |
 
AI ka suggested group official department nahi hai aur kisi ko access nahi deta. Access sirf Page 13 se. Personal workspace mein owner apni grouping khud badal sakta hai. Confirmed changes ki history rahegi.
 
---
 
## 10. Privacy aur workspace
 
- **Personal** aur **Organization** poori tarah alag. Redrob view mein Jai ke voice assistant ka ek dot bhi nahi.
- **My Work** = Redrob ke andar Jai ka apna view (rr-jobs, rr-kaabil, uske sessions, pending tasks) — teesra account nahi.
- **Organization** = Redrob ka allowed shared view. Admin access apne aap nahi milta. CEO ko bhi sirf granted access.
- Page khulne par last allowed workspace; naye user ke liye abhi chuna hua.
- Workspace badla ya permission gayi → purana selection, graph, Inspector saaf. Chhupe nodes, lines, counts **blur karke bhi nahi**.
- Focus Mode sirf distraction kam karta hai — permission ya data nahi badalta.
---
 
## 11. Jab sab perfect na ho
 
| Situation | User ko kya dikhega |
|---|---|
| Naya account, koi data nahi | "No knowledge yet" + Add Memory (05) / Agent Bridge (08). Nakli dots nahi |
| Naya session process ho raha | Purani confirmed knowledge + "pending" message; Processing Jobs (12) |
| Loading | Chhota indicator; selection same; double click se double action nahi |
| Koi result nahi / khali group | Saaf message + Find suggestions ya Overview. Unknown ko zero nahi maana |
| Proof ya confidence missing | "Unknown / Not available" |
| Conflict | Disputed + dono allowed sides |
| Offline / error | Saaf error + Retry; bina verify naye results nahi |
| Access denied / revoke | Purana sensitive view saaf; Choose Workspace (02) |
| Evidence link forward hua | Sign-in + access check; allowed nahi toh denied message |
| Evidence delete / forget hua | "Unavailable" ya redacted; wapas restore nahi |
| Evidence View ka kuch content viewer nahi dekh sakta (SCR-017, BR-043) | Saved question/summary hide, hidden records omit, sirf ek generic "Unavailable"; hidden count ya totals nahi |
| Refresh / reopen | Allowed view wapas; koi write dobara nahi |
| Group badla / merge hua | Same cheez follow; na mile toh explanation + parent/overview |
 
**Global navigation same:** Home (03) · Ask (04) · Add Memory (05) · Sources (06) · Sessions (07) · Agent Bridge (08) · Conflicts (10) · History (11) · Processing Jobs (12) · Organization Settings (13, sirf authorized) · Privacy & Sharing (14). Page 09 admin dashboard nahi banega.
 
---
 
## 12. Jai ka ek safar — shuru se end tak
 
*Example disclaimer: Redrob, Jai aur 4 project naam scenario se hain. Dates, PR, tests, counts aur rishte imaginary hain. Asli screen sirf allowed saved data dikhayegi.*
 
| Step | Jai kya karta hai | Kya hota hai | Kyun |
|---|---|---|---|
| 1 | Page 09 kholta hai | Memory Mesh, sirf major clusters, auto-rotate ON, Structured Map 🔒 | Pehle pal mein overload nahi |
| 2 | `Projects` par hover | Glow tez | Pata chale click ho sakta hai |
| 3 | `Projects` click | Level 2: rr-jobs, rr-skills, rr-kaabil, rr-common_aut | Pehle project-level context |
| 4 | `rr-jobs` select | Level 3: topics, sessions, dependencies, conflicts | Asli kaam wala area |
| 5 | `Duplicate prevention` kholta hai | Level 4: exact statement + links | Simple, saaf answer |
| 6 | Line `→ Token expiry` click | Rishte ka matlab; destination click = seedha Common Auth | Project ke paar bhi trace |
| 7 | Find: `evidence for duplicate applications` | Memory, sessions, sources; exact path par jump | Har baar haath se graph mein ghoomna nahi |
| 8 | Claude se "Show me the evidence" → link | Evidence View, records highlight, missing proof saaf | Khud verify |
| 9 | Focus Mode ON | Evidence sharp, baaki 90% dim + blur | Bina stress investigation |
| 10 | Structured Map click | Locked screen + "Go back to Memory Mesh" | Future dikhe, confusion nahi |
 
---
 
## 13. Final checklist
 
- [ ] Knowledge pehle, graph baad mein — graph dikhata hai, banata nahi. 50,000 facts ≠ 50,000 dots.
- [ ] Memory Mesh abhi ka main view; Structured Map dikhe par locked.
- [ ] Navigation, filters aur evidence jaldi khulein (exact speed target baad mein).
- [ ] Permanent controls ≤ 9; baaki har kaam Find/click/Inspector se mile.
- [ ] Mesh poore allowed scope ko represent kare; koi chhupa cutoff nahi.
- [ ] 4 levels fixed, content dynamic; kuch invent nahi.
- [ ] Lines band hone par count, khulne par exact endpoints; grouping ≠ rishta.
- [ ] Sessions, sources, current/historical aur structure history alag rahein.
- [ ] Evidence link exact query + answer-time laaye; supporting/opposing/missing alag.
- [ ] Focus Mode = 90% dim + blur, sirf distraction kam.
- [ ] Workspace isolation, privacy, error states sab intact.
## 14. Abhi decide nahi hua (HOW — baad mein)
 
Algorithms, libraries, LLM kitna use hoga, automatic graph kaise banega, 3D renderer, Find natural language kaise samjhega, AI agent integration, speed limits aur testing — sab backend brainstorming mein decide honge.
 