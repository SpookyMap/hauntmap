# Unlock media — drop-in contract (Dan's character trailers/GIFs)

This directory is **not web-served**. It sits outside `static/` and the
`/media` mount on purpose: the only door to these bytes is the
owner-gated route `GET /sack/unlock-video/{slug}`, which streams a
file solely to a signed-in player who has captured that character,
and only on/after that character's reveal day.

## How to add a character's unlock visual

Drop ONE file per character here, named by the character's slug:

    unlock_media/<slug>.mp4     (preferred)
    unlock_media/<slug>.gif     (accepted — either plugs into the slot)

Slugs are the site's character slugs, e.g.:

    santa-claus  krampus  ded-moroz  ebenezer-scrooge  la-befana  pip
    dasher  dancer  prancer  vixen  comet  cupid  donner  blitzen
    tiny-tim  christmas-caroler  yule-tomte  …

Per Dan's delivery spec (Nov 19, 2026): MP4 or GIF, ~8–10s, square
1:1, no text/watermarks. If both `<slug>.mp4` and `<slug>.gif` exist,
the MP4 wins. The moment a file lands here, the owner's Sack card
gains a "▶ Watch my unlock" button — no code change needed. Delete
the file and the button disappears.

Already dropped in (Dan's Nov 19, 2026 deliveries, renamed to slug
convention): santa-claus.gif, krampus.gif, ded-moroz.gif,
ebenezer-scrooge.gif, la-befana.gif (from la-befana-v2.gif).
