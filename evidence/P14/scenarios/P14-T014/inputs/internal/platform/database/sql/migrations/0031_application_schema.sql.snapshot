-- Read-only build identity for serving startup. The owner resolves the private
-- ledger; service roles receive no ledger/schema mutation or SQL-text access.
CREATE VIEW platform.application_schema AS
 SELECT version,name,sha256 FROM maps_migrations.versions;
REVOKE ALL ON platform.application_schema FROM PUBLIC;
GRANT SELECT ON platform.application_schema TO maps_spatial;
