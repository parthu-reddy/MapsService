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

## The restart rule (P5.1, decided 22 December from the source)

Compose stores a config hash on each container and prints the expected one with `config --hash '*'`. An override file generated on the server adds one label per
service, `maps.inputs`, so image, environment, definition and mounted files all end in that hash. **A service is current when its container's hash equals the expected
one.** Checked on Compose 5.8.1: a changed label gave a
new expected hash for that service only, and `up` recreated only it. P5.5 repeats this on the server's version. This replaces the global generation and its `applied-generation` file. Mounts come from `docker compose config --format json`, never from a typed list.

What goes into a service's `maps.inputs`:

1. **Read-only bind mounts:** path, inode, mode and content of every file. Under `/opt/maps/data` (gigabytes) size and modification time replace the content, and the
   sealed national and search manifests are always hashed.
2. **Read-only named volumes** (`edge_secrets`, `gateway_secrets`, `database_tls`, `martin_secrets`): their content after `secrets-init` has run. So a changed secret
   restarts exactly the services that read it, without a hand-kept list of who reads what.
3. **Compose `secrets` files:** content.
4. **Read-write mounts are state,** not inputs: `database`, `proxy_data`, `security_journal`, and Nominatim's `build/db`. A test holds exactly this list, so a new one
   must be decided on purpose.
5. **`/srv` is read live.** Caddy's `file_server` opens files on each request. Only the folder's inode counts, and `configure` updates files inside it: new files first,
   `index.html` after its assets, stale files last. **A web-only deploy restarts nothing.**

**Who follows a restart.** A service is also recreated when one it names in `depends_on` or in an environment URL is recreated, repeatedly until nothing is added. Both lists
come from the resolved Compose file. `secrets-init` is not followed: rule 2 covers it. The gateway's Java client can keep an old address, so this is not left to
chance. An application change therefore restarts edge, spatial, routing, gateway and proxy. The database, Martin, `public`, `assets`, Valhalla, Nominatim and `release` stay up.

**Sending files.** `configure` sends only what differs. `web` is updated in place as above; `public-maps`, `map-assets` and `release` are each swapped whole only when they
changed; files in `repo/deploy` are replaced one at a time, because three of them are mounted by inode.

**Secrets.** One pass per deploy. Its eight Vault values are looked up and fetched four at a time instead of one after another. Refusals, formats and file modes stay.

**Cases the tests must cover:** each mounted file changed, replaced with the same bytes, or removed; a rotated secret of each volume; a rollout that stopped half way (the
next one must finish it, since no "applied" marker can lie); a container recreated by hand; a missing label; a container running an old image; the first rollout, when no
label exists; a new service; a service whose dependency was recreated; migrations running when nothing restarts.

**Risks.** A service that should restart but does not: this is the 1 December fault again. The mount list is therefore read from the Compose files, not typed by hand, and
the validation compares what each running container sees with what was deployed.
