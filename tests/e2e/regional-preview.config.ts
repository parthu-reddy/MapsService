import {defineConfig,devices} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./regional',testMatch:'functional.spec.ts',timeout:100000,globalTimeout:540000,
 projects:[
  ...shared.projects!.filter(p=>['chromium-desktop','firefox-desktop','chromium-android-emulated','webkit-ios-emulated'].includes(p.name!)),
  {name:'webkit-tablet-emulated',use:{...devices['iPad (gen 7)'],browserName:'webkit'}},
 ]});
