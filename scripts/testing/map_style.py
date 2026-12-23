#!/usr/bin/env python3
"""The map style's checks: is every label readable, and does nothing on the map compete with a route?

  python3 scripts/testing/map_style.py [--bundle DIR] [--package DIR]

DIR (--bundle) is an asset bundle, as scripts/mapassets/build.py writes it. Without it, both styles are the national layers
build.py makes from its named values. The Maps accent is read from the pinned @labouffe/ui package's theme.

style_contrast: at zooms 10, 14 and 17 every label's text is at least 4.5:1 against its halo, the land and every fill it can
sit on, and its halo is at least 1 px. The route line is at least 3:1 against every road colour. On the dark map every road
is darker than every label.
no_saturated_conflict: no road or fill colour is within a CIEDE2000 difference of 15 of the Maps accent, and none is a
saturated red.

The route line is --color-maps-accent-ink, the accent for drawing on a surface. --color-maps-accent is a fill under white
text; on the dark map it is too dark for any visible road to be 3:1 from it. In light the two are the same colour.

Expressions are evaluated, never skipped: one this file does not know fails the check. Standard library only.
liquid_glass_ux.py's phase 8 takes `checks`.
"""
import argparse
import functools
import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZOOMS = (10, 14, 17)
THEMES = {'streets': False, 'dark': True}
TEXT, ROUTE, HALO, DIFFERENCE = 4.5, 3, 1, 15
RED, SATURATED = 40, 30  # degrees either side of CIELAB hue 0 (up to an orange-red), and the chroma that is too strong
ACCENTS = ('--color-maps-accent', '--color-maps-accent-ink')


