# Phase 5: mistakes and improvements

## Result

Seconds on staging. The first two columns are the deploys before this phase.

| Part | `8080496b7` | `8fbb93fc1`, web only | First with the new code | App only | No change | Caddyfile | Rollback of `public` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Secrets, both passes | 101 | 56 | 7 | 8 | 8 | 8 | 8 |
| Restarts (`up`) | 49 | 48 | 69 | 45 | 3 | 18 | 38 |
| Public checks | 55 | 57 | 12 | 9 | 8 | 9 | 9 |
| Map checks | 62 | 61 | 20 | 10 | 11 | 9 | 10 |
| **Whole deploy** | **280** | **238** | **121** | **83** | **42** | **57** | **77** |
| Services restarted | 12 | 12 | 13, all | edge, spatial, routing, gateway, proxy | none | proxy | public, gateway, proxy |

- The first deploy restarted everything because no container had its label yet. Its restarts took longer than before (69 s against 49 s): services now start in waves, each
  after the ones it follows. That happens again only when nearly everything changes.
- `secrets` varied between 29 and 72 s because the CA key search hashed 132,912 small files: 26 s from disk, 3.8 s from memory, measured one after the other. It now reads
  only files of the key's exact size.

## Mistakes

- **The rollback did not work, and only the real one showed it.** The deploy asked the registry for every image. The registry's clean-up had deleted the earlier `public`, which the server
  still held. The fault is older than this phase. Only missing images are asked for now, and the test sandbox has a registry that holds nothing (CP-137).
- **The new tests would have stopped every ship.** They passed alone, but the deploy group of the preflight has 240 s and was at 171 s already. The first preflight on the branch
  showed it. The group now runs its files four at a time: 79 s (CP-138).
- **Too much at once on this Mac.** A preflight beside three planted-defect runs and another session's browsers reached a load of 67, and the preflight timed out without
  showing anything. Two runs at a time, and the preflight alone.
- **Two subagents shared one scratch folder.** One ran the other's edit script and rewrote `stack.py` in the wrong worktree; it was restored. Give each its own folder (CP-139).
- **A check could stay true after a broken read.** `map:glyphs` was set before the ranges were read. A range that never answered left it true. It is now set last.
- **A pin change of `tools` alone was not noticed** by the old rule, so its migrations would have been skipped. `migrations_applied` now compares the image.
- **One planted defect of P5.4 survived** its first full run: no test broke the release request. The agent had reported its tests, not the defects.
- **A second container of a service was never tested.** A later cross-check of the phase replaced "each container is current" with "one is", and every test still passed. The code was
  right; it now has a test and a planted defect.

## Unknown

- `test_only_the_arm64_reference_counts_for_martin` failed once in a preflight on a busy Mac: git ended with 128. Twelve repeats passed. Its message is now kept.
- One no-change deploy failed because this Mac lost its network for about a minute ("Network is unreachable"). The deploy stopped and said so, and the server was untouched.

## Improvements for later phases

- `restart_reasons`, `inputs_before` and `inputs_after` in a deploy receipt say which input restarted what.
- Vault is now the largest fixed part (7 s): four values at a time, each two or more calls of the `oci` command.
- The server holds 150 images. `stack.py prune` keeps the ones a rollback needs; it was not run here.
