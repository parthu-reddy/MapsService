# Phase 6 human checklist

- [x] H6a GitHub secrets CHECKOUT_TOKEN, OCIR_USERNAME, OCIR_TOKEN, PACKAGES_TOKEN on MapsService — provided
      (user, 1 Dec; names verified with `gh secret list -R parthu-reddy/MapsService`, values never read)
- [x] H6a push identity in tenancy ramky1107 (group image-publishers, user github-actions-pusher, policy
      maps-registry-publish) — provided (user, 1 Dec)
- [x] H6a approval to commit and push the Phase 6 work to MapsService main — provided (user, 1 Dec: "Yes, commit and
      push"; pushed as 57627e79b)
- [x] H6a pull-only user, policy and token in ramky1107, logged in on the Maps VM — provided (user, 1 Dec:
      maps-vm-puller with the read-repos policy; `scripts/deploy/registry_login.py` run by the user). Verified by the
      agent the same day: root's Docker config names `hyd.ocir.io`; a pull of `maps/tools:2e53a8b4…` succeeded as
      linux/arm64; a push to `maps/pull-only-probe` was refused with "not authorized". The token was never seen.
