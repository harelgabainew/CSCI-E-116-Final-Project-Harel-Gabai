import {checkDomainChoices} from './domain-checks';
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const raw=JSON.parse(fs.readFileSync('public/data/phase2.json','utf8')).tables.comparisons;
const rows=raw.rows.map((r:any[])=>Object.fromEntries(raw.columns.map((k:string,i:number)=>[k,r[i]])));
const row=(target:string,horizon:number,model_id:string,period='all',metric='rmse',benchmark='both')=>rows.find((r:any)=>r.target===target&&r.horizon===horizon&&r.model_id===model_id&&r.period===period&&r.metric===metric&&r.benchmark===benchmark);

test('better-baseline interpretation distinguishes mixed, positive and nearly equal results',async({page})=>{
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();
 const select=async(target:string,h:string,model:string,period='all',metric='rmse')=>{
  for(const [label,value] of [['Outcome',target],['Horizon',h],['Economic domain / model',model],['Origin period',period],['Loss function',metric],['Benchmark','both']])await page.getByLabel(label,{exact:true}).selectOption(value);
 };
 const mixed=row('UNRATE',12,'global3');expect(mixed.skill_pct).toBeLessThan(0);expect(row('UNRATE',12,'global3','all','rmse','ar').skill_pct).toBeGreaterThan(0);
 await select('UNRATE','12','global3');await expect(page.locator('.result-reading')).toHaveText('Higher RMSE than the better-performing baseline.');
 const positive=row('CPIAUCSL',1,'domain_8');expect(positive.skill_pct).toBeGreaterThan(0);expect(row('CPIAUCSL',1,'domain_8','all','rmse','zero').skill_pct).toBeGreaterThan(0);
 await select('CPIAUCSL','1','domain_8');await expect(page.locator('.result-reading')).toHaveText('Lower RMSE than both baselines.');
 const near=row('CPIAUCSL',6,'domain_3','2010-2019');expect(near.skill_pct).toBeGreaterThan(0);expect(near.skill_pct).toBeLessThan(.005);
 await select('CPIAUCSL','6','domain_3','2010-2019');await expect(page.getByTestId('selected-skill')).toContainText('+0.0004');await expect(page.locator('.result-reading')).toContainText('Approximately equal RMSE; 0.0004% lower than both baselines.');
 await select('CPIAUCSL','12','joint8','2010-2019','mae');await expect(page.locator('.result-reading')).toHaveText('Approximately equal MAE; 0.0044% higher than the better-performing baseline.');
 await select('UNRATE','12','zero');await expect(page.locator('.result-reading')).toHaveText('Equal RMSE to the better-performing baseline on this evaluation sample.');
});

test('all economic domains, indicators, linked controls and discovery charts match the saved data',async({page})=>{
 await page.setViewportSize({width:1366,height:768});await page.goto('/');
 await expect(page.getByRole('heading',{level:1})).toHaveText('When does more economic information improve forecasting?');
 await expect(page.getByRole('combobox')).toHaveCount(5);await expect(page.locator('body')).not.toContainText(/recovery/i);
 await expect(page.getByLabel('Investigation scale')).toContainText('34,476');
 await expect(page.getByTestId('discovery-benchmark').getByRole('img')).toHaveAttribute('aria-label','48 of 96 RMSE comparisons beat AR; 8 beat both baselines');
 await expect(page.getByTestId('discovery-metric').getByRole('img')).toHaveAttribute('aria-label',/MAE \+2.86%; RMSE -40.01%/);
 await expect(page.getByTestId('discovery-horizon').getByRole('img')).toHaveAttribute('aria-label',/1m \+2.46%.*12m -0.26%/);
 await expect(page.getByTestId('discovery-instability').getByRole('img')).toHaveAttribute('aria-label',/2007–09 \+10.01%.*2022–25 -26.11%/);
 expect((await page.getByTestId('discovery-benchmark').boundingBox())!.y).toBeLessThan(768);
 await checkDomainChoices(page);
});

test('context controls preserve shared selections and repeated replay restarts conceal outcomes',async({page})=>{
 await page.goto('/');await page.getByTestId('discovery-metric').click();
 await page.getByLabel('Origin period',{exact:true}).selectOption('2010-2019');await page.getByLabel('Horizon',{exact:true}).selectOption('6');
 await expect(page.getByLabel('Forecast origin',{exact:true})).toHaveCount(0);
 await page.getByRole('tab',{name:'Signal network'}).click();
 await expect(page.getByLabel('Forecast origin',{exact:true})).toHaveCount(0);
 for(const label of ['Outcome','Economic domain'])await expect(page.getByLabel(label,{exact:true})).toBeVisible();
 for(const [label,value] of [['Horizon','6'],['Loss function','mae'],['Benchmark','zero'],['Origin period','2010-2019']])await expect(page.getByLabel(label,{exact:true})).toHaveValue(value);
 await page.getByTestId('edge-3-CPIAUCSL').focus();await page.keyboard.press('Enter');await page.getByRole('button',{name:'Explore the factor'}).click();
 await expect(page.getByText('Fit ID:',{exact:false})).toContainText('CPIAUCSL_2019-10_3');
 for(const label of ['Loss function','Benchmark','Origin period'])await expect(page.getByLabel(label,{exact:true})).toHaveCount(0);
 await page.getByRole('tab',{name:'Historical replay'}).click();
 for(let i=0;i<2;i++){
  await page.getByRole('button',{name:'April 2020 unemployment',exact:true}).click();await expect(page.getByTestId('withheld-outcome')).toBeVisible();await expect(page.getByTestId('replay-contribution')).toHaveCount(0);
  await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();await expect(page.getByTestId('replay-contribution')).toContainText('58.87%');
 }
 await page.getByRole('button',{name:'April 2020 unemployment',exact:true}).click();await expect(page.getByTestId('withheld-outcome')).toBeVisible();
});

test('six views remain readable and functional on desktop laptop and mobile',async({page,baseURL})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await page.route('**/*',r=>r.request().url().startsWith(baseURL!)?r.continue():r.abort());
 for(const [width,height,label] of [[1440,1000,'desktop'],[1366,768,'laptop'],[390,844,'mobile']] as const){
  await page.setViewportSize({width,height});await page.goto('/');
  const choose=(name:string,value:string)=>page.getByLabel(name,{exact:true}).selectOption(value);
  await choose('Economic domain / model','domain_3');
  await choose('Underlying indicator','HOUST');
  await expect(page.getByTestId('indicator-evidence')).toContainText('PC 1');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await page.screenshot({path:'../tmp/domain-'+label+'.png',fullPage:true});
  await page.getByRole('button',{name:'Reset',exact:true}).click();
  for(const name of ['Research discoveries','Predictive atlas','Signal network','Forecast lab','Factor inspector','Historical replay']){
   await page.getByRole('tab',{name,exact:true}).click();
   if(name==='Factor inspector')await expect(page.getByText('Fit ID:',{exact:false})).toBeVisible();
   if(name==='Historical replay'){
    await page.getByRole('button',{name:'April 2020 unemployment',exact:true}).click();
    if(width>760){const button=await page.getByRole('button',{name:'Reveal outcome',exact:true}).boundingBox();expect(button!.y+button!.height).toBeLessThan(height);}
    await page.screenshot({path:`../tmp/final-refinement-screenshots/replay-hidden-${label}.png`,fullPage:true});
    await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();
   }
   expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
   await page.screenshot({path:`../tmp/final-refinement-screenshots/${name.replaceAll(' ','-').toLowerCase()}-${label}.png`,fullPage:true});
  }
 }
 expect(errors).toEqual([]);
});
