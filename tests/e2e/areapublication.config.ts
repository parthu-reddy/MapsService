import {defineConfig} from '@playwright/test';
import shared from './mapexperience.config';
export default defineConfig({...shared,testDir:'./areapublication',timeout:60000});
