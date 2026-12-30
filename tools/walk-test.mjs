import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import path from 'node:path'
import {mkdirSync} from 'node:fs'
mkdirSync('checks',{recursive:true})
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']})
try{
 const p=await browser.newPage({viewport:{width:1060,height:692},reducedMotion:'reduce'})
 p.setDefaultTimeout(140000)
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message.slice(0,400))})
 p.on('console',msg=>{if(msg.type()==='error'){errors.push(msg.text().slice(0,450));console.log('error',msg.text().slice(0,450))}})
 const shot=async n=>{
  await p.waitForFunction(()=>document.querySelector('main canvas').getBoundingClientRect().width>=window.innerWidth-1)
  await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
  await p.waitForTimeout(750)
  await p.screenshot({path:path.resolve('checks/p02-'+n+'.png'),timeout:90000})
  console.log(n,(await p.locator('h1').allTextContents()).join(' '),await p.evaluate(()=>document.querySelector('canvas')?.dataset.eye||''))
 }
 const click=async name=>p.getByRole('button',{name,exact:true}).first().click()
 const search=async term=>{await p.keyboard.press('/');await p.locator('input').fill(term);await p.keyboard.press('Enter');await p.locator('aside').waitFor()}
 const eye=()=>p.evaluate(()=>document.querySelector('canvas').dataset.eye)
 const on=async l=>p.waitForFunction(fl=>document.querySelector('canvas').dataset.level===fl,l)
 await p.goto(process.env.URL||'http://127.0.0.1:4173/')
 await p.waitForFunction(()=>[...document.querySelectorAll('.tag')].some(t=>getComputedStyle(t).visibility==='visible'))
 await shot('plan')
 const part=process.argv[2]||'everything'
 if(part==='rack'){
  await search('G-Z16');await click('Walk here');await on('G');await shot('rack')
  assert.equal(errors.length,0)
 }
 if(part==='everything'){
  await p.locator('.rail button[title="First floor"]').click()
  await click('Top view')
  await shot('first-plan')
  await click('Orbit view')
 }
 if(part!=='stairs'&&part!=='rack'){
  for(const [name,q] of [['bedroom','L1-U01'],['reception','G-Z01'],['rack','G-Z16'],['corridor','L1-Z04'],['cctv','G-Z17']]){
   await search(q);await click('Walk here');await on(q.split('-')[0]);await shot(name)
   await click('Exit walk');await click('Close details')
  }
 }
 if(part!=='rooms'&&part!=='rack'){
  await p.locator('.rail button[title="Ground floor"]').click()
  await click('Stairs')
  const east=p.locator('.stair-card').first()
  await east.locator('.manual').click();await on('G');await shot('east-entry')
  const a=await eye();await p.keyboard.down('w')
  try{await p.waitForFunction(()=>document.querySelector('canvas').dataset.stair==='east')}
  finally{await p.keyboard.up('w')}
  const b=await eye();assert.notEqual(a,b);console.log('manual',a,b)
  await click('Stairs')
  await p.locator('.stair-card').first().locator('.route').first().click()
  await p.waitForFunction(()=>Number(document.querySelector('canvas').dataset.eye?.split(',')[1])>2.40)
  console.log('Guided ascent',await eye())
  await on('L1');await shot('east-exit');assert.equal((await eye()).split(',')[1],'5.89')
  assert.match(await p.locator('.eyebrow').first().textContent(),/first floor/i)
  assert.ok(await p.locator('.locator').evaluate(c=>c.getContext('2d').getImageData(4,4,1,1).data[3]===255))
  await click('Stairs')
  await p.locator('.stair-card').last().locator('.route').last().click()
  await p.waitForFunction(()=>document.querySelector('canvas').dataset.stair==='west')
  console.log('Guided descent',await eye())
  await on('G');await shot('west-exit')
 }
 console.log('errors',errors.length);assert.equal(errors.length,0)
} catch(e){console.error(e);process.exitCode=1}finally{await browser.close()}
