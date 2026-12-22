import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
import {recorded} from './recording';
// These suites open only their own local fixtures.
export default defineConfig(recorded({...shared,testDir:'./workflows',globalTimeout:900000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:true}}))},true));
