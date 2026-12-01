# Phase 8 — human responsibility

## H8a — Origin certificate for maps.labouffe.in (Cloudflare dashboard)

1. Cloudflare → `labouffe.in` → SSL/TLS → Origin Server → **Create Certificate**.
2. Key type RSA (2048) or ECDSA, hostnames **only** `maps.labouffe.in`, validity your choice (15 years is the default).
3. Save the certificate as `maps-origin.crt` and the private key as `maps-origin.key` in
   `Phase8_CloudflareIngress/HumanResponsibility/resources/`. That folder is gitignored, so the files never enter Git.
   Cloudflare shows the key only once.
4. Tell the agent. It inspects the files, places them on the VM with the exact modes, records their SHA-256 (not their
   content) in the checklist, and then deletes the key from the Mac.

## H8b — OCI ingress, Maps account (console)

In the Maps instance's VCN security list (or NSG), add ingress TCP **443** and TCP **80**, source each Cloudflare IPv4
range from <https://www.cloudflare.com/ips-v4>. The agent gives you the exact current list.
Remove any `0.0.0.0/0` rule for 80/443 if one exists. Port 22 stays as it is.

## H8c — Optional, Cloudflare

To keep plain HTTP from reaching the origin at all, add a redirect rule for `maps.labouffe.in` only. Without it, Caddy
redirects. Zone-wide settings (minimum TLS 1.0, Always Use HTTPS off) also affect labouffe.in and are yours to change.

- **Blocks:** public access only. Phases 9 and 11 can proceed through the tunnel meanwhile.
