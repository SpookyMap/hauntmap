// =====================================================================
// EPISODE FRAME — games built like canon episodes (Dan, Dec 16, 2026,
// design directive #2). ONE shared frame every game wears:
//
//   1. STORY-FIRST ENTRY — a ~5-second, skippable mission brief from
//      Pip (grid alert / radio transmission register) that plays
//      BEFORE the game's own first screen: brief -> play.
//   2. BUILT-IN STINGER — a ~5-second, skippable post-credits tease
//      at a run's end: either a flickering silhouette of an
//      unrevealed Guardian (SILHOUETTE ONLY — no name, no face, no
//      role tag; reveal discipline is hard law) or an encrypted-
//      coordinate card pointing at the next Tuesday drop.
//   3. CROSS-GAME CONTINUITY — the GuardianStanding data layer below:
//      one localStorage record every game on this origin reads and
//      writes, so standing earned in one game is visible to the next.
//
// ADOPTION (see templates/_episode_frame.html for the snippet): a
// game sets window.EpisodeFrameConfig = { game, brief, stingers }
// and loads this file. Text lives in that per-game config, never in
// code, so Brick Stack / Glow Breaker / the quiz adopt the frame by
// pasting the snippet and writing their two lines — no code changes.
//
// SKIN: the frame wears the HOST PAGE's palette. It reads the same
// CSS vars the both-brand games already define (--acc, --acc2,
// --gold, --ink, --muted, --line, --panel, --glow, --btn-ink), with
// HauntMap-ember fallbacks, so on Aurora pages (html.mq) it renders
// pine-teal and on HauntMap pages ember with no per-brand code.
//
// ---------------------------------------------------------------------
// GuardianStanding — the continuity contract (data layer, v1 LOCAL).
//
//   localStorage key: "guardian-standing-v1" (one record per origin,
//   shared by every game/profile surface on the site):
//     {
//       v: 1,
//       quiz: null | { guardian: "santa"|"krampus"|"scrooge"|
//                      "dedmoroz"|"befana", at: ISO string },
//       allegiance: null | "warden" | "arbiter",
//       allegianceAt: null | ISO string,
//       goldenNightVariants: [variantId, ...],
//       arena: { cleared: 0, champ: false, unlocked: [fighterId, ...] },
//       intercepts: [rewardId, ...],
//       updatedAt: ISO string
//     }
//
//   (a) GOLDEN NIGHT VARIANTS — the Golden Night build (separate, in
//       flight) records a variant unlock by calling
//         GuardianStanding.unlockGoldenVariant("<variantId>")
//       variantId is the slug THAT build defines (e.g. a character
//       slug + its golden variant suffix). Idempotent; returns true
//       only when newly added. Readers use .hasGoldenVariant(id) /
//       .get().goldenNightVariants. FLAG for the server step: on the
//       account side these belong with the Sack — quest_sack rows
//       (or a profiles.standing_golden_variants JSON column) written
//       by the Golden Night capture flow itself, so the local list
//       is a device mirror, not the record of truth.
//   (b) VERSUS SIDING — the Warden vs. Arbiter poll calls
//         GuardianStanding.setAllegiance("warden" | "arbiter")
//       (null clears). Both are revealed Guardians; naming them in
//       this API is fine. A change fires the event below so any
//       surface already on screen can re-render.
//   (c) ARENA — Guardians: Arena keeps its own progress key
//       (guardians-arena-progress-v1) as its source of truth and
//       MIRRORS it here via GuardianStanding.syncArena({...}) on
//       every save, so the profile and future games can read Arena
//       standing without knowing the Arena's internals.
//   (d) DECRYPT INTERCEPTS — the Decrypt Terminal (/decrypt) calls
//         GuardianStanding.unlockIntercept("<rewardId>")
//       when a planted stinger code redeems server-side. Only the
//       reward id is recorded here; the reward content stays in
//       the terminal's own browser cache (decrypt-rewards-v1).
//       FLAG for the server step: like the rest of standing, these
//       belong on the account side with the Passport when Dan
//       approves that backend, so intercepts follow the member,
//       not the device.
//
//   Change notification: every write dispatches
//     window CustomEvent "guardian-standing" (detail = the record)
//   and calls any GuardianStanding.onChange(fn) subscribers. A
//   `storage` listener re-broadcasts writes from other tabs.
//
//   SERVER STEP (flagged, NOT built — needs Dan's go + backend work
//   beyond the existing Sack/profile plumbing): profiles columns
//   standing_allegiance TEXT, standing_golden_variants TEXT (JSON),
//   standing_arena TEXT (JSON), plus an authenticated
//   POST /api/standing modeled on /api/games/ghost-maze/score that
//   merges the local record server-side at sign-in. Until then
//   standing is per-device, exactly like the games' own progress.
// =====================================================================
(function () {
  "use strict";

  /* ==================== GuardianStanding ==================== */
  var LS_KEY = "guardian-standing-v1";
  var SIDES = { warden: true, arbiter: true };
  var listeners = [];

  var QUIZ_GUARDIANS = { santa: true, krampus: true, scrooge: true,
                         dedmoroz: true, befana: true };

  function blank() {
    return {
      v: 1,
      quiz: null,
      allegiance: null,
      allegianceAt: null,
      goldenNightVariants: [],
      arena: { cleared: 0, champ: false, unlocked: [] },
      intercepts: [],
      updatedAt: null
    };
  }
  function load() {
    var s = blank();
    try {
      var raw = JSON.parse(localStorage.getItem(LS_KEY) || "null");
      if (raw && typeof raw === "object") {
        if (raw.quiz && typeof raw.quiz === "object"
            && QUIZ_GUARDIANS[raw.quiz.guardian]) {
          s.quiz = { guardian: raw.quiz.guardian,
                     at: raw.quiz.at || null };
        }
        if (raw.allegiance === null || SIDES[raw.allegiance]) {
          s.allegiance = raw.allegiance;
          s.allegianceAt = raw.allegianceAt || null;
        }
        if (Array.isArray(raw.goldenNightVariants)) {
          s.goldenNightVariants = raw.goldenNightVariants.filter(function (x) {
            return typeof x === "string" && x.length > 0 && x.length <= 80;
          });
        }
        if (Array.isArray(raw.intercepts)) {
          s.intercepts = raw.intercepts.filter(function (x) {
            return typeof x === "string" && x.length > 0 && x.length <= 60;
          });
        }
        if (raw.arena && typeof raw.arena === "object") {
          s.arena = {
            cleared: Math.max(0, parseInt(raw.arena.cleared, 10) || 0),
            champ: !!raw.arena.champ,
            unlocked: Array.isArray(raw.arena.unlocked)
              ? raw.arena.unlocked.filter(function (x) { return typeof x === "string"; })
              : []
          };
        }
        s.updatedAt = raw.updatedAt || null;
      }
    } catch (e) {}
    return s;
  }
  function emit(rec) {
    try {
      window.dispatchEvent(new CustomEvent("guardian-standing", { detail: rec }));
    } catch (e) {}
    listeners.slice().forEach(function (fn) {
      try { fn(rec); } catch (e) {}
    });
  }
  function save(rec) {
    rec.updatedAt = new Date().toISOString();
    try { localStorage.setItem(LS_KEY, JSON.stringify(rec)); } catch (e) {}
    emit(rec);
    return rec;
  }

  var Standing = {
    get: function () { return load(); },

    /* Quiz result — the clearance scan writes its Guardian here
       (Operative Dossier, Dec 16, 2026) so the dossier card can
       show the assigned Guardian without re-asking the quiz.
       Only the five revealed Guardians are valid keys. */
    setQuizResult: function (guardian) {
      if (!QUIZ_GUARDIANS[guardian]) return load();
      var rec = load();
      if (rec.quiz && rec.quiz.guardian === guardian) return rec;
      rec.quiz = { guardian: guardian,
                   at: new Date().toISOString() };
      return save(rec);
    },

    /* Versus siding — the poll's setter stub. */
    setAllegiance: function (side) {
      if (side !== null && !SIDES[side]) return load();
      var rec = load();
      if (rec.allegiance === side) return rec;
      rec.allegiance = side;
      rec.allegianceAt = side ? new Date().toISOString() : null;
      return save(rec);
    },

    /* Golden Night variants — the Golden Night build's setter. */
    unlockGoldenVariant: function (variantId) {
      if (typeof variantId !== "string" || !variantId) return false;
      var rec = load();
      if (rec.goldenNightVariants.indexOf(variantId) >= 0) return false;
      rec.goldenNightVariants.push(variantId);
      save(rec);
      return true;
    },
    hasGoldenVariant: function (variantId) {
      return load().goldenNightVariants.indexOf(variantId) >= 0;
    },

    /* Decrypt Terminal intercepts — the terminal marks a reward
       here when a planted code redeems (Dec 16, 2026). The reward
       CONTENT lives in the terminal's own browser cache; this list
       is the standing-level fact that the intercept was recovered,
       so the profile/Passport can show it later. Idempotent;
       returns true only when newly added. */
    unlockIntercept: function (rewardId) {
      if (typeof rewardId !== "string" || !rewardId) return false;
      var rec = load();
      if (rec.intercepts.indexOf(rewardId) >= 0) return false;
      rec.intercepts.push(rewardId);
      save(rec);
      return true;
    },
    hasIntercept: function (rewardId) {
      return load().intercepts.indexOf(rewardId) >= 0;
    },

    /* Arena mirror — the Arena calls this on every progress save. */
    syncArena: function (arena) {
      if (!arena || typeof arena !== "object") return load();
      var rec = load();
      rec.arena = {
        cleared: Math.max(0, parseInt(arena.cleared, 10) || 0),
        champ: !!arena.champ,
        unlocked: Array.isArray(arena.unlocked) ? arena.unlocked.slice() : []
      };
      return save(rec);
    },

    onChange: function (fn) {
      if (typeof fn === "function") listeners.push(fn);
    }
  };
  window.addEventListener("storage", function (ev) {
    if (ev.key === LS_KEY) emit(load());
  });
  window.GuardianStanding = Standing;

  /* ==================== Episode frame overlays ==================== */
  var CSS = [
    ".ef-root{position:fixed;inset:0;z-index:9990;display:flex;align-items:center;justify-content:center;",
    "background:rgba(3,5,14,.82);backdrop-filter:blur(3px);padding:18px;",
    "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;",
    "color:var(--ink,#fdf1e3);-webkit-tap-highlight-color:transparent}",
    ".ef-card{position:relative;width:100%;max-width:520px;overflow:hidden;text-align:left;",
    "background:var(--panel,rgba(32,16,58,.95));border:1.5px solid var(--line,rgba(255,170,90,.38));",
    "border-radius:18px;box-shadow:0 0 40px var(--glow,rgba(255,154,61,.16)),inset 0 0 60px rgba(0,0,0,.4);padding:22px 22px 18px}",
    ".ef-card:before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.5;",
    "background:repeating-linear-gradient(0deg,rgba(255,255,255,.028) 0 1px,transparent 1px 3px)}",
    ".ef-kicker{font-size:11px;font-weight:900;letter-spacing:.22em;text-transform:uppercase;color:var(--acc,#ff9a3d)}",
    ".ef-kicker .ef-blink{animation:efBlink 1.1s steps(1) infinite}",
    "@keyframes efBlink{0%,60%{opacity:1}61%,100%{opacity:.15}}",
    ".ef-from{display:flex;align-items:center;gap:11px;margin-top:14px}",
    ".ef-from img{width:44px;height:44px;border-radius:50%;object-fit:cover;object-position:50% 12%;",
    "border:2px solid var(--line,rgba(255,170,90,.38));box-shadow:0 0 14px var(--glow,rgba(255,154,61,.16))}",
    ".ef-from .ef-who{font-weight:900;letter-spacing:.14em;font-size:13.5px;text-transform:uppercase}",
    ".ef-from .ef-chan{font-size:11px;color:var(--muted,#c9b3d9);letter-spacing:.08em;text-transform:uppercase;margin-top:1px}",
    ".ef-sig{margin-left:auto;display:flex;align-items:flex-end;gap:2.5px;height:18px;flex:none}",
    ".ef-sig i{display:block;width:3.5px;border-radius:2px;background:var(--acc,#ff9a3d);animation:efSig 1s ease-in-out infinite}",
    ".ef-sig i:nth-child(1){height:6px}.ef-sig i:nth-child(2){height:13px;animation-delay:-.3s}",
    ".ef-sig i:nth-child(3){height:18px;animation-delay:-.6s}.ef-sig i:nth-child(4){height:9px;animation-delay:-.15s}",
    "@keyframes efSig{0%,100%{transform:scaleY(.55)}50%{transform:scaleY(1)}}",
    ".ef-line{font-size:16.5px;line-height:1.55;margin-top:14px;animation:efIn .5s ease both}",
    ".ef-line.ef-l2{animation-delay:.55s;color:var(--muted,#c9b3d9);font-size:15px}",
    "@keyframes efIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}",
    ".ef-cursor{display:inline-block;width:9px;height:17px;margin-left:5px;vertical-align:-3px;",
    "background:var(--acc,#ff9a3d);animation:efBlink 1s steps(1) infinite}",
    ".ef-actions{display:flex;gap:10px;margin-top:20px;flex-wrap:wrap;align-items:center}",
    ".ef-primary{border:none;cursor:pointer;border-radius:999px;padding:13px 30px;font-size:14.5px;font-weight:900;",
    "letter-spacing:.1em;text-transform:uppercase;color:var(--btn-ink,#2a1503);",
    "background:linear-gradient(90deg,var(--acc,#ff9a3d),var(--acc2,#ffb35c));box-shadow:0 6px 22px var(--glow,rgba(255,154,61,.16))}",
    ".ef-primary:active{transform:scale(.97)}",
    ".ef-skip{border:none;background:none;cursor:pointer;color:var(--muted,#c9b3d9);font-size:12.5px;font-weight:800;",
    "letter-spacing:.1em;text-transform:uppercase;padding:10px 6px}",
    ".ef-skip:hover{color:var(--acc,#ff9a3d)}",
    ".ef-progress{height:3px;border-radius:99px;background:rgba(255,255,255,.13);margin-top:16px;overflow:hidden}",
    ".ef-progress i{display:block;height:100%;width:0;border-radius:99px;background:var(--acc,#ff9a3d)}",
    /* stinger */
    ".ef-stinger .ef-card{text-align:center;background:rgba(5,6,16,.96)}",
    ".ef-stinger .ef-kicker{text-align:center}",
    ".ef-sil{display:flex;justify-content:center;margin-top:10px}",
    ".ef-sil svg{width:150px;height:196px;filter:drop-shadow(0 0 22px var(--glow,rgba(255,154,61,.16))) drop-shadow(0 0 3px rgba(0,0,0,.9));",
    "animation:efFlicker 2.6s linear infinite}",
    "@keyframes efFlicker{0%,100%{opacity:.94;transform:none}7%{opacity:.35}9%{opacity:.88}22%{opacity:.55;transform:translateX(.6px)}",
    "24%{opacity:.95;transform:none}39%{opacity:.3}41%{opacity:.82}57%{opacity:.62}59%{opacity:.96}74%{opacity:.42;transform:translateX(-.6px)}76%{opacity:.9;transform:none}88%{opacity:.58}90%{opacity:.93}}",
    ".ef-coords{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:clamp(19px,5.4vw,27px);",
    "font-weight:700;letter-spacing:.14em;color:var(--gold,#ffd23e);margin-top:20px;animation:efFlicker 3.4s linear infinite}",
    ".ef-stinger .ef-line{text-align:center;font-size:17px}",
    ".ef-sub{text-align:center;color:var(--muted,#c9b3d9);font-size:12.5px;letter-spacing:.14em;text-transform:uppercase;margin-top:10px;font-weight:800}",
    ".ef-tap{text-align:center;margin-top:14px;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--muted,#c9b3d9);opacity:.75}",
    ".ef-syslink{display:block;text-align:center;margin-top:16px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;",
    "font-size:12px;font-weight:700;letter-spacing:.16em;color:var(--acc,#ff9a3d);text-decoration:none;",
    "animation:efBlink 2.8s steps(1) infinite}",
    ".ef-syslink:hover{text-decoration:underline}",
    "@media (prefers-reduced-motion: reduce){.ef-sil svg,.ef-coords,.ef-sig i,.ef-line{animation:none!important}}"
  ].join("");

  var styleDone = false;
  function injectStyle() {
    if (styleDone) return;
    styleDone = true;
    var st = document.createElement("style");
    st.id = "ef-style";
    st.textContent = CSS;
    document.head.appendChild(st);
  }
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* A generic cloaked figure — hood up, no face, no props, no marks.
     It is deliberately NOBODY: no horns, no staff, no hat, nothing
     that points at any Guardian, revealed or not. */
  var SILHOUETTE_SVG =
    '<svg viewBox="0 0 200 260" aria-hidden="true" focusable="false">' +
    '<path fill="#04040a" d="M100 14c-23 0-36 20-37 41-.6 13-4 21-12 30C38 100 31 146 27 246h146c-4-100-11-146-24-161-8-9-11-17-12-30-1-21-14-41-37-41z"/>' +
    '<ellipse cx="100" cy="58" rx="21" ry="27" fill="#000"/>' +
    '<path fill="rgba(255,255,255,.05)" d="M63 55c1-21 14-41 37-41-14 2-30 16-33 41-1 12-4 20-10 28 4-8 6-17 6-28z"/>' +
    "</svg>";

  function mount(html) {
    injectStyle();
    var root = document.createElement("div");
    root.innerHTML = html;
    var el = root.firstChild;
    document.body.appendChild(el);
    return el;
  }
  function runOverlay(el, seconds, onDone) {
    var done = false;
    var bar = el.querySelector(".ef-progress i");
    var started = Date.now();
    var total = Math.max(1, seconds) * 1000;
    var raf = null;
    function tick() {
      var pct = Math.min(100, (Date.now() - started) / total * 100);
      if (bar) bar.style.width = pct + "%";
      if (pct < 100) raf = requestAnimationFrame(tick);
    }
    if (bar) raf = requestAnimationFrame(tick);
    var timer = setTimeout(finish, total);
    function finish() {
      if (done) return;
      done = true;
      clearTimeout(timer);
      if (raf) cancelAnimationFrame(raf);
      document.removeEventListener("keydown", onKey, true);
      if (el.parentNode) el.parentNode.removeChild(el);
      if (typeof onDone === "function") onDone();
    }
    function onKey(ev) { if (ev.key === "Escape") finish(); }
    document.addEventListener("keydown", onKey, true);
    return { el: el, finish: finish };
  }

  function showBrief(cfg, onDone) {
    cfg = cfg || {};
    var html =
      '<div class="ef-root ef-brief" role="dialog" aria-modal="true" aria-label="Mission briefing">' +
      '<div class="ef-card">' +
      '<div class="ef-kicker"><span class="ef-blink">&#9679;</span> ' + esc(cfg.kicker || "GRID ALERT") + "</div>" +
      '<div class="ef-from"><img src="' + esc(cfg.avatar || "/static/img/pip-tech.jpg") + '" alt="">' +
      '<div><div class="ef-who">' + esc(cfg.from || "Pip") + '</div>' +
      '<div class="ef-chan">' + esc(cfg.channel || "Guardian Channel · Live") + "</div></div>" +
      '<div class="ef-sig"><i></i><i></i><i></i><i></i></div></div>' +
      '<p class="ef-line ef-l1">' + esc(cfg.line1 || "") + "</p>" +
      '<p class="ef-line ef-l2">' + esc(cfg.line2 || "") + '<span class="ef-cursor"></span></p>' +
      '<div class="ef-actions"><button type="button" class="ef-primary">' + esc(cfg.cta || "Begin") + "</button>" +
      '<button type="button" class="ef-skip">Skip briefing</button></div>' +
      '<div class="ef-progress"><i></i></div>' +
      "</div></div>";
    var ov = mount(html);
    var ctl = runOverlay(ov, cfg.seconds || 6, onDone);
    ov.querySelector(".ef-primary").addEventListener("click", ctl.finish);
    ov.querySelector(".ef-skip").addEventListener("click", ctl.finish);
    var btn = ov.querySelector(".ef-primary");
    if (btn && btn.focus) btn.focus({ preventScroll: true });
    return ctl;
  }

  /* Planted-key reveal (Decrypt Terminal, Dec 16, 2026): a coords
     stinger whose config carries revealB64 keeps scrambling, then
     RESOLVES — for a few seconds the static settles into a legible
     signal key a watcher can catch — then fades back to ENCRYPTED
     before the stinger ends. The key ships base64'd in the game
     config: it is meant to be SEEN on screen, never read out of the
     terminal (validation there is server-side regardless). */
  function armKeyReveal(el, cfg, seconds) {
    var timers = [];
    var key = "";
    try { key = atob(cfg.revealB64 || ""); } catch (e) { key = ""; }
    if (!el || !key) return timers;
    var glyphs = "0123456789▓░#";
    function scramble() {
      var s = "";
      for (var i = 0; i < 17; i++) {
        s += (i === 5 || i === 13) ? "·" : glyphs[Math.floor(Math.random() * glyphs.length)];
      }
      el.textContent = s.slice(0, 5) + "°N " + s.slice(5, 12) + " " + s.slice(12) + "°W";
    }
    scramble();
    var iv = setInterval(scramble, 90);
    timers.push(iv);
    var total = Math.max(1, seconds) * 1000;
    timers.push(setTimeout(function () {
      clearInterval(iv);
      el.style.animation = "none";
      el.textContent = "KEY · " + key;
    }, total * 0.36));
    timers.push(setTimeout(function () {
      el.style.animation = "";
      el.textContent = (cfg.coords || "██.████° N · ██.████° W") + " · ENCRYPTED";
    }, total * 0.86));
    return timers;
  }

  function showStinger(cfg, onDone) {
    cfg = cfg || {};
    var visual = cfg.kind === "coords"
      ? '<div class="ef-coords">' + esc(cfg.coords || "██.████° N · ██.████° W") + "</div>"
      : '<div class="ef-sil">' + SILHOUETTE_SVG + "</div>";
    var html =
      '<div class="ef-root ef-stinger" role="dialog" aria-modal="true" aria-label="Tease">' +
      '<div class="ef-card">' +
      '<div class="ef-kicker"><span class="ef-blink">&#9679;</span> ' + esc(cfg.kicker || "SIGNAL FRAGMENT") + "</div>" +
      visual +
      '<p class="ef-line">' + esc(cfg.line || "") + "</p>" +
      (cfg.sub ? '<div class="ef-sub">' + esc(cfg.sub) + "</div>" : "") +
      /* Decrypt Terminal v2 (Dec 16, 2026): a coords stinger is a
         signal, and the signal's glyph is a door — clicking it
         goes straight to the terminal instead of dismissing. */
      (cfg.kind === "coords"
        ? '<a class="ef-syslink" href="/decrypt">// SYS.OVERRIDE — OPEN THE TERMINAL</a>'
        : "") +
      '<div class="ef-progress"><i></i></div>' +
      '<div class="ef-tap">Tap to continue</div>' +
      "</div></div>";
    var ov = mount(html);
    var syslink = ov.querySelector(".ef-syslink");
    if (syslink) {
      syslink.addEventListener("click", function (ev) {
        ev.stopPropagation();
      });
    }
    var revealTimers = [];
    if (cfg.kind === "coords" && cfg.revealB64) {
      revealTimers = armKeyReveal(ov.querySelector(".ef-coords"), cfg, cfg.seconds || 5);
    }
    function clearReveal() {
      revealTimers.forEach(function (t) { clearTimeout(t); clearInterval(t); });
      revealTimers = [];
    }
    var ctl = runOverlay(ov, cfg.seconds || 5, function () {
      clearReveal();
      if (typeof onDone === "function") onDone();
    });
    ov.addEventListener("click", function () { clearReveal(); ctl.finish(); });
    return ctl;
  }

  var Frame = {
    showBrief: showBrief,
    showStinger: showStinger,
    /* Config-driven helpers — the path the snippet in
       templates/_episode_frame.html sets up. */
    briefFromConfig: function (onDone) {
      var cfg = window.EpisodeFrameConfig || {};
      return showBrief(cfg.brief || {}, onDone);
    },
    stingerFromConfig: function (kind, onDone) {
      var cfg = window.EpisodeFrameConfig || {};
      var s = (cfg.stingers || {})[kind] || {};
      return showStinger(s, onDone);
    },
    boot: function () {
      var cfg = window.EpisodeFrameConfig || {};
      if (!cfg.brief) return;
      if (cfg.briefOncePerSession && cfg.game) {
        var key = "ef-brief-seen-" + cfg.game;
        try {
          if (sessionStorage.getItem(key)) return;
          sessionStorage.setItem(key, "1");
        } catch (e) {}
      }
      showBrief(cfg.brief, cfg.onBriefDone || null);
    }
  };
  window.EpisodeFrame = Frame;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { Frame.boot(); });
  } else {
    Frame.boot();
  }
})();
