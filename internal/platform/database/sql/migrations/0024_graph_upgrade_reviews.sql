ALTER TABLE routing.resource_authorities DROP CONSTRAINT resource_authorities_kind_check;
ALTER TABLE routing.resource_authorities ADD CONSTRAINT resource_authorities_kind_check
 CHECK(kind IN ('road','road_section','metadata','saved_route','routing_control','graph_upgrade'));
CREATE TABLE routing.graph_upgrade_jobs (
 id uuid PRIMARY KEY REFERENCES routing.resource_authorities(id),
 source_set text NOT NULL CHECK(source_set ~ '^[0-9a-f]{64}$'),
 source_review bigint NOT NULL CHECK(source_review>0),
 target_set text NOT NULL CHECK(target_set ~ '^[0-9a-f]{64}$'),
 target_review bigint NOT NULL CHECK(target_review>0),
 target_catalog text NOT NULL CHECK(target_catalog ~ '^[0-9a-f]{64}$'),
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','cancelled','complete')),
 generation integer NOT NULL DEFAULT 1 CHECK(generation BETWEEN 1 AND 8),
 delegated_until timestamptz NOT NULL,
 CHECK(source_set<>target_set)
);
CREATE TABLE routing.graph_upgrade_items (
 job_id uuid NOT NULL REFERENCES routing.graph_upgrade_jobs(id),
 resource_id uuid NOT NULL REFERENCES routing.resource_authorities(id),
 kind text NOT NULL CHECK(kind IN ('road_section','saved_route','routing_control')),
 source_revision bigint NOT NULL CHECK(source_revision>0),
 source_sha256 text NOT NULL CHECK(source_sha256 ~ '^[0-9a-f]{64}$'),
 state text NOT NULL DEFAULT 'review_required' CHECK(state IN ('review_required','matched','quarantined','history_retained')),
 result_revision bigint,
 PRIMARY KEY(job_id,resource_id)
);
CREATE TABLE routing.graph_upgrade_decisions (
 job_id uuid NOT NULL,
 resource_id uuid NOT NULL,
 generation integer NOT NULL,
 decision text NOT NULL CHECK(decision IN ('accept','quarantine','retain')),
 reason text NOT NULL CHECK(octet_length(reason) BETWEEN 1 AND 1024),
 result_revision bigint NOT NULL CHECK(result_revision>0),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(job_id,resource_id),
 FOREIGN KEY(job_id,resource_id) REFERENCES routing.graph_upgrade_items(job_id,resource_id)
);
GRANT SELECT,INSERT ON routing.graph_upgrade_jobs,routing.graph_upgrade_items,routing.graph_upgrade_decisions TO maps_routing;
GRANT UPDATE(state,generation) ON routing.graph_upgrade_jobs TO maps_routing;
GRANT UPDATE(state,result_revision) ON routing.graph_upgrade_items TO maps_routing;
