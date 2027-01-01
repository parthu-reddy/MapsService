-- A copy of the places of the Food Delivery platform that a customer can visit and book: public, slow facts only.
-- No price, free time, booking or person. Every edge reads it; whichever asks first keeps it up to date.
CREATE TABLE spatial.business_places (
 place_id uuid PRIMARY KEY,
 kind text NOT NULL CHECK(kind ~ '^[A-Z][A-Z_]{0,31}$'),
 name text NOT NULL CHECK(char_length(name) BETWEEN 1 AND 200),
 categories text[] NOT NULL CHECK(cardinality(categories)<=50),
 lon double precision NOT NULL CHECK(lon BETWEEN -180 AND 180),
 lat double precision NOT NULL CHECK(lat BETWEEN -90 AND 90),
 time_zone text NOT NULL CHECK(char_length(time_zone) BETWEEN 1 AND 64),
 hours jsonb NOT NULL CHECK(jsonb_typeof(hours)='array'),
 open_place_id text CHECK(char_length(open_place_id)<=120)
);
-- One row: how far the copy is, and when it was last known to be right.
CREATE TABLE spatial.business_places_state (
 one boolean PRIMARY KEY DEFAULT true CHECK(one),
 last_number bigint NOT NULL DEFAULT 0 CHECK(last_number>=0),
 revision bigint NOT NULL DEFAULT 0,
 asked_at timestamptz NOT NULL DEFAULT 'epoch',
 heard_at timestamptz NOT NULL DEFAULT 'epoch',
 whole_at timestamptz NOT NULL DEFAULT 'epoch',
 refused_at timestamptz
);
INSERT INTO spatial.business_places_state DEFAULT VALUES;
GRANT SELECT,INSERT,DELETE ON spatial.business_places TO maps_spatial;
GRANT UPDATE(kind,name,categories,lon,lat,time_zone,hours,open_place_id) ON spatial.business_places TO maps_spatial;
GRANT SELECT ON spatial.business_places_state TO maps_spatial;
GRANT UPDATE(last_number,revision,asked_at,heard_at,whole_at,refused_at) ON spatial.business_places_state TO maps_spatial;
