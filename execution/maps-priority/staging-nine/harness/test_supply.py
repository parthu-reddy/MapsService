#!/usr/bin/env python3
"""Unit tests for supply.py's pure review rules: each is planted with the defect it must catch."""
import copy
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import supply  # noqa: E402

COMPOSE = json.loads((supply.ROOT/'deploy/compose.production.json').read_text())
TODAY = dt.date(2026, 12, 12)


class Licences(unittest.TestCase):
    def test_licence_files_are_classified_and_bsd3_is_not_read_as_bsd2(self):
        bsd = ('Redistribution and use in source and binary forms ... this list of conditions ... '
               'Neither the name of the copyright holder')
        self.assertEqual(supply.classify_licence(bsd), 'BSD-3-Clause')
        self.assertEqual(supply.classify_licence(bsd.split('Neither')[0]), 'BSD-2-Clause')
        self.assertEqual(supply.classify_licence('Permission is hereby granted, free of charge, to any person'), 'MIT')
        self.assertEqual(supply.classify_licence('Apache License\n Version 2.0, January 2004'), 'Apache-2.0')
        self.assertIsNone(supply.classify_licence('All rights reserved.'))

    def test_network_copyleft_and_source_available_licences_are_denied(self):
        self.assertEqual(supply.denied(['MIT', 'AGPL-3.0-only', 'GPL-2.0-only', 'BUSL-1.1', 'SSPL-1.0']),
                         ['AGPL-3.0-only', 'BUSL-1.1', 'SSPL-1.0'])
        self.assertEqual(supply.denied(['GPL-2.0-or-later', 'LGPL-2.1', 'Apache-2.0']), [])

    def test_an_image_record_resolves_go_modules_and_names_what_stays_unresolved(self):
        sbom = {'artifacts': [
            {'name': 'a', 'version': '1', 'type': 'deb', 'licenses': [{'value': 'GPL-2', 'spdxExpression': 'GPL-2.0-only'}]},
            {'name': 'golang.org/x/net', 'version': 'v0.64.0', 'type': 'go-module', 'licenses': []},
            {'name': 'example.com/m', 'version': 'v1.0.0', 'type': 'go-module', 'licenses': []},
            {'name': 'x.jar', 'version': '2', 'type': 'java-archive'}]}
        subject = dict(reference='r@sha256:' + 'a'*64, sha256='sha256:' + 'b'*64, architecture='arm64', packages=4)
        record = supply.image_record(subject, [{'severity': 'medium'}, {'severity': 'medium'}, {'severity': 'low'}], sbom,
                                     {'golang.org/x/net@v0.64.0': 'BSD-3-Clause', 'example.com/m@v1.0.0': None}, [])
        self.assertEqual(record['licences'], {'BSD-3-Clause': 1, 'GPL-2.0-only': 1})
        self.assertEqual(record['unresolved_licences'], ['go-module:example.com/m@v1.0.0', 'java-archive:x.jar@2'])
        self.assertEqual(record['findings_by_severity'], {'medium': 2, 'low': 1})
        self.assertEqual(record['denied_licences'], [])


