# Sponsor Tracking Spec — UTM convention + monthly sponsor report

Staged Dec 3, 2026 with the Aurora Bitfrost advertiser-inventory revision.
Status: **convention live in code where marked BUILT; report defined, assembly
still manual** (same as today's reports — this spec makes them repeatable).

## 1. UTM convention (BUILT)

Every sponsor outbound link routes through `/sponsor/click/{sponsor_id}` —
that endpoint is the single counting chokepoint. On redirect it appends,
unless the sponsor's own URL already carries a `utm_source`:

| Param | Value |
|---|---|
| `utm_source` | `aurorabitfrost` when the click happens on the merryquest brand, else `hauntmap` |
| `utm_medium` | `sponsor` (always) |
| `utm_campaign` | the sponsor's tier: `featured` / `premium` / `title` |

Rules:
- Store the sponsor's **bare** URL in `sponsors.website_url` (no UTMs) —
  the click route adds them, so they can never drift or double up.
- If a sponsor insists on their own UTMs, theirs win: the route appends
  nothing when `utm_source` is already present.
- Internal placement links (email, social posts) that bypass the click
  route should carry the same three params by hand, with
  `utm_campaign=<tier>` and, for email, `utm_medium=sponsor-email`.

## 2. Click measurement (BUILT)

Two layers, deliberately redundant:

1. **Lifetime counter** — `sponsors.clicks`, incremented per click
   (unchanged; this is what existing reports, e.g. Glenn Nelson's
   December report of 138 clicks, were read from).
2. **Click events** — `sponsor_click_events(id, sponsor_id, clicked_at,
   placement, brand)`, one row per click, written by the same endpoint.
   Monthly numbers come from here, never from counter deltas.

Placement codes (`?p=` on the click link):

| Code | Render site |
|---|---|
| `home` | Homepage Featured Sponsors row (BUILT — index.html) |
| `advertise` | The live-example card on /advertise (BUILT) |
| `display` | "Presented by" credit on a sponsored display page (at first fulfillment) |
| `town` | Sponsor block on a sponsored town page (at first fulfillment) |
| `dotd` | Display of the Day presenter credit (at first fulfillment) |
| `quest` | Tonight's Quest anchor-stop credit (at first fulfillment) |
| `tour` | Sponsored stop inside Build My Tour (at first fulfillment) |
| `email` | Newsletter sponsor spot (hand-built links) |
| `site` | Default / anything not yet coded |

Unknown codes fall back to `site`; the endpoint never fails a click
over a bad code.

## 3. The monthly sponsor report (DEFINED — assemble on the 1st, for the prior month)

One page per sponsor, four numbers. All view counts use the stats
system's human screen, identical to /admin/stats and the media kit:
`is_machine = 0 AND (user_agent IS NULL OR user_agent NOT LIKE
'%HauntMap-Verify%')`, brand split on `page_views.host`
(`gomerryquest.com`/`aurorabitfrost.com` vs `gethauntmap.com`).

### 3a. Placement page views — page_views

Sponsored display page (path is the entry's pin page):

```sql
SELECT COUNT(*) AS views, COUNT(DISTINCT sid) AS visitors
FROM page_views
WHERE path = '/d/' || :entry_id
  AND day BETWEEN :month_start AND :month_end
  AND COALESCE(is_machine, 0) = 0
  AND COALESCE(user_agent, '') NOT LIKE '%HauntMap-Verify%';
```

Town sponsorship (the town's page):

```sql
-- same shape, path = '/towns/' || :town_slug
```

Display of the Day presenter days (the `display_of_day` table maps each
Eastern day to its entry):

```sql
SELECT d.day, pv.views
FROM display_of_day d
LEFT JOIN (
  SELECT day, COUNT(*) AS views FROM page_views
  WHERE path = '/d/' || :entry_id
    AND COALESCE(is_machine, 0) = 0
    AND COALESCE(user_agent, '') NOT LIKE '%HauntMap-Verify%'
  GROUP BY day
) pv ON pv.day = d.day
WHERE d.entry_id = :entry_id
  AND d.day BETWEEN :month_start AND :month_end;
```

### 3b. Outbound clicks — sponsor_click_events

```sql
SELECT placement, COUNT(*) AS clicks
FROM sponsor_click_events
WHERE sponsor_id = :sponsor_id
  AND date(clicked_at) BETWEEN :month_start AND :month_end
GROUP BY placement ORDER BY clicks DESC;
```

### 3c. Quest check-ins at their location — quest_checkins

At the sponsor's own pin (sponsored display / quest anchor):

```sql
SELECT COUNT(*) AS checkins, COUNT(DISTINCT user_id) AS players
FROM quest_checkins
WHERE entry_id = :entry_id
  AND date(created_at) BETWEEN :month_start AND :month_end;
```

Across their sponsored town (town sponsorship):

```sql
SELECT COUNT(*) AS checkins, COUNT(DISTINCT user_id) AS players
FROM quest_checkins c JOIN entries e ON e.id = c.entry_id
WHERE e.town = :town_label
  AND date(c.created_at) BETWEEN :month_start AND :month_end;
```

### 3d. Report format

One short email/page per sponsor: placement views + visitors, clicks by
placement, check-ins + distinct players, month over month once two
months exist. This is the renewal document — it goes out even when the
numbers are small; the local frame ("families in your town, driving to
see lights") leads, raw totals follow.

## 4. Fulfillment checklist (per new sponsor)

1. Admin → Sponsors → add: business name, **bare** website URL, tier,
   banner text, logo.
2. Note the sponsor id + the entry id / town slug of their placement —
   those three ids are all the monthly report needs.
3. When a new placement render site ships (display credit, town block,
   DOTD credit, quest credit, tour stop), its click links carry the
   matching `?p=` code from §2 from day one.

## 5. Phase 2 (specified, not built)

- **Tour-inclusion counts** — tours are built client-side today; there
  is no server-side tour log, so "your stop appeared in N built tours"
  cannot be reported yet. Needs a lightweight tour-build beacon
  (tour stop ids + timestamp, no user id) before it can join the report.
- **Admin report page** — `/admin/sponsors/report?month=YYYY-MM`
  rendering §3 for every active sponsor; the queries above are written
  to drop straight in. Until then the report is assembled by running
  them against the production DB.
- **Aurora homepage sponsor row** — index_merryquest.html renders no
  sponsor cards yet; when it gains one, its links take `?p=home` like
  the HauntMap row.
