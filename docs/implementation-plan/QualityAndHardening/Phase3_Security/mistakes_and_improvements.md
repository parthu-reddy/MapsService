# Phase 3: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The page policy also refused the statistics script that Cloudflare adds on the way. No local run could show it, because the script is not in the page we build. | Check a page policy on the live address as well, and list what the network in between adds. |
| A container made read-only broke the tools that copy files into it. | Before taking a right away, search for every script that uses it (CP-179). |
| `govulncheck` reports a fault of a package that is imported but never called. | Read "imported" and "called" apart. Only a called fault stops the build; an accepted one needs a reason and an end date in `config/security/accepted-go-findings.json`. |

What worked: each protection was first seen to fail with the protection taken away.

Open, for the user: the certificates, the weekly image scan and GitHub's security settings.
