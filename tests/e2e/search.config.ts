import {defineConfig} from '@playwright/test';
import shared from './directions.config';
export default defineConfig({...shared,testDir:'./search'});
