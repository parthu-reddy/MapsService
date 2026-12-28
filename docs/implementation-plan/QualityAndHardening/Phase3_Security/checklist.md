# Phase 3 checklist

| | Item | Model |
| --- | --- | --- |
| [ ] 3.0 | User: certificates in Cloudflare; decision C; GitHub's security settings | User |
| [ ] 3.1 | List what the page loads, from code and from a run; check whether any app frames the map | Opus |
| [ ] 3.2 | Headers in the Caddyfile; `tests/deploy/test_security_headers.py` | Opus |
| [ ] 3.3 | Built page with the policy on: map, search, directions, voice, sign-in, exports; no console refusal | Opus |
| [ ] 3.4 | Database and `secrets-init`: least rights; empty start, existing volume, restart, backup, restore | Opus |
| [ ] 3.5 | Vite update; build output compared | Sonnet |
| [ ] 3.6 | `npm audit` and `govulncheck` in CI, with dated exceptions | Sonnet |
| [ ] 3.7 | Weekly scan of the live images; first run read, findings sorted | Sonnet |
| [ ] 3.8 | Keys: the whole history once, then every file in CI with the same key shapes | Sonnet |
| [ ] 3.9 | Review by reading (section 5); every finding with a failing test first | Opus |
| [ ] 3.10 | `validate.py 3` passes; diff read as an attacker | Opus review |
| [ ] 3.11 | Ship after the user's yes; `validate.py 3 --live`; `mistakes_and_improvements.md` | Haiku |
