import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const out=new URL('../checks/',import.meta.url)
fs.mkdirSync(out,{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']})
try{
 const page=await browser.newPage({viewport:{width:1360,height:820},reducedMotion:'reduce'})
 page.setDefaultTimeout(85000)
 const errors=[]
 page.on('pageerror',e=>{errors.push(e.message);console.log(e.message.slice(0,650))})
 page.on('console',m=>{if(['error','warning'].includes(m.type()))console.log('browser',m.text().slice(0,300))})
 const shot=async name=>{
  await page.waitForFunction(()=>Math.abs(document.querySelector('main canvas').getBoundingClientRect().width-document.querySelector('main').clientWidth)<2)
  await page.waitForTimeout(1050)
  await page.screenshot({path:decodeURIComponent(new URL(name+'.png',out).pathname).replace(/^\/(.:)/,'$1'),timeout:85000})
  console.log(name,(await page.locator('.tag:visible').allTextContents()).slice(0,10))
 }
 const click=async name=>page.getByRole('button',{name,exact:true}).first().click({timeout:60000})
 const search=async q=>{
  await page.keyboard.press('/')
  await page.locator('input').fill(q)
  await page.locator('input').press('Enter')
 }
 await page.goto(process.env.URL||'http://127.0.0.1:4173/',{timeout:45000})
 await page.waitForSelector('canvas',{timeout:60000})
 await page.waitForFunction(()=>[...document.querySelectorAll('.tag')].some(t=>getComputedStyle(t).visibility==='visible'),null,{timeout:30000})
 await shot('home')
 if(!process.argv.includes('--first')){
  await click('IT suite')
  await page.waitForSelector('aside')
  await shot('server')
  await search('L1-U01-W1')
  await page.locator('aside').getByText('Switch port').waitFor()
  assert((await page.locator('aside').innerText()).includes('L1-U01-W1'))
  assert((await page.locator('aside').innerText()).includes('Switch port'))
  await click('Walk here')
  const eyes=()=>page.locator('canvas').first().getAttribute('data-eye')
  await page.waitForFunction(()=>document.querySelector('canvas').dataset.eye)
  const before=await eyes()
  console.log('Eye before movement',before)
  await page.keyboard.down('w')
  try {await page.waitForFunction(eye=>document.querySelector('canvas').dataset.eye!==eye,before,{timeout:30000})}
  finally{await page.keyboard.up('w')}
  await shot('walk')
  const after=await eyes()
  console.log('Eye after movement',after)
  assert.equal(after.split(',')[1],'5.89')
  assert(after.split(',').map(Number).every(Number.isFinite))
  await click('Exit walk');await click('Close details')
  await search('L1-U01');await click('Walk here');await shot('unit')
  await click('Exit walk');await click('Close details')
  if(process.argv.includes('--walk')){assert.equal(errors.length,0); await browser.close();process.exit(0)}
  await click('Top view');await shot('first')
  await click('Layers');await page.getByRole('switch',{name:'Cable trays'}).click();await click('Close panel')
  await click('Building');await shot('building')
  await click('Exploded');await shot('stack')
  await click('Ground floor')
  await page.setViewportSize({width:390,height:844})
  await shot('mobile')
  await page.locator('.rail button[title="Third floor"]').click()
  await shot('mobile3')
  await search('L3-Z13');await page.locator('aside').waitFor();await shot('mobile-room')
  const panel=await page.locator('aside').boundingBox()
  assert(panel.y<750&&panel.height>100,'Mobile room panel is off screen')
  await click('Close details')
  for(const f of ['Basement','Rooftop','Gatehouse','Second floor']){
   await page.locator('.rail button[title="'+f+'"]').click()
   await page.locator('h1').getByText(f,{exact:true}).or(page.locator('h1',{hasText:f})).first().waitFor()
  }
  const guide=await page.request.get(new URL('guide.pdf',page.url()).href,{headers:{Range:'bytes=0-20'}})
  assert(guide.ok())
 }
 console.log('Page errors',errors.length);assert.equal(errors.length,0)
}finally{await browser.close()}
