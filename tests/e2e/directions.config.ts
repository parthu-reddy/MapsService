import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./directions',timeout:90000,globalTimeout:1200000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:true}}))});
