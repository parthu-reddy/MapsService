import {defineConfig} from '@playwright/test';
import shared from './playwright.config';

// Reuse the locked browsers, evidence reporters and zero-retry policy. Keep the
// foundation inventory separate from the already accepted P02 previews.
export default defineConfig({...shared,testDir:'./foundation',globalTimeout:900000});
