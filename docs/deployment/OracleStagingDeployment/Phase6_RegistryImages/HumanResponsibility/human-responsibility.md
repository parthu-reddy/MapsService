# Phase 6 — human responsibility

## H6a — Registry credentials (the agent cannot create Oracle auth tokens or GitHub secrets)

- **Done (GitHub, 1 Dec):** `parthu-reddy/MapsService` has `CHECKOUT_TOKEN` (rotated fine-grained PAT covering the private
  repositories), `OCIR_USERNAME` (`axboggo7hxqm/github-actions-pusher`), `OCIR_TOKEN` and `PACKAGES_TOKEN`. The
  pusher is in the `image-publishers` group of tenancy `ramky1107`, under policy `maps-registry-publish`.
- **Allow the commit and push** of the Phase 6 files to MapsService `main`. The workflow must exist on `main`, and it
  publishes only a commit whose `foundation-checks` passed. Nothing is committed without your word.
- **Do (Oracle, Maps tenancy `ramky1107`, `Default` domain; not the labouffe tenancy):**
  1. Create a group `image-pullers` and a user `maps-vm-puller` in it. The user needs no console password and no API
     keys.
  2. Add a policy: `Allow group 'Default'/'image-pullers' to read repos in tenancy`. `read repos` allows pulling only;
     a push from the VM must be refused.
  3. Create an auth token for `maps-vm-puller`. The registry login name is `axboggo7hxqm/maps-vm-puller`.
- **Then:** run the one command the agent gives you in your own terminal. It opens SSH to the Maps VM and runs
  `docker login hyd.ocir.io -u axboggo7hxqm/maps-vm-puller`, which prompts you for the token. The token never passes
  through the agent, Git, a log or chat. The agent then verifies a pull works and a push is refused.
- **Blocks:** Phase 6 and everything after it.
