import {defineConfig} from '@playwright/test';
import {resolve} from 'node:path';
import shared from './playwright.config';
const port=process.env.MAPS_NAVIGATE_PORT??'8793',web=resolve(import.meta.dirname,'../../apps/web/node_modules/vite/bin/vite.js');
export default defineConfig({...shared,testDir:'./navigate',timeout:90000,use:{...shared.use,baseURL:`http://127.0.0.1:${port}`},
 webServer:{command:`node ${JSON.stringify(web)} --config ${JSON.stringify(resolve(import.meta.dirname,'navigate-vite.config.ts'))}`,url:`http://127.0.0.1:${port}/`,reuseExistingServer:false,timeout:60000,stdout:'ignore',stderr:'pipe'}});
