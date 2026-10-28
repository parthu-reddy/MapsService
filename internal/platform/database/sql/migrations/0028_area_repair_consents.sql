-- Explicit repair acceptance is immutable provenance for one canonical area
-- revision. Ordinary area documents and prior application consumers are intact.
CREATE TABLE spatial.area_repair_consents (
 area_id uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 input_sha256 text NOT NULL CHECK(input_sha256 ~ '^[0-9a-f]{64}$'),
 preview_sha256 text NOT NULL CHECK(preview_sha256 ~ '^[0-9a-f]{64}$'),
 reason_code text NOT NULL CHECK(reason_code='explicit_topology_repair'),
 PRIMARY KEY(area_id,revision),
 FOREIGN KEY(area_id,revision) REFERENCES spatial.area_revisions(area_id,revision)
);
GRANT SELECT,INSERT ON spatial.area_repair_consents TO maps_spatial;
-- No UPDATE, DELETE, PUBLIC or cross-domain grants. The existing revision,
-- authority, receipt, redacted audit and outbox commit remains one transaction.
