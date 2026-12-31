// A real continuous browser recording. No fake responses, no inference POSTs.
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const require=createRequire(new URL('../frontend/package.json',import.meta.url));
const {chromium}=require('@playwright/test');
const scenes=JSON.parse(fs.readFileSync('submission/GHCI-Round2/video-scenes.json','utf8'));
const base=process.env.SUBMISSION_BASE_URL || 'https://crashtest-ai-4qfc.onrender.com';
fs.mkdirSync('tmp/submission-video',{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true});
const context=await browser.newContext({viewport:{width:1280,height:720},ignoreHTTPSErrors:true,recordVideo:{dir:'tmp/submission-video',size:{width:1280,height:720}}});
const page=await context.newPage();
const seen=[];
page.on('request',r=>{if(r.method()!=='GET')throw Error('Recording must remain read only: '+r.method());});
async function badge(local){
  await page.evaluate(local=>{
    const el=document.createElement('div');el.id='recording-disclosure';
    el.style.cssText='position:fixed;bottom:0;left:0;width:100%;z-index:99999;background:#12263b;color:#fff;font:14px Arial;padding:8px 14px;border-top:2px solid teal';
    el.textContent=(local?'LOCAL RELEASE PREVIEW':'ACTUAL PUBLIC RELEASE')+' / Genuine archive + offline recheck / No new AI inference';document.body.append(el);
  },new URL(base).hostname !== 'crashtest-ai-4qfc.onrender.com');
}
async function show(selector){
  await page.locator(selector).evaluate(el=>window.scrollTo({top:window.scrollY+el.getBoundingClientRect().top-90,behavior:'smooth'}));
}
for(const scene of scenes){
  const start=Date.now();
  if(scene.route==='public')await page.goto(base+'/',{timeout:90000});
  else if(scene.route==='original')await page.goto(base+'/demo');
  else if(['source','decision','trace'].includes(scene.route)){
    await page.locator('#'+scene.route).evaluate(el=>el.scrollIntoView({block:'start',behavior:'smooth'}));
    if(scene.route==='trace')await page.getByText('Provenance and complete archived trace',{exact:true}).click();
  } else if(scene.route==='benchmarks')await page.goto(base+'/benchmarks');
  else if(scene.route==='citizen')await page.goto(base+'/');
  if(['public','original','benchmarks','citizen'].includes(scene.route))await badge(scene.route!=='public');
  if(scene.route==='public'){
    await page.waitForTimeout(3000);
    const alerts=page.getByRole('alert');
    const message=await alerts.count() ? alerts.last() : page.getByRole('button',{name:'Get checked guidance'});
    await message.evaluate(el=>el.scrollIntoView({block:'center'}));
  }
  if(scene.route==='source'){
    await show('#conflict');await page.waitForTimeout(14000);await show('#source');
  }
  if(scene.route==='decision')await show('#decision');
  if(scene.route==='trace')await show('#trace');
  if(scene.route==='benchmarks'){
    await page.getByText('Recorded verdicts',{exact:false}).waitFor();
    await page.getByText('Recorded verdicts',{exact:false}).evaluate(el=>el.scrollIntoView({block:'center'}));
  }
  if(scene.route==='citizen'){
    await page.waitForTimeout(3000);
    const alerts=page.getByRole('alert');
    const target=await alerts.count() ? alerts.last() : page.getByRole('button',{name:'Get checked guidance'});
    await target.evaluate(el=>el.scrollIntoView({block:'center'}));
  }
  seen.push({route:scene.route,seconds:scene.seconds,url:page.url()});
  const remaining=scene.seconds*1000-(Date.now()-start);
  if(remaining<0)throw Error('Page load exceeded planned scene time');
  await page.waitForTimeout(remaining);
  console.log('Recorded scene '+scene.route+' ('+scene.seconds+'s)');
}
const video=page.video();await context.close();
const videoPath=await video.path();
fs.writeFileSync('tmp/submission-video/capture.json',JSON.stringify({videoPath:path.resolve(videoPath),scenes:seen,paidInferenceCalls:0,disclosure:'Actual deployed public release; genuine archived recording and offline authored-source recheck, with Windows synthetic narration. No new model inference.'},null,2));
await browser.close();
console.log('Actual browser video saved: '+videoPath);
