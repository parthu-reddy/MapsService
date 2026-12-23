#!/usr/bin/env python3
"""A proof of the palette, road ramps, label hierarchy and icons that build.py and icons.py name.

    python3 scripts/mapassets/samples.py DIR    # DIR must not exist; writes a national bundle with the proof styles

It is the national bundle with every layer redrawn from those values, for samples.mjs to photograph and
scripts/testing/map_style.py to judge. It is never served. P8.2 moves `layers` into build.py, where the bundle's own
styles are made, and deletes this file.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import icons  # noqa: E402

NAME = ['coalesce', ['get', 'name:en'], ['get', 'name'], '']
CLASS = ['get', 'class']


def ramp(stops, base=1, more=0):
    """{zoom: number} as a zoom curve, each number raised by `more`."""
    return ['interpolate', ['exponential', base] if base != 1 else ['linear'], ['zoom'],
            *[v for zoom, value in stops.items() for v in (zoom, round(value + more, 2))]]


def half(stops):
    return {zoom: value / 2 for zoom, value in stops.items()}


def layers(theme):
    colour = build.PALETTE[theme]
    suffix = '-dark' if theme == 'dark' else ''

    def layer(id, kind, source, paint, **more):
        return {'id': id, 'type': kind, 'source': 'basemap', 'source-layer': source, 'paint': paint, **more}

    def classes(names):
        return ['in', CLASS, ['literal', names]]

    out = [{'id': 'background', 'type': 'background', 'paint': {'background-color': colour['land']}},
           layer('land', 'fill', 'land', {'fill-color': ['match', CLASS, *[v for name, found in build.LAND_CLASSES.items()
                                                                          for v in (found, colour[name])], colour['land']]}),
           layer('land-shine', 'line', 'land', {'line-color': colour['park-shine'], 'line-width': 1.2, 'line-blur': .6},
                 minzoom=13, filter=classes(build.LAND_CLASSES['park'])),
           layer('water', 'fill', 'water', {'fill-color': colour['water']}),
           # A polygon's inside is on the right of its line, so a positive offset stays in the water.
           layer('water-depth', 'line', 'water', {'line-color': colour['water-depth'], 'line-width': ramp(build.EDGE),
                                                  'line-blur': ramp(build.EDGE), 'line-offset': ramp(half(build.EDGE))}, minzoom=9),
           layer('water-shine', 'line', 'water', {'line-color': colour['water-shine'], 'line-width': 1.1, 'line-blur': .4}, minzoom=12),
           layer('buildings-shadow', 'fill', 'buildings',
                 {'fill-color': colour['shadow'], 'fill-antialias': False,
                  'fill-translate': ['interpolate', ['linear'], ['zoom'],
                                     *[v for zoom, px in build.SHADOW['offset'].items() for v in (zoom, ['literal', [round(px * .6, 2), px]])]]},
                 minzoom=build.BUILDINGS_FROM),
           layer('buildings', 'fill', 'buildings', {'fill-color': colour['building'], 'fill-outline-color': colour['building-line']},
                 minzoom=build.BUILDINGS_FROM)]
    for id, minzoom, levels, width in [('country', 4, ['2'], 1.4), ('state', 5, ['3', '4'], 1), ('district', 8, ['5', '6'], .8),
                                       ('local', 11, ['7', '8', '9', '10'], .7)]:
        out.append(layer('boundaries-' + id, 'line', 'boundaries',
                         {'line-color': colour['boundary'], 'line-width': width, 'line-dasharray': [4, 2]}, minzoom=minzoom,
                         filter=['all', ['==', CLASS, 'administrative'], ['in', ['get', 'admin_level'], ['literal', levels]]]))
    joined = {'line-cap': 'round', 'line-join': 'round'}
    major, primary = build.ROADS[:2]

    def of_both(change):
        """One zoom curve for the two amber roads, each from its own ramp."""
        zooms = [z for z in major['width'] if z in primary['width'] and z >= build.SHADOW['from']]
        return ['interpolate', ['exponential', build.WIDTH_BASE], ['zoom'],
                *[v for z in zooms for v in (z, ['match', CLASS, major['classes'], change(major['width'][z]), change(primary['width'][z])])]]

    amber = classes(major['classes'] + primary['classes'])
    out.append(layer('roads-shadow', 'line', 'roads',
                     {'line-color': colour['shadow'], 'line-width': of_both(lambda w: round(w + 4 * build.SHADOW['road'], 2)),
                      'line-blur': 2 * build.SHADOW['road'], 'line-translate': [.6, 1.4]},
                     minzoom=build.SHADOW['from'], filter=amber, layout=joined))
    for road in reversed(build.ROADS):
        out.append(layer(f"roads-{road['id']}-casing", 'line', 'roads',
                         {'line-color': colour[road['colour'] + '-casing'],
                          'line-width': ramp(road['width'], build.WIDTH_BASE, 2 * road['casing'])},
                         minzoom=max(road['minzoom'], road['casing_from']), filter=classes(road['classes']), layout=joined))
    for road in reversed(build.ROADS):
        out.append(layer(f"roads-{road['id']}", 'line', 'roads',
                         {'line-color': colour[road['colour']], 'line-width': ramp(road['width'], build.WIDTH_BASE)},
                         minzoom=road['minzoom'], filter=classes(road['classes']), layout=joined))
    out.append(layer('roads-shine', 'line', 'roads',
                     {'line-color': ['match', CLASS, major['classes'], colour['road-major-shine'], colour['road-primary-shine']],
                      'line-width': of_both(lambda w: round(w * build.SHINE['width'], 2)), 'line-blur': of_both(lambda w: round(w * .2, 2))},
                     minzoom=build.SHINE['from'], filter=amber, layout=joined))
    # MapLibre places the labels of the last layer first, so the strongest label is drawn last.
    for label in reversed(build.LABELS):
        layout = {'text-font': build.STACK, 'text-field': NAME, 'text-size': ramp(label['size']), 'text-padding': ramp(label['padding'])}
        if label['source'] == 'roads':
            layout.update({'symbol-placement': 'line', 'symbol-spacing': 400})
        elif label['source'] == 'pois':
            layout.update({'icon-image': ['match', CLASS, *[v for name, found in icons.CLASSES.items() for v in (found, name + suffix)],
                                          ['case', ['==', ['slice', CLASS, 0, 5], 'shop:'], icons.SHOP + suffix, 'poi' + suffix]],
                           'icon-size': 1, 'icon-padding': ramp(label['padding']), 'text-max-width': 8,
                           'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 1.2,
                           'text-justify': 'auto', 'text-optional': False})
        else:
            layout.update({'text-max-width': 8})
        if 'spaced' in label:
            layout.update({'text-transform': 'uppercase', 'text-letter-spacing': label['spaced']})
        more = {'filter': classes(label['classes'])} if label['classes'] else {'filter': ['any', ['has', 'name'], ['has', 'name:en']]}
        if 'maxzoom' in label:
            more['maxzoom'] = label['maxzoom']
        out.append(layer(label['id'], 'symbol', label['source'],
                         {'text-color': colour[label['colour']], 'text-halo-color': colour['halo'], 'text-halo-width': build.HALO_WIDTH},
                         minzoom=label['minzoom'], layout=layout, **more))
    return out


def proof(out):
    build.build(out, '0' * 64)
    for theme in build.PALETTE:
        path = out / f'styles/{theme}.json'
        style = json.loads(path.read_text(encoding='utf-8'))
        style['layers'] = layers(theme)
        path.write_text(json.dumps(style, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    proof(Path(sys.argv[1]).resolve())
