-- Any signed-in account may save its own places (user decision, 23 December 2026).
-- Its first save adds it here with the defaults, an unapproved viewer. The service
-- still cannot choose a role, approve, block or unblock an account.
ALTER TABLE spatial.actor_authorities ALTER COLUMN role SET DEFAULT 'viewer';
GRANT INSERT(issuer,subject) ON spatial.actor_authorities TO maps_spatial;
