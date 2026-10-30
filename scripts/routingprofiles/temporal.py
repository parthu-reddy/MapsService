"""Owned temporal restriction input and synthetic timezone polygon, never admission."""
import ctypes
import ctypes.util
import os
import xml.etree.ElementTree as ET


def extend(xml):
    root = ET.fromstring(xml)
    points = {91001: (77.8200, 13.1100), 91002: (77.8205, 13.1100),
              91003: (77.8225, 13.1100), 91004: (77.8230, 13.1100),
              91005: (77.8205, 13.1150), 91006: (77.8225, 13.1150)}
    for identity, (lon, lat) in points.items():
        ET.SubElement(root, 'node', id=str(identity), version='1', lon=str(lon), lat=str(lat))
    for identity, nodes, name, extra in [
        (91001, [91001, 91002], 'Temporal Approach', {}),
        (91002, [91002, 91003], 'Temporal Restricted', {'access:conditional': 'no @ (Mo 08:00-09:00)'}),
        (91003, [91003, 91004], 'Temporal Exit', {}),
        (91004, [91002, 91005, 91006, 91003], 'Temporal Bypass', {}),
    ]:
        way = ET.SubElement(root, 'way', id=str(identity), version='1')
        for node in nodes:
            ET.SubElement(way, 'nd', ref=str(node))
        for key, value in dict(highway='residential', name=name, maxspeed='30', surface='asphalt', **extra).items():
            ET.SubElement(way, 'tag', k=key, v=value)
    # Preserve reference-complete, canonical entity ordering (CP-029).
    root[:] = sorted(root, key=lambda row: ({'node': 0, 'way': 1, 'relation': 2}[row.tag], int(row.attrib['id'])))
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def timezone_database(target):
    """Use the engine image's actual SQLite/SpatiaLite API; no data downloads."""
    if os.path.exists(target):
        raise ValueError('timezone_output_exists')
    sql = ctypes.CDLL(ctypes.util.find_library('sqlite3'))
    spatial = ctypes.CDLL(ctypes.util.find_library('spatialite'))
    sql.sqlite3_open.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
    sql.sqlite3_exec.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]
    sql.sqlite3_close.argtypes = [ctypes.c_void_p]
    spatial.spatialite_alloc_connection.restype = ctypes.c_void_p
    spatial.spatialite_init_ex.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
    spatial.spatialite_cleanup_ex.argtypes = [ctypes.c_void_p]
    handle = ctypes.c_void_p()
    if sql.sqlite3_open(os.fsencode(target), ctypes.byref(handle)):
        raise ValueError('timezone_sqlite_open_failed')
    cache = spatial.spatialite_alloc_connection()
    try:
        spatial.spatialite_init_ex(handle, cache, 0)
        statements = [
            'SELECT InitSpatialMetaData(1)',
            'CREATE TABLE tz_world(TZID TEXT NOT NULL)',
            "SELECT AddGeometryColumn('tz_world','geom',4326,'MULTIPOLYGON',2)",
            "INSERT INTO tz_world(TZID,geom) VALUES('Asia/Kolkata',GeomFromText('MULTIPOLYGON(((77.5 12.8,78 12.8,78 13.3,77.5 13.3,77.5 12.8)))',4326))",
            "SELECT CreateSpatialIndex('tz_world','geom')",
        ]
        for statement in statements:
            error = ctypes.c_char_p()
            if sql.sqlite3_exec(handle, statement.encode(), None, None, ctypes.byref(error)):
                raise ValueError('timezone_sqlite_statement_failed')
    finally:
        sql.sqlite3_close(handle)
        spatial.spatialite_cleanup_ex(cache)


if __name__ == '__main__':
    import sys
    timezone_database(sys.argv[1])
