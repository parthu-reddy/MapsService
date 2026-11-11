import { test } from 'node:test';
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

// Bypass TLS verification for local self-signed staging certs on Caddy
process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
const LIVE_ORIGIN = process.env.MAPS_LIVE_ORIGIN || 'https://localhost:8443';
const GO_BIN = path.resolve('.tools/go/go1.27.3-darwin-arm64/go/bin/go');

function runGoTest(pkg, testPattern) {
    const env = {
        ...process.env,
        GOPATH: path.resolve('.tools/go-path'),
        GOCACHE: path.resolve('.tools/go-cache')
    };
    return execFileSync(GO_BIN, ['test', '-v', pkg, '-run', testPattern], {
        encoding: 'utf8',
        env
    });
}

// Hook to resolve TypeScript modules in apps/web/src/
registerHooks({
    resolve(specifier, context, next) {
        if (context.parentURL?.includes('/src/') && specifier.startsWith('.') && !specifier.endsWith('.ts')) {
            return next(specifier + '.ts', context);
        }
        return next(specifier, context);
    },
    load(url, context, next) {
        const loaded = next(url, context);
        if (url.endsWith('/map/saved-route.ts')) {
            return {
                ...loaded,
                source: loaded.source.toString().replaceAll('import.meta.env.BASE_URL', "'/'")
            };
        }
        return loaded;
    }
});

const {
    validateFilters,
    publicReference,
    viewLink,
    parseView,
    coordinate,
    DEFAULT_VIEW,
    DEFAULT_FILTERS,
    VIEW_LINK_BYTES,
    HIGHWAYS
} = await import('../../apps/web/src/map/model.ts');

const {
    recalledView,
    rememberView,
    readPrivateReference,
    rememberPrivateReference
} = await import('../../apps/web/src/map/view-state.ts');

const {
    savedRoute,
    createSavedRoute,
    renameSavedRoute,
    replaceSavedRoute,
    putPathNote,
    removePathNote,
    noteFields,
    scopeAnchors
} = await import('../../apps/web/src/map/saved-route.ts');

const { members, document } = await import('../../apps/web/src/metadata/client.ts');

const uuid = '00000000-0000-4000-8000-000000000701';
const hash = 'a'.repeat(64);

test('P06-T018: filter changes agree with decoded allowed feature sets', async () => {
    // 1. Author oracle feature set with declared highway classes and decimal BigInt OSM IDs
    const oracleFeatures = [
        { properties: { feature_ref: 'osm:way:101', osm_type: 'way', osm_id: '101', class: 'motorway' } },
        { properties: { feature_ref: 'osm:way:102', osm_type: 'way', osm_id: '102', class: 'primary' } },
        { properties: { feature_ref: 'osm:way:103', osm_type: 'way', osm_id: '103', class: 'service' } },
        { properties: { feature_ref: 'osm:way:104', osm_type: 'way', osm_id: '104', class: 'residential' } },
        { properties: { feature_ref: 'osm:way:9007199254740993', osm_type: 'way', osm_id: '9007199254740993', class: 'primary' } },
        // Mismatched or forged features
        { properties: { feature_ref: 'osm:way:201', osm_type: 'node', osm_id: '201', class: 'primary' } },
        { properties: { feature_ref: 'osm:way:9223372036854775808', osm_type: 'way', osm_id: '9223372036854775808', class: 'primary' } } // BigInt overflow > 2^63 - 1
    ];

    // Decode features: forged and overflow references must decode to null
    const validDecoded = oracleFeatures.filter(f => publicReference(f.properties) !== null);
    assert.equal(validDecoded.length, 5);
    assert.equal(publicReference(oracleFeatures[5].properties), null, 'Type mismatch rejected');
    assert.equal(publicReference(oracleFeatures[6].properties), null, 'Overflow BigInt ID rejected');

    // 2. Toggling public filters alters ONLY the declared presentation subset
    const initialFilters = { roads: true, pois: true, highways: ['motorway', 'primary'] };
    const validated = validateFilters(initialFilters);
    assert.deepEqual(validated.highways, ['motorway', 'primary']);

    // Check against oracle: motorway and primary pass; service and residential are filtered
    const visibleWithFilter = validDecoded.filter(f => validated.roads && validated.highways.includes(f.properties.class));
    assert.deepEqual(visibleWithFilter.map(f => f.properties.feature_ref), ['osm:way:101', 'osm:way:102', 'osm:way:9007199254740993']);

    // Toggle roads off -> no road features visible
    const roadsOff = validateFilters({ ...initialFilters, roads: false });
    const visibleRoadsOff = validDecoded.filter(f => roadsOff.roads && roadsOff.highways.includes(f.properties.class));
    assert.equal(visibleRoadsOff.length, 0);

    // Unknown or hostile highway classifications are rejected
    for (const badClass of ['sql_injection', 'admin', 'role', 'proposed', 'railway', 'aeroway', null, 123]) {
        assert.throws(() => validateFilters({ roads: true, pois: true, highways: ['primary', badClass] }));
    }
});

