INSERT INTO spatial.engineering_fixtures VALUES (
 '00000000-0000-4000-8000-000000000101','synthetic','Synthetic private area',1,
 public.ST_GeomFromText('POLYGON((1 1,2 1,2 2,1 2,1 1))',4326),'{"fixture":"spatial-private"}'
) ON CONFLICT (id) DO NOTHING;
INSERT INTO routing.engineering_fixtures VALUES (
 '00000000-0000-4000-8000-000000000201','synthetic','Synthetic private path',1,
 public.ST_GeomFromText('LINESTRING(1 1,2 2)',4326),'{"fixture":"routing-private"}'
) ON CONFLICT (id) DO NOTHING;
INSERT INTO tiles_public.engineering_fixtures VALUES (
 '00000000-0000-4000-8000-000000000301','synthetic','Synthetic public area',1,
 public.ST_GeomFromText('POLYGON((1 1,2 1,2 2,1 2,1 1))',4326)
) ON CONFLICT (id) DO NOTHING;
