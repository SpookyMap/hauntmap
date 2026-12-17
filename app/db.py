"""SQLite layer for HauntMap. Synchronous sqlite3 — fine for MVP traffic.

Schema note: votes are a plain counter; the one-vote-per-browser rule is
enforced with cookies in main.py (a soft limit, documented there).
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Editor's-pick pins (Dan, Oct 23): hand-picked "feature as Top 10"
# placements, guaranteed a slot in their state's Top 10 list (and the
# sitewide Top Haunts board) with an honest ⭐ Featured marker. The
# list is code-owned and enforced by init_db on every boot, so the
# flagged set is exactly these pins and survives deploys/restarts.
# Ranking data (views/votes) is never altered. No DMV pick: Dan ruled
# his Silver Spring (DMV) candidate stays held (2024 video).
#   5541 NC Wake Forest · 5542 SC Mauldin · 5551 CA Mission Viejo
#   5584 CA Santa Fe Springs · 5587 OR Happy Valley
#   5175 IL Oak Lawn · 4370 CO Denver
#   5653 NJ Park Ridge · 5654 NJ Fair Lawn · 5655 NJ Cherry Hill (Oct 24 Top 10 NJ batch)
#   5766 NJ Point Pleasant (Oct 25: Dan's showcase — the site's #1 pin
#   by interactions; also hand-picked below so it tops the homepage feed)
#   5572 NY Brooklyn (Oct 26: Dan's Top 10 NY pick — the Bay Ridge
#   holiday house, 635 79th St, from the @dj.darth.vader video; that
#   video was last-season footage of this already-posted display, so
#   the ⭐ lands on this existing pin and its embed stays untouched.
#   Featured only — this change does not touch the hand-picked list.)
#   5940 FL Orlando (Oct 26: Dan's send — @explore_orlando's TikTok
#   live room, a Featured Live pin mirroring Ghost Manor 171, the
#   site's original live-category pin; also hand-picked below.)
#   6006 CA San Jose (Oct 27: Dan's Top 10 CA pick — the Gory
#   Operation Theatre House, 1360 Tenaya Dr, restored today as 6006
#   after the Oct 26 purge deleted its original pin 4566; one of the
#   site's highest-interaction pins. Featured only — this change does
#   not touch the hand-picked list.)
#   116 NY Croton-on-Hudson (Oct 27: Dan's "Top 10" pick — the Great
#   Jack O'Lantern Blaze at Van Cortlandt Manor, 525 S Riverside Ave;
#   the pin already existed as an events pin, so no duplicate was
#   posted and @suzebauer's TikTok of the Blaze was attached to it.
#   Featured only — the hand-picked list is untouched.)
#   6084 NJ Fair Lawn (Oct 27: Dan's "Top 10" pick — Halloween House,
#   17-05 Ellis Ave, @lilroamingexplorers Part 14, posted today as
#   pin 6084. Featured only — the hand-picked list is untouched.)
#   4932 IL Orland Park (Oct 27: Dan's "All top 10" burst pick —
#   Gloomy Oaks Manor, 12351 Derby Lane; the pin already existed
#   with no video, so no duplicate was posted and the creator's own
#   TikTok (@gloomyoaksmanor) was attached to it below. Featured
#   only — the hand-picked list is untouched.)
#   6085 FL Kissimmee (Oct 27: Dan's "All top 10" burst pick —
#   Mortem Manor, 5770 W Irlo Bronson Memorial Hwy, posted today as
#   pin 6085 via @hiddenshorestravel's TikTok. Featured only — the
#   hand-picked list is untouched.)
#   6086 CA Sacramento (Oct 27: Dan's "All top 10" burst pick —
#   Phantom Manor, 875 Rancho Roble Way; the interactive Halloween
#   Scavenger Haunt home haunt from @ulyssesbaltazar's TikTok,
#   posted today as pin 6086. Featured only — the hand-picked
#   list is untouched.)
#   30 NJ Ridgewood (Oct 27: Dan's "All top 10" burst pick —
#   Ridgewood Halloween House, 294 West End Ave; the pin already
#   existed with no video, so no duplicate was posted and
#   @growingwithju's TikTok was attached to it below. Featured
#   only — the hand-picked list is untouched.)
#   6098 IL Chicago (Oct 27: Dan's "All top 10" burst pick —
#   Grimm's Carnevil, 11045 S St Louis Ave; the free Mount
#   Greenwood walk-through home haunt from @yourhappilylove's
#   TikTok, posted today as pin 6098. Featured only — the
#   hand-picked list is untouched.)
#   6096 NY Monroe (Oct 27: Dan's "Longest haunted house in the
#   world — top ten and top 100" pick — Pure Terror Scream Park,
#   1008 NY-17M; the Guinness-certified longest horror attraction
#   (6,344 ft route, certified 2015), posted today as pin 6096 via
#   @savannahvinsonn's TikTok. Featured only — the hand-picked
#   list is untouched.)
#   1641 PA Bethel Park (Oct 27: Dan's "All top 10" burst pick —
#   Hundred Acres Manor, 2133 100 Acres Drive; the pin already
#   existed in haunted_houses with no video, so no duplicate was
#   posted and @dreadalertmedia's TikTok review of the manor's
#   five attractions was attached to it below. Featured only —
#   the hand-picked list is untouched.)
#   6092 CA San Diego (Oct 27: Dan's "All top 10" burst pick —
#   Whaley House Museum, 2476 San Diego Ave; the year-round
#   haunted house museum in Old Town San Diego, billed as
#   America's most haunted house, posted today as pin 6092 in
#   haunted_houses via @fablittledish's TikTok. Featured only —
#   the hand-picked list is untouched.)
#   6100 NV Elko (Oct 27: Dan's "All top 10" burst pick —
#   Haunted Commercial Hotel, 345 4th St; the two-haunted-house
#   attraction (Check In + Night Shift) inside Elko's historic
#   Commercial Hotel from @commercial.fun's TikTok, posted
#   today as pin 6100. Featured only — the hand-picked list
#   is untouched.)
#   6099 CA Temecula (Oct 27: Dan's "All top 10" burst pick —
#   Anton Haunt, 42330 Wyandotte St; the long-running home haunt
#   (18th year in 2026) from @susanscottphotography's TikTok,
#   posted today as pin 6099. Featured only — the hand-picked
#   list is untouched.)
#   haunted house (since 2003, 2026 season Oct 3-31) from
#   @cazsavaa's TikTok, posted today as pin 6101. Featured only —
#   the hand-picked list is untouched.)
#   Dread Alert Media review pins (Oct 27: Dan named the haunt-review
#   account @dreadalertmedia a featured review partner — "all of
#   these should be featured" — so every pin carrying their reviews
#   is featured: 1239 PA West Mifflin (Portals of Fear, review
#   attached below), 5728 PA Kennywood Phantom Fall Fest (two videos
#   attached below), 5967 OH Cedar Point HalloWeekends (review
#   attached below), 6095 PA Monongahela (Triple B Farms Fall
#   Festival, posted today with their review as its media), 6097 PA
#   Monroeville (The Living Dead Museum, posted today with their
#   review as its media). Pin 1641 (Hundred Acres Manor) carries
#   two of their videos and was featured by the burst ship above.
#   Featured only — the hand-picked list is untouched.)
#   6093 TN Knoxville (Oct 27: the FIRST hotels pin — Hyatt Place
#   Knoxville/Downtown, 530 S Gay St, the historic 1919 Farragut
#   Hotel building, via @aboveallmediasc's TikTok. Dan created the
#   hotels Tour Fuel category for this held link. Featured alone on
#   the brand-new Tennessee Hotels board. Hotels are venues: no
#   Scare-O-Meter, no vote. The hand-picked list is untouched.)
#   6094 WA Spokane (Oct 27: hotels pin #2 — The Historic Davenport
#   Hotel, 10 S Post St, via @charliesretroreality's ghost-stories
#   stay video; the haunting (Ellen McNamara, 1920) is genuinely
#   documented and the hotel runs Davenport After Dark tours.
#   Featured alone on the brand-new Washington Hotels board. The
#   hand-picked list is untouched.)
#   6102 BC Abbotsford (Oct 27: CANADA OPENS — Maan Farms'
#   Halloween Fright Festival, 790 McKenzie Road; HauntMap's
#   first Canadian pin, posted with @maanfarms' own TikTok on
#   Dan's explicit freshness override + Canada order. Featured
#   so it leads the new British Columbia board. Featured only —
#   the hand-picked list is untouched.)
#   6105 UK Betws-y-Coed (Oct 27: Dan's "All top 10" burst pick —
#   @zipworld's own TikTok, posted today as pin 6105 in events.


#   6106 IL Buffalo Grove (Oct 27: Dan's OVERRIDE — Scare Worth
#   Manor, 1138 Lockwood Court W; the Worth family's clown home
#   haunt from @scareworthmanor's own TikTok. Posted today as pin
#   6106 under Dan's explicit freshness override (the video is
#   from Oct 2022 and no 2026 operation is verified — Dan ruled
#   to post it anyway). Featured only — the hand-picked list is
#   untouched.)
#   1996 KY Louisville (Oct 27: Dan's "All top 10" burst pick —
#   Halloween on Hillcrest, 301 Hillcrest Ave; the pin already
#   existed with no video, so no duplicate was posted and
#   @geras88jerry's TikTok was attached to it below. Featured
#   only — the hand-picked list is untouched.)
#   6104 + 6108 CA Chino (Oct 27: Dan's "All top 10" burst pick —
#   Dan captioned the link "Recanted House encino CA", a garbled
#   dictation of "haunted houses in Chino, CA": @explorewithcourt's
#   TikTok tours TWO free Chino home haunts, posted today as two
#   pins sharing the one video per the one-pin-per-house rule —
#   6104 Dread Town, 6542 Germantown Ct (Dr. Dready's manor yard
#   haunt, 8th year), and 6108 Rotten Realms, 12850 17th St
#   (mineshaft-to-farmhouse walk-through). Featured only — the
#   hand-picked list is untouched.)
#   6107 CA Idyllwild (Oct 27: Dan's "All top 10" burst pick —
#   hotels pin #3, Hicksville Pines, 23493 CA-243, via
#   @byvanessadaily's tour of its Haunted Mansion room in the
#   Blue Chalet. Featured alone on the brand-new California
#   Hotels board. Hotels are venues: no Scare-O-Meter, no vote.
#   The hand-picked list is untouched.)
#   5950 NY New York City (Oct 27: Dan's explicit call — the NYC
#   Village Halloween Parade, Sixth Avenue, Sat Oct 31 7pm, FREE;
#   the city's flagship Halloween event. It already carried its
#   2026 edition (posted Oct 26) but was unfeatured, so it missed
#   the New York Events Top 10 entirely. Dan tapped "Feature the
#   Village Parade on NY Events Top 10" — it joins this set for
#   the New York events board. Featured only — the hand-picked
#   list is untouched.)
FEATURED_ENTRY_IDS = (5541, 5542, 5551, 5584, 5587, 5175, 4370, 5653, 5654, 5655, 5766, 5572, 5940, 6006, 116, 6084, 4932, 6085, 6087, 6088, 6086, 6090, 6089, 6091, 30, 6098, 6096, 1641, 6092, 6100, 6099, 6101, 1239, 5728, 5967, 6095, 6097, 6093, 6094, 6102, 6103, 6105, 6106, 1996, 6104, 6108, 6107, 4268, 3983, 3992, 3997, 4004, 4193, 4677, 5966, 5970, 6109, 6110, 6111, 6112, 6113, 6114, 5950, 6226, 8537, 8826, 9137)
# Hand-picked pins (Dan, Oct 23): pins Dan personally sent in chat or
# curated for posting. These lead every feed view — hand-picked first
# (newest hand-picked first), then all other pins newest-first — per
# Dan's feed-order rule. The list is code-owned and enforced by
# init_db on every boot, so the flagged set is exactly these pins and
# survives deploys/restarts (same mechanism as the Top 10 editor's
# picks). To extend: append the new pin ids here and deploy — the
# posting flows record Dan's sends, this list is the durable marker.
# Provenance of the initial set (all Oct 23, 2026):
#   * posting-log entries carrying a dan_* source marker
#     (dan_feed_add / dan_top10_feed / dan_tour_feed / dan_creator_feed
#     / dan_toks): 5065, 5105, 5540, 5541, 5542, 5548, 5552-5563,
#     5595-5618
#   * pins posted from links Dan sent in chat on Oct 23 whose log
#     entries carry no source marker (Naperville / Whittier / Mission
#     Viejo / UES tour runs and the 35-link batch): 5543-5547, 5549,
#     5550, 5551, 5564-5570, 5571-5593
#   * already-live pins whose displays Dan sent links for on Oct 23
#     (incl. his Top 10 Illinois / Colorado picks and tour stops that
#     were already posted): 805, 930, 936, 4370, 4372-4377, 4384,
#     4395, 4465, 4546, 4548, 4550, 4557-4562, 4594, 4595, 4681,
#     4925, 5175, 5308
# Dan's sends from Oct 15-22 predate source marking in the posting log
# and are NOT in this set — the log cannot identify them reliably.
# Oct 25 addition: 5766 (Point Pleasant NJ) — Dan's explicit showcase
# pick ("give the top pin some love"): the site's #1 pin by
# interactions. As the newest hand-picked pin it leads the homepage
# feed as the first card for every visitor.
# Oct 26 addition: 5940 (Orlando FL) — @explore_orlando's TikTok live
# room, sent by Dan personally ("add this to the live button and
# feature it"), so it joins this Dan-sent set as the newest entry.
# Oct 27 addition: 6005 (Pittsburgh PA) — Jonas Brothers — Live,
# @nycthrasher's live room, posted Oct 26 on Dan's hold-until-live
# instruction. Dan (Oct 27): "Move Jonas Brothers to #1 on the Live
# board." As the newest hand-picked pin it leads the live category;
# 5940 keeps its flag and follows at #2 — nothing else moves.
HANDPICKED_ENTRY_IDS = (
    805, 930, 936, 4370, 4372, 4373, 4374, 4375, 4376, 4377, 4384,
    4395, 4465, 4546, 4548, 4550, 4557, 4558, 4559, 4560, 4561, 4562,
    4594, 4595, 4681, 4925, 5065, 5105, 5175, 5308, 5540, 5541, 5542,
    5543, 5544, 5545, 5546, 5547, 5548, 5549, 5550, 5551, 5552, 5553,
    5554, 5555, 5556, 5557, 5558, 5559, 5560, 5561, 5562, 5563, 5564,
    5565, 5566, 5567, 5568, 5569, 5570, 5571, 5572, 5573, 5574, 5575,
    5576, 5577, 5578, 5579, 5580, 5581, 5582, 5583, 5584, 5585, 5586,
    5587, 5588, 5589, 5590, 5591, 5592, 5593, 5595, 5596, 5597, 5598,
    5599, 5600, 5601, 5602, 5603, 5604, 5605, 5606, 5607, 5608, 5609,
    5610, 5611, 5612, 5613, 5614, 5615, 5616, 5617, 5618, 5766, 5940,
    6005,
    # Oct 31 (Halloween night) additions: 8537 — Rock Cauldron
    # Cabaret LIVE (Salem), Dan-sent ("post live, feature on the
    # homepage"); as the newest live hand-picked pin it leads the
    # Live board tonight, 6005 follows at #2. 8685 — NYC Village
    # Halloween Parade event, Dan-sent ("feature event on the
    # homepage"); newest hand-picked overall, leads the feed.
    8537, 8685,
    # Oct 31, later: 8826 — DinomiteTwins LIVE from NYC (Ali & Lexi,
    # IRL streamers), Dan-sent ("top live feature, and feature on
    # homepage"); newest live hand-picked, leads the Live board,
    # 8537 follows at #2.
    8826,
    # Oct 31: 9137 — Witch City Today LIVE (Winston-Salem
    # NC; Dan corrected "Salem NC"). Its hand-picked flag was
    # lost in a later tuple edit — restored 2026-10-31 21:5x.
    9137,
    # Oct 31, late: 9469 — Get It CornDog LIVE, Broadway
    # Nashville; Dan made him the homepage Haunt Culture
    # feature, so he leads the Live board too.
    9469,
    # Nov 3 evening additions: 9489 — Gray Pizza LIVE haunted
    # tours (WV / Ohio), and 9490 — Haunted Live Scream
    # (@travelbyashleyz), both Dan-sent with the Pop Haunt
    # Culture feature batch. 9490 is the newest hand-picked
    # pin and leads the Live board; 9489 follows at #2.
    9489, 9490,
    # Nov 4 additions: 9493 — The McDonald's Drive-Thru
    # Trunk-or-Treat (@chelseawheeler119), and 9492 — A Fall
    # Day at Carm's Farms (@carolyn.polanco), Dan's two Pop
    # Haunt Culture top picks, also featured on the Live
    # board per his order. 9493 is the newest hand-picked
    # pin and leads the Live board; 9492 follows at #2.
    9493, 9492,
    # Dec 3, 2026: 9859 — Macy's Herald Square Christmas
    # Dance Party (@newyorkersofficial), Dan-sent ("feature
    # this on the family fun section on homepage"): the flag
    # is what seats it at the head of the December Family Fun
    # rail, whose build now sorts hand-picked first like every
    # other feed (see _family_fun_home in main.py). 9859 is
    # the PRODUCTION id from the Dec 3 post (the staging rig's
    # 9857 is Oscar Wilde in production — never hand-pick it).
    9859,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    display_name TEXT,
    text TEXT NOT NULL,
    hidden INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    location TEXT,                        -- town, county, or 'everywhere'
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    town TEXT NOT NULL,
    display_name TEXT,
    media_path TEXT NOT NULL,   -- path relative to the uploads dir, e.g. "abc123.jpg"
    thumb_path TEXT,            -- relative path of photo thumbnail, NULL for video
    media_type TEXT NOT NULL,   -- 'photo' | 'video'
    lat REAL,                   -- optional map pin
    lng REAL,
    votes INTEGER NOT NULL DEFAULT 0,
    flagged INTEGER NOT NULL DEFAULT 0,   -- 1 when a visitor reported it
    hidden INTEGER NOT NULL DEFAULT 0,    -- 1 hides it from public pages (admin action)
    is_sample INTEGER NOT NULL DEFAULT 0, -- 1 for seeded demo entries
    is_featured INTEGER NOT NULL DEFAULT 0, -- 1 for editor's-pick pins (Dan's hand-picked Top 10 placements)
    is_handpicked INTEGER NOT NULL DEFAULT 0, -- 1 for Dan's hand-picked pins (feed boost, see HANDPICKED_ENTRY_IDS)    -- Future "food & drink" section (post-Halloween). V1 UI stays Halloween-only;
    -- these columns let the food section ship without a schema rebuild.
    category TEXT NOT NULL DEFAULT 'halloween', -- 'halloween' | 'food'
    food_subcategory TEXT,                -- e.g. 'coffee', 'pizza', 'croissant'
    tiktok_url TEXT,                      -- optional TikTok video link
    created_at TEXT NOT NULL,             -- UTC ISO timestamp
    scare_level TEXT,                     -- 'family' | 'spooky' | 'terrifying'
    tags TEXT,                            -- comma-separated: animatronics,inflatables,handmade,walkthrough,projector,lights,music,street-wide,multi-house
    ev_type TEXT,                         -- events facet: event type (see EVENT_TYPES in main.py)
    ev_genre TEXT,                        -- events facet: music genre (see EVENT_GENRES in main.py)
    ev_venue TEXT,                        -- events facet: venue style (see EVENT_VENUES in main.py)
    virtual INTEGER NOT NULL DEFAULT 0,   -- 1 = online/virtual LIVE room (Dan, Oct 27): no street address, no coords, town stored as "Online / Virtual"; live category only
    county_fips TEXT,                     -- US county FIPS (5 chars) resolved from lat/lng by the quest county engine (Nov 24, 2026); NULL until tagged
    county_name TEXT,                     -- display name, e.g. 'Monmouth County'
    lit_status TEXT NOT NULL DEFAULT 'unconfirmed', -- 'lit' | 'unconfirmed' (Dan, Nov 20, 2026): only lit christmas displays are capturable or appear in tours
    lit_source TEXT,                      -- who confirmed it: 'curation' | 'visitor' | 'owner'
    lit_at TEXT,                          -- when it was confirmed lit (UTC ISO)
    lit_dark INTEGER NOT NULL DEFAULT 0,   -- 'not lit' reports against a lit pin; 2 demote it back to unconfirmed for review
    report_count INTEGER NOT NULL DEFAULT 0, -- distinct listing reports; 2 auto-hide the pin pending admin review (app-store UGC posture, Dan, Nov 20, 2026)
    loc_source TEXT NOT NULL DEFAULT 'verified' -- 'verified' = address confirmed by us/owner; 'inferred' = location guessed from a post's captions/tags: public map shows an approximate point and the listing hides the exact address until the owner claims it (Dan, Nov 20, 2026)
);
CREATE INDEX IF NOT EXISTS idx_entries_town ON entries(town);
CREATE INDEX IF NOT EXISTS idx_entries_votes ON entries(votes DESC);
CREATE TABLE IF NOT EXISTS entry_videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    video_id TEXT NOT NULL,          -- TikTok video id (the dedupe key)
    url TEXT NOT NULL,               -- canonical TikTok /video/ URL
    creator TEXT,                    -- @handle parsed from the URL
    cover_path TEXT,                 -- optional per-video cover frame (site path, e.g. /static/img/tt_<id>.jpg); NULL = fall back to the pin's own thumbnail
    embed_dead INTEGER NOT NULL DEFAULT 0, -- 1 = TikTok refuses to embed this video (ad post / embed-disabled / gone): pages render a link card, never a dead player (Nov 26, 2026)
    position INTEGER NOT NULL DEFAULT 0, -- 0 = primary; position 0 always mirrors entries.tiktok_url
    created_at TEXT NOT NULL,
    UNIQUE(entry_id, video_id)
);
CREATE INDEX IF NOT EXISTS idx_entry_videos_entry ON entry_videos(entry_id, position);
-- Display of the Day (Dan, Nov 26, 2026): one admin-set pick per
-- calendar day (US Eastern, the _quest_today date). A row for today
-- features that pin on both homepages; no row (or a pick whose pin
-- lost its thumbnail) falls back to a deterministic daily rotation
-- in app/main.py (_display_of_day). Set a pick with one SQL line:
--   INSERT OR REPLACE INTO display_of_day (day, entry_id, set_at)
--   VALUES ('2026-11-27', 9711, '2026-11-26T20:00:00Z');
CREATE TABLE IF NOT EXISTS display_of_day (
    day TEXT PRIMARY KEY,          -- 'YYYY-MM-DD', US Eastern
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    set_at TEXT NOT NULL           -- UTC ISO timestamp of the pick
);
CREATE TABLE IF NOT EXISTS page_views (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL,                   -- URL path visited, e.g. "/" or "/d/5"
    viewed_at TEXT NOT NULL,              -- UTC ISO timestamp
    referrer TEXT,                        -- Referer header (admin traffic stats)
    device TEXT,                          -- coarse UA bucket: iOS/Android/Windows/Mac/Linux/Other
    sid TEXT,                             -- anonymous hm_sid session cookie id
    country TEXT,                         -- Cloudflare cf-ipcountry (Oct 26 geo stats); NULL on older rows
    region TEXT,                          -- cf-ipregion: US state code when resolvable, else CF's region name; from Oct 27 also filled by the writer's IP lookup when the header is absent
    city TEXT,                            -- cf-ipcity (needs CF's visitor-location transform); NULL when absent
    user_agent TEXT,                      -- raw User-Agent header, <=512 chars (Oct 27 UA logging); NULL on older rows
    ip_addr TEXT,                         -- visitor IP as delivered by Cloudflare (cf-connecting-ip); tracker-table only, never displayed (Oct 27); NULL on older rows
    geo_src TEXT,                         -- where region came from: 'cf' (Cloudflare header) | 'ip' (bundled GeoLite2 lookup); NULL when no region
    host TEXT,                            -- serving domain, www-normalized (Nov 19, 2026): gethauntmap.com | gomerryquest.com | merryquest.app; NULL on older rows
    is_machine INTEGER,                   -- write-time machine-UA stamp (Nov 25, 2026): 1 when the UA matches the machine screen (_UA_FAMILY_RULES), else 0; NULL until the startup backfill reaches the row
    day TEXT                              -- write-time date stamp (Nov 25, 2026): date(viewed_at), 'YYYY-MM-DD'; NULL until the startup backfill reaches the row
);
CREATE INDEX IF NOT EXISTS idx_page_views_date ON page_views(viewed_at);
CREATE TABLE IF NOT EXISTS sponsors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT NOT NULL,
    logo_path TEXT,                  -- path relative to uploads dir, e.g. "sponsors/abc123.jpg"
    website_url TEXT NOT NULL,
    tier TEXT NOT NULL DEFAULT 'featured', -- 'featured' | 'premium' | 'title'
    banner_text TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    clicks INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sponsors_active ON sponsors(is_active);
CREATE TABLE IF NOT EXISTS sms_subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL UNIQUE,           -- E.164, e.g. +19735551234
    zip TEXT,                             -- 5-digit ZIP (radius matching)
    town TEXT,                            -- subscriber's town (town-only matching)
    state TEXT,                           -- 2-letter state for the town
    radius_miles INTEGER NOT NULL DEFAULT 15,  -- 0 = my town only
    interests TEXT NOT NULL DEFAULT 'both',    -- 'haunts' | 'events' | 'both'
    consent_at TEXT NOT NULL,             -- UTC ISO timestamp of web opt-in
    status TEXT NOT NULL DEFAULT 'captured',   -- captured | confirmed | opted_out
    confirm_code TEXT,                    -- 6-digit code while status=captured
    confirm_expires TEXT,                 -- UTC ISO expiry for the code
    source TEXT,                          -- page the signup came from
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shared_tours (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,            -- URL-safe token, /t/{slug}
    title TEXT NOT NULL,                  -- e.g. "My Fright Night — Seekonk, MA"
    pin_ids TEXT NOT NULL,                -- JSON array of entry ids, array order = tour order
    created_at TEXT NOT NULL,             -- UTC ISO timestamp
    views INTEGER NOT NULL DEFAULT 0      -- GET /t/{slug} loads (verification UA excluded)
);
CREATE TABLE IF NOT EXISTS engagement_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,             -- UTC ISO timestamp
    event TEXT NOT NULL,                   -- video_play | tour_add | next_bar_click | rail_click | vote | unvote | scare | tip | engaged
    entry_id INTEGER,                      -- pin the interaction is attributed to, NULL when not pin-bound
    town TEXT,                             -- pin's town label, derived server-side from entry_id
    path TEXT,                             -- 'engaged' rows only: page path the time was spent on
    seconds INTEGER,                       -- 'engaged' rows only: incremental engaged seconds (clamped server-side)
    sid TEXT,                              -- 'engaged' rows only: visitor's hm_sid cookie (same id page_views stores)
    pvid TEXT,                             -- 'engaged' rows only: random per-page-load id minted by the beacon, so the deltas of ONE page view can be SUM-med into that view's dwell (per-page time-on-page stats, Oct 25); NULL on rows from before it existed
    source TEXT                            -- 'rail_click' rows only (Rail Boost, Oct 25): which rail the click came from (footage | town | near | near-here | like-this | explore); NULL on older rows and all other events
);
CREATE INDEX IF NOT EXISTS idx_engagement_created_event ON engagement_events(created_at, event);
CREATE INDEX IF NOT EXISTS idx_engagement_entry ON engagement_events(entry_id);
CREATE INDEX IF NOT EXISTS idx_sms_subscribers_status ON sms_subscribers(status);
CREATE TABLE IF NOT EXISTS sms_sends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscriber_id INTEGER NOT NULL REFERENCES sms_subscribers(id),
    kind TEXT NOT NULL,                   -- 'confirm' | 'digest'
    body TEXT NOT NULL,
    pin_ids TEXT,                         -- comma-separated entry ids in a digest
    twilio_sid TEXT,
    status TEXT NOT NULL DEFAULT 'queued', -- queued | sent | failed | dry_run
    created_at TEXT NOT NULL
);
-- ------------------------------------------------ HauntMap Social (Phase 1)
-- Member accounts + profiles (plan: hauntmap-social-plan-2026-10-24.md).
-- Sessions are DATABASE-backed (the admin's in-memory set wipes on every
-- deploy; member sessions must not). Only the token HASH is stored.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,           -- stored lowercase
    password_hash TEXT NOT NULL,          -- pbkdf2_hmac hex
    password_salt TEXT NOT NULL,          -- per-user salt hex
    handle TEXT NOT NULL UNIQUE,          -- lowercase, 3-20 chars [a-z0-9_]
    dob TEXT,                             -- ISO date, age gate at signup
    is_admin INTEGER NOT NULL DEFAULT 0,
    is_official INTEGER NOT NULL DEFAULT 0, -- 1 = official host (Frank)
    status TEXT NOT NULL DEFAULT 'active', -- active | suspended
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_handle ON users(handle);
CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    display_name TEXT,
    bio TEXT,
    town TEXT,                            -- hometown
    current_city TEXT,                    -- where they live now (edit-page only)
    avatar_choice TEXT,                   -- preset key, NULL = initial tile
    avatar_path TEXT,                     -- uploaded profile picture (rel path under uploads/); beats avatar_choice
    banner_choice TEXT,                   -- preset key, NULL = default banner
    theme TEXT,                           -- HauntSocial preset theme key
    music_embed_url TEXT,                 -- member-supplied Spotify/SC/YT URL
    website_url TEXT,
    -- "Get to know me" bundle (Dan, Oct 25): all optional, edit-page
    -- only, rendered on the profile only when set. Picks store keys
    -- validated against the GTK_* dicts in app/main.py.
    fav_joke TEXT,                        -- favorite Halloween joke (140)
    costume_pick TEXT,                    -- yes | no | undecided
    costume_as TEXT,                      -- dressing up as… (80)
    best_memory TEXT,                     -- best Halloween memory (500)
    scare_tolerance TEXT,                 -- a SCARE_LEVELS key
    haunter_kind TEXT,                    -- decorator | scare_actor | …
    candy_fav TEXT,                       -- favorite candy (60)
    candy_trade TEXT,                     -- candy they'd trade away (60)
    first_horror TEXT,                    -- first horror movie seen (120)
    monster_ego TEXT,                      -- vampire | ghost | werewolf | …
    haunt_name TEXT,                      -- my haunt this year: name (80)
    haunt_theme TEXT,                     -- my haunt this year: theme (80)
    season_start TEXT,                    -- sep1 | oct1 | yearround
    fav_song TEXT,                        -- favorite Halloween song (120)
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,          -- sha256 of the cookie token
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS follows (
    follower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    followee_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    UNIQUE (follower_id, followee_id)
);
CREATE TABLE IF NOT EXISTS wall_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    author_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    sticker TEXT,                         -- HauntSocial treat sticker (emoji)
    hidden INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_wall_profile ON wall_comments(profile_user_id, created_at);
-- HauntSocial Phase A: "My Top 8" — THINGS, never people (research
-- guardrail): each slot is a HauntMap pin or a favorite horror film.
CREATE TABLE IF NOT EXISTS profile_top8 (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot INTEGER NOT NULL,                -- 1..8, display order
    kind TEXT NOT NULL,                   -- 'haunt' | 'film'
    entry_id INTEGER REFERENCES entries(id) ON DELETE CASCADE,
    film_title TEXT,
    PRIMARY KEY (user_id, slot)
);
-- HauntSocial photo uploads (Dan, Oct 25): a member's own photos on
-- their profile page. Files live under uploads/photos/ + uploads/thumbs/;
-- the uploaded profile picture itself is profiles.avatar_path.
CREATE TABLE IF NOT EXISTS profile_photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    path TEXT NOT NULL,                   -- rel path under uploads/ (photos/…)
    thumb_path TEXT,                      -- rel thumb path under uploads/ (thumbs/…)
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_profile_photos_user ON profile_photos(user_id, id);
-- HauntSocial passport stamps (#11, Dan, Oct 25): the per-user mirror
-- of the device-local hm_seen set (templates/base.html). Rows are
-- written ONLY by the authenticated union merge in
-- POST /api/passport/sync; anonymous passport progress never leaves
-- the visitor's device and never reaches this table. One row per
-- (member, pin): re-syncing is a no-op, and a second device ADDS to
-- the same collection instead of overwriting the first one's.
CREATE TABLE IF NOT EXISTS passport_stamps (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    stamped_at TEXT NOT NULL,
    PRIMARY KEY (user_id, entry_id)
);
CREATE INDEX IF NOT EXISTS idx_passport_stamps_user ON passport_stamps(user_id, stamped_at);
-- GHOST MAZE member leaderboard (Dan, Oct 25): one row per member —
-- their best GHOST MAZE score, kept by the authenticated submit in
-- POST /api/games/ghost-maze/score (best-only upsert, server-side
-- plausibility cap). Anonymous players keep a device-local best and
-- never reach this table.
CREATE TABLE IF NOT EXISTS game_scores (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    best_score INTEGER NOT NULL DEFAULT 0,
    achieved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_user_id INTEGER REFERENCES users(id),
    target_type TEXT NOT NULL,            -- profile | comment | pin
    target_id INTEGER NOT NULL,
    reason TEXT,
    status TEXT NOT NULL DEFAULT 'open',  -- open | reviewed | actioned
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS blocks (
    blocker_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    UNIQUE (blocker_id, blocked_id)
);
CREATE TABLE IF NOT EXISTS password_reset_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued', -- queued | sent | done
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS social_meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
-- Haunt Chat (Dan, Oct 27): the single members-only chat room at /chat.
-- One row per message; deleted is a soft delete so a moderator removal
-- can propagate to already-open rooms through the since-id poll (the
-- poll reports recently deleted ids alongside new messages). Frank's
-- pinned welcome is rendered from code, never a row here.
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'text',  -- text | sticker | poll | checkin | system
    channel TEXT NOT NULL DEFAULT 'general',  -- general|sightings|tips|events (Social refactor Dec 16, 2026)
    pin_id INTEGER,                     -- entries.id for kind='checkin' cards
    reply_to INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL,
    deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    deleted_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_chat_messages_id ON chat_messages(id);
-- Haunt Chat real-time upgrade (Dan, Oct 27): treat reactions, the
-- moderation audit log + shadow-mutes, and member-vs-member word games.
-- Reactions: one row per (message, member, sticker) — re-tapping the
-- same sticker deletes the row (toggle), enforced by the primary key.
CREATE TABLE IF NOT EXISTS chat_reactions (
    message_id INTEGER NOT NULL REFERENCES chat_messages(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sticker TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (message_id, user_id, sticker)
);
CREATE INDEX IF NOT EXISTS idx_chat_reactions_msg ON chat_reactions(message_id);
-- Moderation audit log: every delete / shadow-mute / unmute / report /
-- word-filter catch lands here so admins can see who did what, when.
CREATE TABLE IF NOT EXISTS chat_mod_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    target_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    message_id INTEGER,
    detail TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chat_mod_log_id ON chat_mod_log(id);
-- Shadow-mute: a muted member's messages are stored but delivered only
-- to themselves (and admins) — no public scene, per the research brief.
CREATE TABLE IF NOT EXISTS chat_mutes (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    muted_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
-- Word games: one row per challenge/game. state is the game's JSON
-- state (kind-specific); status walks pending -> active -> finished,
-- with declined / expired as terminal side-exits from pending.
CREATE TABLE IF NOT EXISTS chat_games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    challenger_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    opponent_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending',
    state TEXT NOT NULL DEFAULT '{}',
    winner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_chat_games_status ON chat_games(status, id);
-- Haunt Chat Wave 0 quick wins (Dan, Oct 27 — benchmark brief §4):
-- @mentions, room polls. (Reply/quote rides chat_messages.reply_to;
-- pin-a-message rides social_meta; sticker sends ride kind='sticker'.)
-- Mentions persist so a member who was offline still finds them in
-- the mentions panel; seen flips when they open it.
CREATE TABLE IF NOT EXISTS chat_mentions (
    message_id INTEGER NOT NULL REFERENCES chat_messages(id) ON DELETE CASCADE,
    mentioned_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    seen INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    PRIMARY KEY (message_id, mentioned_user_id)
);
CREATE INDEX IF NOT EXISTS idx_chat_mentions_user
    ON chat_mentions(mentioned_user_id, seen, message_id);
-- Room polls: one row per poll; the poll also lives in the room as a
-- chat_messages row of kind='poll' (message_id) so ordering, catch-up
-- and the teaser treat it like any message. Options are a JSON list.
CREATE TABLE IF NOT EXISTS chat_polls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER REFERENCES chat_messages(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    options TEXT NOT NULL,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    pinned INTEGER NOT NULL DEFAULT 0,  -- 1 = the ONE pinned quick poll (Social refactor)
    brand TEXT NOT NULL DEFAULT 'haunt',
    closed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    closed_at TEXT
);
CREATE TABLE IF NOT EXISTS chat_poll_votes (
    poll_id INTEGER NOT NULL REFERENCES chat_polls(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    option_idx INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (poll_id, user_id)
);
-- Social refactor (Dec 16, 2026): counter badges on the shared users
-- identity. badge_key is brand-neutral; LABELS come from
-- app/social_config.py per brand. Plus is NOT a badge (display marker only).
CREATE TABLE IF NOT EXISTS user_badges (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    badge_key TEXT NOT NULL,  -- first_checkin | road_warrior | spotter | day_one
    awarded_at TEXT NOT NULL,
    PRIMARY KEY (user_id, badge_key)
);
-- Per-member, per-game win/loss tally rendered on HauntSocial profiles.
CREATE TABLE IF NOT EXISTS chat_game_tallies (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    wins INTEGER NOT NULL DEFAULT 0,
    losses INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, kind)
);
-- Haunt Chat Wave 1 (Dan, Oct 27 — benchmark brief §4 headline #1):
-- Web Push + PWA. One row per browser/device subscription a member
-- has granted (endpoint is the push service's unique URL); a member
-- can have several devices. Dead endpoints (404/410 from the push
-- service) are pruned at send time.
CREATE TABLE IF NOT EXISTS push_subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint TEXT NOT NULL UNIQUE,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    user_agent TEXT,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_push_subs_user
    ON push_subscriptions(user_id);
-- Per-member notification preferences. The master switch defaults
-- OFF (opt-in only, brief §4); the per-type switches default ON so
-- that turning the master on once enables the full set, and a member
-- can then mute individual types. No row = all defaults.
CREATE TABLE IF NOT EXISTS push_settings (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    enabled INTEGER NOT NULL DEFAULT 0,
    mentions INTEGER NOT NULL DEFAULT 1,
    challenges INTEGER NOT NULL DEFAULT 1,
    frank INTEGER NOT NULL DEFAULT 1,
    replies INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);
-- ------------------------------------------------ MerryQuest game (v1 shell)
-- Quest layer (spec: merryquest-gamification-spec, cast lock Nov 6,
-- 2026). Additive only. The whole layer is gated server-side by env
-- flags in app/main.py (QUEST_ENABLED / QUEST_SPAWNS_ENABLED /
-- QUEST_SPONSOR_LAYER_ENABLED, all default OFF), so these tables sit
-- unused until the Dec 1 unlock flips the flags.
CREATE TABLE IF NOT EXISTS quest_characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,          -- stable key, e.g. 'santa-claus'
    name TEXT NOT NULL,                 -- display name
    tier TEXT NOT NULL,                 -- legendary | epic | rare | common | original
    set_name TEXT,                      -- 'santas_team' | 'dickens' | NULL
    source TEXT,                        -- public-domain / folklore provenance
    collectible INTEGER NOT NULL DEFAULT 1, -- 0 = NPC guide (Noelle)
    spawnable INTEGER NOT NULL DEFAULT 1,   -- 0 = not in the normal spawn pool:
                                            -- Legendaries are golden-night only;
                                            -- Krampus + Ded Moroz join mid-season;
                                            -- Pip is the tutorial capture
    sort INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS quest_checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    character_id INTEGER REFERENCES quest_characters(id),
    lat REAL NOT NULL,                  -- client-submitted coordinates
    lng REAL NOT NULL,
    distance_ft REAL NOT NULL,          -- server-computed distance to the pin
    county_fips TEXT,                   -- county the PIN sits in, denormalized at check-in (county quest engine, Nov 24, 2026)
    points INTEGER NOT NULL DEFAULT 0,  -- Quest Points actually awarded for this capture, post nightly soft cap (Nov 24, 2026)
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quest_county_badges (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    county_fips TEXT NOT NULL,
    county_name TEXT,
    awarded_at TEXT NOT NULL,
    PRIMARY KEY (user_id, county_fips)
);
CREATE INDEX IF NOT EXISTS idx_quest_checkins_user
    ON quest_checkins(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_quest_checkins_entry
    ON quest_checkins(entry_id);
CREATE TABLE IF NOT EXISTS quest_sack (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    character_id INTEGER NOT NULL REFERENCES quest_characters(id),
    count INTEGER NOT NULL DEFAULT 1,   -- duplicates kept: they feed the
                                        -- ornament upgrade chains later
    first_at TEXT NOT NULL,
    last_at TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id)
);
"""

