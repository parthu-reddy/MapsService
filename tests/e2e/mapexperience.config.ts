import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./mapexperience',globalTimeout:900000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:true}}))});
