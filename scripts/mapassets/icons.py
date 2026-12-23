"""The map's place icons: original artwork, drawn here from circles, bars, lines and polygons.

Provenance: composed for MapsService on 23 December 2026 on a 24-unit grid, from the shapes written below. No icon set,
font, image or other map's artwork was copied, traced or imported, and nothing is downloaded. The code is the artwork.

Each icon is a glyph on a bead of frosted glass in a paler or dimmer tint of its own colour: a round marker with a thin rim, like the shared `createMapPin` of
@labouffe/ui, with a sheen above, a glow below and a soft shadow, like its glass surfaces. The bead's colour is the place's family. One sheet serves both styles, so every icon is there twice: `cafe`, `cafe-dark`.
The style picks an icon with CLASSES and SHOP. `poi` is the icon of any other class.
"""
import functools
import math

CELL = 28          # units, and pixels at 1x: the 24-unit grid with room for a shadow around it
LEFT, TOP = 2, 1.4
COLUMNS = 8
DISC, RIM, DROP = 10, 10.9, 1.1
WHITE, INK = (255, 255, 255), (16, 22, 30)
# family: (bead, glyph) on the light map, then on the dark map. Every family has the same lightness and strength in OKLCH and
# only its hue differs (services is nearly grey), so no kind of place shouts over another.
FAMILIES = {
    'food': (('#f8d6c0', '#80481c'), ('#553c2b', '#f6d3bc')),
    'health': (('#fcd2d5', '#843f4a'), ('#58383c', '#faced2')),
    'transport': (('#c6e2fd', '#265b8a'), ('#2f4559', '#c2defb')),
    'shopping': (('#e7d6f7', '#674881'), ('#493c55', '#e4d3f5')),
    'services': (('#d7dfe9', '#4c596b'), ('#3d434b', '#d3dce6')),
    'leisure': (('#d2e5c5', '#446327'), ('#39482e', '#cfe2c0')),
}
# (white in the rim, strength of the shadow, of the glyph's own shadow, of the sheen) on the light and the dark map
FINISH = ((.85, .34, .1, .62), (.22, .6, .35, .3))


