-- The digest is a server-held pointer to the initiating relay. Older jobs
-- remain accessible through the current person path and cannot be delegated.
ALTER TABLE spatial.delivery_jobs
 ADD COLUMN initiating_relay text CHECK(initiating_relay ~ '^[0-9a-f]{64}$');
REVOKE UPDATE ON spatial.delivery_jobs FROM maps_spatial;
GRANT UPDATE(state,result,result_type,result_epoch) ON spatial.delivery_jobs TO maps_spatial;
