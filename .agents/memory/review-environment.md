---
name: Review environment constraints
description: Non-obvious access and toolchain behavior encountered in the imported Replit review environment.
---

The GitHub integration can attach successfully while its connection credentials
are withheld from the JavaScript sandbox. An already authenticated `gh`
command may still work through the workspace's supported GitHub access.

**Why:** an attached connection returned no usable connection object, whereas
the workspace could fetch the private PR and its metadata through `git` and
`gh`. Reconnecting unnecessarily would not address withheld credentials.

**How to apply:** after confirming the integration handle and connector slug,
use existing authenticated tooling when available. Never inspect or extract
tokens, credential files or environment secrets as a workaround.

The imported environment may set `GOSUMDB=off`, which prevents verification
of an automatically downloaded Go toolchain. A command-scoped
`GOSUMDB=sum.golang.org` allowed the exact declared toolchain to download and
verify without changing project version requirements.

**Why:** the first Go invocation failed on disabled checksum verification,
not on an unavailable declared toolchain.

**How to apply:** distinguish this environment failure from a product failure.
Keep checksum verification enabled; do not downgrade the module's Go version
or silently substitute the host toolchain.
