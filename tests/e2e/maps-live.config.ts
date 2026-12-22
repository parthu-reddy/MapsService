import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
import {recorded} from './recording';

// Only an owned review stack on loopback has an untrusted certificate, and only it runs outside Chromium.
const loopback=/^maps-review-[a-z0-9]+$/.test(process.env.MAPS_LIVE_COMPOSE_PROJECT??'')&&/^https:\/\/localhost:\d+$/.test(process.env.MAPS_SESSION_ORIGIN??'');

// Live cookies and codes must never enter traces or automatic screenshots, and never video of a real site. The one exception
// (user, 22 December 2026): MAPS_E2E_VIDEO=on films an owned review stack on loopback, whose accounts and codes are
// throwaway, so nothing on screen is masked. Anywhere else that setting stops the run. Traces stay off everywhere.
// The spec retains finite diagnostics and explicitly masked screenshots.
export default defineConfig(recorded({...shared,testDir:'./maps-live',globalTimeout:Number(process.env.MAPS_LIVE_GLOBAL_TIMEOUT_MS??240000),timeout:120000,
 use:{...shared.use,ignoreHTTPSErrors:loopback,trace:'off',video:'off',screenshot:'off'},
 projects:shared.projects?.filter(p=>loopback||p.name==='chromium-desktop').map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:loopback,trace:'off',video:'off',screenshot:'off'}}))},loopback));
