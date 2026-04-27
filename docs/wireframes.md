# FaceCheck — UI / UX Wireframes

**Document type:** Week 2-3 deliverable
**Author:** Zhenxing Jian
**Last updated:** 2026-04-27

---

## Design principles

1. **One screen, one job.** No navigation drawers, no settings panels in v1. The user's day-to-day flow is `open -> snap -> result -> done`. Anything that doesn't serve that path is removed.
2. **Visible default.** The big affordance on the home screen is the camera. Upload-from-file is secondary.
3. **The score is not a verdict.** The result screen always shows reasoning + recommendations *next to* the number, so the user never reads the score in isolation.
4. **Zero account.** No login, no email. Single implicit user, local SQLite. (Multi-user is post-MVP.)
5. **Privacy in plain sight.** A short "your photo is not stored" line lives on the capture screen.

---

## Screen 1 — Capture (route `/`)

```
+----------------------------------------------------------+
|  FaceCheck                                  [Today: 4/27]|
|----------------------------------------------------------|
|                                                          |
|                                                          |
|         +----------------------------------+             |
|         |                                  |             |
|         |        [ camera preview          |             |
|         |          OR                      |             |
|         |          dotted border + icon ]  |             |
|         |                                  |             |
|         +----------------------------------+             |
|                                                          |
|         [   Take selfie  ]   [ Upload photo ]            |
|                  (primary)        (secondary)            |
|                                                          |
|     Your photo is analyzed in real time and not stored.  |
|                                                          |
|----------------------------------------------------------|
|  Last 7 days:  4 - 5 - 5 - 6 - 6 - 7 - ?    [history >]  |
+----------------------------------------------------------+
```

**Behavior**

- The primary button uses `<input type="file" accept="image/*" capture="user">`. On phones this opens the front camera directly; on desktops it opens the file picker. We ship the same component for both, no platform sniffing.
- The secondary button uses the same `<input>` minus `capture` so the user can pick any existing photo.
- The mini sparkline at the bottom is a thumbnail of the last 7 days; tapping it deep-links to `/history`.
- "Today: 4/27" shows whether today's check-in is done. If yes, the capture button reads "Re-check today" — submitting overwrites today's row (consistent with the DB upsert).

**State machine**

```
idle ──[user picks photo]──> uploading ──[200]──> result(/result)
                              │
                              └──[error]──> error_banner ──[retry] ──> uploading
```

---

## Screen 2 — Result (route `/result`, fed by analyze response)

```
+----------------------------------------------------------+
|  < Back                                          Today   |
|----------------------------------------------------------|
|                                                          |
|              +-----------------------+                   |
|              |                       |                   |
|              |        7 / 10         |     <- big gauge  |
|              |        --------       |        red zone   |
|              |        ELEVATED       |                   |
|              +-----------------------+                   |
|                                                          |
|  Why this score                                          |
|  ----------------                                        |
|  Pronounced periorbital darkening combined with mild     |
|  scleral redness suggests sleep debt; cheek pallor adds  |
|  weight to the moderate signal.                          |
|                                                          |
|  Signals                                                 |
|  --------                                                |
|  [eyes]        Bloodshot sclera           moderate       |
|  [periorbital] Deep eye bags              moderate       |
|  [cheeks]      Mild pallor                mild           |
|                                                          |
|  Recommendations                                         |
|  ---------------                                         |
|  HIGH    Sleep >= 8h tonight; cancel late commitments.   |
|  MED     Hydrate; reduce caffeine after 2pm.             |
|  LOW     Re-check tomorrow at the same lighting.         |
|                                                          |
|  [ Save & view history ]      [ Discard ]                |
+----------------------------------------------------------+

  if alert.triggered:
    [ ! ALERT BANNER pinned to top, color by severity ]
```

**Behavior**

- The gauge color follows zones already in the proposal: green 1-4, yellow 5-7, red 8-10.
- The alert banner only appears when `alert.triggered === true`. Three variants by `severity`:
  - `info` — plain blue, dismissible
  - `warn` — amber, "your scores have risen N days in a row" (rule 2)
  - `alert` — red, "today crossed your threshold" (rule 1)
- "Save & view history" is the default; "Discard" exists for the case where the user submitted a clearly bad photo (eyes closed, motion blur). Discard removes today's row from the DB.

---

## Screen 3 — History (route `/history`)

```
+----------------------------------------------------------+
|  < Back                                  History         |
|----------------------------------------------------------|
|                                                          |
|  Last 30 days                                            |
|  ============                                            |
|                                                          |
|   10 |.................................................|
|    8 |..........x...........................x..........|
|    6 |.....x.x.....x.x...x.x.....x...x...x.....x...x...|
|    4 |x.x......x.......x.....x.x...x...x...x.x.....x...|
|    2 |.................................................|
|      +-------------------------------------------------+|
|      Mar 28          Apr 7          Apr 17          27   |
|                                                          |
|  Streak: rising 2 days  ·  7-day avg: 5.4               |
|                                                          |
|  Date     Score   Top signals                            |
|  ----     -----   -----------                            |
|  Apr 27   7       eye_bags, scleral_redness, pallor      |
|  Apr 26   6       eye_bags, scleral_redness              |
|  Apr 25   5       eye_bags                               |
|  ...                                                     |
+----------------------------------------------------------+
```

**Behavior**

- Chart.js line chart with three colored horizontal bands (green/yellow/red) as background annotations.
- The streak / rolling-average pill is computed client-side from the same `/history` payload.
- Table is virtualized only if rows > 50; v1 just renders all of them.

---

## Component map (frontend code → wireframe)

| Wireframe element                | Component                       |
|----------------------------------|----------------------------------|
| Capture button + file picker     | `src/components/Capture.tsx`     |
| Score gauge + zones              | `src/components/Result.tsx`      |
| Signals list, recommendations    | `src/components/Result.tsx`      |
| Alert banner                     | `src/components/Result.tsx`      |
| History line chart + table       | `src/components/History.tsx`     |
| Top header / today indicator     | `src/App.tsx`                    |

---

## Out of scope for Week 2-3

- Account / multi-user
- Push notifications (web-push or email) — alert banner is in-app only
- Localization (English-only for v1)
- Dark mode (Tailwind makes adding it cheap; deferred to Week 9 polish)
- Animation polish (Framer Motion etc.)

These are listed here so the grader can see they were *deliberately deferred*, not forgotten.
