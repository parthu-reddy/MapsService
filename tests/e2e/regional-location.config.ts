import {defineConfig} from '@playwright/test';
import regional from './regional-preview.config';
export default defineConfig({...regional,testMatch:'location.spec.ts'});
