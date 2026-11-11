"""Hosted CI summaries may expose static test symbols, never raw failure values."""
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
import ci

class HostedDiagnosticsTest(unittest.TestCase):
    def test_go_failure_discards_private_subtest_and_output_values(self):
        private='PRIVATE-caller-value'
        records=[{'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':'TestJavaProducerContract/'+private,'Output':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity'},
                 {'Action':'fail','Package':private,'Test':'TestJavaProducerContract'},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':42}]
        actual=ci.safe_go_failures('\n'.join([json.dumps(row) for row in records]+['malformed', '[]']))
        self.assertEqual(actual,[{'package':'mapsservice.local/maps/internal/identity','test':''},
                                 {'package':'mapsservice.local/maps/internal/identity','test':'TestJavaProducerContract'}])
        self.assertNotIn(private,json.dumps(actual))

    def test_public_summary_never_serializes_private_command_or_raw_logs(self):
        private='PRIVATE-driver-argument'
        row={'argv':[private],'stdout':private,'stderr':private,'exit_code':1,'timed_out':False,'timeout_seconds':120,'elapsed_seconds':.1}
        actual=ci.public_summary([row],['GATE_FAILED'],True)
        self.assertFalse(actual['passed']);self.assertTrue(actual['complete'])
        self.assertEqual(actual['commands'][0]['stage'],'go-version')
        self.assertNotIn(private,json.dumps(actual))
