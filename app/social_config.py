"""HauntSocial / Aurora Social brand config (Dan spec, Dec 16, 2026).

ONE config per brand. Brand keys match _brand_of() in main.py:
"haunt" = HauntMap, "merryquest" = Aurora Bitfrost (Aurora).
Channels share slot IDs on both brands; only labels/theme differ.
Badge LABELS come from here; badge identity (user_badges.badge_key)
is brand-neutral and lives on the shared users table.
"""
CHANNELS = ["general", "sightings", "tips", "events"]

SOCIAL_CONFIG = {
    "haunt": {
        "brand_key": "haunt",
        "social_name": "HauntSocial",
        "accent": "#f59e0b",          # amber / pumpkin
        "accent2": "#ff7a1a",
        "bg": "#0f172a",              # dark slate
        "board_title": "Top Scouts",
        "member_noun": "Scouts",
        "channels": {
            "general": "#basecamp",
            "sightings": "#field-reports",
            "tips": "#map-intel",
            "events": "#countdown",
        },
        "reactions": ["🎃", "👻", "🔥"],
        "badges": {
            "first_checkin": "First Sighting",
            "road_warrior": "Road Warrior",
            "spotter": "Spotter",
            "day_one": "Day One",
        },
        "plus_label": "Plus",
        "pinned_poll": {
            "question": "Which haunt category deserves the spotlight this week?",
            "options": ["Haunted houses", "Home haunts", "Hayrides & trails", "Ghost tours"],
        },
    },
    "merryquest": {
        "brand_key": "merryquest",
        "social_name": "Aurora Social",
        "accent": "#34d399",          # aurora green
        "accent2": "#7dd3fc",
        "bg": "#071a1e",              # dark northern-lights
        "board_title": "Top Operatives",
        "member_noun": "Operatives",
        "channels": {
            "general": "#control-bay",
            "sightings": "#light-sightings",
            "tips": "#map-help",
            "events": "#lore-and-clues",
        },
        "reactions": ["✨", "🌌", "🔥"],
        "badges": {
            "first_checkin": "First Sighting",
            "road_warrior": "Road Warrior",
            "spotter": "Spotter",
            "day_one": "Day One",
        },
        "plus_label": "Plus",
        "pinned_poll": {
            "question": "Which display category deserves the bonus this week?",
            "options": ["Animated displays", "Music-synced shows", "Walk-throughs", "Inflatable scenes"],
        },
    },
}

def social_config(brand: str) -> dict:
    return SOCIAL_CONFIG.get(brand) or SOCIAL_CONFIG["haunt"]
