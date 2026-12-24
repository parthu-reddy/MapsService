# Telemetry retention and access policy: 14 days adopted, the rest still a draft

Status: **the user adopted on 25 December 2026 that service logs are kept for 14 days on the server** ([INPUT-DECISIONS.md](INPUT-DECISIONS.md)).
The parts listed under "Not yet accepted" are still proposals, and P15-T008 stays open until they are settled.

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
| Ordinary application and access logs | **14 days, on the server only (adopted)** | `scripts/deploy/log_age.py`, daily and at every deploy: removes older lines from every container of the stack. Up to 15 days between two runs. Docker's limit of 10 MB a container also stays |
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

## Not yet accepted

The user was told only "keeps them for 14 days on the server". These parts of the draft say more, and wait for an answer:

1. **Security events for 90 days (§2),** then deleted. Longer than the 14 days they were told. Today nothing is deleted from the database or the security journal.
   Recommended: keep these without a limit for now, and settle it together with the audit entries of the publication policy.
2. **Who may read the logs (§4),** and that every reading is itself logged. Recommended: only the operator of the server; reading is not logged without a log store.
3. **No store for metrics and no diagnostic captures (§2).** Nothing collects them today. Recommended: say "not kept".
4. **Where P15-T008 is judged (§5).** Recommended: on the server, with its own logs as the only store.

Not covered by the 14 days: the operating system's own journal on the server (sign-ins to the machine, Docker's messages; at most 500 MB, no age limit).