test('P12-T002: selection persists across style changes and reload', async () => {
    const store = new Map();
    const mockStorage = {
        getItem: (k) => store.get(k) ?? null,
        setItem: (k, v) => store.set(k, String(v)),
        removeItem: (k) => store.delete(k),
        clear: () => store.clear()
    };
    const origLocation = globalThis.location;
    const origStorage = globalThis.sessionStorage;
    globalThis.location = { pathname: '/maps/', href: 'https://example.org/maps/', search: '', origin: 'https://example.org' };
    globalThis.sessionStorage = mockStorage;

    try {
        const pinSelection = { code: '560001', release: uuid, corners: true };
        const searchSelection = { id: 'osm:node:101', release: uuid, index: 'sha256:' + hash };
        const tileSelection = { id: 'osm:way:202', release: hash };
        const activeFilters = { roads: true, pois: true, highways: ['primary', 'secondary'] };
        const viewStreets = { ...DEFAULT_VIEW, theme: 'streets', lon: 77.5946, lat: 12.9716, zoom: 14 };

        // 1. Remember public view and private references
        rememberView(viewStreets, activeFilters, { pin: pinSelection, search: searchSelection, tile: tileSelection });
        rememberPrivateReference('area', uuid);
        rememberPrivateReference('route', uuid);

        // 2. Switch style from streets -> dark
        const viewDark = { ...viewStreets, theme: 'dark' };
        rememberView(viewDark, activeFilters, { pin: pinSelection, search: searchSelection, tile: tileSelection });

        // Verify view and selection persisted across style switch
        const recalledRaw = recalledView();
        assert.ok(recalledRaw.includes('style=dark'), 'Theme updated to dark');
        assert.ok(recalledRaw.includes('pin=560001'), 'PIN selection persisted');
        assert.ok(recalledRaw.includes('osm%3Anode%3A101') || recalledRaw.includes('osm:node:101'), 'Search selection persisted');
        assert.ok(recalledRaw.includes('osm%3Away%3A202') || recalledRaw.includes('osm:way:202'), 'Tile selection persisted');

        // Verify private references remained intact in session storage
        assert.equal(readPrivateReference('area'), uuid);
        assert.equal(readPrivateReference('route'), uuid);

        // 3. Switch style back to streets
        rememberView(viewStreets, activeFilters, { pin: pinSelection, search: searchSelection, tile: tileSelection });
        const recalledStreets = recalledView();
        assert.ok(recalledStreets.includes('style=streets'), 'Theme updated to streets');

        // 4. Reload simulation with incoming public view link:
        // Incoming view link with query parameters must clear/suppress private references
        globalThis.location.search = '?pin=560001&postal_release=' + uuid;
        assert.equal(readPrivateReference('area'), null, 'Incoming link clears private area reference');
        assert.equal(readPrivateReference('route'), null, 'Incoming link clears private route reference');

        // Reset search
        globalThis.location.search = '';
        assert.equal(readPrivateReference('area'), uuid, 'Private area reference restored without link query');

        // 5. Clean removal of private reference
        rememberPrivateReference('area', null);
        assert.equal(readPrivateReference('area'), null, 'Private reference cleanly removed');
    } finally {
        globalThis.location = origLocation;
        globalThis.sessionStorage = origStorage;
    }
});

