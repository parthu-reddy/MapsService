# Telemetry retention and access policy — DRAFT, not adopted

Status: **draft for the user's review (27 November 2026).** Nothing here is adopted. P15-T008 needs the adopted
policy as its precondition; until the user adopts this text (or an edited version), P15-T008 stays open.

The "current behaviour" column is read from source and configuration on `main` `6f69fbf59`. The draft rules are
proposals. A row marked **gap** needs implementation after adoption, before P15-T008 can pass.

## 1. What is produced

| Output | Current behaviour (verified) | Draft rule |
|---|---|---|
| Structured service logs (Go edge, workers, routing, public tier) | JSON to stderr. Fields: operation, stage, run/request correlation, duration, safe `error_kind`. No tokens, coordinates, addresses, metadata values, SQL arguments or exception text (`docs/development/TELEMETRY.md`) | Keep this field allowlist. Any new field needs review against §3 |
| Java IdentityService / ApiGateway logs | Spring logs; correlation ID is a validated 32-hex value (`TELEMETRY.md:20`) | Same allowlist and retention as Go logs |
| Container log files | Compose caps each container's JSON log at two 5 MB files (`deploy/compose.*.json`, `max-size: 5m`, `max-file: 2`) | Production: ship to one log store. Never retain on hosts beyond this rotation |
| Metrics (`GET /metrics`) | Counters and duration sums. Labels are finite enums only (service, operation, method, status class, safe code). Reset on restart; internal listener only; public proxies answer 404 | Keep. Labels never carry IDs, request IDs, users, coordinates or free text |
| Traces | No trace exporter or span store exists | None collected. Adopting tracing later needs a separate amendment |
| Diagnostic exceptions / crash dumps | No sensitive diagnostic mode; panics log no value (`TELEMETRY.md`) | No raw exception capture in production. A time-boxed diagnostic capture needs a named approver and the expiry in §2 |
| Engineering evidence (`evidence/`, `execution/`) | Owned synthetic fixtures; archived under `EVIDENCE-ARCHIVE.md` | Out of scope: never mixed with production telemetry |

## 2. Retention (draft)

| Class | Retention | Deletion |
|---|---|---|
| Ordinary application and access logs | 14 days | Automatic expiry in the log store (**gap**: no production log store is configured) |
| Security/audit events (sign-in, refusal classes, publication, grant and release changes) | 90 days | Automatic expiry. The in-database audit journals follow the record's own retention ([publication draft](PUBLICATION-MODERATION-POLICY-DRAFT.md)) |
| Metrics | 30 days at full resolution, then deleted (no downsampled copy kept) | Automatic (**gap**: no metrics store is configured) |
| Time-boxed diagnostic captures | 72 hours at most, then deleted, with a deletion record | Manual approval and an automatic deletion job (**gap**) |
| Backups of telemetry | None. Telemetry is not backed up | — |

## 3. Never retained in any output

Tokens, cookies, CSRF values, OTPs, passwords and keys; raw private coordinates, route geometry and GPS traces;
addresses and search text from protected users; private metadata values; SQL text and arguments; raw upstream or
exception messages. Exports from the log store inherit the same rule.

## 4. Access (draft)

| Role | Access |
|---|---|
| On-call operator | Read ordinary logs and metrics for incident work. No export without a ticket |
| Security reviewer | Read security/audit events. Export only to a named incident record |
| Developers | No production log access by default. Time-boxed read access only through an approved incident |
| Everyone else, including Maps editors and publishers | None |

Every log-store read and export is itself audit-logged (**gap**: depends on the chosen log store).

## 5. How P15-T008 would check this after adoption

Exercise private routes, addresses, metadata and induced errors on the owned stack with unique synthetic canaries.
Scan every Go and Java service output and the metrics export for the canaries. Assert that metric labels are from the
finite sets. Show that the configured retention and access controls match §2 and §4 on the deployment being judged.
That last part needs the production log and metrics store, which does not exist yet. The user should decide whether
P15-T008 is judged on a deployed store or on the owned stack's configuration.

## Decisions the user needs to make

1. Adopt the retention periods in §2, or give others.
2. Adopt the access roles in §4.
3. Name the log/metrics store, or decide that P15-T008 is judged on the owned stack's configuration only.

## Recommended answer (25 December 2026)

**Adopt §2 to §4, and run without a log or metrics store for now.** The server's own container logs are then the only store. That needs these
two changes to the text, and leaves one thing to build:

- §2, ordinary logs: "on the server only, at most 10 MB a container and at most 14 days". The size limit exists; the age limit does not (**to build**: a
  daily job that removes older log lines, and a check of it at each deploy).
- §2, metrics and diagnostic captures: "not kept". Nothing collects them today, so nothing has to be built.
- §2, security events: 90 days for what the database and the security journal hold; an event that is only in the ordinary logs follows their 14 days.
  Which events those are must be read from the code before building.

A log store later (search over old logs, alerts) needs an amendment with its own access rules.
