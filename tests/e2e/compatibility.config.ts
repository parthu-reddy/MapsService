import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./compatibility',timeout:65000,globalTimeout:900000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(p=>({...p,use:{...p.use,deviceScaleFactor:p.use?.deviceScaleFactor??2,ignoreHTTPSErrors:true}}))});
