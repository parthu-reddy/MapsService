# Phase 5: restart only what changed

**Goal.** A normal deploy takes 2.5 minutes or less and leaves the database, search and routing running when they did not change.

## Evidence

- Every publishing deploy recreated all 13 containers. The rollout computes **one** fingerprint over all mounted files, and any change forces every service.
- That rule exists for a good reason. Compose does not notice a changed mounted file, and on 1 December a running edge kept an old setting and refused every sign-in.
- One ship's deploy: secrets 76 s and 38 s, starting services 54 s, image pull 14 s, some 25 short calls of 0.2 to 1.3 s each, and the untimed work from phase 1.
- Restarts have a cost after the deploy too. [MapTileLatency phase 3](../../MapTileLatency/Phase3_GatewayColdStart/plan.md) shows a restarted gateway using more CPU
  in its first minutes. A gateway that is not restarted stays warm.

## Design

1. **One fingerprint per service**, over exactly the files that service mounts (content and inode, as now) and the secrets it reads. It is given to Compose as a label in an
   override file generated on the server, so Compose itself recreates the services whose image, definition or mounted files changed. `compose.production.json` stays
   unchanged, because 11 current receipts pin it.
2. **Order is kept:** database, bootstrap and migrations, Martin, then the rest. Migrations still run on every rollout. Services that depend on a recreated one are
   checked for health as now.
3. **One secrets pass per deploy.** `up` reuses the pass the same deploy just made. `stack.py up` on its own still makes one. The search for stray copies of the CA key
   stays, once per deploy, running beside the image pull.
4. **One SSH connection** shared by a deploy's calls, with its socket in a private folder and closed at the end.
5. **Public checks side by side,** a few at a time, reusing connections and staying well under the gateway's 100 requests a second per client. Every check stays.

**Risks.** A service that should restart but does not: this is the 1 December fault again. The mount list is therefore read from the Compose files, not typed by hand, and
the validation compares what each running container sees with what was deployed.
