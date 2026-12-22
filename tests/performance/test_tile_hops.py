"""The collector that turns the proxy's and the public service's timing logs into hops.jsonl (MapTileLatency Phase 1, V3)."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import tile_hops  # noqa: E402

START = 1797905400.0  # 2026-12-22T02:10:00Z
PROXY = ('2026-12-22T02:10:46.048532388Z {"level":"warn","msg":"proxy load shed","operation":"proxy_admission","class":"tiles"}\n'
         '2026-12-22T02:10:50.500000000Z {"level":"info","ts":1797905450.5,"logger":"http.handlers.maps_admission","msg":"proxy tile time",'
         '"operation":"proxy_tile_time","stage":"admission","count":2000,"p50_ms":12,"p95_ms":80,"max_ms":240,"window_ms":10004}\n')
PUBLIC = ('2026-12-22T02:10:51.25Z 2026/12/22 02:10:51 INFO public tile time operation=public_tile stage=timing count=1990 p50_ms=5 p95_ms=41 max_ms=90 '
          'upstream_count=1990 upstream_p50_ms=2 upstream_p95_ms=17 upstream_max_ms=60 window_ms=10001\n'
          '2026-12-22T02:10:52Z 2026/12/22 02:10:52 INFO something else count=7\n')


class Hops(unittest.TestCase):
    def test_each_services_own_log_format_becomes_the_same_fields(self):
        self.assertEqual(tile_hops.parse('proxy', PROXY, START), [
            dict(service='proxy', end_s=50.5, count=2000, p50_ms=12, p95_ms=80, max_ms=240, window_ms=10004)])
        self.assertEqual(tile_hops.parse('public', PUBLIC, START), [
            dict(service='public', end_s=51.25, count=1990, p50_ms=5, p95_ms=41, max_ms=90, upstream_count=1990,
                 upstream_p50_ms=2, upstream_p95_ms=17, upstream_max_ms=60, window_ms=10001)])

    def test_the_messages_are_the_ones_the_services_write(self):
        for service, source in (('proxy', 'proxy/admission/timing.go'), ('public', 'internal/publicmaps/timing.go')):
            text = (ROOT/source).read_text()
            self.assertIn(f'"{tile_hops.MESSAGES[service]}"', text, service)
            for field in tile_hops.parse(service, PROXY if service == 'proxy' else PUBLIC, START)[0].keys()-{'service', 'end_s'}:
                self.assertIn(f'"{field}"', text, f'{service} {field}')

    def test_the_remote_command_is_valid_shell_and_covers_the_run(self):
        script = tile_hops.script('public', START)
        subprocess.run(['bash', '-n'], input=script.encode(), check=True)
        self.assertIn(f'--since {int(START)} --until {int(START)+1410} ', script)

    def test_cpu_waiting_is_a_rate_summed_over_the_shards_and_a_missing_reading_is_left_out(self):
        text = """t 1040.0
cpu 0 0 0 0 0 0 0 0
p 1000000
n a /maps-staging-proxy-1
n g1 /p14-gen-x-stress-0
n g2 /p14-gen-x-stress-1
c a stall_usec=0
c g1 stall_usec=0
c g2 stall_usec=0
t 1042.0
cpu 60 0 0 30 10 0 0 0
p 1600000
c a stall_usec=unavailable
c g1 stall_usec=100000
c g2 stall_usec=300000
t 1400.0
cpu 100 0 0 30 10 0 0 0
"""
        self.assertEqual(tile_hops.waiting(text.splitlines()[:-2], 1000.0), [(40.0, 0.6, dict(host=300.0, generator=200.0))])


if __name__ == '__main__':
    unittest.main()
