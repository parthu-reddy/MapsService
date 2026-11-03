import {defineConfig} from '@playwright/test';
import shared from './playwright.config';
export default defineConfig({...shared,testDir:'./private-projections',timeout:25000,globalTimeout:240000});
