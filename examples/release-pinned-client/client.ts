/** Public release pinning only. A renderer must be recreated on explicit reload.
 * This module never authenticates, grants private access or falls back to a new set. */
export type Service = 'graph' | 'tiles' | 'search';
export type ReleasePin = Readonly<{contract: 1; release: string; expires_at_utc: string;
  synthetic: boolean; services: Readonly<Record<Service, string>>}>;
export class ReleaseError extends Error {
  constructor(readonly code: string) { super(code); }
}
export class ReleaseClient {
  #pin: ReleasePin | undefined;
  readonly #base: URL;
  constructor(base: string) {
    this.#base = new URL(base);
    if (!['http:', 'https:'].includes(this.#base.protocol) || this.#base.username || this.#base.password ||
        this.#base.search || this.#base.hash || !this.#base.pathname.endsWith('/')) throw new ReleaseError('INVALID_RELEASE_BASE');
  }
  get pin(): ReleasePin | undefined { return this.#pin; }
  async connect(signal?: AbortSignal): Promise<ReleasePin> {
    if (this.#pin) return this.#pin;
    const response = await fetch(new URL('v1/context', this.#base), {credentials: 'omit', cache: 'no-store', redirect: 'error', signal});
    if (!response.ok) throw new ReleaseError('RELEASE_UNAVAILABLE');
    const p = await response.json();
    if (p.contract !== 1 || !/^[a-f0-9]{64}$/.test(p.release) || typeof p.synthetic !== 'boolean' ||
        !Number.isFinite(Date.parse(p.expires_at_utc)) || Date.parse(p.expires_at_utc) <= Date.now()) throw new ReleaseError('INVALID_RELEASE_CONTEXT');
    const services = {} as Record<Service, string>;
    for (const service of ['graph', 'tiles', 'search'] as const) {
      const expected = new URL(`v1/sets/${p.release}/${service}/`, this.#base);
      if (typeof p.services?.[service] !== 'string' || new URL(p.services[service], this.#base).href !== expected.href) throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
      services[service] = expected.href;
    }
    // Concurrent connects may finish out of order across a switch. First pin wins
    // for this client; no later response can replace a renderer's chosen set.
    this.#pin ??= Object.freeze({contract: 1, release: p.release, expires_at_utc: p.expires_at_utc,
      synthetic: p.synthetic, services: Object.freeze(services)});
    return this.#pin;
  }
  url(service: Service, path: string): string {
    const pin = this.#pin;
    if (!pin || Date.now() >= Date.parse(pin.expires_at_utc)) throw new ReleaseError('RELEASE_RELOAD_REQUIRED');
    if (!path || path.startsWith('/') || /[\\#%]/.test(path) || path.split(/[/?]/).some(p => p === '..' || p === '.')) throw new ReleaseError('INVALID_RELEASE_PATH');
    const url = new URL(path, pin.services[service]);
    if (!url.href.startsWith(pin.services[service])) throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
    return url.href;
  }
  async request(service: Service, path: string, signal?: AbortSignal): Promise<Response> {
    const pin = this.#pin;
    const response = await fetch(this.url(service, path), {credentials: 'omit', redirect: 'error', cache: 'no-store', signal});
    if (response.status === 409 || response.status === 426) throw new ReleaseError('RELEASE_RELOAD_REQUIRED');
    if (!response.ok) throw new ReleaseError('RELEASE_UNAVAILABLE');
    if (response.headers.get('X-Maps-Release') !== pin?.release || response.headers.get('X-Maps-Contract') !== '1') throw new ReleaseError('RELEASE_CONTEXT_MISMATCH');
    return response;
  }
}