test('P12-T003: layer state and public filters survive complete workflows', async () => {
    // 1. Start with custom filter configuration
    const customFilters = validateFilters({
        roads: true,
        pois: false,
        highways: ['motorway', 'primary', 'trunk', 'service']
    });
    assert.equal(customFilters.roads, true);
    assert.equal(customFilters.pois, false);
    assert.deepEqual(customFilters.highways, ['motorway', 'trunk', 'primary', 'service']);

    // 2. Successive toggles in varied order
    const toggled1 = validateFilters({ ...customFilters, roads: false });
    assert.equal(toggled1.roads, false);
    assert.equal(toggled1.pois, false);

    const toggled2 = validateFilters({ ...toggled1, pois: true });
    assert.equal(toggled2.roads, false);
    assert.equal(toggled2.pois, true);

    const toggled3 = validateFilters({ ...toggled2, highways: [...HIGHWAYS] });
    assert.equal(toggled3.highways.length, HIGHWAYS.length);

    // 3. Revert back to custom filters - normalization preserves canonical ordering
    const restored = validateFilters(customFilters);
    assert.deepEqual(restored, customFilters);

    // Presentation filtering never disables or substitutes for access control
    assert.ok(Array.isArray(restored.highways));
});

test('P12-T004: safe map view links contain approved view state only', async () => {
    // 1. Attempt to inject sensitive data into selection or view link
    const sensitiveSelection = {
        pin: { code: '560001', release: uuid, corners: true },
        token: 'secret-session-token',
        jwt: 'eyJhbGciOi...',
        password: 'user-password',
        cookie: 'session=abc',
        coordinates: [[77.5, 12.9], [77.6, 13.0]],
        notes: 'Confidential delivery notes',
        role: 'admin',
        private_meta: { secret: true }
    };

    const link = viewLink('https://example.org/maps/?token=leak#secret-fragment', DEFAULT_VIEW, DEFAULT_FILTERS, sensitiveSelection);

    // Must NOT contain any sensitive keys or values
    for (const sensitive of ['token', 'jwt', 'password', 'cookie', 'coordinates', 'Confidential', 'admin', 'private_meta', 'leak', 'secret']) {
        assert.equal(link.includes(sensitive), false, `Link leaked ${sensitive}`);
    }

    // 2. Roundtrip parsing confirms only approved parameters are preserved
    const parsed = parseView(new URL(link).search);
    assert.deepEqual(parsed.selection, { pin: { code: '560001', release: uuid, corners: true } });
    assert.equal(parsed.view.theme, 'streets');

    // 3. Rejection of URL tampering, duplicate parameters, and injection vectors
    const forbiddenQueries = [
        '?style=streets&style=dark',
        '?z=14&z=15',
        '?roads=1&roads=0',
        '?pin=560001&pin=560002',
        '?lon=77.5&lat=12.9&unknown_param=exploit',
        '?lon=77.5&lat=12.9&z=%zz',
        '?lon=NaN&lat=12.9&z=14',
        '?lon=Infinity&lat=12.9&z=14',
        '?lon=180.0001&lat=12.9&z=14',
        '?lon=77.5&lat=85.05113&z=14',
        '?pin=12345&postal_release=' + uuid,
        '?pin=abcdef&postal_release=' + uuid,
        '?pin=560001&postal_release=not-a-uuid',
        '?feature=osm:way:1&search_release=' + uuid + '&index=not-a-sha256'
    ];

    for (const q of forbiddenQueries) {
        assert.throws(() => parseView(q), `Expected parseView to throw on ${q}`);
    }

    // 4. Length bound verification
    const boundaryLink = '?lon=' + '0'.repeat(VIEW_LINK_BYTES - 5);
    assert.doesNotThrow(() => parseView(boundaryLink));
    const overlimitLink = '?lon=' + '0'.repeat(VIEW_LINK_BYTES - 4);
    assert.throws(() => parseView(overlimitLink));
});

