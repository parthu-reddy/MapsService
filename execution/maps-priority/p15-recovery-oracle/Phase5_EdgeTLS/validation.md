# Phase 5 validation

1. `edge_drill.py` passes:
   - every generated URL is `https://maps.labouffe.in/...` or an allow-listed attribution host;
   - http redirects permanently to the same path and query;
   - none of the eight foreign-target probes redirects off the host;
   - an immutable asset answers 304 to its strong ETag;
   - a range answers an exact 206 (or an identical full 200);
   - every cookie is Secure, HttpOnly, SameSite and Path=/;
   - the certificate names the host and has more than 30 days left.
2. Renewal: every internal leaf has a new serial and a later `notAfter`, and `stack.py verify` passes afterwards.
3. Invalid TLS (if R9 is approved): 526 through Cloudflare for public and protected paths, never a 2xx; recovery within
   the measured outage; `stack.py verify` passes.
4. The alert assertion is open until R8. P15-T020 cannot pass with it open.
