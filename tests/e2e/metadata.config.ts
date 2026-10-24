import {defineConfig} from '@playwright/test';
import shared from './mapexperience.config';
export default defineConfig({...shared,testDir:'./metadata',timeout:60000});
