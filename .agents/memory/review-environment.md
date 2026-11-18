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

Native review fixtures must use architecture-specific immutable image pins
and their actual source/artifact hashes, not the original host's receipts.
Rust database clients may require their own explicit CA flag even when a
libpq connection URL already supplies a CA path; retain full TLS verification.

**Why:** the imported review originated on macOS/ARM but runs here on
Linux/AMD64. Reusing architecture pins or assuming identical PostgreSQL client
options caused repeated fixture setup failures unrelated to product behavior.

**How to apply:** check the exact native client's supported TLS options and
platform manifest before rebuilding a fixture. Never replace real workers
with mocks or weaken certificate checks to make review setup pass.
