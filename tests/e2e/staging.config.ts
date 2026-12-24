import {defineConfig} from '@playwright/test';
import shared from './playwright.config';

// The deployed staging site (python3 scripts/e2e/staging.py). Anonymous journeys only: no account, cookie or code is
// used, so traces, video and failure screenshots stay on. Certificates are checked as a browser checks them.
export default defineConfig({...shared,testDir:'./staging',timeout:90000,globalTimeout:600000,
 use:{...shared.use,ignoreHTTPSErrors:false},
 projects:shared.projects?.map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:false}}))});
