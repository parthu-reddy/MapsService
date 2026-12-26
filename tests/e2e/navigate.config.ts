import {defineConfig} from '@playwright/test';
import {resolve} from 'node:path';
import shared from './playwright.config';
const port=process.env.MAPS_NAVIGATE_PORT??'8793',web=resolve(import.meta.dirname,'../../apps/web/node_modules/vite/bin/vite.js');
const vite=(command:string)=>`node ${JSON.stringify(web)} ${command} --config ${JSON.stringify(resolve(import.meta.dirname,'navigate-vite.config.ts'))}`;
export default defineConfig({...shared,testDir:'./navigate',timeout:90000,use:{...shared.use,baseURL:`http://127.0.0.1:${port}`},
 webServer:{command:`${vite('build')} && ${vite('preview')}`,url:`http://127.0.0.1:${port}/`,reuseExistingServer:false,timeout:120000,stdout:'ignore',stderr:'pipe'}});
