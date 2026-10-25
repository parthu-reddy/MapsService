import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./releasepool',testMatch:'workspace.spec.ts',timeout:60000,globalTimeout:600000});
