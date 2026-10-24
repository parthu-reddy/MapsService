# Current session and private-state recovery (P05-W05)

`make session-recovery-test` exercises actual HTTPS BFF/Keycloak/PostGIS with
small synthetic resources. `python3 scripts/e2e/session_recovery.py` runs rendered
recovery exercises against an owned fixture using the production Account and
SessionProvider components. The fixture's operator fault buttons and document
previews are test-only; they are not a product permission-management UI or map.

SessionController polls every five seconds with a three-second total deadline,
including current-account and registered resource probes. Private state clears
within eight seconds in a visible responsive document. Hidden/offline documents
clear immediately and focus/pageshow recheck access. Suspended browser processes
cannot guarantee timers; content already delivered cannot be retracted remotely.
Polling counts as activity under the existing five-minute idle policy; absolute
expiry remains at most fifteen minutes and never slides. No refresh token exists.

Owning feature adapters must register synchronous map/source/search/form cleanup
and an authenticated probe that requires the current private grant (a public projection returning
200 is insufficient), use privateRead for private I/O, and
never place private responses in persistent storage, service workers or URLs.
privateRead bounds requests, aborts and fences responses from older generations.
Permission denial/unavailability hides state conservatively. Independent public
assets remain available. Test drafts live only in tab memory, hidden after loss
of access; same-account recovery requires reopening the currently allowed item without
navigating away. Full-page sign-in discards the in-memory draft.
Changing accounts cannot reveal another account's draft. Closing/reloading the
tab discards the draft. No automatic public save or mutation retry occurs.

BFF.AccountActive is trusted constructor wiring configured before requests when
mounting a domain adapter, using access.Store.Active or equivalent current
authority. Identity-only deployments can omit it. A disabled account invalidates
the existing cookie; re-enabling requires login. Database failures return an
unavailable error, never anonymous authority. Each domain operation independently
locks and checks current actor/resource authority through commit. No permission
or response cache is introduced; all shared private delivery remains no-store.
Local signer-policy failure fails closed. After successful OIDC login the BFF
retains no provider token and does not require live issuer introspection for
each read: provider outage alone allows existing locally verified unexpired
sessions under current local policy/account/grants. Login/key discovery fails
closed. Provider-only disable is not an application revoke; operators must update
the application's actor authority (issuer+subject). Distributed sessions, provider
account synchronization and recovery fencing remain separate work.

Full map/overlay/edit/search adapters, organisation switching, restored-security
reconciliation, physical devices, actual-source rights and production acceptance
remain open. Default binaries still mount no protected domain adapter or release.
