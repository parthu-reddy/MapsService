-- Operator-only bootstrap, run transactionally under the migration lock.
-- Capability roles have no passwords or login; deployment logins are separate.
DO $bootstrap$
DECLARE item text;
BEGIN
  IF NOT (SELECT rolsuper FROM pg_catalog.pg_roles WHERE rolname = current_user) THEN
    RAISE EXCEPTION 'bootstrap requires database operator';
  END IF;
  FOREACH item IN ARRAY ARRAY['maps_migrator','maps_relay','maps_spatial','maps_routing','maps_route_results','maps_martin','maps_ingest'] LOOP
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = item) THEN
      EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS', item);
    END IF;
    IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = item AND
      (rolcanlogin OR rolsuper OR rolcreatedb OR rolcreaterole OR rolinherit OR rolreplication OR rolbypassrls))
      OR EXISTS (SELECT FROM pg_catalog.pg_auth_members m JOIN pg_catalog.pg_roles r ON r.oid=m.member WHERE r.rolname=item)
    THEN RAISE EXCEPTION 'unsafe existing capability role'; END IF;
  END LOOP;
  EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database());
  EXECUTE format('GRANT CONNECT ON DATABASE %I TO maps_migrator, maps_relay, maps_spatial, maps_routing, maps_route_results, maps_martin, maps_ingest', current_database());
  FOREACH item IN ARRAY ARRAY['maps_migrations','spatial','routing','tiles_public','ingest','platform'] LOOP
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_namespace WHERE nspname=item) THEN
      EXECUTE format('CREATE SCHEMA %I AUTHORIZATION maps_migrator', item);
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_namespace n JOIN pg_catalog.pg_roles r ON n.nspowner=r.oid WHERE n.nspname=item AND r.rolname='maps_migrator')
    THEN RAISE EXCEPTION 'unexpected existing schema owner'; END IF;
    EXECUTE format('REVOKE ALL ON SCHEMA %I FROM PUBLIC', item);
  END LOOP;
END
$bootstrap$;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA public;
-- Maps uses postgis only. PostGIS images also install the topology and tiger geocoder extensions, whose tables are
-- readable by PUBLIC, so every capability role could read them (P15-T007 staging probe, 11 December 2026).
DROP EXTENSION IF EXISTS postgis_tiger_geocoder;
DROP EXTENSION IF EXISTS postgis_topology;
DROP EXTENSION IF EXISTS fuzzystrmatch;
-- Their home schemas are not extension members; RESTRICT refuses if anything else was put in them.
DROP SCHEMA IF EXISTS topology, tiger, tiger_data RESTRICT;
GRANT USAGE ON SCHEMA public TO maps_migrator, maps_spatial, maps_routing, maps_martin, maps_ingest;
GRANT USAGE ON SCHEMA ingest TO maps_ingest;
GRANT USAGE ON SCHEMA spatial TO maps_spatial;
GRANT USAGE ON SCHEMA routing TO maps_routing, maps_route_results;
GRANT USAGE ON SCHEMA tiles_public TO maps_martin;
-- No implicit access to future tables or functions. Explicit grants belong
-- beside each reviewed migration; PUBLIC function EXECUTE is otherwise default.
ALTER DEFAULT PRIVILEGES FOR ROLE maps_migrator REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE maps_migrator REVOKE ALL ON TABLES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE maps_migrator REVOKE ALL ON SEQUENCES FROM PUBLIC;
