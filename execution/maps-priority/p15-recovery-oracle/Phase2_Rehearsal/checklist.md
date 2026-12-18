# Phase 2 checklist

- [ ] The soak session says the Maps VM is clear; `docker ps` on the VM shows no `maps.p13-oracle`/`maps.p14-oracle`
      container; `python3 scripts/deploy/stack.py verify` passes.
- [x] R7 (reuse of customers 489/490 and the Dev OTP lookup) confirmed by the user, 18 Dec 2026 (`INPUT-DECISIONS.md`).
- [ ] Public paths read from the live `GET /api/v1/release/bootstrap` (through Cloudflare): one content-addressed style and
      one populated z14 tile. Written once into `bounds.json` `public_paths`, committed, before the run.
- [ ] Phase 3 steps 1-19 run as a rehearsal RUN. Every receipt written; record `record.py RUN --check` output here.
- [ ] Measured: dump time, `database_restored_s`, time from the viewer's last activity to the Variant B matrix (K1),
      reconcile time per scope, Martin restart count, public probe statuses throughout.
- [ ] Any script fault fixed in Phase 1 tooling with a test and a killed mutant before Phase 3; frozen bounds unchanged
      except `public_paths`.
