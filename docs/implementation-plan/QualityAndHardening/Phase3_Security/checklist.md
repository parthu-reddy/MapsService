# Phase 3 checklist

Live since 29 December 2026, 03:35 IST: MapsService `4324e7764` with pins `a1379c8d6`. The live page sends the headers. **Open, for the user:** the certificates (end 6 January 2027), GitHub's security settings.

The policy also refuses the statistics script that Cloudflare adds to the live page, so Cloudflare's page statistics no longer count Maps visits. The live checks name this one refusal apart. The user either switches the statistics off in Cloudflare or allows the script.

| | Item | Model |
| --- | --- | --- |
| [ ] 3.0 | User: certificates in Cloudflare; GitHub's security settings | User |
| [x] 3.1 | List what the page loads, from code and from a run; check whether any app frames the map | Opus |
| [x] 3.2 | Headers in the Caddyfile; `tests/deploy/test_security_headers.py` | Opus |
| [x] 3.3 | Built page with the policy on: map, search, directions, voice, sign-in, exports; no console refusal | Opus |
| [x] 3.4 | Database and `secrets-init`: least rights; empty start, existing volume, restart, backup, restore | Opus |
| [x] 3.5 | Vite update; build output compared | Sonnet |
| [x] 3.6 | `npm audit` and `govulncheck` in CI, with dated exceptions | Sonnet |
| [ ] 3.7 | Monthly scan of the live images (user, 29 December 2026). Scheduled; **open:** the first run on 8 January 2027, its findings read and sorted | Sonnet |
| [x] 3.8 | Keys: the whole history once, then every file in CI with the same key shapes | Sonnet |
| [x] 3.9 | Review by reading (section 5); every finding with a failing test first | Opus |
| [x] 3.10 | `validate.py 3` passes; diff read as an attacker | Opus review |
| [x] 3.11 | Ship after the user's yes; `validate.py 3 --live`; `mistakes_and_improvements.md` | Haiku |
