import {defineConfig} from '@playwright/test';
import shared from './playwright.config';

// Only an owned review stack on loopback has an untrusted certificate, and only it runs outside Chromium.
const loopback=/^maps-review-[a-z0-9]+$/.test(process.env.MAPS_LIVE_COMPOSE_PROJECT??'')&&/^https:\/\/localhost:\d+$/.test(process.env.MAPS_SESSION_ORIGIN??'');

// Live cookies/codes must never enter traces, video or automatic screenshots.
// The spec retains finite diagnostics and explicitly masked screenshots.
export default defineConfig({...shared,testDir:'./maps-live',globalTimeout:Number(process.env.MAPS_LIVE_GLOBAL_TIMEOUT_MS??240000),timeout:120000,
 use:{...shared.use,ignoreHTTPSErrors:loopback,trace:'off',video:'off',screenshot:'off'},
 projects:shared.projects?.filter(p=>loopback||p.name==='chromium-desktop').map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:loopback,trace:'off',video:'off',screenshot:'off'}}))});
