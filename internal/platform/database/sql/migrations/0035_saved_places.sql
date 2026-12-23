-- Private saved places: Home, Work and starred points of one account. The
-- authority ledger owns identity, revision and epoch. A place is never shared,
-- published or exported, and only its present value is stored: no history of
-- where a person lives or works is kept. Archive hides a place from every read.
ALTER TABLE spatial.resource_authorities DROP CONSTRAINT resource_authorities_kind_check;
ALTER TABLE spatial.resource_authorities ADD CONSTRAINT resource_authorities_kind_check
 CHECK (kind IN ('area','metadata','saved_route','place'));
CREATE TABLE spatial.saved_places (
 id uuid PRIMARY KEY,
 resource_kind text NOT NULL DEFAULT 'place' CHECK(resource_kind='place'),
 owner_issuer text NOT NULL,
 owner_subject text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('home','work','starred')),
 label text NOT NULL CHECK(octet_length(label) BETWEEN 1 AND 64 AND btrim(label)<>'' AND label !~ '[[:cntrl:]]'),
 feature_ref text CHECK(feature_ref ~ '^osm:(node|way|relation):[1-9][0-9]{0,18}$'),
 lon double precision NOT NULL CHECK(lon BETWEEN -180 AND 180),
 lat double precision NOT NULL CHECK(lat BETWEEN -90 AND 90),
 state text NOT NULL DEFAULT 'active' CHECK(state IN ('active','archived')),
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(id,resource_kind) REFERENCES spatial.resource_authorities(id,kind)
);
-- At most one active Home and one active Work per owner. Its name is the
-- store's only source for the conflict answer.
CREATE UNIQUE INDEX saved_place_single_kind ON spatial.saved_places(owner_issuer,owner_subject,kind)
 WHERE state='active' AND kind IN ('home','work');
-- Serves the owner's active count (limit of 500) and listing.
CREATE INDEX saved_place_owner_active ON spatial.saved_places(owner_issuer,owner_subject,id) WHERE state='active';
-- The owner columns exist for the unique index, so they must equal the ledger's
-- owner, and the ledger row must stay a private draft without any grant.
CREATE FUNCTION spatial.guard_saved_place() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM spatial.saved_places p JOIN spatial.resource_authorities r ON r.id=p.id
   WHERE p.id=NEW.id AND (r.visibility<>'private' OR r.publication<>'draft'
    OR r.owner_issuer<>p.owner_issuer OR r.owner_subject<>p.owner_subject)) THEN
   RAISE EXCEPTION 'Incoherent or published saved place' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
CREATE FUNCTION spatial.refuse_place_grant() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM spatial.resource_authorities r WHERE r.id=NEW.resource_id AND r.kind='place') THEN
   RAISE EXCEPTION 'A saved place cannot be shared' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_saved_place(), spatial.refuse_place_grant() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER saved_place_consistent AFTER INSERT OR UPDATE ON spatial.saved_places
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_saved_place();
CREATE CONSTRAINT TRIGGER saved_place_authority_consistent AFTER UPDATE ON spatial.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_saved_place();
CREATE TRIGGER refuse_place_grant BEFORE INSERT OR UPDATE ON spatial.resource_grants
 FOR EACH ROW EXECUTE FUNCTION spatial.refuse_place_grant();
GRANT SELECT,INSERT ON spatial.saved_places TO maps_spatial;
GRANT UPDATE(kind,label,feature_ref,lon,lat,state,updated_at) ON spatial.saved_places TO maps_spatial;
-- The service cannot move a place to another owner or delete it. Routing, Martin,
-- ingestion and PUBLIC receive nothing.