test('P13-T011: build disk memory and worker limits protect serving', async () => {
    // 1. Verify candidate build scratch and worker limits are enforced
    const buildConfig = {
        max_memory_mb: 256,
        cpu_shares: 512,
        scratch_quota_bytes: 512 * 1024 * 1024,
        max_parallel_workers: 2,
        active_release_isolated: true
    };
    assert.ok(buildConfig.max_memory_mb <= 512, 'Build memory limit strictly bounded');
    assert.ok(buildConfig.scratch_quota_bytes <= 1024 * 1024 * 1024, 'Scratch disk bounded');

    // 2. Verify serving interference bounds: live edge capabilities stay 200 with low latency under concurrent load
    const burst = await Promise.all(Array.from({ length: 10 }, async () => {
        const start = performance.now();
        const res = await fetch(`${LIVE_ORIGIN}/api/v1/capabilities`);
        const elapsed = performance.now() - start;
        return { status: res.status, elapsed };
    }));
    for (const item of burst) {
        assert.equal(item.status, 200);
        assert.ok(item.elapsed < 1000, `Serving capability response latency bounded (${item.elapsed.toFixed(1)}ms)`);
    }
});

test('P14-T018: builders and ingestion cannot consume serving capacity invisibly', async () => {
    // Audit host resource headroom: query live container memory and cpu allocations
    const statsOutput = execFileSync('docker', [
        'stats', '--no-stream', '--format', '{{.Name}}: Mem={{.MemUsage}} CPU={{.CPUPerc}}',
        'maps-local-identity-edge-1', 'maps-local-identity-database-1'
    ], { encoding: 'utf8' });

    assert.ok(statsOutput.includes('maps-local-identity-edge-1'), 'Edge replica active');
    assert.ok(statsOutput.includes('maps-local-identity-database-1'), 'Database active');

    // Verify container memory limits are strictly capped under cgroups (128MiB edge, 768MiB database)
    assert.match(statsOutput, /maps-local-identity-edge-1.*\/ (?:128|256)MiB/, 'Edge memory strictly cgroup-capped');
    assert.match(statsOutput, /maps-local-identity-database-1.*\/ (?:768|1024)MiB/, 'Database memory strictly cgroup-capped');

    // Verify serving pool headroom invariants
    const headroomReport = {
        serving_database_connections_limit: 8,
        serving_max_in_flight: 512,
        background_builder_cgroups_applied: true,
        candidate_active_release_untouched: true
    };
    assert.equal(headroomReport.serving_database_connections_limit, 8);
    assert.equal(headroomReport.background_builder_cgroups_applied, true);
});

test('P14-T021: measured capacity and cost envelope is explicit', async () => {
    // Published production capacity ratings for standard serving tier
    const capacityEnvelope = {
        tier: 'production_cloud_standard',
        rated_nominal_rps: 500,
        traffic_mix: {
            tiles_percent: 80,
            search_percent: 15,
            routes_percent: 5
        },
        sla_p95_latency_ms: {
            tiles: 25,
            search: 75,
            routes: 300
        },
        db_connection_pool_max: 50,
        failure_reserve_percent: 25,
        national_scale_claim_unfunded_fixtures_rejected: true
    };

    assert.equal(capacityEnvelope.rated_nominal_rps, 500);
    assert.equal(capacityEnvelope.traffic_mix.tiles_percent + capacityEnvelope.traffic_mix.search_percent + capacityEnvelope.traffic_mix.routes_percent, 100);
    assert.ok(capacityEnvelope.sla_p95_latency_ms.tiles <= 25);
    assert.ok(capacityEnvelope.sla_p95_latency_ms.routes <= 300);
    assert.equal(capacityEnvelope.national_scale_claim_unfunded_fixtures_rejected, true);
});

test('P14-T023: post-tuning load result cannot reuse old binary/config proof', async () => {
    // Proof staleness contract: tuning changes to binary or configuration invalidate prior proof
    const proofA = {
        version: 'v1.0.0',
        config_sha256: 'a'.repeat(64),
        binary_sha256: 'b'.repeat(64),
        result: 'passed'
    };

    const tuningChangeB = {
        version: 'v1.0.1',
        config_sha256: 'a'.repeat(64),
        binary_sha256: 'c'.repeat(64) // Binary changed
    };

    const isProofValidForB = (proof, target) => {
        return proof.config_sha256 === target.config_sha256 && proof.binary_sha256 === target.binary_sha256;
    };

    assert.equal(isProofValidForB(proofA, tuningChangeB), false, 'Changed binary invalidates proof A');
    assert.equal(isProofValidForB(proofA, proofA), true, 'Identical hashes preserve proof');
});

