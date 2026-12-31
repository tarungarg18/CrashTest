// Actual browser captures. This script never submits an AI request.
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(new URL('../frontend/package.json',import.meta.url));
const {chromium} = require('@playwright/test');
const out=path.resolve('submission/GHCI-Round2/screens');
fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:900},ignoreHTTPSErrors:true});
const page=await context.newPage();
await page.goto('https://crashtest-ai-4qfc.onrender.com/',{timeout:90000});
await page.getByText('Unable to verify independent provider spending cap',{exact:false}).waitFor({timeout:60000});
await page.screenshot({path:path.join(out,'deployed-provider-unavailable.png')});
for(const [route,name] of [['/','citizen'],['/demo','recorded-example'],['/benchmarks','benchmarks']]){
  await page.goto('https://127.0.0.1:8043'+route);
  await page.waitForTimeout(3500);
  await page.screenshot({path:path.join(out,name+'.png')});
  if(route==='/demo') for(const part of ['original','conflict','source','decision','trace'])
    await page.locator('#'+part).screenshot({path:path.join(out,'recorded-'+part+'.png')});
}
await page.setViewportSize({width:390,height:900});
await page.goto('https://127.0.0.1:8043/demo');
await page.getByRole('heading',{name:'A genuine recorded failure'}).waitFor();
await page.screenshot({path:path.join(out,'recorded-mobile.png'),fullPage:true});
await browser.close();
console.log('Captured actual deployed status and local release UI. No inference submitted.');
