# Placeholder services

Kit had placeholder copy/facts rules, no placeholder *services*
registry — so agents hotlinked fake faces, sent join URLs to QR
APIs, and treated public Nominatim as generic geocoding. This
closes that. Registry: `references/placeholder-services.json`
(35 entries, checked 2026-12-21, Exa sweep). Router:
`python3 tools/placeholder_services.py list|search Q|show ID|plan CAT`.
Gate: `tools/placeholder_check.py` in detector (placeholder.*).

## Tiers (local-first, always)

0. **Local/own code** — own SVG, segno QR, Faker seeded, MSW.
   Default. No licence, no leak, deterministic.
1. **Self-host OSS** — Mailpit, Keycloak, DiceBear local,
   Photon, WireMock. Check licence (MinIO/Garage AGPL).
2. **Hosted free, dev-only** — Picsum, JSONPlaceholder,
   DummyJSON, placehold.co. Hotlink leaks IP/referrer; declare
   in PLACEHOLDER-SERVICES.md with swap trigger, swap pre-launch.
X. **Reject** — pravatar as proof (fake people), hosted QR APIs
   (encoded URL leaks), webhook.site with real payloads,
   InsightFace pretrained models commercially (non-commercial
   research licence), Unsplash Source (deprecated).

## Rules

- Every placeholder service in a project is recorded:
  service, tier, data sent, licence, swap trigger, owner
  (templates/PLACEHOLDER-SERVICES.md). Undeclared hotlink =
  detector Floor; declared dev-only = Reflex until swapped.
- Never send real names, addresses, join/payment URLs, or
  payloads to a placeholder host. QR is generated locally.
- Maps/geocoding: attribution always; public Nominatim max
  1 req/s, identifying UA/referer, cache, deliberate use only
  (its policy bars generic no-code/vibe-platform use) — prefer
  self-host Photon/Nominatim or OpenFreeMap tiles + PMTiles.
- Face search is biometric, not a placeholder: self-host only,
  explicit consent + retention + legal review, non-biometric
  fallback (event-media.md). Model licence ≠ code licence.
- Payments/auth/email placeholders are test-mode/catcher only;
  a placeholder must never fake success to a real user
  (existing form/checkout rule applies).
- Avatars: abstract/initials, never fake-person proof.
  DiceBear style licences vary per style — record the style.
- Production swap is a launch-checklist item, not a hope:
  grep the registry hosts (placeholder_check does this).
