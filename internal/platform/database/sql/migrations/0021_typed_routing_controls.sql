ALTER TABLE routing.resource_authorities DROP CONSTRAINT resource_authorities_kind_check;
ALTER TABLE routing.resource_authorities ADD CONSTRAINT resource_authorities_kind_check CHECK(kind IN ('road','road_section','metadata','saved_route','routing_control'));
CREATE TABLE routing.control_epoch (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 epoch bigint NOT NULL DEFAULT 1 CHECK(epoch>0)
);
INSERT INTO routing.control_epoch DEFAULT VALUES;
CREATE TABLE routing.controls (
 id uuid PRIMARY KEY REFERENCES routing.resource_authorities(id),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 approved_revision bigint,
 CHECK(approved_revision IS NULL OR approved_revision=current_revision)
);
CREATE TABLE routing.control_revisions (
 control_id uuid NOT NULL REFERENCES routing.controls(id),
 revision bigint NOT NULL CHECK(revision>0),
 state text NOT NULL CHECK(state IN ('draft','approved','withdrawn')),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(encode(sha256(canonical_document),'hex')=document_sha256),
 graph_release text NOT NULL,
 profile_release text NOT NULL,
 profile text NOT NULL CHECK(profile IN ('car','truck','bicycle','pedestrian')),
 valid_from timestamptz NOT NULL,
 valid_until timestamptz NOT NULL CHECK(valid_until>valid_from),
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 approver_issuer text,
 approver_subject text,
 catalog_sha256 text NOT NULL,
 compiled_sha256 text,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(control_id,revision),
 FOREIGN KEY(graph_release,profile_release,catalog_sha256) REFERENCES routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject),
 FOREIGN KEY(approver_issuer,approver_subject) REFERENCES routing.actor_authorities(issuer,subject),
 CHECK(state<>'approved' OR (approver_subject IS NOT NULL AND (author_issuer,author_subject)<>(approver_issuer,approver_subject) AND compiled_sha256 ~ '^[0-9a-f]{64}$'))
);
ALTER TABLE routing.controls ADD FOREIGN KEY(id,current_revision) REFERENCES routing.control_revisions(control_id,revision) DEFERRABLE INITIALLY DEFERRED;
GRANT SELECT,INSERT,UPDATE ON routing.controls TO maps_routing;
GRANT SELECT,INSERT ON routing.control_revisions TO maps_routing;
GRANT SELECT,UPDATE ON routing.control_epoch TO maps_routing;
