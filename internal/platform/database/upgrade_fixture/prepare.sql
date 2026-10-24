-- Test-only owned rehearsal, never embedded in maps-db or applied to user data.
CREATE TABLE spatial.upgrade_policy(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton), minimum_app integer NOT NULL CHECK(minimum_app IN (1,2)));
INSERT INTO spatial.upgrade_policy VALUES(true,1);
CREATE TABLE spatial.upgrade_content(id integer PRIMARY KEY,label text NOT NULL,revision integer NOT NULL DEFAULT 1,owner text NOT NULL,payload jsonb NOT NULL);
CREATE TABLE spatial.upgrade_history(id integer NOT NULL,revision integer NOT NULL,payload jsonb NOT NULL,PRIMARY KEY(id,revision));
CREATE TABLE spatial.upgrade_checkpoint(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),last_id integer NOT NULL);
INSERT INTO spatial.upgrade_checkpoint VALUES(true,0);
GRANT SELECT ON spatial.upgrade_policy TO maps_spatial;
GRANT SELECT,INSERT,UPDATE ON spatial.upgrade_content TO maps_spatial;
GRANT SELECT,INSERT ON spatial.upgrade_history TO maps_spatial;
