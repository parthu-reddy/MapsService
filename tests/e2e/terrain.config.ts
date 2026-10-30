import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./terrain',timeout:90000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(p=>({...p,use:{...p.use,ignoreHTTPSErrors:true}}))});
