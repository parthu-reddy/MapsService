# Phase 8 human checklist

- [x] H8a origin certificate and key uploaded to `resources/` — provided. Local verification found issuer
      `CloudFlare Origin SSL Certificate Authority`, SAN only `maps.labouffe.in`, validity 2 December 2026 through
      28 November 2041, and a matching private key. SHA-256: certificate
      `64fa008e143d5a9582149630e050d7ae46fe3959912c56c18b3b9660efd6061d`; key
      `49060f0fe33f19bb10ec1992ee083a9b95fc740d83e2ab953430ca5df79b7505`.
      Agent installation run `ba4473677362243a` succeeded; the Mac private-key copy was deleted afterward, while the
      certificate remains in `resources/`.
- [x] H8b OCI ingress 443/80 from Cloudflare ranges only — provided in the default security list for `vcn-maps`
      (`ocid1.securitylist.oc1.ap-hyderabad-1.aaaaaaaapflizwz22yqk2on5shek6g6aluqyiscblkuhdkal6n2ttnm4lrsa`):
      stateful TCP 80/443 for all 15 pinned Cloudflare IPv4 ranges, no `0.0.0.0/0` on those ports, SSH unchanged.
- [x] H8c hostname redirect rule (optional) — not requested; Caddy owns the HTTP-to-HTTPS redirect. DNS is proxied,
      TLS mode is Full (strict), and zone-wide Always Use HTTPS remains off so `labouffe.in` is unaffected.
