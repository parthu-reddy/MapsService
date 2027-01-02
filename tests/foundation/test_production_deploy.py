"""The Maps server's deploy files: what they expose and how requests must travel. Nothing is started here."""
import ast
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
compose = json.loads((ROOT/'deploy/compose.production.json').read_text())
local = json.loads((ROOT/'deploy/compose.local-identity.json').read_text())
caddy = (ROOT/'deploy/Caddyfile.production.example').read_text()
secrets = (ROOT/'deploy/install-secrets.sh').read_text()
services = compose['services']
gateway = services['gateway']['environment']
HASH = 'a'*64


def placed(owner):
    """The files install-secrets.sh gives to one service, with its line continuations joined."""
    line = re.search(rf'place \d+ /{owner} (.*)', secrets.replace('\\\n', ' ')).group(1)
    return line.split()


class ComposeTest(unittest.TestCase):
    def test_only_the_proxy_is_reachable_from_outside(self):
        published = {name for name, service in services.items() if service.get('ports')}
        self.assertEqual(published, {'proxy'})
        for name, service in local['services'].items():
            if name in ('identity', 'identity-app'):
                self.assertTrue(all(port.startswith('127.0.0.1:') for port in service.get('ports', ())), name)
            else:
                self.assertFalse(service.get('ports'), f'{name} must stay unpublished in the local stack')

    def test_maps_shutdown_budget_fits_the_container_stop_grace(self):
        local_foundation = json.loads((ROOT/'deploy/compose.json').read_text())['services']
        for profile, configured in (('production', services), ('foundation', local_foundation)):
            for name in ('edge', 'spatial', 'routing'):
                with self.subTest(profile=profile, service=name):
                    seconds = re.fullmatch(r'(\d+)s', configured[name].get('stop_grace_period', ''))
                    self.assertIsNotNone(seconds)
                    # Allow up to 10s for readiness propagation and 10s to drain requests.
                    self.assertGreater(int(seconds.group(1)), 20)

    def test_the_service_networks_cannot_reach_out(self):
        self.assertTrue(compose['networks']['app']['internal'])
        self.assertTrue(compose['networks']['data']['internal'])

    def test_only_the_edge_can_reach_identity_on_the_other_server(self):
        self.assertFalse(compose['networks']['identity_egress'].get('internal', False), 'an internal network has no route to the other server')
        users = {name for name, service in services.items() if 'identity_egress' in service.get('networks', [])}
        self.assertEqual(users, {'edge'})

    def test_the_edge_uses_java_identity_and_no_local_shortcut(self):
        environment = services['edge']['environment']
        self.assertIn('MAPS_JAVA_IDENTITY_CONFIG', environment)
        self.assertNotIn('MAPS_IDENTITY_CONFIG', environment)
        self.assertNotIn('MAPS_LOCAL_INSECURE_DEPENDENCIES', environment)
        self.assertEqual(environment['MAPS_LISTEN_ADDR'], '0.0.0.0:8780')

    def test_the_gateway_needs_nothing_from_the_food_delivery_server(self):
        self.assertEqual(gateway['SPRING_PROFILES_ACTIVE'], 'maps')
        self.assertEqual(gateway['SPRING_CLOUD_CONFIG_ENABLED'], 'false')
        self.assertNotIn('CONFIG_SERVER_URL', gateway)
        self.assertNotIn('IDENTITY_HMAC_SECRET', gateway)

    def test_the_session_hop_is_tls_and_every_plain_hop_is_a_service_on_the_app_network(self):
        self.assertTrue(gateway['MAPS_EDGE_URI'].startswith('https://edge:'))
        for key in ('MAPS_PUBLIC_URI', 'MAPS_ASSETS_URI', 'MAPS_POSTAL_URI'):
            match = re.fullmatch(r'http://([a-z-]+):(\d+)', gateway[key])
            self.assertIsNotNone(match, key)
            target = services[match.group(1)]
            self.assertIn('app', target['networks'], key)
            self.assertEqual(target['environment']['MAPS_LISTEN_ADDR'], f'0.0.0.0:{match.group(2)}', key)

    def test_route_operations_reach_routing_only_through_the_edge(self):
        # The edge applies the shared heavy-operation budget, so the gateway has no routing hop of its own.
        self.assertNotIn('MAPS_ROUTING_URI', gateway)
        self.assertNotIn('routing', compose['services']['gateway']['depends_on'])
        edge = services['edge']
        match = re.fullmatch(r'http://([a-z-]+):(\d+)', edge['environment']['MAPS_ROUTING_UPSTREAM'])
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), 'routing')
        self.assertTrue(set(edge['networks']) & set(services['routing']['networks']) >= {'app'})
        self.assertEqual(services['routing']['environment']['MAPS_LISTEN_ADDR'], f'0.0.0.0:{match.group(2)}')
        self.assertEqual(edge['depends_on']['routing'], {'condition': 'service_healthy'})
        # Every gateway replica must share one pseudonym key, supplied by the operator.
        self.assertRegex(gateway['MAPS_GATEWAY_CLIENT_KEY_SECRET'], r'^\$\{MAPS_GATEWAY_CLIENT_KEY_SECRET:\?[^}]+\}$')

    def test_only_the_proxy_network_is_a_trusted_proxy(self):
        subnet = compose['networks']['ingress']['ipam']['config'][0]['subnet']
        self.assertEqual(gateway['MAPS_GATEWAY_TRUSTED_PROXIES'], subnet)
        self.assertEqual(services['proxy']['networks'], ['ingress'])

    def test_the_gateway_supplies_every_setting_its_profile_requires(self):
        workspace = next((p for p in [*ROOT.parents, ROOT.parent/'Food Delivery.nosync'] if (p/'ApiGateway').is_dir()), None)
        if workspace is None:
            self.skipTest('ApiGateway is not checked out beside this repository')
        # Read the profile at the commit this deploy is written against, not whatever the checkout holds.
        pin = json.loads((ROOT/'deploy/java-integration.json').read_text())['ApiGateway']
        shown = subprocess.run(['git', '-C', str(workspace/'ApiGateway'), 'show', f'{pin}:src/main/resources/application-maps.yml'],
                               capture_output=True, text=True)
        if shown.returncode != 0:
            self.skipTest(f'ApiGateway checkout does not contain the pinned commit {pin[:7]}')
        profile = shown.stdout
        required = set(re.findall(r'\$\{([A-Z_]+)\}', profile))
        self.assertTrue(required)
        self.assertEqual(required-set(gateway), set())

    def test_map_data_services_are_opt_in_because_they_need_a_release(self):
        for name in ('public', 'assets', 'martin'):
            self.assertEqual(services[name]['profiles'], ['map-data'], name)

    def test_secrets_reach_the_paths_the_services_read(self):
        self.assertEqual({gateway['MAPS_GATEWAY_TLS_KEY_STORE'], gateway['MAPS_GATEWAY_TLS_TRUST_CERTIFICATES']},
                         {f'file:/run/maps/{name}' for name in placed('gateway')})
        self.assertIn('gateway_secrets:/run/maps:ro', services['gateway']['volumes'])
        self.assertIn('edge_secrets:/run/maps:ro', services['edge']['volumes'])
        # Every file the edge is configured to read, as the local stack writes that configuration.
        stack = (ROOT/'scripts/dev/local_identity_stack.py').read_text()
        config = next(node for node in ast.parse(stack).body if isinstance(node, ast.FunctionDef) and node.name=='write_config')
        configured = set(re.findall(r'/run/maps/([a-z0-9./-]+)', ast.get_source_segment(stack,config)))|{'java-adapter.json'}
        # ...and every file the edge's own environment names (the security journal key).
        configured |= {m for value in services['edge']['environment'].values() for m in re.findall(r'^/run/maps/([a-z0-9./-]+)$', value)}
        self.assertEqual(configured, set(placed('edge')), 'Default edge configuration lost an installed dependency')
        installed = {name for line in re.findall(r'place \d+ /edge (.*)', secrets.replace('\\\n',' ')) for name in line.split()}
        references = set(re.findall(r'/run/maps/([a-z0-9./-]+)', stack))
        self.assertLessEqual(references, installed, 'Configured optional dependency is not installed')
        read = set(re.findall(r'/run/tls/([a-z.-]+)', ' '.join(services['database']['command'])))
        self.assertEqual(read, set(placed('database')))

    def test_the_local_stack_replaces_only_what_the_real_server_reaches_over_the_network(self):
        self.assertEqual(set(local['services']), {'secrets-init', 'edge', 'identity', 'identity-app', 'identity-database', 'identity-cache'})
        self.assertEqual(set(local['services']['edge']), {'depends_on'})
        self.assertTrue(local['networks']['identity_data']['internal'])
        environment = local['services']['identity']['environment']
        # An imported settings file outranks the maps profile, and identity-service.yml sets server.port to 8086.
        self.assertEqual(environment['SERVER_PORT'], '8446')
        self.assertEqual(environment['SPRING_PROFILES_ACTIVE'], 'maps')
        self.assertNotIn('DEV_OTP_ENABLED', environment)
        stack = (ROOT/'scripts/dev/local_identity_stack.py').read_text()
        self.assertEqual(re.findall(r'GRANT (maps_[a-z_]+) TO relay_runtime', stack), ['maps_relay'])

    def test_the_local_app_is_the_same_service_without_the_rights_of_maps(self):
        """A pass is made by the app's IdentityService and used at the one for Maps, so both share their stores and secrets."""
        maps, app = local['services']['identity'], local['services']['identity-app']
        for name in ('image', 'networks', 'cap_drop', 'security_opt', 'read_only', 'mem_limit'):
            self.assertEqual(app[name], maps[name], name)
        for name in ('DB_URL', 'DB_USERNAME', 'DB_PASSWORD', 'REDIS_HOST', 'IDENTITY_HMAC_SECRET', 'SPRING_CONFIG_IMPORT'):
            self.assertEqual(app['environment'][name], maps['environment'][name], name)
        self.assertNotIn('SPRING_PROFILES_ACTIVE', app['environment'])
        self.assertNotIn('DEV_OTP_ENABLED', app['environment'])
        self.assertEqual([k for k in app['environment'] if k.startswith('MAPS_IDENTITY')], [])
        self.assertNotIn('identity_secrets:/run/maps:ro', app['volumes'])
        self.assertEqual(app['environment']['IDENTITY_SIGNIN_MAPSORIGIN'], '${MAPS_PUBLIC_ORIGIN:?required}')
        self.assertEqual(app['ports'], ['127.0.0.1::8086'])

    def test_local_identity_pool_overrides_imported_settings(self):
        environment = local['services']['identity']['environment']
        for key, value in {
            'SPRING_DATASOURCE_HIKARI_CONNECTIONTIMEOUT': '250',
            'SPRING_DATASOURCE_HIKARI_MAXIMUMPOOLSIZE': '8',
            'SPRING_DATASOURCE_HIKARI_MINIMUMIDLE': '1',
        }.items():
            with self.subTest(setting=key):
                self.assertEqual(environment.get(key), value)


