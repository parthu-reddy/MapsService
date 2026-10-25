import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./releasepool',testMatch:'workspace-live.spec.ts',timeout:60000,globalTimeout:240000});
