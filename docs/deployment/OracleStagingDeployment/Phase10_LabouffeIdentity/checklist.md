# Phase 10 checklist

- [ ] Read the merged IdentityService and ApiGateway code for the 8446 listener, the trusted client identity and the
      Maps profile; record the exact settings the edge needs (from source, not from the PR text).
- [ ] H10a: Java PRs merged and released to labouffe; 8446 ingress opened for the Maps server only.
- [ ] Certificates exchanged; `identity_reachable` green; the stand-in services removed from the production compose
      list; `expected_services` updated with its test.
- [ ] User signs in with their own labouffe account through `https://maps.labouffe.in` (user observation).