class Support(unittest.TestCase):
    def test_a_cycle_is_supported_only_before_its_end_of_life(self):
        self.assertTrue(supply.supported({'eol': False}, TODAY))
        self.assertTrue(supply.supported({'eol': '2029-05-31'}, TODAY))
        self.assertFalse(supply.supported({'eol': '2026-12-12'}, TODAY))
        self.assertFalse(supply.supported({'eol': '2025-01-01'}, TODAY))
        self.assertFalse(supply.supported({'eol': None}, TODAY))  # unknown is never supported

    def test_runtimes_come_from_the_go_stdlib_and_the_jdk_packages(self):
        artifacts = [{'name': 'stdlib', 'version': 'go1.27.5'}, {'name': 'openjdk', 'version': '25.0.5.1+2-LTS'},
                     {'name': 'stdlib', 'version': 'go1.27.5'}, {'name': 'jackson-datatype-jdk8', 'version': '2.23.0'}]
        self.assertEqual(supply.runtimes(artifacts), [('eclipse-temurin', '25', '25.0.5.1+2-LTS'), ('go', '1.27', 'go1.27.5')])

    def test_support_review_maps_the_distro_to_its_cycle_and_marks_an_ended_one(self):
        responses = {'https://endoflife.date/api/ubuntu/24.04.json': b'{"eol": "2029-05-31", "latest": "24.04.5"}',
                     'https://endoflife.date/api/alpine-linux/3.18.json': b'{"eol": "2025-05-09"}',
                     'https://endoflife.date/api/go/1.27.json': b'{"eol": false}'}
        rows = supply.support_review({'distro': {'id': 'ubuntu', 'versionID': '24.04'},
                                      'artifacts': [{'name': 'stdlib', 'version': 'go1.27.5'}]}, responses.__getitem__, TODAY)
        self.assertEqual([(r['product'], r['cycle'], r['supported']) for r in rows], [('ubuntu', '24.04', True), ('go', '1.27', True)])
        rows = supply.support_review({'distro': {'id': 'alpine', 'versionID': '3.18.4'}, 'artifacts': []}, responses.__getitem__, TODAY)
        self.assertEqual([(r['cycle'], r['supported']) for r in rows], [('3.18', False)])
        self.assertEqual(supply.support_review({'distro': {}, 'artifacts': []}, responses.__getitem__, TODAY), [])

    def test_a_rolling_base_needs_its_application_on_the_newest_major_line(self):
        releases = json.dumps([{'tag_name': 'martin-v2.1.0'}, {'tag_name': 'martin-v3.0.0-rc1', 'prerelease': True},
                               {'tag_name': 'mbtiles-v9.0.0'}, {'tag_name': 'martin-v2.0.0'}]).encode()
        fetch = lambda url: releases
        sbom = {'distro': {'id': 'wolfi', 'versionID': '20230201'}, 'artifacts': []}
        rows = supply.support_review(sbom, fetch, TODAY, ('maplibre/martin', 'martin-v', '2.0.0'))
        self.assertEqual([(r['latest'], r['supported']) for r in rows], [('2.1.0', True)])
        newer = json.dumps([{'tag_name': 'martin-v3.0.0'}, {'tag_name': 'martin-v2.1.0'}]).encode()
        rows = supply.support_review(sbom, lambda url: newer, TODAY, ('maplibre/martin', 'martin-v', '2.0.0'))
        self.assertEqual([(r['latest'], r['supported']) for r in rows], [('3.0.0', False)])
        with self.assertRaises(supply.Failed):
            supply.support_review(sbom, fetch, TODAY)


class TrustBoundaries(unittest.TestCase):
    def test_the_production_compose_holds_every_boundary(self):
        rows, checks = supply.trust_boundaries(COMPOSE)
        self.assertTrue(all(checks.values()), checks)
        self.assertEqual(rows['proxy']['exposure'], 'public')
        self.assertEqual(rows['edge']['exposure'], 'identity-egress')
        self.assertEqual(rows['database']['exposure'], 'internal')

    def test_each_boundary_defect_fails_its_named_check(self):
        def broken(change):
            compose = copy.deepcopy(COMPOSE)
            change(compose)
            return {name for name, ok in supply.trust_boundaries(compose)[1].items() if not ok}
        services = 'services'
        self.assertEqual(broken(lambda c: c[services]['gateway'].update(ports=['8080:8080'])), {'only_proxy_publishes_ports'})
        self.assertEqual(broken(lambda c: c['networks']['data'].pop('internal')), {'app_and_data_networks_internal'})
        self.assertEqual(broken(lambda c: c[services]['database']['networks'].append('app')), {'database_only_on_data'})
        self.assertEqual(broken(lambda c: c[services]['routing']['networks'].append('identity_egress')),
                         {'only_edge_reaches_identity'})
        self.assertEqual(broken(lambda c: c[services]['public']['networks'].append('ingress')), {'proxy_reaches_only_the_gateway'})
        self.assertEqual(broken(lambda c: c[services]['valhalla']['networks'].append('data')), {'data_network_members'})


if __name__ == '__main__':
    unittest.main()