@functools.lru_cache(maxsize=None)
def module(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def gate():
    """The colour and stylesheet functions of the Liquid Glass gate."""
    return module('scripts/testing/liquid_glass_ux.py')


# --- expressions

def values(expression, zoom):
    """Every value a style expression can take at a zoom: branches on a feature's properties give them all."""
    if not isinstance(expression, list):
        return [expression]
    name, *rest = expression
    if name == 'literal':
        return [rest[0]]
    if name == 'match':  # input, (label, output)..., default
        return [v for output in [*rest[2:-1:2], rest[-1]] for v in values(output, zoom)]
    if name == 'case':  # (condition, output)..., default
        return [v for output in [*rest[1:-1:2], rest[-1]] for v in values(output, zoom)]
    if name == 'coalesce':
        return [v for output in rest for v in values(output, zoom)]
    if name == 'step' and rest[0] == ['zoom']:
        outputs = [rest[1]] + [output for stop, output in pairs(rest[2:]) if zoom >= stop]
        return values(outputs[-1], zoom)
    if name == 'interpolate' and rest[1] == ['zoom'] and rest[0][0] in ('linear', 'exponential'):
        stops = pairs(rest[2:])
        below = [s for s in stops if s[0] <= zoom]
        above = [s for s in stops if s[0] > zoom]
        if not below or not above:
            return values((below[-1] if below else above[0])[1], zoom)
        (start, one), (end, two) = below[-1], above[0]
        base = 1 if rest[0][0] == 'linear' else rest[0][1]
        share = (zoom - start) / (end - start) if base == 1 else (base ** (zoom - start) - 1) / (base ** (end - start) - 1)
        return [blend(a, b, share) for a, b in itertools.product(values(one, zoom), values(two, zoom))]
    raise ValueError(f'cannot evaluate {json.dumps(expression)[:120]}')


def pairs(items):
    if len(items) % 2 or not items:
        raise ValueError('stops without outputs')
    return list(zip(items[::2], items[1::2]))


def blend(one, two, share):
    if isinstance(one, str):
        a, b = gate().colour(one), gate().colour(two)
        red, green, blue, alpha = (p + (q - p) * share for p, q in zip(a, b))
        return f'rgba({red}, {green}, {blue}, {alpha})'
    return one + (two - one) * share


# --- colour

def lab(colour):
    """CIELAB (D65) of an sRGB colour."""
    r, g, b = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (c / 255 for c in colour[:3]))
    x, y, z = ((.4124564 * r + .3575761 * g + .1804375 * b) / .95047, .2126729 * r + .7151522 * g + .0721750 * b,
               (.0193339 * r + .1191920 * g + .9503041 * b) / 1.08883)
    x, y, z = (v ** (1 / 3) if v > 216 / 24389 else (24389 / 27 * v + 16) / 116 for v in (x, y, z))
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def ciede2000(one, two):
    """The CIEDE2000 difference of two CIELAB colours (Sharma, Wu and Dalal, 2005)."""
    (l1, a1, b1), (l2, a2, b2) = one, two
    mean = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = .5 * (1 - math.sqrt(mean ** 7 / (mean ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = (math.degrees(math.atan2(b, a)) % 360 for a, b in ((a1, b1), (a2, b2)))
    turn = 0 if not c1 * c2 else (h2 - h1 + 180) % 360 - 180
    if c1 * c2 and h2 - h1 == 180:
        turn = 180
    dl, dc, dh = l2 - l1, c2 - c1, 2 * math.sqrt(c1 * c2) * math.sin(math.radians(turn / 2))
    l, c = (l1 + l2) / 2, (c1 + c2) / 2
    if not c1 * c2:
        h = h1 + h2
    elif abs(h1 - h2) <= 180:
        h = (h1 + h2) / 2
    else:
        h = (h1 + h2 + (360 if h1 + h2 < 360 else -360)) / 2
    t = (1 - .17 * math.cos(math.radians(h - 30)) + .24 * math.cos(math.radians(2 * h))
         + .32 * math.cos(math.radians(3 * h + 6)) - .2 * math.cos(math.radians(4 * h - 63)))
    sl = 1 + .015 * (l - 50) ** 2 / math.sqrt(20 + (l - 50) ** 2)
    sc, sh = 1 + .045 * c, 1 + .015 * c * t
    twist = -math.sin(math.radians(60 * math.exp(-((h - 275) / 25) ** 2))) * 2 * math.sqrt(c ** 7 / (c ** 7 + 25 ** 7))
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dh / sh) ** 2 + twist * (dc / sc) * (dh / sh))


# --- what a style paints

def shown(layer, zoom):
    return layer.get('minzoom', 0) <= zoom < layer.get('maxzoom', 25) and layer.get('layout', {}).get('visibility') != 'none'


def painted(style, zoom, kinds):
    """[(colour as written, where)] of the fills ('fill'), or of the roads and other lines ('line'), shown at a zoom."""
    names = {'fill': {'background': ('background-color',), 'fill': ('fill-color', 'fill-outline-color')},
             'line': {'line': ('line-color',)}}[kinds]
    return [(text, f"{layer['id']} at z{zoom}") for layer in style['layers'] if shown(layer, zoom)
            for name in names.get(layer['type'], ()) if name in layer.get('paint', {})
            for text in values(layer['paint'][name], zoom)]


def grounds(style, zoom):
    """The solid colours a label can sit on: the background, and every fill over it."""
    g = gate()
    base = next((g.colour(v) for layer in style['layers'] if layer['type'] == 'background'
                 for v in values(layer['paint']['background-color'], zoom)), None)
    if base is None or base[3] != 1:
        raise ValueError('the style has no solid background')
    return base, [(g.over(g.colour(text), base), where) for text, where in painted(style, zoom, 'fill')]


def roads(style, zoom):
    lines = {layer['id'] for layer in style['layers'] if layer.get('source-layer') == 'roads' and layer['type'] == 'line'}
    return [(text, where) for text, where in painted(style, zoom, 'line') if where.rsplit(' at ', 1)[0] in lines]


def labels(style, zoom):
    """[(layer id, text colours, halo colours, halo widths)] of the label layers shown at a zoom, with MapLibre's defaults."""
    found = []
    for layer in style['layers']:
        if layer['type'] == 'symbol' and layer.get('layout', {}).get('text-field') and shown(layer, zoom):
            paint = layer.get('paint', {})
            if paint.get('text-opacity', 1) != 1:
                raise ValueError(f"{layer['id']} has see-through text")
            found.append((layer['id'], values(paint.get('text-color', '#000000'), zoom),
                          values(paint.get('text-halo-color', 'transparent'), zoom), values(paint.get('text-halo-width', 0), zoom)))
    return found


# --- the checks

def accents(css, dark):
    g = gate()
    _, value = g.token_values(g.css_declarations(css), dark)
    found = {name: value(name) for name in ACCENTS}
    missing = [name for name, text in found.items() if text is None]
    if missing:
        raise ValueError(f'the package theme does not declare {missing[0]}')
    return {name: g.colour(text) for name, text in found.items()}


def check_style_contrast(styles, css):
    g, problems, compared, lowest = gate(), [], 0, (99, '')
    seen = set()

    def report(kind, subject):
        if (kind, subject) not in seen:
            seen.add((kind, subject))
            problems.append((kind, subject))

    for theme, dark in THEMES.items():
        style, route = styles[theme], accents(css, dark)['--color-maps-accent-ink']
        for zoom in ZOOMS:
            base, fills = grounds(style, zoom)
            lines = [(g.over(g.colour(text), base), where) for text, where in roads(style, zoom)]
            texts = labels(style, zoom)
            for what, found in (('road', lines), ('label', texts)):
                if not found:
                    report(f'{theme} shows no {what} at z{zoom}', None)
            for id, colours, halos, widths in texts:
                if min(widths) < HALO:
                    report(f'{theme}: a label has a halo of {min(widths):g} px, needs {HALO}', id)
                behind = [(g.over(g.colour(text), base), 'its halo') for text in halos] + fills
                for text, (ground, where) in itertools.product(colours, behind):
                    ratio = g.contrast(g.over(g.colour(text), ground), ground)
                    compared, lowest = compared + 1, min(lowest, (ratio, f'{theme} {id} on {where}'))
                    if ratio < TEXT:
                        report(f'{theme}: a label is {ratio:.2f}:1 on {where}, needs {TEXT}', id)
                for text, (road, where) in itertools.product(colours if dark else (), lines):
                    if lab(road)[0] >= lab(g.colour(text))[0]:
                        report(f'{theme}: a road is as light as the label {id}', where)
            for road, where in lines:
                ratio = g.contrast(route, road)
                compared += 1
                if ratio < ROUTE:
                    report(f'{theme}: the route line is {ratio:.2f}:1 against a road, needs {ROUTE}', where)
    return problems, f'{compared} pairs at zooms {", ".join(map(str, ZOOMS))}; lowest label {lowest[0]:.2f}:1, {lowest[1]}'


def check_no_saturated_conflict(styles, css):
    g, problems, judged, nearest = gate(), [], set(), (999, '')
    for theme, dark in THEMES.items():
        avoid = {name: lab(colour) for name, colour in accents(css, dark).items()}
        style = styles[theme]
        # Every whole zoom, not only the three of the labels: a colour may appear between them.
        for zoom in range(23):
            base, _ = grounds(style, zoom)
            for text, where in painted(style, zoom, 'fill') + painted(style, zoom, 'line'):
                id = where.rsplit(' at ', 1)[0]
                if (theme, id, text) in judged:
                    continue
                judged.add((theme, id, text))
                lightness, a, b = seen = lab(g.over(g.colour(text), base))
                for name, accent in avoid.items():
                    difference = ciede2000(seen, accent)
                    nearest = min(nearest, (difference, f'{theme} {id} {text} to {name}'))
                    if difference < DIFFERENCE:
                        problems.append((f'{theme}: {text} is {difference:.1f} from {name}, needs {DIFFERENCE}', id))
                hue = (math.degrees(math.atan2(b, a)) + 180) % 360 - 180
                if abs(hue) <= RED and math.hypot(a, b) > SATURATED:
                    problems.append((f'{theme}: {text} is a saturated red', id))
    return problems, f'{len(judged)} road, line and fill colours; nearest {nearest[0]:.1f}, {nearest[1]}'


def load_styles(bundle=None):
    if bundle:
        return {theme: json.loads((Path(bundle) / f'styles/{theme}.json').read_text(encoding='utf-8')) for theme in THEMES}
    build = module('scripts/mapassets/build.py')
    return {theme: {'layers': build.national_layers(theme)} for theme in THEMES}


def checks(root=ROOT, bundle=None, package=None):
    """[(name, function returning (problems, summary))], the shape of a phase in liquid_glass_ux.py."""
    def on(check):
        def run():
            theme = Path(package or root / gate().PACKAGE) / 'src/theme.css'
            return check(load_styles(bundle), theme.read_text(encoding='utf-8'))
        return run
    return [('style_contrast', on(check_style_contrast)), ('no_saturated_conflict', on(check_no_saturated_conflict))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--bundle', help='an asset bundle directory instead of the layers of build.py')
    parser.add_argument('--package', help='a built packages/labouffe-ui directory instead of the pinned one')
    args = parser.parse_args(argv)
    failed = 0
    for name, check in checks(bundle=args.bundle, package=args.package):
        try:
            problems, summary = check()
        except (OSError, ValueError, KeyError) as error:
            problems, summary = [(f'{type(error).__name__}: {error}', None)], ''
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'} {name}: {gate().describe(problems) if problems else summary}")
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
