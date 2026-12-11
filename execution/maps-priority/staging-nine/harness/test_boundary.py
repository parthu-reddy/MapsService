"""Each P15-T007 verdict check must turn red on the defect it targets (CLAUDE.md: a gate is unverified until seen failing).

Built from a real staging report (runs/P15-T007/20261211T125639Z); the only observed failure there (PostGIS topology
metadata readable) is removed first so the base is green, then one defect is injected per test.
"""
import copy
import json
import unittest
from pathlib import Path

import boundary

REPORT = Path(__file__).resolve().parents[1] / "runs/P15-T007/20261211T125639Z/report.json"


class Verdict(unittest.TestCase):
    def setUp(self):
        report = json.loads(REPORT.read_text())
        self.public, self.vm = report["public"], report["vm"]
        self.vm["privileges"]["readable"] = [r for r in self.vm["privileges"]["readable"] if r["schema"] != "topology"]
        checks, _ = boundary.verdict(self.public, self.vm)
        self.assertTrue(all(checks.values()), checks)

    def red(self, name, public=None, vm=None):
        checks, _ = boundary.verdict(public or self.public, vm or self.vm)
        self.assertFalse(checks[name], name)
        self.assertEqual([k for k, v in checks.items() if not v], [name])

    def test_enumeration_answer_is_red(self):
        public = copy.deepcopy(self.public)
        public["enumeration"]["/catalog"].update(status=200, content_type="application/json", spa_fallback=False)
        self.red("enumeration_finds_nothing", public=public)

    def test_revision_variant_served_is_red(self):
        public = copy.deepcopy(self.public)
        path = next(iter(public["public_revision_variants"]))
        public["public_revision_variants"][path].update(status=200, spa_fallback=False)
        self.red("public_revision_serves_only_documented_names", public=public)

    def test_role_query_bypass_is_red(self):
        public = copy.deepcopy(self.public)
        item = public["bypass"]["/api/v1/resources"]
        item["query"] = dict(item["query"], status=200, shape_sha256="x")
        self.red("private_reads_refused_and_not_bypassed", public=public)

    def test_forged_header_changes_refusal_is_red(self):
        public = copy.deepcopy(self.public)
        item = public["bypass"]["/api/v1/resources"]
        item["headers"] = dict(item["headers"], status=403, shape_sha256="y")
        self.red("private_reads_refused_and_not_bypassed", public=public)

    def test_direct_port_open_is_red(self):
        public = copy.deepcopy(self.public)
        public["direct_tcp"]["5432"]["result"] = "connected"
        self.red("direct_tcp_closed", public=public)

    def test_private_martin_source_is_red(self):
        vm = copy.deepcopy(self.vm)
        vm["martin_catalog"]["tiles"]["areas_private"] = {}
        self.red("martin_catalogue_only_public_sources", vm=vm)

    def test_private_relation_readable_is_red(self):
        vm = copy.deepcopy(self.vm)
        vm["privileges"]["readable"].append(dict(role="martin_runtime", schema="spatial", name="areas", kind="r"))
        self.red("martin_roles_read_no_private_relation", vm=vm)

    def test_select_allowed_is_red(self):
        vm = copy.deepcopy(self.vm)
        vm["attempts"][0]["result"] = "allowed"
        self.red("martin_roles_select_attempts_denied", vm=vm)

    def test_privileged_role_is_red(self):
        vm = copy.deepcopy(self.vm)
        vm["privileges"]["login"]["maps_martin"]["bypassrls"] = True
        self.red("martin_roles_not_privileged", vm=vm)

    def test_second_public_binding_is_red(self):
        vm = copy.deepcopy(self.vm)
        vm["bindings"].append("maps-staging-database-1 0.0.0.0:5432->5432/tcp")
        self.red("only_proxy_binds_publicly", vm=vm)


if __name__ == "__main__":
    unittest.main()
