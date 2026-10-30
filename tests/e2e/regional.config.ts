import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./regional',testMatch:['functional.spec.ts','country-workspace.spec.ts'],timeout:100000,globalTimeout:360000,projects:shared.projects!.filter(p=>['chromium-desktop','firefox-desktop'].includes(p.name!))});
