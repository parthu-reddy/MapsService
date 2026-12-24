import {defineConfig,devices} from '@playwright/test';
import path from 'node:path';
const run=process.env.MAPS_E2E_RUN_DIR;
if(!run)throw Error('Use python3 scripts/e2e/run.py so evidence and owned fixtures are configured');
// Chromium draws in software unless a machine with a graphics chip says otherwise (MAPS_E2E_ANGLE=metal on a Mac).
const angle=process.env.MAPS_E2E_ANGLE,drawn=(name:string)=>({name,use:{launchOptions:{chromiumSandbox:true,args:['--use-gl=angle','--use-angle='+angle]}}});
export default defineConfig({
  testDir:'./specs',fullyParallel:false,workers:1,retries:0,forbidOnly:true,maxFailures:Number(process.env.MAPS_E2E_MAX_FAILURES??1),
  timeout:35000,globalTimeout:900000,expect:{timeout:7000},
  outputDir:path.join(run,'artifacts'),
  reporter:[['line'],['json',{outputFile:path.join(run,'playwright.json')}],['junit',{outputFile:path.join(run,'junit.xml')}],['html',{outputFolder:path.join(run,'html'),open:'never'}]],
  use:{headless:true,viewport:{width:1280,height:1000},locale:'en-US',timezoneId:'Asia/Kolkata',
    trace:'retain-on-failure',screenshot:'only-on-failure',video:'retain-on-failure',
    actionTimeout:6000,navigationTimeout:15000,
    launchOptions:{chromiumSandbox:true}},
  projects:[
    {name:'chromium-desktop',use:{browserName:'chromium',channel:'chromium',launchOptions:{chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader']}}},
    {name:'firefox-desktop',use:{browserName:'firefox'}},
    {name:'webkit-desktop',use:{browserName:'webkit'}},
    {name:'chromium-android-emulated',use:{...devices['Pixel 7'],browserName:'chromium',channel:'chromium',launchOptions:{chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader']}}},
    {name:'webkit-ios-emulated',use:{...devices['iPhone 13'],browserName:'webkit'}},
  ],
},angle?{projects:['chromium-desktop','chromium-android-emulated'].map(drawn)}:{});
