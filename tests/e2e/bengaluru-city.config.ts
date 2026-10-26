import {defineConfig} from '@playwright/test';
import base from './playwright.config';
export default defineConfig({...base,testDir:'./city-preview',timeout:90000,globalTimeout:240000,
 projects:base.projects!.filter(p=>['chromium-desktop','firefox-desktop'].includes(p.name!)),
});
