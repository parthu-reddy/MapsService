import {defineConfig} from '@playwright/test';
import shared from './mapexperience.config';
export default defineConfig({...shared,testDir:'./roads',timeout:60000});
