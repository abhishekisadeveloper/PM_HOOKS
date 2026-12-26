# PM Hook — Rulebook

This is the single rulebook for the project. Every implementation decision we agree on gets recorded here and is followed strictly going forward. When a new rule is added, update this file first.

---

## 1. Repository layout

```
PM_Hook/
├── src/pm_hook/      # FastAPI backend (Python package, uv_build) — untouched by frontend work
├── frontend/         # Next.js frontend, outside src/ and outside backend folders
├── migrations/  scripts/  tests/
├── compose.yaml
├── roulbook.md       # this file
└── ...
```

- Never put frontend/JS/TS files inside `src/` or `src/pm_hook/`.
- `frontend/` has its own `package.json` and lockfile; never mix JS deps into `pyproject.toml`.
- `.gitignore` ignores `frontend/node_modules/`, `frontend/.next/`, `frontend/out/`.
- Backend and frontend can be deployed separately or as one unit; the tree supports both.

---

## 2. Frontend stack

- **Next.js (App Router) + TypeScript** (`allowJs: true` to honor `Typography.jsx` / `typography.js`), all dashboard data via `'use client'` components.
- **Tailwind v4** driven entirely by the centralized design system.
- **Native `fetch`** via a typed `src/api/client.ts` wrapper — **no Axios**.
- **No TanStack Query**; small custom hooks + a single `refreshAll()` at app level.
- `lucide-react` icons (restrained, 16px) when icons are needed.

---

## 3. Backend wiring

- All backend routes live under `/api`: `/api/projects`, `/api/projects/{id}`, `/api/projects/{id}/tasks`, `/api/chat/messages`, `/api/chat/actions/{id}/confirm|reject`.
- `frontend/next.config.ts` rewrites `/api/:path*` → `${BACKEND_URL ?? "http://localhost:8000"}/api/:path*`; no CORS needed in dev.
- `project_id` always comes from the selected project in the frontend and is injected server-side by the backend; never derive it from LLM output.
- `fetch` wrapper must: check `res.ok` (fetch does not throw on 4xx/5xx), handle `204 No Content` on DELETE without calling `.json()`, and map `{success:false, error:{code, message}, details?}` into a typed `ApiError`.
- **Consistency rule:** every successful mutation (REST CRUD, chat tool result, confirm/reject) calls `refreshAll()` so manual and AI-driven views never drift.

---

## 4. Design system — single source of truth

Files (light mode only for now):

```
frontend/
├── USAGE-GUIDE.md
└── src/
    ├── app/
    │   ├── layout.tsx      # imports globals.css once; loads Inter + Source Code Pro
    │   └── globals.css     # imports tokens.css + @theme inline mapping + base/reduced-motion ONLY
    └── styles/
        ├── tokens.css      # master import + radii, motion, elevation tokens
        ├── colors.css      # all --ds-color-* values
        ├── spacing.css     # 4px base unit, xs–5xl + control heights
        ├── typography.css  # all --ds-font-*/--ds-text-* values + .pm-type-* classes
        ├── Typography.jsx  # variants + shorthands (H1, H2, TitleLg, TitleMd, Body, BodySm, Label, Caption, Mono)
        └── typography.js   # JS mirror of typography.css for GSAP/Framer/tailwind config
```

**Strict rules:**
- **CSS files in `src/styles/` are canonical.** `globals.css` only maps `--ds-*` variables into Tailwind utilities via `@theme inline` — never redefines values.
- **No hardcoded hex colors, font sizes, or spacing px values in components.** Use Tailwind utilities or `var(--ds-*)`.
- Spacing utilities use the `pm-` prefix (`p-pm-md`, `gap-pm-sm`, `px-pm-lg`) to avoid clobbering Tailwind's built-in `max-w-*`/`w-*` scales.
- `Typography.jsx` uses only `.pm-type-*` classes; `typography.js` is a documented mirror to keep in sync if JS animation/config is added.
- Light mode only; dark mode is a commented hook in `colors.css`, not active.
- 8px spacing system with 4px half-step; Inter + Source Code Pro; 100ms state / 200ms enter / 150ms exit motion; `prefers-reduced-motion` respected.
- Crisp 1px `#E2E8F0` borders and tonal surface shifts for depth; shadows only on floating layers; **no glassmorphism, gradients, glows, or oversized metric cards**.
- Semantic colors reserved for status & critical states; red exclusively destructive/error; primary/AI accents stay charcoal/off-black.
- **Copy:** sentence case for task titles and AI responses; Title Case for nav headers, modal titles, primary CTAs; verb-object button labels; destructive confirmation copy states exact scope and consequence.
- See `frontend/USAGE-GUIDE.md` for token-by-token examples.

