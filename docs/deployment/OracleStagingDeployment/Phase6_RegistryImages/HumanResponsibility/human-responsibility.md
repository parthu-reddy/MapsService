# Phase 6 — human responsibility

## H6a — Registry credentials (the agent cannot create Oracle auth tokens or GitHub secrets)

- **Done (GitHub, 1 Dec):** `parthu-reddy/MapsService` has `CHECKOUT_TOKEN` (rotated fine-grained PAT covering the private
  repositories), `OCIR_USERNAME` (`axboggo7hxqm/github-actions-pusher`), `OCIR_TOKEN` and `PACKAGES_TOKEN`. The
  pusher is in the `image-publishers` group of tenancy `ramky1107`, under policy `maps-registry-publish`.
- **Done (1 Dec):** the Phase 6 files are on MapsService `main` (`57627e79b`, foundation-checks passed), and the agent
  dispatched `publish-images` at your request.
- **Done (Oracle, 1 Dec):** the pull-only user `maps-vm-puller` (tenancy `ramky1107`) with `read repos`, logged in on the
  Maps VM by the user through `python3 scripts/deploy/registry_login.py`. The agent verified that a pull works and a
  push is refused (checklist).
- **Blocked:** Phase 6 and everything after it, until the items above were done. Nothing is open here now.
