import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./identity',globalTimeout:360000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(project=>({...project,use:{...project.use,ignoreHTTPSErrors:true}}))});
