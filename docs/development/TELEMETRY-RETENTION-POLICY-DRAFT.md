# Telemetry retention and access policy: adopted

Status: **adopted by the user on 25 December 2026** ([INPUT-DECISIONS.md](INPUT-DECISIONS.md)): first the 14 days for service logs, then the four parts in §6.
The 14-day job is on the server since the ship of 25 December. P15-T008 stays open until the server's crash reporter is off
([result](../../execution/maps-priority/p15-recovery-oracle/P15-T008.md)).

The "current behaviour" column is read from source and configuration on `main` `6f69fbf59`.

## 1. What is produced

| Output | Current behaviour (verified) | Rule |
|---|---|---|
| Structured service logs (Go edge, workers, routing, public tier) | JSON to stderr. Fields: operation, stage, run/request correlation, duration, safe `error_kind`. No tokens, coordinates, addresses, metadata values, SQL arguments or exception text (`docs/development/TELEMETRY.md`) | Keep this field allowlist. Any new field needs review against §3 |
| Java IdentityService / ApiGateway logs | Spring logs; correlation ID is a validated 32-hex value (`TELEMETRY.md:20`) | Same allowlist and retention as Go logs |
| Container log files | Compose caps each container's JSON log at two 5 MB files (`deploy/compose.*.json`, `max-size: 5m`, `max-file: 2`) | They stay on the server only, for 14 days (§2). There is no separate log store |
| Metrics (`GET /metrics`) | Counters and duration sums. Labels are finite enums only (service, operation, method, status class, safe code). Reset on restart; internal listener only; public proxies answer 404 | Keep. Labels never carry IDs, request IDs, users, coordinates or free text |
| Traces | No trace exporter or span store exists | None collected. Adopting tracing later needs a separate amendment |
| Diagnostic exceptions / crash dumps | No sensitive diagnostic mode; panics log no value (`TELEMETRY.md`) | No raw exception capture and no diagnostic capture in production |
| Engineering evidence (`evidence/`, `execution/`) | Owned synthetic fixtures; archived under `EVIDENCE-ARCHIVE.md` | Out of scope: never mixed with production telemetry |

## 2. Retention

| Class | Retention | Deletion |
|---|---|---|
| Ordinary application and access logs | **14 days, on the server only (adopted)** | `scripts/deploy/log_age.py`, daily and at every deploy: removes older lines from every container of the stack. Up to 15 days between two runs. Docker's limit of 10 MB a container also stays |
| Security/audit events (sign-in, refusal classes, publication, grant and release changes) | Those in the database and the security journal: no limit for now. Those in a service log: 14 days, like the log | The journal entries of records get their 2 years with the deletion jobs of the [publication policy](PUBLICATION-MODERATION-POLICY-DRAFT.md); the limit for the rest is settled then |
| Metrics | Not kept: live counters only, no store | They start again with each restart |
| Diagnostic captures, crash reports included | Not kept | No service makes any. The operating system's crash reporter is turned off by `scripts/deploy/host_setup.py`; **not yet run on the server** |
| Backups of telemetry | None. Telemetry is not backed up | — |

## 3. Never retained in any output

Tokens, cookies, CSRF values, OTPs, passwords and keys; raw private coordinates, route geometry and GPS traces;
addresses and search text from protected users; private metadata values; SQL text and arguments; raw upstream or
exception messages.

## 4. Access

Only the operator of the server reads the logs. Nobody else does, including developers, editors and publishers. Reading is not itself logged, as there is no log store.

## 5. How P15-T008 checks this

Exercise private routes, addresses, metadata and induced errors on the owned stack with unique synthetic canaries.
Scan every Go and Java service output and the metrics export for the canaries. Assert that metric labels are from the
finite sets. Then show **on the server, with its own logs as the only store,** that retention and access match §2 and §4.

## 6. The four parts accepted second

The user was first told only "keeps them for 14 days on the server". The rest was then listed for them with a recommendation each, and they accepted these
the same day: security events without a limit for now; only the operator reads the logs, and reading is not logged; metrics and diagnostic captures are
not kept; P15-T008 is judged on the server with its own logs.

Not covered by the 14 days: the operating system's own journal on the server (sign-ins to the machine, Docker's messages; at most 500 MB, no age limit).
