import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./work-dashboard',testMatch:'dashboard.spec.ts',timeout:45000,globalTimeout:180000,
 projects:[
  {...shared.projects!.find(p=>p.name==='chromium-desktop')!,grep:/@desktop/,use:{...shared.projects!.find(p=>p.name==='chromium-desktop')!.use,launchOptions:{chromiumSandbox:true}}},
  {...shared.projects!.find(p=>p.name==='firefox-desktop')!,grep:/@desktop/},
  {name:'chromium-narrow',grep:/@narrow/,use:{browserName:'chromium',channel:'chromium',viewport:{width:420,height:900},launchOptions:{chromiumSandbox:true}}}
 ]});
