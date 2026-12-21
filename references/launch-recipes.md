# Forms / analytics / deploy recipes (marketing site)

Human picks providers at intake; recipes are provider-neutral shapes,
never a default stack. Placeholder endpoint = labelled, never fake
success (components.js enforces).

## Forms backend
Forms ship wired to labelled placeholder endpoints
(`data-endpoint="/api/..." data-placeholder-endpoint="true"` + visible
placeholder note) with real status handling in components.js/app.js —
an unconfigured backend returns a real error status, never fake
success. Standard placeholder routes: `/api/leads` (hero capture),
`/api/contact`, `/api/applications`, `/api/notify`,
`/api/auth/sign-in|sign-up|reset`. Provider pick replaces the URL
(or implements the route); the contract stays:
- Request: POST FormData, `Accept: application/json`; honeypot field
  `company_website` (hidden, must stay empty) on public forms.
- 2xx `{message?}` — success; message shown verbatim (localised by
  server), form reset except auth. Redirect-after-login is the
  auth provider's job, not the form handler's.
- 422 `{errors:{field:message}}` — fields get `aria-invalid`, first
  invalid field focused, localised summary shown.
- 429 — rate-limited message. Other 4xx/5xx — status + server
  `message` if present. Network failure and 15s timeout are distinct
  messages. Submit button disabled while sending.
- Static host form service (host-native forms / form endpoint SaaS):
  point `data-endpoint` at its POST URL; same contract if it can
  return JSON, status-only otherwise. Test live submission + spam
  control + privacy notice before launch gate.
- Own endpoint (chosen stack): POST handler validates server-side
  (client validation is UX only), stores/sends, 2xx only on real
  success; rate-limit + honeypot check; never log passwords.
- Auth: provider picked at intake (hosted auth / framework auth /
  own service with a vetted library); never roll own password
  storage. Reset endpoint always answers 2xx-shaped (no account
  enumeration) once real. Until then auth pages are UI + placeholder
  endpoint, labelled in the page.

## Analytics
- `window.kitTrack(name, data)` + `[data-event]` clicks are wired;
  define `window.__KIT_ANALYTICS__` with the picked provider's call.
  No provider = console placeholder, labelled. Consent before
  non-essential tracking; events list agreed with human, no PII.

## Deploy
- Static: build = copy scaffold output; any static host; HTTPS,
  custom domain + DNS, redirects (www/apex, /ar/), 404 page wired,
  cache headers for assets, rollback = previous deploy.
- Verify after deploy: launch_check on built output, screenshot.py
  desktop+mobile, form live test, analytics event received.
  Unrun = UNVERIFIED, stated at launch gate.
