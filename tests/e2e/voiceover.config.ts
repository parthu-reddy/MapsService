import {defineConfig} from '@playwright/test';
import path from 'node:path';
// 'agreed' speaks aloud and takes the keyboard: only `scripts/compatibility/voiceover.py run` sets it, and never in CI.
// 'silent' checks the same fixture and the same page text in headless engines, without VoiceOver.
const mode=process.env.MAPS_VOICEOVER,silent=mode==='silent';
if(!silent&&(process.env.CI||mode!=='agreed'))throw Error('VoiceOver journeys are opt-in: use python3 scripts/compatibility/voiceover.py run');
const run=process.env.MAPS_E2E_RUN_DIR!;
// No progress reporter: it would print "passed" for phrases that nobody has approved. The runner prints the result.
export default defineConfig({testDir:'./voiceover',testMatch:silent?'fixture.spec.ts':'journeys.spec.ts',workers:1,fullyParallel:false,retries:0,forbidOnly:true,timeout:silent?90000:240000,globalTimeout:1500000,
 outputDir:path.join(run,'artifacts'),reporter:[['json',{outputFile:path.join(run,'playwright.json')}]],
 projects:silent?[{name:'chromium-desktop',use:{browserName:'chromium',channel:'chromium',launchOptions:{args:['--use-gl=angle','--use-angle=swiftshader']}}},{name:'webkit-desktop',use:{browserName:'webkit'}}]:[{name:'safari'},{name:'chrome'}]});