# The locked launch cast (spec cast lock, Nov 6, 2026): 31 collectible
# characters — 3 Legendary + 7 Epic + 13 Rare + 8 Common — plus the 2
# MerryQuest originals (Pip, Noelle) = 33 named figures. Public-domain
# and folklore figures plus originals ONLY (IP guardrails: no Grinch,
# no Rudolph, no Frosty, no Disney/Warner/Rankin-Bass/Peanuts).
# Tuple: (slug, name, tier, set_name, source, collectible, spawnable).
QUEST_CAST = [
    # Legendary — golden-spawn nights only, never in the normal pool.
    ("santa-claus", "Santa Claus", "legendary", None,
     "Folklore", 1, 0),
    ("krampus", "Krampus", "legendary", None,
     "Alpine folklore", 1, 0),
    ("ded-moroz", "Ded Moroz", "legendary", None,
     "Slavic folklore", 1, 0),
    # Epic — the Dickens bench (A Christmas Carol, 1843).
    ("ebenezer-scrooge", "Ebenezer Scrooge", "epic", "dickens",
     "Dickens, A Christmas Carol (1843)", 1, 1),
    ("jacob-marley", "Jacob Marley", "epic", "dickens",
     "Dickens, A Christmas Carol (1843)", 1, 1),
    ("ghost-of-christmas-past", "Ghost of Christmas Past", "epic",
     "dickens", "Dickens, A Christmas Carol (1843)", 1, 1),
    ("ghost-of-christmas-present", "Ghost of Christmas Present", "epic",
     "dickens", "Dickens, A Christmas Carol (1843)", 1, 1),
    ("ghost-of-christmas-yet-to-come", "Ghost of Christmas Yet to Come",
     "epic", "dickens", "Dickens, A Christmas Carol (1843)", 1, 1),
    # Epic — the Nutcracker bench (Hoffmann, 1816).
    ("sugar-plum-fairy", "Sugar Plum Fairy", "epic", None,
     "Hoffmann, The Nutcracker and the Mouse King (1816)", 1, 1),
    ("mouse-king", "Mouse King", "epic", None,
     "Hoffmann, The Nutcracker and the Mouse King (1816)", 1, 1),
    # Rare — Santa's Team: the eight reindeer of Moore's 1823 poem.
    ("dasher", "Dasher", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("dancer", "Dancer", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("prancer", "Prancer", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("vixen", "Vixen", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("comet", "Comet", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("cupid", "Cupid", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("donner", "Donner", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    ("blitzen", "Blitzen", "rare", "santas_team",
     "Moore, A Visit from St. Nicholas (1823)", 1, 1),
    # Rare — affinity rares.
    ("mrs-claus", "Mrs. Claus", "rare", None,
     "American folklore (Bates, Goody Santa Claus, 1889)", 1, 1),
    ("la-befana", "La Befana", "rare", None,
     "Italian folklore", 1, 1),
    ("jack-frost", "Jack Frost", "rare", None,
     "English folklore", 1, 1),
    ("nutcracker-prince", "Nutcracker Prince", "rare", None,
     "Hoffmann, The Nutcracker and the Mouse King (1816)", 1, 1),
    ("belsnickel", "Belsnickel", "rare", None,
     "German & Pennsylvania Dutch folklore", 1, 1),
    # Common — the Sack-fillers.
    ("tiny-tim", "Tiny Tim", "common", None,
     "Dickens, A Christmas Carol (1843)", 1, 1),
    ("toy-soldier", "Toy Soldier", "common", None,
     "Folk / Nutcracker tradition", 1, 1),
    ("christmas-caroler", "Christmas Caroler", "common", None,
     "Folk tradition", 1, 1),
    ("elf-helper", "Elf Helper", "common", None,
     "Folklore", 1, 1),
    ("gingerbread-scout", "Gingerbread Scout", "common", None,
     "MerryQuest Original", 1, 1),
    ("snow-sprite", "Snow Sprite", "common", None,
     "MerryQuest Original", 1, 1),
    ("candy-cane-sprite", "Candy Cane Sprite", "common", None,
     "MerryQuest Original", 1, 1),
    ("pinecone-imp", "Pinecone Imp", "common", None,
     "MerryQuest Original", 1, 1),
    # Originals — mascot + guide (not standard collectibles).
    ("pip", "Pip the Star Pin", "original", None,
     "MerryQuest Original — mascot; every player's tutorial first capture",
     1, 0),
    ("noelle", "Noelle the Navigator", "original", None,
     "MerryQuest Original — quest guide (NPC)", 0, 0),
]


def seed_quest_cast(conn: sqlite3.Connection) -> None:
    """Idempotent cast seed: INSERT OR IGNORE by slug, so re-boots and
    future cast edits in code never duplicate or clobber rows."""
    for i, (slug, name, tier, set_name, source, collectible,
            spawnable) in enumerate(QUEST_CAST):
        conn.execute(
            "INSERT OR IGNORE INTO quest_characters "
            "(slug, name, tier, set_name, source, collectible, spawnable,"
            " sort) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (slug, name, tier, set_name, source, collectible, spawnable,
             i),
        )


def get_conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    # WAL + busy timeout (blip hardening, Oct 25): in WAL mode readers
    # never block the single writer and the writer never blocks readers;
    # a write that still finds the database contended waits up to 5s for
    # the lock instead of failing with "database is locked" — the failure
    # mode behind the Oct 24 stall/restart cycle. WAL is persistent on
    # the database file once set, so the per-connection pragma is a
    # no-op reaffirm after the first connection.
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


# ------------------------------------------------------- entry videos
# Multi-video pins (Dan, Oct 27): every video of a place lives on that
# place's ONE pin. entry_videos is the full ordered list; position 0 is
# the primary and always mirrors entries.tiktok_url, which stays the
# field boards / cards / search read (zero behaviour change for the
# one-video pins that make up nearly the whole site).

def tiktok_video_id(url: str | None) -> str | None:
    """The numeric video id in a TikTok /video/ URL, else None."""
    if not url or "/video/" not in url:
        return None
    vid = url.split("/video/", 1)[1].split("?")[0].split("/")[0].strip()
    return vid or None


def tiktok_creator(url: str | None) -> str | None:
    """The @handle in a TikTok URL, else None."""
    if not url or "/@" not in url:
        return None
    handle = url.split("/@", 1)[1].split("/")[0].split("?")[0].strip()
    return handle or None


def get_entry_videos(conn: sqlite3.Connection, entry_id: int) -> list[dict]:
    """An entry's videos, primary first (position order)."""
    rows = conn.execute(
        "SELECT * FROM entry_videos WHERE entry_id = ? ORDER BY position, id",
        (entry_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def _renumber_entry_videos(conn: sqlite3.Connection, entry_id: int) -> None:
    rows = conn.execute(
        "SELECT id FROM entry_videos WHERE entry_id = ? ORDER BY position, id",
        (entry_id,),
    ).fetchall()
    for pos, r in enumerate(rows):
        conn.execute(
            "UPDATE entry_videos SET position = ? WHERE id = ?", (pos, r["id"])
        )


def _insert_entry_video(conn: sqlite3.Connection, entry_id: int, url: str,
                        position: int, cover_path: str | None = None) -> None:
    conn.execute(
        "INSERT INTO entry_videos "
        "(entry_id, video_id, url, creator, cover_path, position, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (entry_id, tiktok_video_id(url), url, tiktok_creator(url), cover_path,
         position, datetime.now(timezone.utc).isoformat()),
    )


def add_entry_video(conn: sqlite3.Connection, entry_id: int, url: str,
                    cover_path: str | None = None) -> bool:
    """Append a TikTok video to an entry's list. Dedupe by video id —
    re-adding a video the pin already carries is a no-op (False).

    First video of an entry whose entries.tiktok_url is empty also
    fills that primary mirror (fill-if-empty, the pin-116 rule: an
    existing primary is never overwritten). If the entry has a primary
    but no list yet, the primary is seeded as position 0 before the
    append. Appends never touch entries.tiktok_url otherwise."""
    vid = tiktok_video_id(url)
    if not vid:
        return False
    row = conn.execute(
        "SELECT tiktok_url FROM entries WHERE id = ?", (entry_id,)
    ).fetchone()
    if row is None:
        return False
    videos = get_entry_videos(conn, entry_id)
    if any(v["video_id"] == vid for v in videos):
        return False
    if not videos:
        primary = (row["tiktok_url"] or "").strip()
        pid = tiktok_video_id(primary)
        if pid and pid != vid:
            _insert_entry_video(conn, entry_id, primary, 0)
            videos = get_entry_videos(conn, entry_id)
        elif not pid:
            conn.execute(
                "UPDATE entries SET tiktok_url = ? WHERE id = ?", (url, entry_id)
            )
    _insert_entry_video(conn, entry_id, url, len(videos), cover_path)
    return True


def set_entry_primary_video(conn: sqlite3.Connection, entry_id: int,
                            url: str | None) -> None:
    """Re-sync entry_videos after an admin edit of entries.tiktok_url.

    A /video/ URL becomes position 0 (the previous primary row is
    replaced; the rest of the list keeps its order behind it). An
    empty value clears the pin's whole video list — the admin-edit
    mental model is still "the pin's TikTok", singular. Either way
    entries.tiktok_url ends as the position-0 mirror."""
    if url:
        url = url.strip() or None
    vid = tiktok_video_id(url)
    if vid is None:
        if url:
            # Non-video TikTok URL (e.g. a live room): it lives only in
            # the mirror — the video list is not embeddable-video data.
            conn.execute(
                "UPDATE entries SET tiktok_url = ? WHERE id = ?", (url, entry_id)
            )
            return
        conn.execute("DELETE FROM entry_videos WHERE entry_id = ?", (entry_id,))
        conn.execute(
            "UPDATE entries SET tiktok_url = NULL WHERE id = ?", (entry_id,)
        )
        return
    conn.execute(
        "DELETE FROM entry_videos WHERE entry_id = ? AND position = 0",
        (entry_id,),
    )
    conn.execute(
        "DELETE FROM entry_videos WHERE entry_id = ? AND video_id = ?",
        (entry_id, vid),
    )
    _insert_entry_video(conn, entry_id, url, 0)
    _renumber_entry_videos(conn, entry_id)
    conn.execute(
        "UPDATE entries SET tiktok_url = ? WHERE id = ?", (url, entry_id)
    )


def set_entry_video_embed_dead(conn: sqlite3.Connection, entry_id: int,
                               video_id: str, dead: bool = True) -> bool:
    """Flag/unflag one of an entry's videos as embed-dead (Nov 26, 2026).

    TikTok's embed player refuses some videos outright — paid/promoted
    posts, embed-disabled creators, deleted/private videos — while the
    same videos open fine in the TikTok app/site. A flagged video is
    never rendered as a playable facade: detail pages lead with the
    pin's photo and offer a clean "Watch on TikTok" link card instead,
    and /watch skips pins whose primary is flagged. The video row and
    its outbound link always stay. Returns True when a row matched."""
    cur = conn.execute(
        "UPDATE entry_videos SET embed_dead = ? WHERE entry_id = ? AND video_id = ?",
        (1 if dead else 0, entry_id, video_id),
    )
    return cur.rowcount > 0


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA)
        # MerryQuest quest layer: seed the locked cast (idempotent).
        seed_quest_cast(conn)
        # Haunt Chat games opt-out (Oct 27): profiles predating the
        # chat-games build gain the "don't receive game challenges" flag.
        # Per-domain traffic split (Nov 19, 2026): page_views gains the
        # serving host so HauntMap / MerryQuest traffic can be told apart.
        vcols = {r["name"] for r in conn.execute("PRAGMA table_info(page_views)").fetchall()}
        if vcols and "host" not in vcols:
            conn.execute("ALTER TABLE page_views ADD COLUMN host TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_page_views_host ON page_views(host, viewed_at)")
        # Write-time traffic stamps (Nov 25, 2026): the /admin/stats
        # builders used to re-run the 51-pattern machine-UA LIKE screen
        # and date() over every page_views row on every build (~40s a
        # scan at 2M rows; the churn wedged the single worker). Rows
        # now carry is_machine + day, stamped by the analytics writer;
        # existing rows are filled by the batched, resumable startup
        # backfill in main.py (_pv_stamp_backfill_worker) — the ALTERs
        # here only add the empty columns, never a table rewrite.
        # Indexes are created HERE, after the columns exist (same
        # rule as idx_page_views_country), never in SCHEMA.
        if vcols and "is_machine" not in vcols:
            conn.execute("ALTER TABLE page_views ADD COLUMN is_machine INTEGER")
        if vcols and "day" not in vcols:
            conn.execute("ALTER TABLE page_views ADD COLUMN day TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_page_views_sid_time "
            "ON page_views(sid, viewed_at)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_page_views_geo "
            "ON page_views(country, region, city, sid)")
        pcols = {r["name"] for r in conn.execute("PRAGMA table_info(profiles)").fetchall()}
        if "no_challenges" not in pcols:
            conn.execute(
                "ALTER TABLE profiles ADD COLUMN no_challenges INTEGER NOT NULL DEFAULT 0"
            )
        # Haunt Chat Wave 0 (Oct 27): DBs created before the quick-win
        # build gain the message kind + reply pointer in place.
        mcols = {r["name"] for r in conn.execute("PRAGMA table_info(chat_messages)").fetchall()}
        if mcols and "kind" not in mcols:
            conn.execute(
                "ALTER TABLE chat_messages ADD COLUMN kind TEXT NOT NULL DEFAULT 'text'"
            )
        if mcols and "reply_to" not in mcols:
            conn.execute(
                "ALTER TABLE chat_messages ADD COLUMN reply_to INTEGER"
            )
        # Social refactor (Dec 16, 2026): additive only.
        if mcols and "channel" not in mcols:
            conn.execute("ALTER TABLE chat_messages ADD COLUMN channel TEXT NOT NULL DEFAULT 'general'")
        if mcols and "pin_id" not in mcols:
            conn.execute("ALTER TABLE chat_messages ADD COLUMN pin_id INTEGER")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_channel ON chat_messages(channel, id)")
        pcols2 = {r["name"] for r in conn.execute("PRAGMA table_info(chat_polls)").fetchall()}
        if pcols2 and "pinned" not in pcols2:
            conn.execute("ALTER TABLE chat_polls ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        if pcols2 and "brand" not in pcols2:
            conn.execute("ALTER TABLE chat_polls ADD COLUMN brand TEXT NOT NULL DEFAULT 'haunt'")
        conn.execute("CREATE TABLE IF NOT EXISTS user_badges (user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, badge_key TEXT NOT NULL, awarded_at TEXT NOT NULL, PRIMARY KEY (user_id, badge_key))")
        # Day One flair: every account existing at migration time.
        conn.execute("INSERT OR IGNORE INTO user_badges (user_id, badge_key, awarded_at) SELECT id, 'day_one', created_at FROM users")
        # Embed-dead flag (Nov 26, 2026): DBs created before the
        # display-page TikTok audit gain entry_videos.embed_dead.
        evcols = {r["name"] for r in conn.execute("PRAGMA table_info(entry_videos)").fetchall()}
        if evcols and "embed_dead" not in evcols:
            conn.execute(
                "ALTER TABLE entry_videos ADD COLUMN embed_dead INTEGER NOT NULL DEFAULT 0"
            )
        # Migrate DBs created before the food-section columns existed.
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(entries)").fetchall()}
        if "category" not in cols:
            conn.execute(
                "ALTER TABLE entries ADD COLUMN category TEXT NOT NULL DEFAULT 'halloween'"
            )
        if "food_subcategory" not in cols:
            conn.execute("ALTER TABLE entries ADD COLUMN food_subcategory TEXT")
        if "tiktok_url" not in cols:
            conn.execute("ALTER TABLE entries ADD COLUMN tiktok_url TEXT")
        if "scare_level" not in cols:
            conn.execute("ALTER TABLE entries ADD COLUMN scare_level TEXT")
        if "tags" not in cols:
            conn.execute("ALTER TABLE entries ADD COLUMN tags TEXT")
        if "address" not in cols:
            # Verified street address (address-audit cleanup, Oct 2026).
            # NULL until the pin's address has been verified; stored
            # separately so title/town stay display text.
            conn.execute("ALTER TABLE entries ADD COLUMN address TEXT")
        if "description" not in cols:
            # Free-text description sent by posting crews via /upload
            # (Oct 2026). NULL when not provided.
            conn.execute("ALTER TABLE entries ADD COLUMN description TEXT")
        if "virtual" not in cols:
            # Virtual LIVE rooms (Dan, Oct 27): a category='live' entry
            # that is an online-only room (e.g. a TikTok quiz stream)
            # may post with NO street address and NO coordinates; its
            # town is stored as "Online / Virtual". The exemption is
            # scoped to live+virtual in the /upload handler — every
            # other category keeps the street-address mandate.
            conn.execute(
                "ALTER TABLE entries ADD COLUMN virtual INTEGER NOT NULL DEFAULT 0"
            )
        if "is_featured" not in cols:
            # Editor's-pick flag (Top 10 by State staging): Dan's
            # hand-picked pins are guaranteed a slot in their state's
            # Top 10 (and in the sitewide Top Haunts) with an honest
            # "Featured" marker. Ranking data (views/votes) is never
            # altered — the flag only affects list placement.
            conn.execute(
                "ALTER TABLE entries ADD COLUMN is_featured INTEGER NOT NULL DEFAULT 0"
            )
        if "lit_status" not in cols:
            # Lit status (Dan, Nov 20, 2026): a christmas display is
            # 'lit' only once this season's lights are confirmed —
            # by our curation, a visitor's "lit tonight" tap, or the
            # owner. Only lit displays are capturable or enter tours;
            # unconfirmed pins sit on the map as "coming soon."
            conn.execute(
                "ALTER TABLE entries ADD COLUMN lit_status TEXT NOT NULL DEFAULT 'unconfirmed'"
            )
            conn.execute("ALTER TABLE entries ADD COLUMN lit_source TEXT")
            conn.execute("ALTER TABLE entries ADD COLUMN lit_at TEXT")
            conn.execute(
                "ALTER TABLE entries ADD COLUMN lit_dark INTEGER NOT NULL DEFAULT 0"
            )
            # One-time backfill (this block runs only when the column
            # is first added): this season's christmas pins carry
            # current-season media from the 2026 hunt, which is
            # curation-grade evidence the display is up = lit.
            conn.execute(
                "UPDATE entries SET lit_status = 'lit', lit_source = 'curation', "
                "lit_at = created_at WHERE category = 'christmas' "
                "AND created_at >= '2026-10-01'"
            )
        if "loc_source" not in cols:
            # Location confidence (Dan, Nov 20, 2026): pins whose
            # location was inferred from a post (captions/tags) are
            # 'inferred' — the public map jitters their point to
            # neighborhood level and the listing hides the exact
            # address until the owner claims the pin. Everything
            # already in the catalog passed the verified-address
            # gate, so the default 'verified' is honest for them.
            conn.execute(
                "ALTER TABLE entries ADD COLUMN loc_source TEXT NOT NULL DEFAULT 'verified'"
            )
        if "report_count" not in cols:
            # App-review readiness (Dan, Nov 20, 2026): count
            # distinct listing reports so a second one can
            # auto-hide the pin pending admin review (Apple
            # Guideline 1.2 / Google UGC policy posture).
            conn.execute(
                "ALTER TABLE entries ADD COLUMN report_count INTEGER NOT NULL DEFAULT 0"
            )
        if "county_fips" not in cols:
            # County quest engine (Dan, Nov 24, 2026): every pin
            # resolves to a US county (from its coordinates, via the
            # bundled boundary file in app/geo). Filled by the
            # startup backfill in main.py; NULL for coordinate-less
            # pins (virtual rooms), which never spawn.
            conn.execute("ALTER TABLE entries ADD COLUMN county_fips TEXT")
            conn.execute("ALTER TABLE entries ADD COLUMN county_name TEXT")
        qcols = {r["name"] for r in conn.execute(
            "PRAGMA table_info(quest_checkins)").fetchall()}
        if qcols and "county_fips" not in qcols:
            # Captures credit the county the display is in (spec
            # §2.3): denormalized from the pin at check-in time so
            # county progress queries stay cheap.
            conn.execute(
                "ALTER TABLE quest_checkins ADD COLUMN county_fips TEXT")
        if qcols and "points" not in qcols:
            # Quest Points (Dan, Nov 24, 2026): points actually
            # awarded per capture, after the nightly soft cap.
            conn.execute(
                "ALTER TABLE quest_checkins ADD COLUMN points "
                "INTEGER NOT NULL DEFAULT 0")
        # Enforce the code-owned editor's-pick set (FEATURED_ENTRY_IDS):
        # exactly those pins flagged, every other pin unflagged. Runs on
        # every init (idempotent) so the set survives deploys/restarts.
        _ph = ",".join("?" * len(FEATURED_ENTRY_IDS))
        conn.execute(
            f"UPDATE entries SET is_featured = 1 WHERE id IN ({_ph})",
            FEATURED_ENTRY_IDS,
        )
        conn.execute(
            "UPDATE entries SET is_featured = 0 "
            f"WHERE is_featured != 0 AND id NOT IN ({_ph})",
            FEATURED_ENTRY_IDS,
        )
        # Dan-sent video attach (Oct 27): @suzebauer's TikTok of the
        # Great Jack O'Lantern Blaze belongs on the Blaze's one pin
        # (116) — the standing one-pin-per-place rule. Fill-if-empty
        # only: an admin-set tiktok_url is never overwritten, and once
        # the pin carries any video this is a no-op.
        conn.execute(
            "UPDATE entries SET tiktok_url = ? "
            "WHERE id = 116 AND (tiktok_url IS NULL OR TRIM(tiktok_url) = '')",
            ("https://www.tiktok.com/@suzebauer/video/7691338318004440350",),
        )
        # Multi-video pins (Dan, Oct 27): backfill entry_videos from the
        # existing primaries — every entry's current tiktok_url becomes
        # position 0 of its list. The UNIQUE(entry_id, video_id) key +
        # INSERT OR IGNORE make later boots no-ops; entries.tiktok_url
        # itself is untouched (it stays the primary mirror).
        for r in conn.execute(
                "SELECT id, tiktok_url, created_at FROM entries "
                "WHERE tiktok_url LIKE '%/video/%'").fetchall():
            vid = tiktok_video_id(r["tiktok_url"])
            if not vid:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO entry_videos "
                "(entry_id, video_id, url, creator, cover_path, position, created_at) "
                "VALUES (?, ?, ?, ?, NULL, 0, ?)",
                (r["id"], vid, r["tiktok_url"],
                 tiktok_creator(r["tiktok_url"]), r["created_at"]),
            )
        # Dan-sent video append (Oct 27): Al Chile's OWN TikTok joins
        # its one pin (5974) as a second video — @nayecorea00's video
        # stays primary (it was there first). add_entry_video dedupes
        # by video id, so repeat boots are no-ops and the primary is
        # never touched.
        add_entry_video(
            conn, 5974,
            "https://www.tiktok.com/@alchilebarmexican/video/7695615821242027277",
        )
        # Dan-sent video attach (Oct 27): Gloomy Oaks Manor's own
        # TikTok joins its one pin (4932) — the standing
        # one-pin-per-place rule. The pin carried no video, so
        # add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it
        # dedupes by video id, so repeat boots are no-ops.
        add_entry_video(
            conn, 4932,
            "https://www.tiktok.com/@gloomyoaksmanor/video/7699268436223905038",
        )
        # Dan-sent video append (Oct 27): @boosandbubbly's Mortem Manor
        # tour (posted Oct 2, 2026) joins its one pin (6085, Mortem
        # Manor, 5770 W Irlo Bronson Memorial Hwy, Kissimmee FL) as a
        # second video — @hiddenshorestravel's video stays primary.
        # add_entry_video dedupes by video id, so repeat boots are
        # no-ops and the primary is never touched.
        add_entry_video(
            conn, 6085,
            "https://www.tiktok.com/@boosandbubbly/video/7692137070936018207",
        )
        # Dan-sent video append (Oct 27): @freaks_of_hhn's Mortem Manor
        # visit (posted Oct 21, 2026) joins its one pin (6085) as a
        # third video — @hiddenshorestravel's video stays primary.
        # add_entry_video dedupes by video id, so repeat boots are
        # no-ops and the primary is never touched.
        add_entry_video(
            conn, 6085,
            "https://www.tiktok.com/@freaks_of_hhn/video/7698953629817900302",
        )
        # @freaks_of_hhn featured-review batch (Dan, Oct 27): Dan sent
        # the Freaks of HHN account itself (730K followers, haunt
        # reviews) with the standing dreadalertmedia treatment — "all
        # of these should be featured, they do reviews." Their 40 most
        # recent/relevant place videos (Oct 16-27, 2026) join each
        # place's ONE pin below; six places that had no pin were
        # created first via /upload (6109 Fear Reach Scream Park,
        # 6110 Dr. Grimley's Haunted Trail, 6111 Ominous Descent,
        # 6112 Fright Fest at Six Flags Over Georgia, 6113 Dark Harbor,
        # 6114 Jurassic Haunt) and carry their Freaks video as the
        # uploaded primary — only their SECOND videos appear here.
        # Every pin in this table also joins FEATURED_ENTRY_IDS above.
        # add_entry_video dedupes by video id, so repeat boots are
        # no-ops and no primary is ever touched.
        for _pin_id, _pin_urls in (
            # Halloween Horror Nights — Universal Orlando (3983)
            (3983, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7700351818836004110",
                "https://www.tiktok.com/@freaks_of_hhn/video/7700023745154403598",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699925351530499342",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699561525173832974",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698073901993135373",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698038478898056462",
                "https://www.tiktok.com/@freaks_of_hhn/video/7697782097062137102",
            )),
            # Howl-O-Scream — SeaWorld Orlando (3992)
            (3992, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701140016449326349",
                "https://www.tiktok.com/@freaks_of_hhn/video/7700009372511898893",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699582267038928142",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699335000402955533",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698450110878862606",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698224339266571534",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698219338280520974",
            )),
            # Howl-O-Scream — Busch Gardens Tampa (3997)
            (3997, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701194510453247246",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699943559440420109",
                "https://www.tiktok.com/@freaks_of_hhn/video/7699189661574483213",
                "https://www.tiktok.com/@freaks_of_hhn/video/7697747241267744014",
            )),
            # Sir Henry's Haunted Trail (4004)
            (4004, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701470511464762637",
                "https://www.tiktok.com/@freaks_of_hhn/video/7700034910081256718",
            )),
            # Night Creepers Haunted House (4193)
            (4193, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701026245923917070",
                "https://www.tiktok.com/@freaks_of_hhn/video/7697412135931923725",
            )),
            # The Horrorland Scream Park, Miami (4677)
            (4677, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7698971431849184526",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698061558835842318",
            )),
            # Mickey's Not-So-Scary Halloween Party (5966)
            (5966, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701096238598393101",
                "https://www.tiktok.com/@freaks_of_hhn/video/7701033563596115213",
            )),
            # Knott's Scary Farm (5970)
            (5970, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7699177879350906125",
                "https://www.tiktok.com/@freaks_of_hhn/video/7697805155185528077",
            )),
            # Halloween Horror Nights — Universal Studios Hollywood (6090)
            (6090, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7699643125119208718",
                "https://www.tiktok.com/@freaks_of_hhn/video/7698976494063799565",
                "https://www.tiktok.com/@freaks_of_hhn/video/7697834848022613261",
            )),
            # Fear Reach Scream Park (6109) — second video
            (6109, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701085429092650253",
            )),
            # Dr. Grimley's Haunted Trail (6110) — second video
            (6110, (
                "https://www.tiktok.com/@freaks_of_hhn/video/7701031724951555342",
            )),
        ):
            for _pin_url in _pin_urls:
                add_entry_video(conn, _pin_id, _pin_url)
        # Dan-sent video attach (Oct 27): @growingwithju's TikTok of
        # the Ridgewood Halloween House (294 West End Ave, Ridgewood
        # NJ — posted Oct 11, 2026) joins its one pin (30) — the
        # standing one-pin-per-place rule. The pin carried no video,
        # so add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it
        # dedupes by video id, so repeat boots are no-ops.
        add_entry_video(
            conn, 30,
            "https://www.tiktok.com/@growingwithju/video/7695491140866428174",
        )
        # Dan-sent video append (Oct 27): @hownola's Ghost Manor
        # video (posted Oct 23, 2026) joins its one pin (6088, Ghost
        # Manor, 2502 Magazine St, New Orleans LA) as a second video —
        # @closetsamples' video stays primary. add_entry_video dedupes
        # by video id, so repeat boots are no-ops and the primary is
        # never touched. Cover is the video's own frame.
        add_entry_video(
            conn, 6088,
            "https://www.tiktok.com/@hownola/video/7699937273437015309",
            "/static/img/tt_7699937273437015309.jpg",
        )
        # Pin 6088 coords correction (Oct 27): its upload geocode
        # landed on the north shore (30.4306, -90.4171), ~38 mi from
        # the verified address point — Nominatim and Google place
        # data agree 2502 Magazine St is 29.9273, -90.0800. Guarded
        # to the bad pair so it fires once and never overrides a
        # later admin-set position.
        conn.execute(
            "UPDATE entries SET lat = ?, lng = ? WHERE id = 6088 "
            "AND ABS(lat - 30.430578882834343) < 0.001 "
            "AND ABS(lng + 90.41706556462721) < 0.001",
            (29.9272990, -90.0799994),
        )
        # Dan-sent video attach (Oct 27): @dreadalertmedia's TikTok
        # review of Hundred Acres Manor (video 7695878638356516127,
        # Oct 13 2026 — a ranking of the manor's five haunted
        # attractions) joins its one pin (1641) — the standing
        # one-pin-per-place rule. The pin carried no video, so
        # add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it
        # dedupes by video id, so repeat boots are no-ops. (The
        # halloween-category pin 1250 carries this place's name too
        # but at a wrong address — 2919 South Park Rd is an
        # auto-parts store — so the video does NOT go there; 1250
        # is left untouched for a separate merge/cleanup call.)
        add_entry_video(
            conn, 1641,
            "https://www.tiktok.com/@dreadalertmedia/video/7695878638356516127",
        )
        # Dread Alert Media review attaches (Oct 27): Dan named the
        # haunt-review account @dreadalertmedia ("Dread Alert | Horror
        # Reviews") a featured review partner — their review videos
        # join the one pin of each place they reviewed (the standing
        # one-pin-per-place rule). Pins 1239 / 5728 / 5967 carried no
        # video, so add_entry_video fills each empty primary mirror
        # (fill-if-empty) and lists the video at position 0; Kennywood
        # (5728) gets its second video appended behind the review, and
        # Hundred Acres Manor (1641) gets their earlier solo review
        # appended behind the ranking video attached above.
        # add_entry_video dedupes by video id, so repeat boots are
        # no-ops and primaries are never touched.
        add_entry_video(
            conn, 1239,
            "https://www.tiktok.com/@dreadalertmedia/video/7698447615590976798",
        )
        add_entry_video(
            conn, 1641,
            "https://www.tiktok.com/@dreadalertmedia/video/7684659895399992607",
        )
        add_entry_video(
            conn, 5728,
            "https://www.tiktok.com/@dreadalertmedia/video/7691015638931868959",
        )
        add_entry_video(
            conn, 5728,
            "https://www.tiktok.com/@dreadalertmedia/video/7682227810726874398",
        )
        add_entry_video(
            conn, 5967,
            "https://www.tiktok.com/@dreadalertmedia/video/7688108507312311583",
        )
        # Dan-sent video attach (Oct 27): @geras88jerry's Halloween on
        # Hillcrest TikTok (posted Oct 27, 2026) joins its one pin
        # (1996, Halloween on Hillcrest, 301 Hillcrest Ave, Louisville
        # KY) — the standing one-pin-per-place rule. The pin carried
        # no video, so add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it
        # dedupes by video id, so repeat boots are no-ops. Dan also
        # featured the pin (FEATURED_ENTRY_IDS) for the Kentucky
        # Halloween Top 10 — his "All top 10" burst directive.
        add_entry_video(
            conn, 1996,
            "https://www.tiktok.com/@geras88jerry/video/7701197521317563666",
        )
        # Dan-sent video attach (Oct 27): @ninjamomm's TikTok of The
        # Escondido Madhouse (posted Oct 25, 2026 — she calls it the
        # coolest haunted house she has ever seen; the haunt is open
        # Oct 31) joins its one pin (4268, 10275 Spruce Woodlands Way,
        # Escondido CA — the FrightMaps-imported pin already carried
        # the verified address, exact-house coords and a photo, but
        # no video) — the standing one-pin-per-place rule. The pin
        # carried no video, so add_entry_video fills the empty
        # primary mirror (fill-if-empty) and lists the video at
        # position 0; it dedupes by video id, so repeat boots are
        # no-ops. (A fresh /upload for this place was attempted first
        # and correctly rejected/dupe-avoided: the address geocodes
        # only under OSM's "Hidden Meadows" locality and the place
        # already had its pin.) Pin 4268 joins FEATURED_ENTRY_IDS
        # for the California Halloween Top 10 — Dan's "All top 10"
        # burst directive; ranking data untouched.
        add_entry_video(
            conn, 4268,
            "https://www.tiktok.com/@ninjamomm/video/7700668531167350047",
        )
        # batch02 backlog appends (Oct 28): Dan's "post the 153 batch"
        # run — second videos of places whose pins already carry a
        # primary join their one pin (the standing one-pin-per-place
        # rule). Primaries were filled first via /admin/edit where the
        # pin had none (33, 45, 49, 331, 337, 1967); pins 30 and 174
        # already had primaries. add_entry_video dedupes by video id,
        # so repeat boots are no-ops and primaries are never touched.
        add_entry_video(
            conn, 30,
            "https://www.tiktok.com/@lilroamingexplorers/video/7695744716171726111",
        )
        add_entry_video(
            conn, 33,
            "https://www.tiktok.com/@lilroamingexplorers/video/7693949903176879391",
        )
        add_entry_video(
            conn, 45,
            "https://www.tiktok.com/@holiday.houses.on.li/video/7698220441479007502",
        )
        add_entry_video(
            conn, 49,
            "https://www.tiktok.com/@holiday.houses.on.li/video/7695028746406874398",
        )
        add_entry_video(
            conn, 174,
            "https://www.tiktok.com/@palmeravenuehaunt/video/7698864687143849247",
        )
        add_entry_video(
            conn, 331,
            "https://www.tiktok.com/@holiday.houses.on.li/video/7692603341339135246",
        )
        add_entry_video(
            conn, 337,
            "https://www.tiktok.com/@5thstreethaunt/video/7696003645413838094",
        )
        add_entry_video(
            conn, 337,
            "https://www.tiktok.com/@5thstreethaunt/video/7697738366917365006",
        )
        add_entry_video(
            conn, 1967,
            "https://www.tiktok.com/@roroaming/video/7699565270209269022",
        )
        # batch02 appends behind SHORT-LINK primaries (Oct 28): pins
        # 177 and 813 store their primary as a tiktok.com/t/ short
        # link, which has no /video/ id — add_entry_video would treat
        # the pin as video-less and replace the mirror. Seed the
        # resolved primary first (same video: 177 = @thekaylamurphy
        # 7693715642515557645 via t/ZPLAe91oE; 813 = @anniedoescomedy
        # 7698211947409444110 via t/ZPLARyN9E), then append.
        add_entry_video(
            conn, 177,
            "https://www.tiktok.com/@thekaylamurphy/video/7693715642515557645",
        )
        add_entry_video(
            conn, 177,
            "https://www.tiktok.com/@holiday.houses.on.li/video/7700334366261595405",
        )
        add_entry_video(
            conn, 813,
            "https://www.tiktok.com/@anniedoescomedy/video/7698211947409444110",
        )
        add_entry_video(
            conn, 813,
            "https://www.tiktok.com/@afrazexplores/video/7695873448731528461",
        )
        # Dan-sent video append (Oct 28): @kikegonzaleznj's Clinton
        # Place street tour (video 7701136015599127822, posted Oct 26
        # ET 2026 — a Spanish-language walk down Clinton Place,
        # Hackensack NJ: giant skeletons, clowns and full yard scenes
        # house after house) joins the street's roundup pin (32,
        # "Clinton Place — 2 Blocks of Houses", anchored 14 Clinton
        # Place) — the video tours the whole street, so it rides the
        # street pin, not the single-house pins (551/552) and not the
        # second street pin (666). The pin carried no video, so
        # add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it
        # dedupes by video id, so repeat boots are no-ops. Cover is
        # the video's own frame.
        add_entry_video(
            conn, 32,
            "https://www.tiktok.com/@kikegonzaleznj/video/7701136015599127822",
            "/static/img/tt_7701136015599127822.jpg",
        )
        # Dan-sent video appends (Oct 28): @lilroamingexplorers'
        # "7 North Jersey Halloween Houses" roundup (video
        # 7701720133693099295, posted Oct 28, 2026) names seven free
        # displays; five of them already have their one pin, so the
        # video joins those pins (standing one-pin-per-place rule)
        # instead of creating duplicates:
        #   340 — 47 Glenmere Terrace, Mahwah (the earlier of the
        #         340/624 duplicate pair; twin left for Dan's cleanup)
        #   691 — 499 Island Way, Franklin Lakes (earlier of 691/719)
        #   322 — 27 Brooklake Rd, Florham Park (earlier of 322/588)
        #   3213 — Hallows Gate Cemetery, 28 Esplanade Drive,
        #         Hillsdale (the caption's street-only "Esplanade
        #         Drive, Hillsdale" entry — the street's listed
        #         display; the number is confirmed by the pin itself)
        #   24 — Morse Avenue Manor, 41 Morse Ave, Bloomfield (the
        #         caption's "Morse Ave Manor"; number confirmed by
        #         the pin; appends behind the existing
        #         @joanowholidaydisplays primary)
        # The two roundup houses with no pin (162 Lake Ave, Clifton
        # and 92 Monroe Street, Cedar Grove) were posted fresh via
        # /upload as pins 6621/6622 with the video as primary.
        # Pins 340/691/322/3213 carried no video, so add_entry_video
        # fills each empty primary mirror (fill-if-empty) and lists
        # the video at position 0; it dedupes by video id, so
        # repeat boots are no-ops.
        add_entry_video(
            conn, 340,
            "https://www.tiktok.com/@lilroamingexplorers/video/7701720133693099295",
        )
        add_entry_video(
            conn, 691,
            "https://www.tiktok.com/@lilroamingexplorers/video/7701720133693099295",
        )
        add_entry_video(
            conn, 322,
            "https://www.tiktok.com/@lilroamingexplorers/video/7701720133693099295",
        )
        add_entry_video(
            conn, 3213,
            "https://www.tiktok.com/@lilroamingexplorers/video/7701720133693099295",
        )
        add_entry_video(
            conn, 24,
            "https://www.tiktok.com/@lilroamingexplorers/video/7701720133693099295",
        )
        # Dan-sent video append (Oct 28): @estefaniibg's Del Percio's
        # Haunted Estates walkthrough (video 7697022753223740692,
        # 2026 season — Spanish-language tour of the free walk-through
        # at 1000 Robwill Pass, Cherry Hill NJ, Fri–Sun 7–9 PM) joins
        # the place's video-carrying pin (5655, "DelPercio's Haunted
        # Estate", same address) — Dan picked 5655 himself out of the
        # 75/88/5655 duplicate cluster. The pin already carries
        # @shwetharamanna's video as primary, so this appends behind
        # it at position 1; the primary and the pin's thumbnail/title
        # are never touched. add_entry_video dedupes by video id, so
        # repeat boots are no-ops. Cover is the video's own frame
        # (the red-lit dragon).
        add_entry_video(
            conn, 5655,
            "https://www.tiktok.com/@estefaniibg/video/7697022753223740692",
            "/static/img/tt_7697022753223740692.jpg",
        )
        # Dan-sent video append + retitle (Oct 29): @lilroamingexplorers'
        # "Zombie House" (video 7691547861640695070, posted Oct 1, 2026 —
        # Part 3 of their Free Halloween Houses series: a yard packed
        # with more zombie figures than you can count at 193 Lafayette
        # Ave, Hawthorne NJ; parking is on the side streets) joins the
        # address's one pin (1, ex-"Spooky Ghost Yard — Hawthorne") —
        # the standing one-pin-per-place rule. The pin carried no
        # TikTok video (its own media is an uploaded MP4, untouched),
        # so add_entry_video fills the empty primary mirror
        # (fill-if-empty) and lists the video at position 0; it dedupes
        # by video id, so repeat boots are no-ops. Cover is the video's
        # own frame (the red-lit zombie crowd). Dan also approved the
        # retitle — the house's 2026 display IS the Zombie House — so
        # the guarded update below renames the pin to match (no-op once
        # the title is set).
        add_entry_video(
            conn, 1,
            "https://www.tiktok.com/@lilroamingexplorers/video/7691547861640695070",
            "/static/img/tt_7691547861640695070.jpg",
        )
        conn.execute(
            "UPDATE entries SET title = ? "
            "WHERE id = 1 AND title != ?",
            ("Zombie House — Hawthorne", "Zombie House — Hawthorne"),
        )
        # Fall-events date corrections (Nov 4): Netherworld (5969)
        # closes its 30th season with a Final Weekend Nov 6–7, 2026
        # (plus afternoon Lights On Tours both days) — its live title
        # still said "Nightly Through Sun Nov 1" — and Terhune
        # Orchards (143) adds a half-price Encore Weekend Nov 6–8, so
        # its festival span extends to November 8. Neither fix can
        # ride the normal routes: /admin/edit cannot write
        # description, and a fresh /upload re-geocodes and rejects
        # both addresses (OSM has no coverage of 1313 Netherworld
        # Way, a private road, and no house-number match for 330
        # Cold Soil Road), while a recreate would lose the pins'
        # hand-set coordinates. Dan approved the direct DB fix
        # (Nov 4). Guarded on the exact pre-fix titles, so each
        # fires once and can never override a later admin edit;
        # title + description only — address, coordinates, photo
        # and every other field stay exactly as seeded.
        conn.execute(
            "UPDATE entries SET title = ?, description = ? "
            "WHERE id = 5969 AND title = ?",
            ("Netherworld Haunted House — Stone Mountain · Final Weekend Nov 6–7, 2026",
             "📅 Final weekend: Friday, November 6 & Saturday, November 7, 2026 — plus afternoon Lights On Tours both days. Netherworld — one of America's most famous haunted houses — closes its 30th season with two haunts: Curse of the Collector and Beyond Oblivion. Timed tickets; the final weekend sells out.",
             "Netherworld Haunted House — Stone Mountain · Nightly Through Sun Nov 1"),
        )
        conn.execute(
            "UPDATE entries SET title = ?, description = ? "
            "WHERE id = 143 AND title = ?",
            ("Terhune Orchards Fall Festival — September 12 – November 8, 2026",
             "📅 Fall Family Fun weekends through November 1 — plus a half-price Encore Weekend, Friday–Sunday, November 6–8, 2026, 10:00 AM–5:00 PM ($10). Corn maze, hayrides, farm animals and cider at the Princeton farm.",
             "Terhune Orchards Fall Festival — September 12 – November 1, 2026"),
        )
        # Asbury Park Holiday Bazaar 2026 refresh (Nov 23): pin 6014 is
        # the year-round seasonal-series listing for the Grand Arcade of
        # Convention Hall; Dan approved refreshing it in place for the
        # 2026 Holiday Bazaar (Nov 27–Dec 20) rather than posting a
        # duplicate. Same constraint as the Nov 4 fixes above:
        # /admin/edit cannot write description, so title + description
        # ride this guarded boot-time patch. Guarded on the exact
        # pre-refresh title (stored truncated at "Conven"), so it fires
        # once and can never override a later admin edit; title +
        # description only — address, coordinates, photo, category and
        # facets stay exactly as they are.
        conn.execute(
            "UPDATE entries SET title = ?, description = ? "
            "WHERE id = 6014 AND title = ?",
            ("Asbury Park Holiday Bazaar — Asbury Park, NJ · Nov 27–Dec 20, 2026",
             "The Asbury Park Holiday Bazaar takes over the Grand Arcade of Convention Hall for the 2026 season — named New Jersey's Best Holiday Market by Food & Wine Magazine. Free admission, indoors, all ages, leashed pets welcome. Local and regional makers, food and libations, kids' activities and workshops, and Photos with Santa benefiting the Asbury Park Toy Drive. Opens Friday, Nov 27, 2026, 12–8 PM; Sat Nov 28 & Sun Nov 29, 12–5 PM; then every Friday–Sunday through Sunday, Dec 20, 2026 — Fridays 3–7 PM, Saturdays & Sundays 12–5 PM. 1300 Ocean Avenue, Asbury Park, NJ.",
             "Asbury Park Bazaar — Asbury Park, NJ · Seasonal pop-up series in the Grand Arcade of Conven"),
        )
        if "is_handpicked" not in cols:
            # Hand-picked feed boost (Dan, Oct 23): pins Dan personally
            # sent/curated lead every feed. Ranking data is never
            # altered — the flag only affects default list placement.
            conn.execute(
                "ALTER TABLE entries ADD COLUMN is_handpicked INTEGER NOT NULL DEFAULT 0"
            )
        # Enforce the code-owned hand-picked set (HANDPICKED_ENTRY_IDS):
        # exactly those pins flagged, every other pin unflagged. Runs
        # on every init (idempotent) so the set survives deploys.
        _hp = ",".join("?" * len(HANDPICKED_ENTRY_IDS))
        conn.execute(
            f"UPDATE entries SET is_handpicked = 1 WHERE id IN ({_hp})",
            HANDPICKED_ENTRY_IDS,
        )
        conn.execute(
            "UPDATE entries SET is_handpicked = 0 "
            f"WHERE is_handpicked != 0 AND id NOT IN ({_hp})",
            HANDPICKED_ENTRY_IDS,
        )
        # Events facets (Dan, Oct 22): event type / music genre / venue
        # style powering the /events filter dropdowns. NULL = untagged;
        # only set when a listing plainly determines the value.
        for col in ("ev_type", "ev_genre", "ev_venue"):
            if col not in cols:
                conn.execute(f"ALTER TABLE entries ADD COLUMN {col} TEXT")
        # Retention Wave 2, Item 6: engaged-time beacon columns on
        # engagement_events (path / seconds / sid) for DBs created before
        # the beacon existed. main.py also ensures these lazily on insert.
        ecols = {r["name"] for r in conn.execute("PRAGMA table_info(engagement_events)").fetchall()}
        for col, ddl in (("path", "TEXT"), ("seconds", "INTEGER"), ("sid", "TEXT"),
                         ("source", "TEXT"), ("pvid", "TEXT")):
            if col not in ecols:
                conn.execute(f"ALTER TABLE engagement_events ADD COLUMN {col} {ddl}")
        # Page-view analytics columns (blip hardening, Oct 25): referrer /
        # device / sid used to be added by per-request CREATE/ALTER
        # statements inside the tracking middleware — synchronous DDL on
        # the event loop for every page view, a root cause of the Oct 24
        # stalls. They are ensured HERE, at startup, instead; the request
        # path never runs DDL.
        pvcols = {r["name"] for r in conn.execute("PRAGMA table_info(page_views)").fetchall()}
        for col in ("referrer", "device", "sid"):
            if col not in pvcols:
                conn.execute(f"ALTER TABLE page_views ADD COLUMN {col} TEXT")
        # Visitor geography (Dan, Oct 26): country / region / city from
        # Cloudflare's headers, captured per page view for the /admin
        # "Visitors by geography" panel. Same startup-ensure pattern —
        # the request path never runs DDL. Older rows stay NULL (no
        # backfill is possible); the index is created HERE, after the
        # columns exist, never in SCHEMA (an index on a not-yet-added
        # column would fail init on existing DBs).
        for col in ("country", "region", "city"):
            if col not in pvcols:
                conn.execute(f"ALTER TABLE page_views ADD COLUMN {col} TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_page_views_country "
            "ON page_views(country)")
        # Raw User-Agent per page view (Dan, Oct 27): the device bucket
        # alone can't separate bot families (Googlebot vs TikTok /
        # iMessage link previews vs uptime monitors), which the Oct 27
        # machine-traffic breakdown flagged as the blind spot in sponsor
        # reporting. Additive only — no counting query reads this column,
        # so every published figure is unchanged. Same startup-ensure
        # pattern; older rows stay NULL.
        if "user_agent" not in pvcols:
            conn.execute("ALTER TABLE page_views ADD COLUMN user_agent TEXT")
        # Visitor IP + region source (Dan, Oct 27): ip_addr is the
        # visitor address as delivered by Cloudflare (cf-connecting-ip),
        # stored in this tracker table only and never displayed — the
        # analytics writer resolves a U.S. state from it against the
        # bundled GeoLite2 database when Cloudflare's headers carry no
        # region, and geo_src records where the region came from
        # ('cf' | 'ip'). Same startup-ensure pattern; older rows NULL.
        for col in ("ip_addr", "geo_src"):
            if col not in pvcols:
                conn.execute(f"ALTER TABLE page_views ADD COLUMN {col} TEXT")
        # HauntMap Social (Phase 1): a pin's owner once a haunter claims
        # it. NULL until claimed; profile "My haunts" reads this column.
        if "owner_user_id" not in cols:
            conn.execute("ALTER TABLE entries ADD COLUMN owner_user_id INTEGER")
        # HauntSocial Phase A: official-host flag, profile themes,
        # wall treat stickers — for DBs created before they existed.
        ucols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if ucols and "is_official" not in ucols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN is_official INTEGER NOT NULL DEFAULT 0")
        # Per-domain traffic split (Nov 19, 2026): page_views gains the
        # serving host so HauntMap / MerryQuest traffic can be told apart.
        vcols = {r["name"] for r in conn.execute("PRAGMA table_info(page_views)").fetchall()}
        if vcols and "host" not in vcols:
            conn.execute("ALTER TABLE page_views ADD COLUMN host TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_page_views_host ON page_views(host, viewed_at)")
        pcols = {r["name"] for r in conn.execute("PRAGMA table_info(profiles)").fetchall()}
        if pcols and "theme" not in pcols:
            conn.execute("ALTER TABLE profiles ADD COLUMN theme TEXT")
        if pcols and "avatar_path" not in pcols:
            conn.execute("ALTER TABLE profiles ADD COLUMN avatar_path TEXT")
        if pcols and "current_city" not in pcols:
            conn.execute("ALTER TABLE profiles ADD COLUMN current_city TEXT")
        # "Get to know me" bundle columns (Dan, Oct 25) — same pattern.
        for gtk_col in ("fav_joke", "costume_pick", "costume_as",
                        "best_memory", "scare_tolerance", "haunter_kind",
                        "candy_fav", "candy_trade", "first_horror",
                        "monster_ego", "haunt_name", "haunt_theme",
                        "season_start", "fav_song"):
            if pcols and gtk_col not in pcols:
                conn.execute(
                    f"ALTER TABLE profiles ADD COLUMN {gtk_col} TEXT")
        wcols = {r["name"] for r in conn.execute("PRAGMA table_info(wall_comments)").fetchall()}
        if wcols and "sticker" not in wcols:
            conn.execute("ALTER TABLE wall_comments ADD COLUMN sticker TEXT")
        # Dan-sent Adults Only feature (Dec 4, 2026): @anna_knows_nyc's
        # "10 Beautiful Christmas Bars in NYC" TikTok (video
        # 7711019977796537614 — Anna's holiday bar-hopping list, the
        # cover frame reading "10 Beautiful Christmas Bars in NYC"
        # over a floor-to-ceiling tinsel-draped bar; 23s, 166K plays)
        # joins the Adults Only page. That page is entries-driven
        # (see adults_only_page in main.py): visible christmas-
        # category entries carrying the canonical '21+' tag, ordered
        # by votes DESC then id DESC. A citywide bar guide has no one
        # bar's pin to attach to, so the seed creates the video's ONE
        # entry when no entry carries it yet — dedupe is the
        # codebase's own key, the TikTok video id in entry_videos
        # (the mirror backfill earlier in this init has already
        # listed any primary a post may have set, so the check
        # covers both). Fields: category christmas + the '21+' tag
        # is exactly the page's pool — and the tag is also what
        # keeps this entry OUT of the December Family Fun displays
        # pool, which excludes 21+ entries by the same predicate.
        # The cover is the video's own frame, committed at
        # static/img/tt_7711019977796537614.jpg and named as the
        # entry's media so the card and the detail facade carry the
        # real thumbnail. Location is central Manhattan with
        # loc_source 'inferred' — a multi-stop guide prints its
        # town line, never a street address. No hand-picked flag
        # and no seeded votes: the page's standing order seats the
        # guide behind the resident bars (Frosty's Christmas Bar,
        # Oscar Wilde) on their votes. Repeat boots are no-ops:
        # the entry is found by its video id and nothing changes.
        _ao_url = ("https://www.tiktok.com/@anna_knows_nyc/video/"
                   "7711019977796537614")
        _ao_row = conn.execute(
            "SELECT entry_id FROM entry_videos WHERE video_id = ?",
            ("7711019977796537614",)).fetchone()
        if _ao_row is None:
            _ao_cur = conn.execute(
                "INSERT INTO entries (title, town, display_name, "
                "media_path, thumb_path, media_type, lat, lng, "
                "category, scare_level, tags, description, "
                "loc_source, created_at) VALUES "
                "(?, ?, ?, ?, NULL, 'photo', ?, ?, 'christmas', "
                "NULL, '21+', ?, 'inferred', ?)",
                ("10 Beautiful Christmas Bars in NYC",
                 "New York, NY",
                 "@anna_knows_nyc",
                 "tt_7711019977796537614.jpg",
                 40.7549, -73.9840,
                 "Anna (@anna_knows_nyc) saves you the legwork: "
                 "her holiday bar-hopping list of the ten most "
                 "beautiful Christmas bars in New York City — the "
                 "pop-ups and tinsel-draped rooms where the "
                 "decorations run floor to ceiling and the cocoa "
                 "is spiked. Strictly grown-ups' territory: 21+ "
                 "to pour. Video by @anna_knows_nyc (Anna — what "
                 "to see, eat and drink in NYC).",
                 datetime.now(timezone.utc).isoformat()),
            )
            add_entry_video(
                conn, _ao_cur.lastrowid, _ao_url,
                "/static/img/tt_7711019977796537614.jpg")
        # Dan-sent Family Fun listing (Dec 4, 2026): Suze Bauer's
        # (@suzebauer) "Vinter Wonderland" TikTok (video
        # 7711495419347471647 — her walk through Renault Winery
        # Resort's seasonal village, the giant wine-barrel Christmas
        # tree lit behind her in the cover frame; 18s, 27K plays)
        # becomes the venue's own listing AND joins the December
        # Family Fun rail. Unlike the citywide guides above, this
        # video has ONE place, so the seed follows the same
        # create-if-absent shape (dedupe is the codebase's own key,
        # the TikTok video id in entry_videos — the mirror backfill
        # earlier in this init has already listed any primary a post
        # may have set, so the check covers both) but the pin is a
        # real venue pin: the address is VERIFIED — Renault Winery
        # Resort, 72 N Bremen Ave, Egg Harbor City, NJ 08215
        # (forward venue lookup and reverse geocode agree at street
        # level, Dec 4, 2026) — so the coords are the venue's own
        # and loc_source stays 'verified', the address-rule default.
        # Fields follow the Dec 3 Macy's feature (9859): category
        # events + the stored "Family Event" type + scare_level
        # family is the rail pool (see _family_fun_home in main.py),
        # and the description carries the classifier's "holiday
        # village" core marker since the event's own name ("Vinter
        # Wonderland") carries no title marker. The cover is the
        # video's own frame, committed at
        # static/img/tt_7711495419347471647.jpg and named as the
        # entry's media so the card and the detail facade carry the
        # real thumbnail. The hand-picked flag is asserted AFTER the
        # enforcement block above on purpose: that block owns the
        # standing set, and this block re-seats Dan's Family Fun
        # listing on every boot behind it — the rail's sort keeps
        # the Macy's feature (9859) at the head on views and this
        # entry follows it. Repeat boots are no-ops: the entry is
        # found by its video id and only the flag is re-asserted.
        _rw_url = ("https://www.tiktok.com/@suzebauer/video/"
                   "7711495419347471647")
        _rw_row = conn.execute(
            "SELECT entry_id FROM entry_videos WHERE video_id = ?",
            ("7711495419347471647",)).fetchone()
        if _rw_row is None:
            _rw_cur = conn.execute(
                "INSERT INTO entries (title, town, display_name, "
                "media_path, thumb_path, media_type, lat, lng, "
                "category, scare_level, ev_type, ev_venue, "
                "description, loc_source, created_at) VALUES "
                "(?, ?, ?, ?, NULL, 'photo', ?, ?, 'events', "
                "'family', 'Family Event', 'Outdoor', ?, "
                "'verified', ?)",
                ("Vinter Wonderland at Renault Winery",
                 "Egg Harbor City, NJ",
                 "@suzebauer",
                 "tt_7711495419347471647.jpg",
                 39.54628, -74.6041,
                 "Renault Winery Resort (72 N Bremen Ave, Egg "
                 "Harbor City) turns its grounds into Vinter "
                 "Wonderland for the season — a Hallmark-style "
                 "holiday village under the lights, crowned by "
                 "the giant wine-barrel Christmas tree. Entry is "
                 "FREE: wander the little shops, skate the "
                 "outdoor ice rink and warm up by the firepits. "
                 "Open weekends through January 18. Suze Bauer "
                 "(@suzebauer) puts it straight on the holiday "
                 "bucket list. Video by @suzebauer (Suze Bauer "
                 "— New Jersey experiences & day trips).",
                 datetime.now(timezone.utc).isoformat()),
            )
            _rw_id = _rw_cur.lastrowid
            add_entry_video(
                conn, _rw_id, _rw_url,
                "/static/img/tt_7711495419347471647.jpg")
        else:
            _rw_id = _rw_row["entry_id"]
        conn.execute(
            "UPDATE entries SET is_handpicked = 1 WHERE id = ?",
            (_rw_id,))
        conn.commit()
        # Dan-sent Restaurhaunts listing (Dec 4, 2026): Julia's
        # (@littlelocalmagic — Little Local Magic) TikTok (video
        # 7715289574284610829 — her 10s walk-through of the
        # Grinch-themed holiday pop-up, the Grinch himself greeting
        # guests in the cover frame; posted Dec 3) becomes Cucina
        # Calandra's listing in the restaurants lane — the pool the
        # combined /restaurhaunts page reads (category restaurants;
        # see RESTAURHAUNT_CATS in main.py). Same create-if-absent
        # shape as the listings above: dedupe is the codebase's own
        # key, the TikTok video id in entry_videos. The pin is a
        # real venue pin: the address is VERIFIED — Cucina
        # Calandra, inside the Best Western Plus Fairfield
        # Executive Inn, 216 US Highway 46, Fairfield, NJ 07004
        # (venue listings agree; forward geocode resolves the
        # venue at street level and a reverse geocode of the
        # coords returns the same full address in Fairfield,
        # Dec 4, 2026) — so the coords are the venue's own and
        # loc_source stays 'verified'. NOTE: the video's TikTok
        # location tag reads "Cucina Calandra · Montville" — that
        # tag is wrong; the verified town is Fairfield and the
        # entry is seeded under Fairfield. Fields follow the
        # Renault listing: media_type photo with the cover named
        # as the entry's media, scare_level family (a family
        # restaurant and character dining — no scare), and the
        # description carries the pop-up facts (Grinch-themed
        # restaurant AND bar, holiday decorations and themed
        # cocktails, photo ops, character dining on select dates,
        # running through January 14). The cover is the video's
        # own frame, committed at
        # static/img/tt_7715289574284610829.jpg. No hand-picked
        # flag and no seeded votes: the lane's standing order
        # (decked-for-Christmas score on the MerryQuest brand,
        # then hand-picked, then newest) seats a fresh entry with
        # footage and a decor-heavy description on its own merits.
        # Repeat boots are no-ops: the entry is found by its
        # video id and nothing changes.
        _cc_url = ("https://www.tiktok.com/@littlelocalmagic/video/"
                   "7715289574284610829")
        _cc_row = conn.execute(
            "SELECT entry_id FROM entry_videos WHERE video_id = ?",
            ("7715289574284610829",)).fetchone()
        if _cc_row is None:
            _cc_cur = conn.execute(
                "INSERT INTO entries (title, town, display_name, "
                "media_path, thumb_path, media_type, lat, lng, "
                "category, scare_level, description, "
                "loc_source, created_at) VALUES "
                "(?, ?, ?, ?, NULL, 'photo', ?, ?, 'restaurants', "
                "'family', ?, 'verified', ?)",
                ("Cucina Calandra",
                 "Fairfield, NJ",
                 "@littlelocalmagic",
                 "tt_7715289574284610829.jpg",
                 40.87442, -74.3011,
                 "Cucina Calandra (216 US-46, inside the Best "
                 "Western Plus Fairfield Executive Inn) has "
                 "turned into a full Grinch-themed Christmas "
                 "pop-up restaurant and bar for the holidays — "
                 "Whoville decorations everywhere, themed "
                 "cocktails, photo ops with the Grinch and "
                 "character dining on select dates. The holiday "
                 "pop-up runs through January 14. Julia "
                 "(@littlelocalmagic) found it: \"There's an "
                 "entire Grinch-themed restaurant in NJ.\" Video "
                 "by @littlelocalmagic (Julia | Little Local "
                 "Magic — NJ food, travel & local finds).",
                 datetime.now(timezone.utc).isoformat()),
            )
            add_entry_video(
                conn, _cc_cur.lastrowid, _cc_url,
                "/static/img/tt_7715289574284610829.jpg")
        conn.commit()
