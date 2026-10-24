-- A section review and its exact source/target catalogs accompany the new
-- immutable section revision in the same authority/audit/outbox transaction.
CREATE TABLE routing.road_rebinding_reviews (
 section_id uuid NOT NULL,
 revision bigint NOT NULL,
 source_revision bigint NOT NULL CHECK(source_revision>0 AND source_revision<revision),
 target_graph text NOT NULL,
 target_profile text NOT NULL,
 target_catalog_sha256 text NOT NULL,
 decision text NOT NULL CHECK(decision IN ('accept','quarantine')),
 reason text NOT NULL CHECK(octet_length(reason) BETWEEN 1 AND 1024),
 candidate bytea CHECK(candidate IS NULL OR octet_length(candidate)<=65536),
 PRIMARY KEY(section_id,revision),
 FOREIGN KEY(section_id,revision) REFERENCES routing.road_section_revisions(section_id,revision),
 FOREIGN KEY(section_id,source_revision) REFERENCES routing.road_section_revisions(section_id,revision),
 FOREIGN KEY(target_graph,target_profile,target_catalog_sha256)
  REFERENCES routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256),
 CHECK(decision<>'accept' OR candidate IS NOT NULL)
);
CREATE TABLE routing.metadata_binding_corrections (
 record_id uuid NOT NULL,
 revision bigint NOT NULL,
 previous_section_revision bigint NOT NULL CHECK(previous_section_revision>0),
 reason text NOT NULL CHECK(octet_length(reason) BETWEEN 1 AND 1024),
 PRIMARY KEY(record_id,revision),
 FOREIGN KEY(record_id,revision) REFERENCES routing.metadata_revisions(record_id,revision)
);
GRANT SELECT,INSERT ON routing.road_rebinding_reviews,routing.metadata_binding_corrections TO maps_routing;
