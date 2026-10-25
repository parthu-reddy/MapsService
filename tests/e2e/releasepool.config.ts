import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./releasepool',testMatch:'pinning.spec.ts',timeout:45000,globalTimeout:600000});
