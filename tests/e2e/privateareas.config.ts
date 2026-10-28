import {defineConfig} from '@playwright/test';
import shared from './mapexperience.config';
export default defineConfig({...shared,testDir:'./privateareas',timeout:75000});