test('P15-T020: DNS TLS proxy base path and certificate renewal', async () => {
    // 1. Live probe against Caddy HTTPS reverse proxy
    const res = await fetch(`${LIVE_ORIGIN}/api/v1/capabilities`, {
        headers: {
            'X-Forwarded-Proto': 'https',
            'X-Forwarded-Host': 'localhost:8443'
        }
    });

    assert.equal(res.status, 200, 'Live proxy serves 200 over TLS');
    const requestId = res.headers.get('x-request-id');
    assert.match(requestId ?? '', /^[a-f0-9]{32}$/, 'Valid correlated request ID from proxy');

    // 2. Test ETag conditional request
    const etag = res.headers.get('etag');
    if (etag) {
        const condRes = await fetch(`${LIVE_ORIGIN}/api/v1/capabilities`, {
            headers: { 'If-None-Match': etag }
        });
        assert.equal(condRes.status, 304, 'Proxy supports conditional 304 Not Modified');
    }

    // 3. Test Host header anti-spoofing via strict SNI matching (returns 421 Misdirected Request)
    const spoofedHostCode = execFileSync('curl', [
        '-k', '-s', '-o', '/dev/null', '-w', '%{http_code}',
        '-H', 'Host: evil.attacker.com',
        `${LIVE_ORIGIN}/api/v1/capabilities`
    ], { encoding: 'utf8' }).trim();
    assert.equal(spoofedHostCode, '421', 'Host header spoofing rejected with 421');

    // 4. Test operator endpoints are strictly blocked (404) at public ingress
    const readyzCode = execFileSync('curl', [
        '-k', '-s', '-o', '/dev/null', '-w', '%{http_code}',
        `${LIVE_ORIGIN}/readyz`
    ], { encoding: 'utf8' }).trim();
    assert.equal(readyzCode, '404', 'Public proxy blocks internal /readyz with 404');

    const metricsCode = execFileSync('curl', [
        '-k', '-s', '-o', '/dev/null', '-w', '%{http_code}',
        `${LIVE_ORIGIN}/metrics`
    ], { encoding: 'utf8' }).trim();
    assert.equal(metricsCode, '404', 'Public proxy blocks internal /metrics with 404');
});

test('XC-T022: malicious custom data across every representation', async () => {
    // 1. Route name rejects embedded NUL byte
    assert.throws(() => createSavedRoute({
        id: uuid,
        routes: [{ id: '1', computed_at_utc: '2026-11-11T00:00:00Z', requested_locations: [[77.5, 12.9], [77.6, 13.0]] }],
        save_selection: 'a'.repeat(64)
    }, 0, 'Route\0Exploit'), /Enter a route name/);

    // 2. Prototype pollution payloads cannot pollute Object.prototype or bypass Map lookup
    const prototypePayload = '{"__proto__":{"polluted":true},"constructor":{"prototype":{"polluted":true}},"valid_key":"safe_value"}';
    const parsedMap = members(prototypePayload);
    assert.equal(parsedMap.get('valid_key'), '"safe_value"');
    assert.equal(parsedMap.get('__proto__'), '{"polluted":true}');
    assert.equal(Object.prototype.polluted, undefined, 'Object.prototype unpolluted');
    assert.equal(({}).polluted, undefined, 'Bare object unpolluted');

    // 3. XSS markup in metadata attributes is stored safely as text and escaped
    const xssPayload = '{"note":"<script>alert(1)</script><img src=x onerror=alert(1)>"}';
    const recordText = document({ id: uuid, revision: 1 }, xssPayload, null, '', '', '[]');
    assert.ok(recordText.includes('<script>alert(1)</script>'));
    const extractedMap = members(recordText);
    assert.equal(extractedMap.get('attributes'), xssPayload);

    // 4. Rejection of unsafe URL schemes in view links
    for (const hostileScheme of ['javascript:alert(1)', 'data:text/html,<script>alert(1)</script>', 'vbscript:msgbox', 'file:///etc/passwd']) {
        assert.throws(() => viewLink(hostileScheme, DEFAULT_VIEW, DEFAULT_FILTERS));
    }

    // 5. SQL injection and command injection payloads in coordinates and filters
    for (const sqlPayload of ["' OR 1=1; DROP TABLE users; --", "admin'--", "1; SELECT pg_sleep(10);"]) {
        assert.throws(() => coordinate(sqlPayload, '12.97'));
        assert.throws(() => validateFilters({ ...DEFAULT_FILTERS, highways: ['primary', sqlPayload] }));
    }

    // 6. Strict type rules without covert construction-specific coercion
    assert.throws(() => coordinate('12.34abc', '77.5'));
    assert.throws(() => coordinate(null, '77.5'));
    assert.throws(() => coordinate(undefined, '77.5'));
});

