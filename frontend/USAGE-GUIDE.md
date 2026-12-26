# PM Hook Frontend — Design System Usage Guide

This is the practical guide for using the centralized design system in `src/styles/`.
**CSS files are the single source of truth. Never hardcode hex colors, font sizes, or spacing px values in components.**

## Import chain

```
layout.tsx  →  app/globals.css  →  styles/tokens.css  →  colors.css + spacing.css + typography.css
```

`layout.tsx` imports `globals.css` once. `globals.css` imports `tokens.css` and maps `--ds-*` variables into Tailwind v4 utilities via `@theme inline`. It defines no values of its own.

## Files

| File | Purpose |
|---|---|
| `src/styles/colors.css` | All color tokens (`--ds-color-*`) — light mode only |
| `src/styles/spacing.css` | 4px base spacing scale (`--ds-space-*`) + control heights |
| `src/styles/typography.css` | Font families, sizes, weights, line heights, tracking + `.pm-type-*` classes |
| `src/styles/tokens.css` | Master import + radii, motion, elevation tokens |
| `src/styles/Typography.jsx` | React text component + shorthand exports |
| `src/styles/typography.js` | JS mirror of typography tokens (for GSAP / Framer Motion / JS config) |
| `USAGE-GUIDE.md` | This guide |

## Colors

Use **Tailwind utilities** for nearly everything:

```tsx
<div className="bg-surface-app text-on-surface border border-outline" />
<button className="bg-primary text-on-primary hover:bg-primary-hover rounded-default" />
```

Use semantic roles strictly:

| Role | Tokens | Where |
|---|---|---|
| Primary / AI accent | `primary`, `on-primary`, `primary-hover`, `primary-container` | Primary CTAs, active project indicator, AI assistant accents |
| Surfaces | `surface`, `surface-app`, `surface-secondary`, `surface-hover` | Panels, canvas, hover states |
| Text | `on-surface`, `on-surface-variant`, `on-surface-subtle`, `on-surface-muted` | Primary, secondary, labels, metadata |
| Outlines | `outline`, `outline-strong` | 1px structural borders, interactive borders |
| Pending | `on-surface-subtle` on `surface-secondary` | `pending` task status pill |
| In Progress | `on-info-container` on `info-container` | `in_progress` status pill |
| Completed / Success | `on-success-container` on `success-container` | `completed` status, success toasts |
| Warning / Gateway | `on-warning-container` on `warning-container`, `warning-border` | Human Confirmation Gateway card |
| Destructive | `destructive`, `destructive-hover`, `on-destructive-container` on `destructive-container`, `destructive-border` | Delete actions, errors only |

**Rules:** semantic colors only for status & critical states; red reserved for destructive/error; primary accents stay charcoal/off-black; no gradients or glassmorphism.

## Spacing & shape

8px spacing system with 4px half-step (`xs:4, sm:8, md:16, lg:24, xl:32, 2xl:48`, extended `3xl:64, 4xl:80, 5xl:96`). Utilities use the `pm-` prefix (`p-pm-md`, `px-pm-lg`, `gap-pm-sm`, …) so Tailwind's built-in width/max-width scales (`max-w-md`, `w-lg`, …) stay intact:

```tsx
<section className="p-pm-lg gap-pm-md rounded-lg border border-outline bg-surface" />
```

- Inputs: `min-h-[var(--ds-control-input)]` (42px), radius `rounded-default` (8px)
- Buttons: `min-h-[var(--ds-control-button)]` (38px), radius `rounded-default`
- Badges/checkboxes: `rounded-sm` (6px); confirmation/assistant containers: `rounded-lg` (12px); modals/drawers: `rounded-xl` (14px); pills: `rounded-full`
- Panes separated by `1px solid var(--ds-color-outline)`; tonal surface shifts on hover; shadows (`shadow-subtle`, `shadow-floating`) **only** on floating modals, drawers, dropdowns, toasts

## Typography

Import from `@/styles/Typography`:

```tsx
import { H1, TitleLg, Body, BodySm, Label, Mono } from "@/styles/Typography";

<H1>Website Redesign</H1>          {/* headline-lg: 26/34/600 */}
<TitleLg>Tasks</TitleLg>            {/* title-lg: 18/26/600 */}
<Body>Design the landing page</Body> {/* body-md: 14/22/400 */}
<BodySm>Created Dec 26</BodySm>     {/* body-sm: 13/20/400 */}
<Label>New Task</Label>             {/* label-lg: 14/20/500 */}
<Mono tabular>create_task</Mono>    {/* mono-sm: Source Code Pro 12/18/500 */}
```

`<Typography variant="body-sm" as="span" tabular>` supports any variant, any HTML element via `as`, and `tabular` (`font-variant-numeric: tabular-nums`) for dates, IDs, counts, and countdowns.

Tailwind text utilities (`text-headline-lg`, `text-body-md`, `text-mono-sm`, …) are also available and read the same `--ds-*` tokens.

**Rules:** sentence case for task titles and AI responses; Title Case for navigation headers, modal titles, and primary button labels; specific verb-object labels (`Create Project`, `Confirm Action`, `Delete Project`), never `Submit` or `OK`.

## Motion

- State changes (hover/focus): `100ms ease-out` (`duration-[var(--ds-motion-state)] ease-state`)
- Drawers, modals, expandable panels: `200ms cubic-bezier(0.2,0,0,1)` (`duration-[var(--ds-motion-enter)] ease-enter`)
- Exit: `150ms cubic-bezier(0.3,0,1,1)`
- Animate only `opacity`, `transform`, `color`; `prefers-reduced-motion` is handled globally in `globals.css`

## App-specific usage examples

| Area | Tokens / components |
|---|---|
| 3-pane shell (≥1024px) | 240px sidebar / `1fr` workspace / 380–420px assistant, `border-outline` dividers, `bg-surface` panes on `bg-surface-app` canvas |
| Project row (active) | `bg-primary-container text-on-primary-container` + charcoal active indicator |
| Task status pills | `rounded-full` + semantic container/foreground pairs above |
| AI tool chip | `<Mono>create_task</Mono>` inside `bg-surface-secondary` with expandable `tool_result` |
| Human Confirmation Gateway | `bg-warning-container text-on-warning-container border-warning-border rounded-lg`, countdown `<Mono tabular>`, `Confirm Action` primary button |
| Error toast | `bg-destructive-container text-on-destructive-container border-destructive-border shadow-floating` |

## Guardrails

- Do **not** add unsupported task fields (priority, assignee, tags, comments, attachments, search).
- Placeholder/dummy UI lives only in `src/lib/placeholders.ts` (created in a later task).
- For every project-wide rule (stack, folders, backend wiring, dummy boundary, confirmation flow), see `roulbook.md` at the repo root.