---

## 5. Feature scope & dummy boundary

- Build screens strictly against endpoints that exist; **no unsupported task fields** (priority, assignee, tags, comments, attachments, search) and **no auth/login/settings screens** (no auth in backend).
- Placeholder UI is limited to the 4 agreed dummies and **isolated in `src/lib/placeholders.ts`** (created in a later task):
  1. Profile/settings sidebar entry (static)
  2. Compact statistics (placeholder counts, not fabricated metrics presented as real)
  3. Conversation stream — local in-memory session only; no history API, no fake AI replies
  4. Reference to canonical `@components/*.html` sticker sheets (tokens + local `components/ui/` used instead)
- Everything else is genuinely wired: projects CRUD, tasks CRUD + status filter/pagination, chat messages, `tool_result` rendering, Human Confirmation Gateway.
- Chat is single-turn; switching projects clears the chat pane.

---

## 6. Confirmation Gateway (human-in-the-loop)

- When `ChatMessageResponse.pending_action` is present, render an amber card (`warning-container` / `on-warning-container` / `warning-border`) showing `summary` and a live countdown to `expires_at` (5 min TTL).
- `Confirm Action` → `POST /api/chat/actions/{id}/confirm`; Cancel → `POST /api/chat/actions/{id}/reject`; both send `{project_id}` only.
- Never send client-supplied tool/args; backend executes stored validated arguments.
- Handle `409` (`PENDING_ACTION_EXPIRED`, `PENDING_ACTION_NOT_PENDING`, `ACTION_TARGET_GONE`) by disabling the card and showing the error inline.
- After confirm/reject, append the returned response to chat and call `refreshAll()`; if the active project was deleted, select another project or show empty state.

---

## 7. Process

- Implement only the task agreed for the current turn; do not jump ahead into later screens.
- Verify with `npm run build` (and `npm run dev` smoke when useful) after setup/config changes.
- New conventions go into this rulebook before or alongside implementation so the project stays consistent.

---

## 8. Frontend screen-building workflow (Atomic Design, UI-first)

- When a screen's HTML (with embedded CSS and JS) is provided, **break it down bottom-up using Atomic Design**:
  - **Atoms** — smallest indivisible UI pieces: buttons, inputs, badges, icons, labels, status pills, avatars.
  - **Molecules** — simple groups of atoms working together: form field + label, task status pill + due date, confirmation countdown + action buttons, message bubble + tool chip.
  - **Organisms** — self-contained UI sections: project sidebar, task list/board, chat message stream, Human Confirmation Gateway card, modal dialogs.
  - **Templates / Screens** — full page layouts composed from organisms: the 3-pane workspace, responsive tablet/mobile variants.
- **Build atoms first, then molecules, then organisms, then compose the screen.** Never jump straight to a monolithic screen file.
- **UI only in this phase.** Translate the provided HTML/CSS/JS into Next.js components that consume the centralized `--ds-*` tokens and `Typography` variants (no hardcoded values). Keep any JS behavior as local UI state/interaction only — **no API calls, no data-fetching hooks** until explicitly asked in a later task.
- Place components in `frontend/src/components/{atoms,molecules,organisms,screens}/`, with the token-based primitives in `frontend/src/components/ui/` as the atom foundation. Export cleanly so screens only compose already-built parts.
- Verify `npm run build` after each layer before moving up.
