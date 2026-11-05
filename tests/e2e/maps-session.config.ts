import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./maps-session',globalTimeout:240000,timeout:35000,use:{...shared.use,ignoreHTTPSErrors:true},projects:shared.projects?.map(project=>({...project,use:{...project.use,ignoreHTTPSErrors:true}}))});
