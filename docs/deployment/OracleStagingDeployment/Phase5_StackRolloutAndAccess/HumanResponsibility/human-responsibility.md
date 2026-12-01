# Phase 5 — human responsibility

**Provided 1 December 2026; superseded.** The user created `maps.labouffe.in` (Cloudflare, proxied, Full (strict)).
The HTTPS work moved to [Phase 8](../../Phase8_CloudflareIngress/plan.md), whose H8a/H8b replace the steps below; the
ACME and `sslip.io` options no longer apply.

## H5 — Public access mode and hostname (needed only for HTTPS mode; tunnel mode needs nothing)

- **Decide:** whether the Maps app should be reachable at an HTTPS hostname, and which one:
  (a) a domain or subdomain you control, or
  (b) a free `sslip.io` name derived from the server address. This needs no DNS work, but Let's Encrypt rate limits are
  shared with other `sslip.io` users, so issuance can fail.
- **Decide:** which source addresses may connect (your home/office IP ranges, or anyone). The app has sign-in, but the
  public map is public by design.
- **Do (in the Oracle Cloud console, which the agent cannot reach):** in the instance's VCN security list or network
  security group, add ingress TCP 443 and TCP 80 (80 is used for the certificate challenge and the redirect) from the
  chosen sources.
- **Do, for option (a):** create an A record from the hostname to the server's public address. Do not publish an AAAA
  record (the server has no tested IPv6 ingress).
- **Output:** the hostname and allowed CIDRs, typed in chat. The agent puts them in the gitignored target file, never in
  Git.
- **Blocks:** HTTPS mode only. Tunnel access, and Phases 6–7, continue without it.
