# Before G4: final UX refinement — execution plan

**Audience:** a fresh Codex agent with no prior context. **Scope:** three owner-approved UX tasks in **one PR**.
**Status:** planned 6 Dec 2026 (IST); **owner decisions A–D approved 6 Dec 2026** (video Option A, PNG logo, light default + dark toggle, original headline with named integrations). Nothing here is implemented. **G4 closure is paused** until this PR is
implemented, owner-approved, deployed in a new owner-approved window and the affected checks re-run (section 11).

Companion files (same folder): [owner-brief.md](owner-brief.md) (owner's words, authoritative for intent) and
`references/01…05-*.png` (design references; section 2). Decisions are in
[../decisions.md](../decisions.md) Part 6 (BG4-xx). Overall state: [../../../PROGRESS.md](../../../PROGRESS.md).

---

## 0. What E-BRAIN is, in 10 lines

E-BRAIN is a private pilot "memory with evidence" for coding agents (Claude Code, Codex). Agents save claims
through MCP/CLI; an engine (`ebrain/engine/`) decides what is accepted, disputed, replaced or held, and keeps every
quote as evidence. The website lets one signed-in GitHub user inspect this. Two sites share one server
(`ebrain/server.py`, Starlette): **Streamlit** (`ebrain/web/streamlit_app.py`, served at `/`, the rollback fallback)
and the **React app** (`frontend/`, served at **`/new/`** while `EBRAIN_UI=streamlit`, and at `/` when
`EBRAIN_UI=react`; routing in `ebrain/spa.py`). Production commit `9cb09b6` (PR #25, `origin/main`, verified by
`git fetch` on 6 Dec) serves Streamlit at `/`, React at `/new/`. **This plan changes React presentation only.**

## 1. Hard boundaries (do not cross)

- No change to: engine (`ebrain/engine/`), DB/migrations, API or MCP contracts (`docs/contracts/openapi-mvp.yaml`,
  `frontend/src/lib/api/schema.d.ts`), auth (`ebrain/auth/`, OAuth/PKCE, cookies, CSRF, `SessionProvider.tsx`
  behaviour), the CLI/installers, Streamlit (`ebrain/web/*`), the Mesh renderer (`ebrain/web/mesh/frontend/*`).
- No new paid service, hosted inference, new sign-in provider, mobile work, or unrelated feature. No new npm
  dependency unless free and justified in the PR (none expected; `radix-ui`, `lucide-react` are already installed).
- No manual "pick a winner"/override control. No invented explanations: every sentence about *why* comes from a
  backend field (`explanation`, `reason_code`, `status`, `confidence`, `trust_class`, …).
- Never automate GitHub sign-in (an automated window got the owner's GitHub access restricted). Local browser tests
  use the existing stand-in auth (`tests/fake_auth.py`) only. Do not touch production, Render, Supabase or the
  owner's data. Never run Forget or write against production. Windows desktop is the tested target.
- No merge, no deploy. One PR, green CI, then stop.

## 2. Reference images and the video (all verified by reading)

| File | Contains | Use |
|---|---|---|
| `references/01-current-sign-in.png` | Current dark text-only sign-in: ◈ E-BRAIN, "Signed out." banner, pilot notice, button, cold-start and cookie lines, "System status" `<details>` | Before; wording to preserve |
| `references/02-sign-in-layout-reference.png` | Third-party (Claude) split sign-in: logo top-left, centred headline + sub-line, rounded form card, large rounded photo right | **Layout inspiration only. Do not copy its marks, type, photo or any provider/email/download buttons.** Third-party; keep out of any served path |
| `references/03-ebrain-logo-reference.png` | 458×204 PNG: multicolour four-lobe mark with a hub-and-spoke network + white lowercase "ebrain" on flat purple | The logo to use (section 4.A.4) |
| `references/04-current-home.png` | Home in OS-dark mode: black shell, **white** Knowledge-Map hero, **dark** Add/Ask cards | Before for B |
| `references/05-current-conflicts.png` | Conflicts, synthetic data: Payments queue · region, `ap-south-1` vs `eu-west-1`, metadata repeated in both columns | Before for C and the worked example |

No private data appears in them (synthetic labels only).
**Video:** the owner supplied a *local file*, not a URL: `gemini_generated_video_53ddbc65.mp4` in the repo root,
11.9 MB, untracked (40 s, 1280×720 H.264 with an AAC audio track). It was transcoded on 6 Dec 2026 (section 4.A.3).
**Owner approved Option A (BG4-04):** a silent, optimized, same-origin video of **at most 3 MB** may be committed;
the 11.9 MB original must **never** be committed. If compression is unavailable, ship the built-in fallback panel
and say so in the PR (section 4.A.3).

## 3. Verified current state (read from the repo at `c289165`)

React source: `frontend/src/`. Build: `cd frontend && npm ci && npm run build` → `frontend/dist`, served at
`/ui-assets/`. Stack: React 19, react-router 8, TanStack Query, Tailwind 4 (`@import "tailwindcss"` but styles are
hand-written CSS), `radix-ui`, `lucide-react` (no brand icons in v1: draw the GitHub mark as inline SVG).

| Fact | Where | Consequence |
|---|---|---|
| Colours are `--background:#fff … --primary:#000` and a `@media (prefers-color-scheme: dark)` block flips **everything** | `styles/tokens.css` | The owner's "black workspace" screenshot is OS dark mode. In light mode the hero is already black. B = make light the default for everyone, make cards/sidebar match section 5 |
| `.sidebar{background:var(--surface)}` (grey), `.knowledge` uses `--primary`; Add/Ask are plain `.card`s | `styles/index.css`, `features/home/Home.tsx` | Sidebar → white; Add/Ask → ink |
| Signed-out screen is `features/auth/SignIn.tsx`, rendered by `app/App.tsx` `Gates` for `view.kind === "signed-out"`; pilot notice gate `features/notice/PilotNotice.tsx` | React only | **Streamlit's sign-in is separate code and is not shared.** Change `SignIn.tsx` only: it covers `/new/` now and the React root later (same component, base path from `<meta name="ebrain-base">`). Streamlit fallback stays untouched |
| Sign-in is `<a href="/auth/web/start[?snapshot|memory=ID]">`; tests find `get_by_role("link", name="Sign in with GitHub")` | `SignIn.tsx`, `tests/ui/*` | Keep it an `<a>` with that exact accessible name and the same `href` |
| Authoritative notice text (acknowledged after sign-in) | `ebrain/api/notice.py`, `NOTICE_VERSION="mvp-1-2026-12-03"` | Do not change (a new version forces everyone to re-acknowledge). Pre-sign-in copy is React text and may be restyled. It currently omits "This build offers no export." — add that sentence (it is verbatim from the notice) |
| CSP `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'` (no `media-src`) | `ebrain/spa.py` `CSP`, asserted in `tests/test_spa.py` | A **same-origin** video/poster works unchanged. An external video URL is blocked until a `media-src` entry is added (server header change: needs separate owner approval) |
| Only hashed files `name-<8+ chars>.ext` are served under `/ui-assets/assets/` (`ASSET` regex) | `ebrain/spa.py` | Import media through Vite (`import src from "./x.mp4"`) so it is hashed; files in `frontend/public/` would 404 |
| Mesh draws inside a shadow root with its own CSS and `#07080b` background | `features/mesh/MeshCanvas.tsx`, `.mesh-host` | Page CSS cannot leak in. Do not edit `ebrain/web/mesh/frontend/*` or `MeshCanvas.tsx`/`view-model.ts`/`panels.ts` |
| `Decisions.tsx` (used by Add preview/receipt and Home demo) prints `ACTION_LABELS[action]`, then `explanation [reason_code]` | `components/Decisions.tsx`, `lib/format.ts` | Replace with the explainer (section 6.3) |
| Stored records expose **status + reason_code + explanation**, not the submission *action* | `MemorySummary`, `MemoryVersionView` | Actions (REPLACE …) exist only in submission results. Never display an action for a stored record (6.3) |
| Existing tests that will need updating | `tests/ui/test_react_accessibility.py` (parametrised light/dark via `emulate_media`; asserts `.knowledge` is white in dark), `tests/ui/test_react_records.py` (conflict heading `"◐ Disputed"`, `summary "Evidence for this side"`), other sign-in tests | Update deliberately; do not delete coverage |

### Page inventory (route → file → target)

| Route | File | Change |
|---|---|---|
| signed-out | `features/auth/SignIn.tsx` | A: split layout |
| pilot notice gate | `features/notice/PilotNotice.tsx` | B: restyle only (same text, checkbox, buttons, API) |
| `/` Home | `features/home/Home.tsx` | B hero + ink Add/Ask; C header + help; collapse "Workspace tools" (already) |
| `/connect` | `features/connect/Connect.tsx`, `Received.tsx` | C header + help; B restyle; keep steps/disclosures |
| `/mesh` | `features/mesh/MeshPage.tsx` | C header + help; B panels light; renderer untouched |
| `/activity/sessions/:id?` | `features/activity/Sources.tsx` | C header + help; keep "forgetting is irreversible" visible |
| `/activity/conflicts` | `features/activity/Conflicts.tsx` | **C showcase** (section 6.2) |
| `/activity/history` | `features/activity/History.tsx` | C: simplified filters, compact cards, version outcomes |
| `/records`, `/records/memory/:id`, `/records/snapshot/:id` | `features/records/Records.tsx` | C: Evidence page, relations/versions plain language |
| `/add` (reached from Conflicts/Sources) | `features/add/AddMemory.tsx` | C: decision explainer in preview/receipt; help |
| Forget dialogs | `components/ForgetDialog.tsx` | B restyle only. **Consequence text stays visible** |
| `/coming-soon`, `/compatibility` | `features/coming-soon/*`, `features/compatibility/*` | C header; B restyle |
| Shell | `app/Shell.tsx` | B: white sidebar; theme toggle in Account |

---

## 4. Task A — Sign-in (`features/auth/SignIn.tsx`)

### 4.A.1 Target layout (desktop ≥1024 px; tested 1280×800 and 1440×900)

Dark page `#0f0f0f` (own scoped tokens `.signin`, **independent of the light/dark app theme**), full viewport,
CSS grid `minmax(0,1fr) minmax(0,1.05fr)`, 24 px outer padding, 40 px gap.

- **Top-left:** logo (section 4.A.4), height 32 px, link-less (no navigation while signed out).
- **Left column** (vertically centred, content width 28 rem, left-aligned):
  1. Optional banners first (existing `message` `role="status"` and error `role="alert"` with `MESSAGES[...]`,
     same copy, restyled as bordered boxes).
  2. `h1`: **Your knowledge. Across every agent.** (clamp 2rem → 3rem, weight 600, `#f5f5f5`). Keep this headline.
  3. Sub-line (muted `#a3a3a3`): "Private pilot · a personal memory with evidence. Currently supported integrations:
     Claude Code and Codex." (The supported agents must be named explicitly.)
  4. **Card** (`#161616`, 1 px `#2a2a2a`, radius 20 px, padding 24 px) containing, in order:
     a. **Pilot notice — visible, not in a disclosure**: label "Pilot notice" (0.75 rem uppercase), then the
        text, 0.9375 rem/1.55, `#e5e5e5`: "This pilot ends **26 Dec 2026, 08:00 IST** and its data is deleted on
        **9 Jan 2027, 08:00 IST**. This build offers no export. Signing in with GitHub creates an account record
        at our authentication provider (Supabase). Do not store secrets or other people’s personal data."
        plus one line: "The full notice appears after sign-in, and you acknowledge it before continuing."
     b. Deep-link box (only when `recordTarget(...)` is set): keep the existing explanatory paragraph and the
        `<code>{query}</code>` line.
     c. **Primary action** full width, white `#fff` on black text, height 44 px, radius 10 px, GitHub mark SVG
        (`aria-hidden`) + "Sign in with GitHub". Same `<a>`/`href`. When `ready.data?.sign_in === "not_configured"`
        render the existing "Sign-in is not configured on this deployment yet." notice instead.
     d. Honest limits, muted 0.875 rem, kept verbatim: "The first visit after a quiet period can take up to a
        minute." and "A sign-in cookie lasts up to 7 days. The server holds the session in memory. You will
        need to sign in again when it sleeps, restarts or is redeployed."
  5. `<details>` "System status" (kept, collapsed, small, below the card): same query and text.
  6. GitHub is the **only** method: no Google/Apple/email/desktop-download controls, no "OR" divider.
- **Right column:** `SignInMedia` panel (4.A.3): radius 24 px, `height: calc(100vh - 48px)`, `overflow:hidden`,
  background `#1a1a1a`.
- **<1024 px:** single column, media hidden, notice and button still first. (No mobile optimisation promised;
  `DesktopNotice` in `App.tsx` stays.) Loading/unconfirmed gate screens in `App.tsx` use the same dark ground
  with the logo and `RequestPending`/`RequestError` unchanged.
- Contrast: text on `#0f0f0f`/`#161616` ≥ 7:1 for body, ≥ 4.5:1 muted; focus ring 2 px `#fff` with 3 px offset.

### 4.A.2 Behaviour that must not change

`href` construction (`/auth/web/start` + `?snapshot|memory=<id>`), `MESSAGES`, `?error=` handling, `reason`/`message`
props from `SessionProvider`, readiness query, `RequestError` retry. No change to cookies/PKCE/callback/CSRF.
`PilotNotice.tsx` keeps its API calls, checkbox gate and sign-out button; restyle only (centred card, same dark
ground as sign-in is optional; light shell tokens acceptable — pick one, document it in the PR).

### 4.A.3 Video panel (`components/SignInMedia.tsx`, config `lib/signin-media.ts`)

```ts
// lib/signin-media.ts — one place to swap the asset
import video from "../assets/signin/signin-hero.mp4";      // optional file, see below
import poster from "../assets/signin/signin-hero-poster.jpg";
export const SIGNIN_MEDIA = { video, poster } as const;      // or { video: undefined, poster: undefined }
```

**Approved path (Option A):** use the prepared optimized file (see Asset below) and commit it. **Fallback path** (only if no
transcoder can be installed or the result exceeds 3 MB after reasonable settings): no `video`; `SignInMedia`
renders the **fallback panel** — a large monochrome knowledge-graph illustration (reuse the SVG idea from `Home.tsx` `KnowledgeMap`,
extracted to `components/GraphArt.tsx`, white strokes on `#1a1a1a`, static, `aria-hidden`). Use Vite's
`import.meta.glob("../assets/signin/signin-hero.mp4", { eager: true, query: "?url", import: "default" })` so the
build succeeds whether or not the file exists.

When a video exists the component must:
1. Render `<video muted loop playsInline preload="metadata" poster={poster} aria-hidden="true" tabIndex={-1}>`
   with one `<source type="video/mp4">`. No audio, no external hosts, no analytics.
2. Start playback only if `!matchMedia("(prefers-reduced-motion: reduce)").matches` and
   `!navigator.connection?.saveData`; otherwise show poster (or fallback) paused. Handle `play()` rejection.
3. Provide a real `<button>` "Pause video"/"Play video" (lucide `Pause`/`Play`), bottom-right, always keyboard
   reachable, visible on focus and hover, `aria-pressed`.
4. On `error` (or `stalled` > 8 s before `canplay`) hide the video and show the fallback panel; fade the video in on
   `canplay`. **Sign-in is never blocked or delayed by media.** Do not preload outside the sign-in screen (it
   unmounts on sign-in; confirm no request is made afterwards).
5. Replace the asset by dropping `signin-hero.mp4` (+ poster) into `frontend/src/assets/signin/`; nothing else.

**Asset (Option A, approved and already prepared):** the optimized files are on the planning branch at
`docs/frontend-migration/before_g4/assets/signin-hero.mp4` (2,281,636 bytes, 1280×720, 24 fps, 40 s, H.264, **no audio**,
transcoded from the owner's original with `ffmpeg -an -vf "scale=1280:-2,fps=24" -c:v libx264 -crf 29 -preset slow
-pix_fmt yuv420p -movflags +faststart`) and `signin-hero-poster.jpg` (56,225 bytes). **Copy them unchanged** to
`frontend/src/assets/signin/signin-hero.mp4` and `signin-hero-poster.jpg`; do not re-encode. The 11.9 MB original
(`gemini_generated_video_53ddbc65.mp4`, untracked in the owner's tree) must never be committed: add
`/gemini_generated_video_*.mp4` to `.gitignore`. Content notes for the owner's screenshot review: a screen-recording
style clip with orange accents, AI-garbled text and a small Gemini sparkle at the bottom-right of the frame; with
`object-fit: cover` in the tall panel the sparkle falls outside the visible crop (verify in screenshots; if it
shows, set `object-position` to keep it cropped, never edit the pixels). Confirm the hashed file is served at
`/ui-assets/assets/…` with the CSP unchanged and that seeking/loop work in Chromium. Fallback path stays for when
the files are absent.
Option B (external https URL, a `media-src` CSP edit in `ebrain/spa.py`) was **not** chosen: do not touch the CSP.
Verify the committed file is ≤ 3,145,728 bytes (add that as a test) and the poster ≤ 150 KB.

### 4.A.4 Logo (`frontend/src/assets/brand/ebrain-logo.png`, `components/Logo.tsx`)

Source: `references/03-ebrain-logo-reference.png` (458×204, flat purple background, no vector source exists).
Make a transparent PNG: crop to the artwork bounds with ~4 px padding; remove the flat background colour by
distance keying with soft alpha **and unmatting** (the white wordmark's anti-aliased edge must become white at
partial alpha, not purple-tinted). Do not recolour, stretch, redraw or upscale; render at ≤ native size
(display height 32–44 px, `width:auto`). Check it on `#0f0f0f` and `#fff` at 100 %; no purple halo. `alt="E-BRAIN"`.
Optional owner follow-up (not blocking): supply an SVG or ≥ 2× PNG; replacing the file is enough.
The app shell sidebar keeps its typographic "◈ E-BRAIN" (monochrome); the colour logo is for sign-in only.

### 4.A.5 Acceptance (A)

- Signed-out `/new/` matches the composition (screenshot reviewed against `references/02`), at 1280×800 and 1440×900.
- Notice text, dates and "no export" sentence readable above the button without scrolling at 1280×800.
- With media absent, broken (`error`), blocked (reduced motion/save-data) or slow, the button works and the page is
  usable. Paused state reachable by keyboard. No console errors from media.
- Real flows unchanged (verified at the gates, not automated against GitHub): sign-in, refresh, sign-out, consent,
  deep link `?snapshot=`/`?memory=` restore, error banners, not-eligible/ended.
- No other provider text anywhere (`grep -ri "google\|apple\|email" frontend/src/features/auth` finds nothing new).

---

## 5. Task B — Light-first theme

### 5.B.1 Tokens (`styles/tokens.css`; replace, keep names where possible)

```css
:root {                       /* LIGHT = default for everyone, ignore the OS setting */
  color-scheme: light;
  --background:#fff;  --surface:#fafafa; --surface-2:#f4f4f5;
  --text:#0a0a0a;     --muted:#525252;   --border:#e4e4e7;  --border-strong:#a1a1aa;
  --primary:#0a0a0a;  --on-primary:#fff; --link:#0a0a0a;    /* links: near-black, underlined */
  --ink:#0a0a0a; --on-ink:#fff; --ink-muted:#a3a3a3; --ink-border:#2a2a2a; --ink-surface:#171717;
  --code-background:#f4f4f5; --code-text:#262626;
  --ok:#166534; --warn:#92400e; --error:#b91c1c; --radius:8px; --radius-lg:16px;
  --focus:#0a0a0a;
}
:root[data-theme="dark"] {    /* opt-in only; no prefers-color-scheme block */
  color-scheme: dark;
  --background:#0a0a0a; --surface:#141414; --surface-2:#1c1c1c; --text:#f5f5f5; --muted:#b2b2b2;
  --border:#2e2e2e; --border-strong:#525252; --primary:#fff; --on-primary:#0a0a0a; --link:#f5f5f5;
  --ink:#1a1a1a; --on-ink:#fff; --ink-muted:#a3a3a3; --ink-border:#3a3a3a; --ink-surface:#101010;
  --code-background:#151515; --code-text:#d4d4d4; --ok:#86efac; --warn:#fcd34d; --error:#fca5a5; --focus:#fff;
}
```

Theme decision (BG4-02, owner approved): light is the only default; dark is an explicit user choice via the Account menu. Add a small
"Theme: Light / Dark" button in the Account `<details>` in `Shell.tsx`; persist in `localStorage["ebrain-theme"]`
(not sensitive; the only thing stored); apply `document.documentElement.dataset.theme` in `main.tsx` **before**
`createRoot` (CSP forbids inline scripts). The dark toggle is required (owner approved); make it robust.
Remove the old `prefers-color-scheme` block. `.signin` keeps its own dark values regardless of theme.

### 5.B.2 Element rules (`styles/index.css`)

| Element | Rule |
|---|---|
| Body/canvas/sidebar | `--background`; sidebar `background:var(--background)` + `border-inline-end:1px solid var(--border)` (was `--surface`) |
| Sidebar item | 36 px high, radius 8; hover `--surface-2`; active (`aria-current`) `--primary` bg, `--on-primary` text (exists) |
| Titles/text/secondary | `--text` / `--muted`; focus `outline:2px solid var(--focus); outline-offset:3px` (white ring on ink: `.ink :focus-visible{outline-color:var(--on-ink)}`) |
| Cards (`.card`) | `--surface` bg, 1 px `--border`, radius 12, padding 16–20; **no shadows, no gradients** |
| **Ink surface** `.ink` | `--ink` bg, `--on-ink` text, 1 px `--ink-border`, radius `--radius-lg`, padding 24–28; muted text `--ink-muted`; links `color:inherit` underlined; buttons on ink: transparent bg, 1 px `--on-ink` at 40 % alpha, white text, hover `rgb(255 255 255/10%)`; code blocks on ink: `--ink-surface` bg, `#e5e5e5` text |
| Hero (`.knowledge`) | `.ink` + graph SVG enlarged to `min(34%, 240px)`, white nodes/lines (hub r=8, spokes r=5, 1.25 px lines at 60 % opacity), CTA "Open Memory Mesh →" as an on-ink button |
| Add Memory / Ask Memory | `.ink` cards; "Coming soon on the website" becomes a small outlined pill; same copy, same `CodeBlock` prompts and Copy buttons (restyled via ink rules); locked behaviour untouched |
| Buttons | default: `--background` bg, 1 px `--border-strong`, `--text`; `.primary`: `--primary`/`--on-primary` |
| Status chip `.chip` | 1 px border, radius 999, 0.75 rem, text+glyph only (colour never the only signal) |
| Tables/inputs/dialog | `--background`, `--border`; `dialog::backdrop rgb(0 0 0/45%)` |
| Mesh | `.mesh-host` unchanged (`#07080b`), plus `border-radius:var(--radius-lg); overflow:hidden; border:1px solid var(--border)`. Panels around it (`MeshPage.tsx`) follow light shell. **No edits under `ebrain/web/mesh/frontend/`** |

### 5.B.3 Type, spacing, layout

System font stack (no web fonts: CSP and speed). Scale: base 16 px/1.6; `h1` 1.75 rem/650/-0.01em; `h2` 1.25 rem;
`h3` 1rem/600; eyebrow 0.75 rem caps 0.08em; card body 0.9375 rem. Spacing scale 4·8·12·16·24·32·48.
Sidebar 14 rem; page padding 40 px top, `clamp(20px,4vw,64px)` sides; content max 72 rem; reading text max 46 rem;
page-stack gap 24 px. Remove unused tokens/classes you replace; keep class names tests rely on (`.knowledge`,
`.card`, `.sidebar`, `.mesh-host`, `.code-block`).

### 5.B.4 Acceptance (B)

- Screenshots at 1280×800 and 1440×900 (OS **dark** and OS **light**) show a white shell with black hero and
  Add/Ask cards on Home; dark OS setting does **not** darken the shell.
- Every page passes axe (no serious/critical) in light and, with the toggle, dark; ≥ 4.5:1 text contrast, ≥ 3:1 for
  control borders and focus rings; icons have text labels.
- Mesh renders identically (existing `tests/ui/test_react_mesh.py`, `tests/mesh/*` pass untouched).
- Locked Add/Ask, copy buttons, navigation, onboarding (Connect) behave as before.

---

## 6. Task C — Understandable pages; Conflicts as the showcase

### 6.1 Shared pattern and components (create under `frontend/src/components/`)

| Component | Spec |
|---|---|
| `PageHeader` | `{title, purpose, badge?: "Read-only", help: PageHelp}` → `h1`, one plain-English purpose sentence (≤ 20 words), optional badge, `HowItWorks`. Replaces each page's hand-written `<header>` |
| `HowItWorks` | Button with lucide `Info`, text "How it works", `aria-expanded`, `aria-controls`; toggles an inline panel (not a popover) with three labelled lines: **What it does / How to use it / What results mean**. Collapsed by default; never more than ~60 words |
| `Disclosure` | Styled native `<details><summary>`; chevron by CSS; props `title`, `defaultOpen`, `onToggle`. Keep native `summary` (tests use it) |
| `Hint` | Info button + Radix `Tooltip` (`radix-ui`) for terms: Confidence, Scope, Valid, Known, Trust, Layer. Opens on focus and hover; Escape closes; text also in `aria-describedby`; no information only in a tooltip |
| `StatusChip` | Status label from `format.ts` (`STATUS_LABELS`, `statusLabel`) in a `.chip`; stale/not-in-effect warning text stays inline (**never behind a disclosure**) |
| `TechnicalDetails` | `<dl>` inside `Disclosure` "Technical details": IDs, `reason_code`, layer, scope, valid range, timestamps, trust class, evidence IDs |
| `DecisionExplainer`, `lib/decisions.ts`, `content/decision-labels.json` | Section 6.3 |

Content lives in `frontend/src/content/page-help.ts`, typed `Record<RouteKey, {purpose, what, how, means}>`.
Rule: Codex writes the final sentences from the page's real behaviour (read the file first); required facts:

| Page | Purpose line (use verbatim) | Facts the help must state |
|---|---|---|
| Home | "See what your agents have saved and where to look next." | Add/Ask on the website are not available yet; agents do both through E-BRAIN tools; open Mesh to explore |
| Connect | "Connect Claude Code or Codex to your memory with one command." | Connecting creates no memory; an empty workspace is normal; Windows tested, macOS unverified |
| Mesh | "A map of what E-BRAIN knows and how it connects." | Read-only; nodes are memories/subjects/evidence/sessions; select to see evidence; Find searches the map |
| Sources | "The original sessions your agents submitted, with their evidence." | Open a session to see quotes; Forget is irreversible (keep that warning visible) |
| Conflicts | "Where sources disagree, and what E-BRAIN did about it." | No one picks a winner; new qualifying evidence can change the outcome; read-only except Add evidence |
| History | "What was true, and what E-BRAIN knew, at any time." | Valid at = real world; Known at = what was recorded by then; read-only |
| Evidence | "Trace a claim to its quotes, sources and history." | Paste an evidence link or ID; records are read-only; Forget is the only destructive action here |
| Add Memory | "Save one source and the claims it supports." | Submitting is not acceptance; E-BRAIN decides; preview stores nothing; hints are suggestions |
| Coming soon / Compatibility | keep existing summary as purpose | no help panel needed |

### 6.2 Conflicts page (`features/activity/Conflicts.tsx` + new `features/activity/ConflictCard.tsx`)

**Data (existing, unchanged):** `GET /api/v1/conflicts?project=` → `{items: Conflict[]}`;
`Conflict = {subject, predicate, scope, kind: DISPUTED|QUARANTINED|NEEDS_REVIEW, sides: {memory: MemorySummary, evidence: EvidenceView[]}[]}`.
`MemorySummary`: `memory_id, project, subject, predicate, value, scope, layer, status, confidence, stale, reason_code, explanation, valid_from, valid_to, in_effect`.
`EvidenceView`: `evidence_id, session_id, agent_kind, source_kind, source_label, trust_class, author_label, origin_ref, observed_at, excerpt, role, independent, is_ebrain_echo`.

**Layout per conflict (one `ConflictCard`, 2 sides = two columns, otherwise stacked):**

1. **Overview row:** `StatusChip` (DISPUTED → "◐ Disputed" …) · `h2` "`{subject} · {predicate}`" · project label(s)
   from `memory.project` (one chip, or both if they differ) · "Scope: {fmtScope or 'not specified'}" ·
   "Valid: unknown" when both `valid_from`/`valid_to` are null (never a fabricated date).
2. **Three short answers** (labelled lines, ≤ 2 lines each):
   - **What happened:** DISPUTED with 2 sides → "{n} sources give different values for this." (n = sides);
     QUARANTINED → "This claim is held and not treated as true."; NEEDS_REVIEW → "This memory needs review and is
     not treated as current truth."
   - **Why it is unresolved:** the backend `explanation` of the first side, verbatim (e.g. "Sources of equal standing
     disagree. New evidence is needed. …"). If the sides' explanations differ, show each under its side instead.
   - **What happens next:** DISPUTED → "E-BRAIN does not pick a winner. New qualifying evidence can change the
     result." QUARANTINED → "It stays held until stronger or independent evidence arrives." NEEDS_REVIEW → "It stays
     out of current truth until evidence reconfirms it." (**Verify each sentence against `tests/engine/` before
     finalising; if you cannot verify, use only the backend explanation.**)
3. **Side-by-side values:** each side = a compact card: label "Side A/B" (or "Held claim"), the **value** large in
   monospace (`<pre class="plain-text">` kept), confidence chip (`CONFIDENCE_LABELS`), one-line source summary
   derived from `evidence` excluding `is_ebrain_echo`: "{n} source(s) · {Trust label(s)} ·
   {independent|not independent} · latest {fmtTime(observed_at)}" (or "No evidence available"). Do **not** repeat
   subject/predicate/project/scope/layer/valid inside the side cards.
4. **Per side, collapsed disclosures:** "Quotes and sources" (existing `EvidenceCard`s, compact variant: quote first,
   source facts second), "Timeline" (lazy: `GET /api/v1/memories/{id}` only when opened, then `<Versions>`
   compact), link "Open record, evidence and history" (existing route).
5. **Technical details** disclosure (per conflict): both memory IDs, `reason_code`s, layer, full scope, valid range,
   evidence IDs, confidence basis text.
6. **Actions:** existing **"Add evidence about this"** button with the unchanged `openAdd({project, subject,
   predicate, scope})` logic. No winner/resolve/override control anywhere.

**Page chrome:** `PageHeader` + help; compact toolbar: project filter (keep label text "Project label filter
(optional)" and a "Refresh" button); a one-line count summary when items exist ("2 disputed · 1 held · 0 need
review"); empty state: "No conflicts or held claims are listed." + one sentence of what that means. Loading/error
components unchanged. Do not fabricate states: only the three `kind`s exist; "accepted", "historical" appear in
History/Evidence, not here.

**Worked example (`references/05`):** Disputed · Payments queue · region · demo-payments (synthetic) · Scope not
specified · Valid unknown. What: "2 sources give different values for this." Why: "Sources of equal standing
disagree. New evidence is needed. One trusted source, or two independent unverified sources." Next: "E-BRAIN does
not pick a winner…". Side A `ap-south-1` · Medium · source line; Side B `eu-west-1` · Medium · source line.
Technical details: IDs and `DISPUTED_EQUAL_STANDING`.

### 6.3 Decision explainer (reusable)

**Actual engine vocabulary (verified in `ebrain/contracts/vocabulary.py`, `ebrain/engine/rules.py`, `submit.py`):**

- `ResolutionAction` (8): ACCEPT, REPLACE, MODIFY, COEXIST, CORROBORATE, REJECT, QUARANTINE, DISPUTE. Returned
  only in **submission results** (`DecisionView`: `candidate_index, action, reason_code, explanation, memory_id?,
  affected_memory_ids?`) from preview/submit/demo-load. Stored records do **not** carry an action.
- `ClaimStatus` (8, record state): ACCEPTED, PROPOSAL, REJECTED, QUARANTINED, DISPUTED, NEEDS_REVIEW, HISTORICAL,
  RETRACTED; plus flags `stale`, `in_effect`, `confidence` (HIGH/MEDIUM/LOW/UNKNOWN).
- `ChangeHint` (input only): SUPERSEDES, REFINES, CORRECTS — a submitter's belief; the engine decides.
- `RelationType`: SUPERSEDES, REFINES, CONTRADICTS, DEPENDS_ON, RELATED (+ `direction` OUT/IN) on records.
- Action ← reason pairs the engine actually emits (`submit.py` `_verdict`, `commit.py`): REPLACE: SUPERSEDES_EARLIER,
  NEGATION_ENDED_INTERVAL, CORRECTION_APPLIED, CONFLICT_RESOLVED_BY_EVIDENCE · MODIFY: REFINES_EARLIER,
  EFFECTIVE_DATE_REVISED, REEVAL_CHANGED · COEXIST: DIFFERENT_CONTEXT, TEMPORARY_OVERRIDE, HISTORICAL_INSERTED
  (or an existing row reason) · CORROBORATE: INDEPENDENT_SUPPORT_ADDED, NO_NEW_INDEPENDENT_SUPPORT,
  CONFLICT_RESOLVED_BY_EVIDENCE, REEVAL_RECONFIRMED · ACCEPT: NEW_KNOWLEDGE, CONFIRMED_TO_ACCEPTANCE ·
  DISPUTE: DISPUTED_EQUAL_STANDING · QUARANTINE: QUARANTINED_UNCERTAIN/UNVERIFIED/WEAK_CONFLICT/OUTRANKED,
  AMBIGUOUS_SUBJECT, AMBIGUOUS_CONTEXT, REEVAL_STILL_NEEDS_REVIEW (a dependency no longer holds) · REJECT:
  OPTION_REJECTED, RETRACTED_BY_CORRECTION, ECHO_WITHOUT_ORIGIN, EXCERPT_MISMATCH, INJECTION_BLOCKED,
  SECRET_IN_CLAIM, FORGOTTEN_EXCLUDED. Other state codes: SUPERSEDED, SUPERSEDED_DATE_UNKNOWN, REFINED,
  ENDED_BY_NEGATION, VALIDITY_ENDED, PROPOSAL_RECORDED, PLAN_NOT_COMPLETED, AMBIGUITY_RESOLVED, ALREADY_RECORDED,
  ACCEPTED_TRUSTED_SOURCE, ACCEPTED_CORROBORATED. **The full set is `rules.EXPLANATIONS`; treat that dict as the
  source of truth.**

**`content/decision-labels.json`** (hand-written, three maps; text below is the required meaning, polish wording
only if the meaning is kept):

```json
{
  "actions": {
    "ACCEPT":      {"label":"Added",         "changed":"New knowledge was added."},
    "REPLACE":     {"label":"Replaced",      "changed":"The new value replaces the earlier one. The earlier value stays in history."},
    "MODIFY":      {"label":"Updated",       "changed":"Existing knowledge was refined or updated under the engine’s rules. The earlier version stays in history."},
    "COEXIST":     {"label":"Both kept",     "changed":"Both values remain, each valid in its own context or time."},
    "CORROBORATE": {"label":"Supported",     "changed":"New evidence supports existing knowledge. The value did not change."},
    "REJECT":      {"label":"Not accepted",  "changed":"The claim did not meet the acceptance rules, so it was not stored as knowledge."},
    "QUARANTINE":  {"label":"Held",          "changed":"The claim is held and is not treated as true until evidence settles it."},
    "DISPUTE":     {"label":"Disagreement kept","changed":"Sources of equal standing disagree. Both are kept and neither is chosen."}
  },
  "statuses": { "ACCEPTED":"…", "PROPOSAL":"…", "REJECTED":"…", "QUARANTINED":"…", "DISPUTED":"…",
                "NEEDS_REVIEW":"Not treated as current truth: it is stale or something it depends on no longer holds.",
                "HISTORICAL":"…", "RETRACTED":"A correction showed this belief was wrong." },
  "relations": {
    "SUPERSEDES": {"OUT":"This replaces the other record.","IN":"The other record replaces this one."},
    "REFINES":    {"OUT":"This refines the other record.","IN":"The other record refines this one."},
    "CONTRADICTS":{"OUT":"This disagrees with the other record.","IN":"The other record disagrees with this one."},
    "DEPENDS_ON": {"OUT":"This depends on the other record.","IN":"The other record depends on this one."},
    "RELATED":    {"OUT":"Related to the other record.","IN":"Related to the other record."}
  }
}
```

Fill every `…` with one factual sentence grounded in `rules.EXPLANATIONS`/`vocabulary.py` comments (e.g.
ACCEPTED "Accepted as current knowledge when in effect"). The terms "Replace/Modify/Coexist/Reject/Corroborate" the
owner uses are shown **in the Details line** as the engine terms (`Engine action: REPLACE`).

**`DecisionExplainer`** (replaces `components/Decisions.tsx` rendering; keep its props `items`, `links`):
per item a card: **Outcome chip** (`actions[action].label`, `.chip` filled) — visually distinct from the **Status
chip** used for records — then `Claim {candidate_index+1}` or "Related memory"; **What changed** =
`actions[action].changed`; **Why** = backend `explanation` **verbatim** (never rewritten); "Other memories affected:
n" when `affected_memory_ids` non-empty (with n=1 wording "1 other memory"); link "Open record" when `links` and
`memory_id`; `Disclosure` "Technical details": `Engine action: ACCEPT|…`, `Reason code: …`, `memory_id`,
`affected_memory_ids`, `candidate_index`. Unknown action or code (future engine) → neutral "Recorded outcome" +
backend explanation + code; never throw. Not clickable, no override. Do **not** show all eight actions as a legend
of buttons; an optional static "What do these outcomes mean?" `Disclosure` on the Add page may list them as plain text.

**Where each concept appears:** submission preview/receipt (Add) and Home demo load → `DecisionExplainer`;
Conflicts/History/Evidence → `StatusChip` + `statuses[...]` hint + backend `explanation` + code under Details;
Versions → status + reason `explanation`, closed versions say "earlier version" (existing) and show why from
`explanation`; Relations → `relations[type][direction]` sentence. **Documented limitation (record in PR and
`docs/known-limitations.md` only if that file already lists UI limits):** the action a past submission produced is
not stored on records or versions, so History/Evidence can only show the resulting *status and reason*; no
backend change in this PR.

**Pytest guard** (`tests/test_decision_labels.py`): load `frontend/src/content/decision-labels.json`; assert keys of
`actions` == `set(ResolutionAction)`, `statuses` == `set(ClaimStatus)`, `relations` == `set(RelationType)` each with
`OUT`/`IN`. Vitest: `lib/decisions.test.ts` covers lookup, unknown fallback, verbatim explanation, no throw.

### 6.4 Other pages (apply the pattern; keep behaviour)

- **Compact record card** (`MemoryCard` `variant="compact"` default in lists): line 1 `StatusChip` + confidence chip
  (+ `Hint`); line 2 `subject · predicate`; value block; one line "project · scope (if any)"; `Disclosure`
  "Details": layer, valid range, reason code, explanation. **The stale / not-in-effect warning stays in line 1.**
  History keeps `link={false}` and its "Show recorded versions" button.
- **History:** filters row = search, project, status; "Valid at / Known at" moved into a `Disclosure` "Look at a
  past time" (open when set); historical banner unchanged; results summary line unchanged.
- **Evidence (`Records.tsx`):** paste form simplified (single input; keep the "if you pasted only an ID" radios visible; shorten copy only); record view order:
  Memory record (compact), Evidence (quote first, "Source details" disclosure), Relations (plain sentences),
  Versions, Forget (consequence text visible). Snapshot view unchanged in content, light styling.
- **Sources / Connect / Mesh / Add / Home:** `PageHeader` + help only, plus B restyle; Connect/Add keep every step,
  warning and prompt. Never put a warning, irreversible-action consequence or privacy notice behind a disclosure.

### 6.5 Acceptance (C)

- A first-time user reads **what happened / why / what next** on Conflicts without opening any disclosure; both
  values, and both quotes (one click), are inspectable; real `reason_code`s only under Technical details.
- Every `HowItWorks` opens/closes by keyboard, has `aria-expanded`, panel ≤ ~60 words, one per page.
- Every action in `ResolutionAction` renders a distinct label from fixtures; unknown code does not crash.
- No evidence, timestamp, trust, confidence, scope, ID or provenance field is lost: each remains reachable in ≤ 2
  clicks. Unknown scope/time displayed as "not specified"/"Unknown".
- No change to engine decisions or API payloads (diff of `schema.d.ts` and `docs/contracts` is empty).

---

## 7. Dependency-aware tasks (single branch `frontend/before-g4-ux` from verified `origin/main`)

| # | Task | Needs | Files |
|---|---|---|---|
| T0 | `git fetch`; confirm `origin/main`; branch; copy `docs/frontend-migration/before_g4/**` from the planner's working tree if not on main (they are uncommitted there); baseline `npm ci`, build, tests; **capture "before" screenshots** (section 9) | — | `docs/…/screenshots/before/` |
| T1 | Tokens, theme switch, base CSS, sidebar, ink utility | T0 | `styles/*.css`, `main.tsx`, `Shell.tsx` |
| T2 | Shared components + `page-help.ts` | T1 | `components/*` (6.1) |
| T3 | Decision lib/json + `DecisionExplainer`, vitest, pytest | T2 | `lib/decisions.ts`, `content/decision-labels.json`, `components/Decisions.tsx`, tests |
| T4 | Sign-in, logo, media panel, `PilotNotice` restyle | T1 | `features/auth/*`, `components/SignInMedia.tsx`, `Logo.tsx`, `GraphArt.tsx`, `lib/signin-media.ts`, `assets/` |
| T5 | Home + Shell + Connect + Mesh page chrome | T2 | per inventory |
| T6 | Conflicts | T2, T3 | `Conflicts.tsx`, `ConflictCard.tsx` |
| T7 | History, Evidence, Sources, Add, Forget, Coming soon, Compatibility | T2, T3 | per inventory |
| T8 | Update existing tests; add new tests (section 8) | T4–T7 | `tests/ui/*`, vitest |
| T9 | "After" screenshots; owner checkpoint 1 | T8 | `docs/…/screenshots/after/` |
| T10 | Docs: `PROGRESS.md`, `release-evidence.md`, `owner-release-manual.md` (insert "BG4 review" before G4; G4 gains the affected re-checks), decisions Part 6 status | T9 | docs |
| T11 | Full regression, PR, green CI, stop | T10 | — |

Checkpoint rule: after T4 and T6 post screenshots in the PR draft description for owner review before polishing T7.

## 8. Tests (run all; report exact counts; do not claim old G4 results prove this UI)

**Vitest** (`cd frontend && npm test`): `lib/decisions.test.ts`; `SignInMedia` (no source → fallback; `error` →
fallback; reduced-motion → not autoplaying; pause button toggles); `HowItWorks` (aria-expanded, keyboard);
`ConflictCard` (derived What/Why/Next for DISPUTED/QUARANTINED/NEEDS_REVIEW fixtures; unknown scope text; echo
evidence excluded from source count; no winner control); existing 12 stay green.
**Pytest** `tests/test_decision_labels.py`; `tests/test_spa.py` unchanged unless option B (then CSP assertion).
**Playwright** (`tests/ui/`, stand-in auth, synthetic data; new `tests/ui/test_react_before_g4.py`):
signed-out at 1280×800 and 1440×900: headline, notice dates and "no export" visible, link named "Sign in with GitHub"
present with correct `href`, no Google/Apple/email text; block media requests (`route.abort`) → button still works;
`emulate_media(reduced_motion="reduce")`; OS dark + OS light → shell background `rgb(255,255,255)`, `.knowledge`
`rgb(10,10,10)`; Add/Ask cards ink; theme toggle → `data-theme="dark"` persists across reload; Conflicts with the
existing synthetic dispute (reuse seed from `test_react_records.py`): three answers visible without clicks, both
values, "Quotes and sources" opens both quotes, Technical details shows `DISPUTED_EQUAL_STANDING`, no "Pick winner";
submission preview shows `DecisionExplainer` for ACCEPT, CORROBORATE and one REJECT (seed `SECRET_IN_CLAIM` or
echo); Evidence relation sentence; keyboard walk (Tab order, Enter/Space on disclosures, Escape on tooltip); axe on
every route (extend `test_react_accessibility.py`: replace the dark-OS parametrisation with light + toggled dark
and fix the `.knowledge` assertion); deep link `?snapshot=<id>` survives the new sign-in; Mesh tests untouched.
**Regression:** `ruff check .`, `ruff format --check .`, `mypy`, API contract check, `npm run typecheck`,
`npm run lint`, `npm run api:check`, `npm run build`, full `pytest` with PostgreSQL 17 and `EBRAIN_REQUIRE_UI=1`
(baseline: 672 passed, 0 failed, 0 skipped on `600be53`), `tests/local/live_acceptance.py --local` (84/84),
`npm audit`, gitleaks, Docker image build (as in CI). Windows only; macOS stays unverified.

## 9. Screenshots (committed only if synthetic; folder `docs/frontend-migration/before_g4/screenshots/`)

Before (from `origin/main` build) and after, at 1280×800 and 1440×900: signed-out; notice gate; Home (empty and with
data); Connect; Mesh; Sources; Conflicts (disputed, quarantined, needs-review fixtures; expanded and collapsed);
History; Evidence (memory + snapshot); Add preview with decisions; reduced-motion/no-video sign-in; dark toggle on
Home and Conflicts. Name `NN-page-WxH-{before|after}.png`. Use only synthetic data and the stand-in auth server.

## 10. One-PR integration

Branch `frontend/before-g4-ux`; small logical commits per task; PR title "Before G4: sign-in, light theme and
plain-language conflicts"; body: summary, the three decisions BG4-xx, screenshot links, test counts, unverified
list, limitation (actions not stored on records), pending video (BG4-04). Attribution lines per repo convention.
Do not merge, deploy, change Render/Supabase, or write to production. Preserve unrelated working-tree files
(`before_g4_handoff/`, the video file: leave untracked).

## 11. G4 pause, evidence and release path (owner decides each step)

Existing evidence is **preserved, not erased**: G4 read-only 27/27 and the 17 owner-reported browser checks stay in
`release-evidence.md`/`PROGRESS.md` as results **for the old UI at `9cb09b6`**. Pending, unchanged: the
synthetic write acceptance (`tests/local/live_acceptance.py --agent claude-code`, expect 84/0) and the ID comparison
(`scripts/workspace_snapshot.py … --compare`, expect "Identical by ID."), then G5–G8 under their gates.
Order: (1) implementation PR green → (2) owner screenshot review → (3) owner approves merge and a **new**
deployment window (the earlier cutoff has passed) → (4) **re-run on the new UI**: sign-in, refresh, notice,
record deep links, privacy/sign-out, Home, Connect, Conflicts, History, Evidence, Mesh (local first, then live, owner
doing real GitHub sign-in by hand) → (5) finish the synthetic acceptance and ID comparison → (6) G5–G8.
Final handoff states implementation complete vs production verified separately.

## 12. Edge cases checklist

Notice text wraps at 1280×800 without pushing the button below the fold; very long project/subject strings wrap
(`overflow-wrap:anywhere`); conflict with one side, with three sides, with zero evidence, with only echo evidence;
scope `{}`; null `valid_from/valid_to`; `stale` accepted memory (warning visible in list line); `in_effect=false`;
unknown future `action`/`reason_code`; `candidate_index` null; empty lists; API error and cold-start
(`RequestPending` 4 s message) on every page; `localStorage` unavailable (theme falls back to light); video
`play()` rejected; screen-reader name of the video control; browser zoom 200 % on sign-in.

## 13. Definition of done

All acceptance sections (4.A.5, 5.B.4, 6.5) met with screenshots; tests of section 8 green with exact counts
reported; no boundary in section 1 crossed (show `git diff --stat` has no paths under `ebrain/` except, if
approved, `spa.py`/`test_spa.py`); docs updated (T10); one PR, CI green; unverified items listed (live GitHub
sign-in on the new UI, macOS, real video if still pending, live deploy).

## 14. Open items (non-blocking)

None block implementation. Optional owner follow-up: a higher-resolution or SVG logo (drop-in replacement).
Decided 6 Dec 2026: video Option A (≤ 3 MB, silent, same-origin, original never committed; fallback panel if
compression is unavailable), PNG logo unaltered, light default + Account-menu dark toggle, original headline with
Claude Code and Codex named as currently supported.