class LocalCertificateTest(unittest.TestCase):
    def test_generated_service_chain_passes_strict_verification(self):
        import importlib.util
        import subprocess
        import tempfile
        from unittest.mock import patch
        java = Path('/opt/homebrew/opt/openjdk@21')
        if not (java/'bin/keytool').exists():
            self.skipTest('requires the local JDK 21 fixture tool')
        spec = importlib.util.spec_from_file_location('local_identity_stack', ROOT/'scripts/dev/local_identity_stack.py')
        stack = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(stack)
        with tempfile.TemporaryDirectory(prefix='maps-certificate-contract-') as temporary:
            runtime = Path(temporary)
            private = runtime/'private'
            private.mkdir(mode=0o700)
            with patch.object(stack, 'RUNTIME', runtime), patch.object(stack, 'PRIVATE', private):
                stack.certificates(java, 'disposable-fixture-only')
            for name, hostname in [('identity-server', 'localhost'), ('edge-server', 'edge'), ('database-server', 'database')]:
                result = subprocess.run(['openssl', 'verify', '-x509_strict', '-purpose', 'sslserver', '-verify_hostname', hostname,
                                         '-CAfile', str(private/'ca.pem'), str(private/(name+'.pem'))], capture_output=True)
                self.assertEqual(result.returncode, 0, 'strict server certificate verification failed: '+name)
            for name in ['edge-client', 'gateway-client']:
                result = subprocess.run(['openssl', 'verify', '-x509_strict', '-purpose', 'sslclient',
                                         '-CAfile', str(private/'ca.pem'), str(private/(name+'.pem'))], capture_output=True)
                self.assertEqual(result.returncode, 0, 'strict client certificate verification failed: '+name)


