import {defineConfig} from '@playwright/test';
import shared from './playwright.config';

// Live cookies/codes must never enter traces, video or automatic screenshots.
// The spec retains finite diagnostics and explicitly masked screenshots.
export default defineConfig({...shared,testDir:'./maps-live',globalTimeout:Number(process.env.MAPS_LIVE_GLOBAL_TIMEOUT_MS??240000),timeout:120000,
 use:{...shared.use,ignoreHTTPSErrors:false,trace:'off',video:'off',screenshot:'off'},
 projects:shared.projects?.filter(p=>p.name==='chromium-desktop').map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:false,trace:'off',video:'off',screenshot:'off'}}))});
