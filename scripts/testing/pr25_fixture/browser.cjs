// The actual pinned Chromium runs here. Trust comes from its fresh NSS database,
// never ignoreHTTPSErrors, --ignore-certificate-errors or disabled web security.
const { chromium } = require('/pw/node_modules/playwright');

(async () => {
  const server = await chromium.launchServer({
    headless: true,
    host: '0.0.0.0',
    port: 3000,
    wsPath: '/maps-review',
    args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  console.log('Review browser ready', server.wsEndpoint());
  const close = async () => { await server.close(); process.exit(0); };
  process.once('SIGTERM', close);
  process.once('SIGINT', close);
})().catch(error => { console.error(error.message); process.exit(1); });
