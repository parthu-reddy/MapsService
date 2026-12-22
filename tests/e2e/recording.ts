import path from 'node:path';
import type {PlaywrightTestConfig} from '@playwright/test';

/**
 * Opt-in video of every browser window a suite opens: MAPS_E2E_VIDEO=on, set by scripts/e2e/videos.py. Off by default.
 *
 * The test's own window is recorded at its own size and attached to the result. Windows that a test opens itself (a second
 * account, a signed-out visitor) go to <run>/videos. Only video changes: assertions, timeouts and traces stay as they are.
 *
 * `allowed` is false for a suite whose origin may not be filmed. Asking for video there is an error, not a silent skip.
 */
export function recorded(config:PlaywrightTestConfig,allowed:boolean):PlaywrightTestConfig{
 const asked=process.env.MAPS_E2E_VIDEO;
 if(!asked)return config;
 if(asked!=='on')throw Error('MAPS_E2E_VIDEO must be "on" or unset');
 if(!allowed)throw Error('Video is only for an owned maps-review-* stack on https://localhost');
 const dir=path.join(process.env.MAPS_E2E_RUN_DIR!,'videos'),desktop={width:1280,height:1000};
 return {...config,projects:config.projects?.map(project=>{
  const size=project.use?.viewport??config.use?.viewport??desktop;
  return {...project,use:{...project.use,video:{mode:'on' as const,size},contextOptions:{...project.use?.contextOptions,recordVideo:{dir,size:desktop}}}};
 })};
}