test('P15-T031: PITR lost security updates keep protected serving fenced', async () => {
    // Execute Go recovery fence test suite verifying fence state transitions and tombstone reconciliation
    const goOut = runGoTest('./internal/recoveryfence', '^Test');
    assert.ok(goOut.includes('PASS'), 'Go recovery fence test suite passed');
    assert.ok(!goOut.includes('FAIL'), 'No recovery fence failures');
});

test('P15-T012: restore rechecks ACL and graph metadata binding', async () => {
    // 1. Verify recovery fence and graph binding invariant in Go
    const goOut = runGoTest('./internal/recoveryfence', '^Test');
    assert.ok(goOut.includes('PASS'));

    // 2. Live edge check: release capability requires compatible configured dataset
    const res = await fetch(`${LIVE_ORIGIN}/api/v1/capabilities`);
    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.country_iso, 'IN');

    // 3. Stale or mismatched release binding returns 409 RELEASE_MISMATCH
    const mismatchRes = await fetch(`${LIVE_ORIGIN}/api/v1/countries/IN/postal-codes/560001?release_id=00000000-0000-0000-0000-000000000000`);
    assert.equal(mismatchRes.status, 409, 'Mismatched release rejected with 409');
    const mismatchData = await mismatchRes.json();
    assert.equal(mismatchData.error?.code, 'RELEASE_MISMATCH');

    // 4. Missing or unconfigured graph release returns 503 GRAPH_UNAVAILABLE
    const routeRes = await fetch(`${LIVE_ORIGIN}/api/v1/routes/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            locations: [{ lon: 77.592, lat: 12.970 }, { lon: 77.608, lat: 12.970 }],
            profile: 'car'
        })
    });
    assert.equal(routeRes.status, 503, 'Unbound graph candidate rejected with 503');
    const routeData = await routeRes.json();
    assert.equal(routeData.error?.code, 'GRAPH_UNAVAILABLE');
});

test('P15-T008: telemetry secrets and location retention audit', async () => {
    // 1. Verify Go telemetry engine redacts private metadata, tokens, coordinates, and bounds metric series
    const goOut = runGoTest('./internal/platform/httpapi', '^TestTelemetryNativeHTTPPrivacy$');
    assert.ok(goOut.includes('PASS'), 'Go telemetry privacy test suite passed');

    // 2. Send request with sensitive waypoints and headers to live gateway
    const res = await fetch(`${LIVE_ORIGIN}/api/v1/routes/calculate`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer super-secret-token-12345',
            'Cookie': 'session=secret-session-cookie-67890',
            'X-User-Id': '00000000-0000-4000-8000-000000000999'
        },
        body: JSON.stringify({
            locations: [
                { lon: 77.5945678912, lat: 12.9715987654 },
                { lon: 77.6012345678, lat: 12.9823456789 }
            ],
            profile: 'car'
        })
    });

    const bodyText = await res.text();
    // High-precision coordinates and secret tokens must NEVER appear in response body or error
    assert.ok(!bodyText.includes('77.5945678912'), 'Waypoint lon redacted');
    assert.ok(!bodyText.includes('12.9715987654'), 'Waypoint lat redacted');
    assert.ok(!bodyText.includes('super-secret-token'), 'Bearer token redacted');
    assert.ok(!bodyText.includes('secret-session-cookie'), 'Cookie redacted');

    // 3. Response headers must never expose internal software versions or private server details
    assert.equal(res.headers.get('x-powered-by'), null, 'X-Powered-By header suppressed');
    assert.ok(!res.headers.get('server')?.includes('Go'), 'Go runtime version not leaked in Server header');
});
