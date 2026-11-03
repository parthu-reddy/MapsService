"""Original parser/negative-reference boundaries, distinct from engine QA."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
import source_route_graph as extraction
import source_isolation as isolation


class SourceRoadGraph(unittest.TestCase):
    def test_relation_selection_keeps_original_way_ids_and_enforces_budget(self):
        rows=[dict(tags={'route':'road','ref':'NH 48'},members=[dict(type='w',ref=10),dict(type='n',ref=4)])]
        self.assertEqual(extraction.selected_relations(rows),{10})
        with self.assertRaises(extraction.Refusal):extraction.selected_relations([])
        rows[0]['tags']['route']='ferry'
        with self.assertRaises(extraction.Refusal):extraction.selected_relations(rows)

    def test_closed_way_is_only_candidate_until_complete_incidence(self):
        rows={'10':dict(tags={'highway':'service','oneway':'yes'},refs=[1,2,3,4,1]),
              '11':dict(tags={'highway':'service'},refs=[1,2,3,4,5]),
              '12':dict(tags={'highway':'service','access':'private'},refs=[6,7,8,9,6])}
        candidates=isolation.closed_candidates(rows)
        self.assertEqual(set(candidates),{'10'})
        self.assertEqual(isolation.isolated_ids(candidates,{'10':['10']}),['10'])
        self.assertEqual(isolation.isolated_ids(candidates,{'10':['10','20']}),[])
        for incidence in [{},{'10':[]},{'10':['20']},{'10':['10','10']}]:
            with self.subTest(incidence=incidence),self.assertRaises(extraction.Refusal):isolation.isolated_ids(candidates,incidence)

    def test_actual_pinned_parser_accepts_extensionless_original_and_retains_restrictions(self):
        # Native source parsing needs its own tiny fixture; geometry-only and
        # engine tests cannot detect file-format inference or lost node tags.
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as name:
            root=Path(name);source=root/'original';xml=root/'fixture.osm'
            xml.write_text('''<osm version="0.6">
<node id="1" version="1" lat="12" lon="77"/>
<node id="2" version="1" lat="12" lon="77.01"><tag k="barrier" v="gate"/></node>
<node id="3" version="1" lat="12.01" lon="77.01"/>
<way id="10" version="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way>
<way id="11" version="1"><nd ref="2"/><nd ref="3"/><tag k="highway" v="residential"/></way>
<relation id="100" version="1"><member type="way" ref="10" role=""/><member type="way" ref="11" role=""/><tag k="type" v="route"/><tag k="route" v="road"/><tag k="ref" v="NH48"/></relation>
<relation id="101" version="1"><member type="way" ref="10" role="from"/><member type="node" ref="2" role="via"/><member type="way" ref="11" role="to"/><tag k="type" v="restriction"/><tag k="restriction" v="no_right_turn"/></relation>
</osm>''')
            runtime=str(ROOT/'.tools/pyosmium/bin/python')
            converter='''import osmium,sys
writer=osmium.SimpleWriter(osmium.io.File(sys.argv[2],'pbf'))
class Copy(osmium.SimpleHandler):
 def node(self,o):writer.add_node(o)
 def way(self,o):writer.add_way(o)
 def relation(self,o):writer.add_relation(o)
try:Copy().apply_file(sys.argv[1])
finally:writer.close()
'''
            result=subprocess.run([runtime,'-c',converter,str(xml),str(source)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            digest=hashlib.sha256(source.read_bytes()).hexdigest();previous=None
            for stage in ['relations','ways','nodes']:
                out=root/stage
                argv=[runtime,str(ROOT/'scripts/national/source_route_graph.py'),'--source',str(source),
                      '--source-sha256',digest,'--stage',stage,'--output',str(out)]
                if previous:argv+=['--previous',str(previous),'--previous-sha256',hashlib.sha256(previous.read_bytes()).hexdigest()]
                result=subprocess.run(argv,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                previous=out/'records.json'
            data=json.loads(previous.read_text())
            self.assertEqual(data['nodes']['2']['tags'],{'barrier':'gate'})
            self.assertEqual(len(data['restrictions']),1)
            self.assertEqual(data['restrictions'][0]['members'][1],dict(type='n',ref=2,role='via'))
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),digest)


if __name__=='__main__':unittest.main()