# Shapes are signed distances in units: negative inside, positive outside.
def dot(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def bar(x0, y0, x1, y1, r=0):
    """A filled box with corners rounded by r."""
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r

    def distance(x, y):
        dx, dy = abs(x - cx) - w, abs(y - cy) - h
        return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r
    return distance


def line(width, *points):
    """A round-ended stroke through points."""
    def distance(x, y):
        best = 1e9
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return best - width / 2
    return distance


def shape(*points):
    """A filled polygon."""
    edges = list(zip(points, points[1:] + points[:1]))

    def distance(x, y):
        inside = False
        for (ax, ay), (bx, by) in edges:
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
        return -outline(x, y) if inside else outline(x, y)
    outline = line(0, *points, points[0])
    return distance


def ring(cx, cy, r, width):
    return lambda x, y: abs(math.hypot(x - cx, y - cy) - r) - width / 2


def both(one, two):
    """Where two shapes overlap."""
    return lambda x, y: max(one(x, y), two(x, y))


def cut(taken):
    """Removes a shape from what is drawn so far."""
    return ('cut', taken)


# icon: (family, shapes in drawing order)
ICONS = {
    'poi': ('services', [dot(12, 12, 3.2)]),
    # food
    'restaurant': ('food', [line(1.1, (7.6, 6.8), (7.6, 9.6)), line(1.1, (9.3, 6.8), (9.3, 9.6)), line(1.1, (11, 6.8), (11, 9.6)),
                            line(1.2, (7.6, 9.8), (11, 9.8)), line(1.5, (9.3, 9.8), (9.3, 17)),
                            shape((14.2, 6.6), (15.8, 7.6), (16.2, 12.6), (14.2, 12.6)), line(1.5, (14.95, 12), (14.95, 17))]),
    'cafe': ('food', [bar(7, 9.6, 14.6, 15.6, 1.8), bar(7, 9.6, 14.6, 12), ring(14.8, 12, 1.9, 1.1), line(1.2, (6.8, 17.2), (15, 17.2)),
                      line(1, (9.4, 6.4), (9.4, 8)), line(1, (12.2, 6.4), (12.2, 8))]),
    'bar': ('food', [shape((7, 7.2), (17, 7.2), (12, 12.8)), line(1.3, (12, 12), (12, 16.6)), line(1.3, (9.4, 16.8), (14.6, 16.8))]),
    'bakery': ('food', [dot(9, 10.4, 2.5), dot(12, 9.6, 2.8), dot(15, 10.4, 2.5), bar(7.6, 10.6, 16.4, 16.6, 1),
                        cut(line(.9, (10.2, 12.6), (10.2, 14.6))), cut(line(.9, (13.8, 12.6), (13.8, 14.6)))]),
    # health
    'hospital': ('health', [bar(10.4, 6.8, 13.6, 17.2, .5), bar(6.8, 10.4, 17.2, 13.6, .5)]),
    'clinic': ('health', [dot(9.5, 10.3, 2.95), dot(14.5, 10.3, 2.95), shape((6.95, 11.7), (17.05, 11.7), (12, 17.3)),
                          shape((9.5, 9.6), (14.5, 9.6), (14, 13), (10, 13)), cut(line(1.1, (12, 10), (12, 13.6))),
                          cut(line(1.1, (10.2, 11.8), (13.8, 11.8)))]),
    'pharmacy': ('health', [line(5.2, (9.4, 14.6), (14.6, 9.4)), cut(both(line(3, (9.4, 14.6), (12, 12)), shape((4, 12), (12, 20), (15.6, 16.4), (7.6, 8.4)))),
                            cut(line(.9, (9.9, 9.9), (14.1, 14.1)))]),
    # transport
    'bus': ('transport', [bar(7.4, 6.8, 16.6, 15.8, 1.5), cut(bar(8.7, 8.6, 15.3, 12, .4)), cut(dot(9.4, 13.9, .75)), cut(dot(14.6, 13.9, .75)),
                          bar(8.2, 15.4, 10, 17.4, .4), bar(14, 15.4, 15.8, 17.4, .4)]),
    'car': ('transport', [shape((8.8, 7.8), (15.2, 7.8), (16.8, 11.4), (7.2, 11.4)), bar(6.6, 11, 17.4, 15, 1), cut(shape((9.5, 8.9), (14.5, 8.9), (15.4, 11), (8.6, 11))),
                          cut(dot(8.9, 13, .8)), cut(dot(15.1, 13, .8)), bar(7.3, 14.4, 9.3, 16.6, .4), bar(14.7, 14.4, 16.7, 16.6, .4)]),
    'fuel': ('transport', [bar(7.4, 6.8, 13.4, 17.2, .9), cut(bar(8.7, 8.2, 12.1, 11, .3)), line(1.1, (13.2, 12.4), (14.8, 12.4), (14.8, 15.4), (16.6, 15.4), (16.6, 10), (14.8, 8.2))]),
    'parking': ('transport', [line(2, (9.7, 7.6), (9.7, 16.8)), bar(9, 6.6, 15.8, 13.4, 3.4), bar(8.7, 6.6, 11.4, 13.4), cut(bar(10.7, 8.6, 13.8, 11.4, 1.4))]),
    'boat': ('transport', [shape((6.4, 13), (17.6, 13), (15.6, 17), (8.4, 17)), shape((11.4, 6.4), (11.4, 12.1), (7.4, 12.1)), shape((12.6, 7.8), (16.2, 12.1), (12.6, 12.1))]),
    # shopping
    'shop': ('shopping', [shape((7.6, 10), (16.4, 10), (17, 17.2), (7, 17.2)), both(ring(12, 9.6, 2.5, 1.2), bar(8, 6, 16, 10.2)),
                          cut(both(ring(12, 11.6, 2.2, 1), bar(8, 11.8, 16, 15)))]),
    'grocery': ('shopping', [line(1.3, (6.4, 7.6), (8.2, 7.6), (9.7, 13.8), (15.7, 13.8)), shape((8.6, 8.9), (17.4, 8.9), (15.9, 13), (9.6, 13)), dot(10.5, 16.3, 1.2), dot(14.9, 16.3, 1.2)]),
    # services
    'bank': ('services', [shape((12, 6.4), (17.4, 10), (6.6, 10)), bar(7.9, 10.8, 9.5, 14.8), bar(11.2, 10.8, 12.8, 14.8), bar(14.5, 10.8, 16.1, 14.8), bar(6.9, 15.4, 17.1, 17)]),
    'post': ('services', [bar(6.6, 8.2, 17.4, 16, .9), cut(line(1.1, (7, 8.9), (12, 12.9), (17, 8.9)))]),
    'school': ('services', [shape((12, 7), (18, 10.1), (12, 13.2), (6, 10.1)), shape((8.6, 12.6), (12, 14.4), (15.4, 12.6), (15.4, 15.2), (12, 16.8), (8.6, 15.2)), line(1, (17, 10.6), (17, 14.6))]),
    'library': ('services', [shape((6.6, 8), (11.5, 9.2), (11.5, 16.8), (6.6, 15.6)), shape((17.4, 8), (12.5, 9.2), (12.5, 16.8), (17.4, 15.6))]),
    'police': ('services', [shape((12, 6.2), (16.8, 8), (16.6, 12.4), (15, 15.4), (12, 17.8), (9, 15.4), (7.4, 12.4), (7.2, 8)), cut(line(1.3, (9.9, 11.9), (11.5, 13.5), (14.3, 10.2)))]),
    'worship': ('services', [dot(12, 11.6, 4.4), shape((12, 5.4), (14.6, 8.4), (9.4, 8.4)), bar(7.6, 11.6, 16.4, 17), cut(dot(12, 13.6, 1.8)), cut(bar(10.2, 13.6, 13.8, 17.4))]),
    'hotel': ('services', [line(1.4, (6.9, 8), (6.9, 16.2)), bar(6.9, 12.4, 17.3, 14.8), line(1.4, (17.1, 13.4), (17.1, 16.2)), bar(10.6, 9.4, 17.6, 13, 1.4), dot(8.9, 10.8, 1.1)]),
    'toilets': ('services', [dot(9, 7.9, 1.3), bar(7.5, 9.7, 10.5, 14, .8), bar(8.1, 12, 9.9, 17.2, .4), dot(15, 7.9, 1.3), shape((14.2, 9.7), (15.8, 9.7), (17.3, 14.2), (12.7, 14.2)), bar(14.1, 13, 15.9, 17.2, .4)]),
    # leisure
    'park': ('leisure', [dot(12, 9.4, 3), dot(9.4, 11.6, 2.5), dot(14.6, 11.6, 2.5), bar(9.4, 10.4, 14.6, 14.1), line(1.5, (12, 13.6), (12, 17.2))]),
    'sport': ('leisure', [dot(12, 12, 5.2), cut(both(ring(5.6, 12, 4.6, 1), dot(12, 12, 5.2))), cut(both(ring(18.4, 12, 4.6, 1), dot(12, 12, 5.2)))]),
    'stage': ('leisure', [bar(6.6, 8.2, 17.4, 15.8, .8), cut(dot(6.6, 12, 1.4)), cut(dot(17.4, 12, 1.4)), cut(shape((10.6, 9.9), (14.2, 12), (10.6, 14.1)))]),
    'sight': ('leisure', [shape(*[(12 + r * math.sin(k * math.pi / 5), 12.3 - r * math.cos(k * math.pi / 5)) for k in range(10) for r in [5.9 if k % 2 == 0 else 2.6]])]),
}
# icon: the tile classes it stands for. The style's icon-image is a match over these; any other shop:* is SHOP.
SHOP = 'shop'
CLASSES = {
    'restaurant': ['amenity:restaurant', 'amenity:fast_food', 'amenity:food_court'],
    'cafe': ['amenity:cafe', 'shop:tea', 'shop:coffee'],
    'bar': ['amenity:bar', 'amenity:pub', 'amenity:biergarten', 'amenity:nightclub', 'shop:alcohol', 'shop:wine'],
    'bakery': ['shop:bakery', 'shop:pastry', 'shop:confectionery', 'amenity:ice_cream'],
    'hospital': ['amenity:hospital'],
    'clinic': ['amenity:clinic', 'amenity:doctors', 'amenity:dentist', 'amenity:health_post', 'amenity:blood_bank', 'shop:optician'],
    'pharmacy': ['amenity:pharmacy', 'shop:chemist', 'shop:medical_supply'],
    'bus': ['amenity:bus_station'],
    'car': ['amenity:taxi', 'amenity:car_rental', 'amenity:car_wash', 'shop:car', 'shop:car_repair', 'shop:car_parts', 'shop:tyres'],
    'fuel': ['amenity:fuel', 'amenity:charging_station'],
    'parking': ['amenity:parking', 'amenity:motorcycle_parking', 'amenity:bicycle_parking'],
    'boat': ['amenity:ferry_terminal'],
    'grocery': ['shop:supermarket', 'shop:convenience', 'shop:greengrocer', 'shop:general', 'shop:dairy', 'shop:butcher', 'shop:beverages', 'shop:kiosk', 'amenity:marketplace'],
    'bank': ['amenity:bank', 'amenity:atm', 'amenity:bureau_de_change'],
    'post': ['amenity:post_office', 'amenity:post_box'],
    'school': ['amenity:school', 'amenity:college', 'amenity:university', 'amenity:kindergarten', 'amenity:childcare', 'amenity:prep_school'],
    'library': ['amenity:library'],
    'police': ['amenity:police'],
    'worship': ['amenity:place_of_worship'],
    'hotel': ['tourism:hotel', 'tourism:hostel', 'tourism:guest_house', 'tourism:apartment', 'tourism:motel'],
    'toilets': ['amenity:toilets'],
    'park': ['leisure:park', 'leisure:garden', 'leisure:playground', 'leisure:nature_reserve'],
    'sport': ['leisure:pitch', 'leisure:sports_centre', 'leisure:stadium', 'leisure:fitness_centre', 'leisure:swimming_pool'],
    'stage': ['amenity:cinema', 'amenity:theatre', 'amenity:arts_centre', 'amenity:events_venue'],
    'sight': ['tourism:attraction', 'tourism:museum', 'tourism:viewpoint', 'tourism:artwork', 'tourism:gallery', 'tourism:zoo', 'tourism:theme_park'],
}


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def coverage(distance, x, y, scale):
    """How much of the pixel centred on (x, y) a shape covers, from its distance to the edge."""
    return max(0.0, min(1.0, .5 - distance(x, y) * scale))


def mix(one, two, share):
    return tuple(p + (q - p) * share for p, q in zip(one, two))


def glass(theme, colour, glyph, x, y):
    """The disc's colour at a point: a bead of tinted glass lit from above, with a sheen, a lit edge and a low glow."""
    shine, deep = FINISH[theme][3], INK if theme else glyph
    down = max(0.0, min(1.0, (y - 2) / 20))
    seen = mix(mix(colour, WHITE, .1), mix(colour, deep, .16), down)
    sheen = max(0.0, 1 - ((x - 12) / 7.6) ** 2 - ((y - 3.4) / 3.7) ** 2)
    seen = mix(seen, WHITE, shine * sheen)
    glow = max(0.0, 1 - ((x - 12) / 7) ** 2 - ((y - 21.6) / 4.2) ** 2)
    seen = mix(seen, WHITE, shine / 2 * glow)
    edge = max(0.0, 1 - abs(math.hypot(x - 12, y - 12) - 9.4) / .8)
    return mix(seen, WHITE, edge * shine * (1 - .75 * down))


def ink(shapes, x, y, scale):
    """How much of a pixel the glyph covers."""
    covered = 0.0
    for item in shapes:
        if isinstance(item, tuple):
            covered = min(covered, 1 - coverage(item[1], x, y, scale))
        else:
            covered = max(covered, coverage(item, x, y, scale))
    return covered


def draw(name, scale):
    """The icon as two CELL*scale square grids of straight-alpha RGBA rows: for the light and for the dark map."""
    family, shapes = ICONS[name]
    disc, rim = dot(12, 12, DISC), dot(12, 12, RIM)
    size = CELL * scale
    pictures = [[], []]
    for row in range(size):
        rows = [bytearray(), bytearray()]
        for column in range(size):
            x, y = (column + .5) / scale - LEFT, (row + .5) / scale - TOP
            solid, fill = coverage(rim, x, y, scale), coverage(disc, x, y, scale)
            # A soft shadow under the bead.
            fade = max(0.0, min(1.0, (RIM + 1.6 - math.hypot(x - 12, y - 12 - DROP)) / 3.2))
            shade = fade * fade * (3 - 2 * fade)
            glyph = ink(shapes, x, y, scale) if fill else 0
            under = ink(shapes, x, y - .7, max(1, scale / 2)) if fill else 0
            for theme, pixels in enumerate(rows):
                edge, depth, relief, _ = FINISH[theme]
                alpha = solid + shade * depth * (1 - solid)
                if alpha < 1 / 510:
                    pixels += bytes(4)
                    continue
                base, mark = map(rgb, FAMILIES[family][theme])
                body = mix(glass(theme, base, mark, x, y), INK, relief * under)
                body = mix(mix(base, WHITE, edge), mix(body, mark, glyph), fill)
                pixels += bytes(round(v) for v in mix(INK, body, solid / alpha))
                pixels.append(round(255 * alpha))
        for picture, pixels in zip(pictures, rows):
            picture.append(bytes(pixels))
    return pictures


@functools.lru_cache(maxsize=None)
def _sheet(scale):
    size = CELL * scale
    cells = [(name + suffix, picture) for name in ICONS for suffix, picture in zip(('', '-dark'), draw(name, scale))]
    lines = math.ceil(len(cells) / COLUMNS)
    blank = [bytes(4 * size)] * size
    raw = bytearray()
    for line_ in range(lines):
        pictures = [p for _, p in cells[line_ * COLUMNS:(line_ + 1) * COLUMNS]]
        pictures += [blank] * (COLUMNS - len(pictures))
        for row in range(size):
            raw.append(0)  # PNG filter: none
            for picture in pictures:
                raw += picture[row]
    places = tuple((name, i % COLUMNS * size, i // COLUMNS * size) for i, (name, _) in enumerate(cells))
    return COLUMNS * size, lines * size, bytes(raw), places


def sheet(scale):
    """(width, height, PNG scanlines, MapLibre sprite index) of every icon."""
    width, height, raw, places = _sheet(scale)
    size = CELL * scale
    return width, height, raw, {name: {'width': size, 'height': size, 'x': x, 'y': y, 'pixelRatio': scale} for name, x, y in places}
