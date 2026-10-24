import {defineConfig} from '@playwright/test';
import shared from './mapexperience.config';
export default defineConfig({...shared,testDir:'./savedareas',timeout:60000});