class ProxyTest(unittest.TestCase):
    def setUp(self):
        self.pattern = re.compile(re.search(r'path_regexp (\S+)', caddy).group(1))

    def test_every_gateway_path_reaches_the_gateway(self):
        for path in ('/api/v1/capabilities', '/api/v1/maps-session/session', '/api/v1/routes/calculate', '/api/v1/not-declared',
                     f'/assets/{HASH}/styles/streets.json', f'/public/{HASH}/basemap.json','/terrain/capabilities.json',f'/terrain/{HASH}/dem/14/11723/7596.png'):
            self.assertRegex(path, self.pattern)

    def test_the_web_build_is_not_taken_for_map_data(self):
        for path in ('/', '/index.html', '/assets/index-BigBCz6e.js', '/assets/maplibre-gl-worker.mjs', '/public/logo.svg', '/apiary'):
            self.assertNotRegex(path, self.pattern)

    def test_nothing_but_the_gateway_is_proxied(self):
        self.assertEqual(re.findall(r'reverse_proxy (\S+)', caddy), ['gateway:8080'])

    def test_operator_paths_are_closed_before_the_web_app_fallback(self):
        closed = re.search(r'@closed \{\s*path ([^\n]+)', caddy).group(1).split()
        for path in ('/healthz', '/readyz', '/metrics', '/actuator', '/actuator/*', '/maps-service/*'):
            self.assertIn(path, closed)
        self.assertLess(caddy.index('handle @gateway'), caddy.index('handle @closed'))
        self.assertLess(caddy.index('handle @closed'), caddy.index('try_files'))

    def test_a_request_for_another_host_is_refused(self):
        self.assertIn('strict_sni_host on', caddy)


if __name__ == '__main__':
    unittest.main()
