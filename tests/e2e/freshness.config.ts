import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./work-dashboard',testMatch:'freshness.spec.ts',timeout:30000,projects:[shared.projects!.find(p=>p.name==='chromium-desktop')!]});
