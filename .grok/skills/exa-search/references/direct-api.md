# Exa search — direct API + references

Loaded on demand from `exa-search` SKILL.md only when the helper
route is unavailable.

## Direct API (if the helper is unavailable)

`POST https://api.exa.ai/search` and `POST https://api.exa.ai/contents`
with headers `x-api-key: $EXA_API_KEY` and
`Content-Type: application/json`. Search takes
`{query, numResults, type, contents:{highlights:true}}` (content
options nested under `contents`); contents takes
`{urls:[...], text:{maxCharacters:N}}` (options at top level).
Use an honest `User-Agent`; default Python user-agents are refused
by Exa's Cloudflare rules before the API sees the request.

## Websites

- [Exa search docs](https://exa.ai/docs/search/quickstart) for search
  types, parameters, and output shapes. Fetch when helper behaviour
  contradicts this skill, and report any staleness to the user.
- [Exa contents docs](https://exa.ai/docs/contents/quickstart) for
  extraction options and per-URL statuses.
- [Exa dashboard](https://dashboard.exa.ai/api-keys) to create or
  revoke an API key.

## Alternatives for better results

- Compare Exa results with built-in search when the answer is
  consequential or the sources disagree, and prefer primary sources
  over either engine's ranking.
- Fetch the strongest result pages directly (contents) when search
  highlights are thin, instead of running more searches.
