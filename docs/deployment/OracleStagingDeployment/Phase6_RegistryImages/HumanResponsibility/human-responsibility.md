# Phase 6 — human responsibility

## H6a — Registry credentials (the agent cannot create Oracle auth tokens or GitHub secrets)

- **Done (GitHub, 1 Dec):** `parthu-reddy/MapsService` has `CHECKOUT_TOKEN` (rotated fine-grained PAT covering the private
  repositories), `OCIR_USERNAME` (`axboggo7hxqm/github-actions-pusher`), `OCIR_TOKEN` and `PACKAGES_TOKEN`. The
  pusher is in the `image-publishers` group of tenancy `ramky1107`, under policy `maps-registry-publish`.
- **Done (1 Dec):** the Phase 6 files are on MapsService `main` (`57627e79b`, foundation-checks passed), and the agent
  dispatched `publish-images` at your request.
- **Do (Oracle, Maps tenancy `ramky1107`, `Default` domain; not the labouffe tenancy):**
  1. Create a group `image-pullers` and a user `maps-vm-puller` in it. The user needs no console password and no API
     keys.
  2. Add a policy: `Allow group 'Default'/'image-pullers' to read repos in tenancy`. `read repos` allows pulling only;
     a push from the VM must be refused.
  3. Create an auth token for `maps-vm-puller`. The registry login name is `axboggo7hxqm/maps-vm-puller`.
- **Then:** in your own terminal, run `python3 scripts/deploy/registry_login.py`. It opens SSH to the Maps VM and runs
  `sudo docker login hyd.ocir.io -u axboggo7hxqm/maps-vm-puller` (compose runs as root), which prompts you for the token. The token never passes
  through the agent, Git, a log or chat. The agent then verifies a pull works and a push is refused.
- **Blocks:** Phase 6 and everything after it.
