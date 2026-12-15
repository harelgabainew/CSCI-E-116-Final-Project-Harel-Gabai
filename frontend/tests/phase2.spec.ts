import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const raw=JSON.parse(fs.readFileSync('public/data/phase2.json','utf8'));
const unpack=(key:string)=>raw.tables[key].rows.map((r:any[])=>Object.fromEntries(raw.tables[key].columns.map((k:string,i:number)=>[k,r[i]])));
const comparisons=unpack('comparisons'),rolling=unpack('rolling_verified');
const research=JSON.parse(fs.readFileSync('public/data/research.json','utf8'));
const fmt=(n:number,d=4)=>n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});

test('discoveries populate complete evidence states',async({page})=>{
 await page.goto('/');
 for(const [id,view,target,h,model,loss,bench,period] of [
  ['benchmark','Predictive atlas','CPIAUCSL','1','domain_8','rmse','both','all'],
  ['metric','Predictive atlas','UNRATE','12','domain_2','mae','zero','all'],
  ['horizon','Signal network','CPIAUCSL','1','domain_8','rmse','ar','all'],
  ['instability','Predictive atlas','UNRATE','12','global3','rmse','ar','2020-2021']]){
  await page.getByRole('tab',{name:'Research discoveries'}).click();await page.getByTestId(`discovery-${id}`).click();
  await expect(page.getByRole('tab',{name:view})).toHaveAttribute('aria-selected','true');
  if(view==='Signal network')await page.getByRole('tab',{name:'Predictive atlas'}).click();
  for(const [label,value] of [['Outcome',target],['Horizon',h],['Economic domain / model',model],['Loss function',loss],['Benchmark',bench],['Origin period',period]])await expect(page.getByLabel(label,{exact:true})).toHaveValue(value);
 }
 await page.getByRole('tab',{name:'Research discoveries'}).click();await page.screenshot({path:'../tmp/phase2-screenshots/discoveries-desktop.png',fullPage:true});
});

test('all task controls and period losses match approved tables; export follows selection',async({page})=>{
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();
 for(const loss of ['rmse','mae'])for(const bench of ['ar','zero','both'])for(const period of ['all','2007-2009','2010-2019','2020-2021','2022-onward']){
  await page.getByLabel('Loss function',{exact:true}).selectOption(loss);await page.getByLabel('Benchmark',{exact:true}).selectOption(bench);await page.getByLabel('Origin period',{exact:true}).selectOption(period);
  for(const target of ['INDPRO','CPIAUCSL','UNRATE']){
   await page.getByLabel('Outcome',{exact:true}).selectOption(target);
   for(const h of [1,3,6,12]){
    const r=comparisons.find((x:any)=>x.target===target&&x.horizon===h&&x.model_id==='domain_2'&&x.period===period&&x.metric===loss&&x.benchmark===bench);
    await page.getByTestId(`cell-2-${h}`).click();await expect(page.getByTestId('selected-loss')).toHaveText(fmt(r.model_loss));
    await expect(page.getByTestId(`cell-2-${h}`)).toHaveAttribute('title',new RegExp(`${loss.toUpperCase()} ${fmt(r.model_loss)}`));
   }
  }
 }
 const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Export this comparison'}).click();const download=await pending;
 expect(download.suggestedFilename()).toContain('mae-both');const csv=fs.readFileSync((await download.path())!,'utf8');expect(csv).toContain('benchmark_selected');expect(csv).toContain('2022-onward');expect(csv.split('\n')).toHaveLength(14);
 await page.screenshot({path:'../tmp/phase2-screenshots/atlas-desktop.png',fullPage:true});
});

test('network supports edge selection, controls, keyboard and linked views',async({page})=>{
 await page.goto('/');await page.getByRole('tab',{name:'Signal network'}).click();
 await expect(page.locator('[data-testid^="edge-"]')).toHaveCount(24);
 await page.getByLabel('Loss function',{exact:true}).selectOption('mae');await page.getByLabel('Benchmark',{exact:true}).selectOption('both');await page.getByLabel('Origin period',{exact:true}).selectOption('2010-2019');
 for(let g=1;g<=8;g++)for(const target of ['INDPRO','CPIAUCSL','UNRATE']){
  const r=comparisons.find((x:any)=>x.target===target&&x.horizon===12&&x.model_id===`domain_${g}`&&x.period==='2010-2019'&&x.metric==='mae'&&x.benchmark==='both');
  const line=page.getByTestId(`edge-${g}-${target}`);await line.focus();await page.keyboard.press('Enter');
  await expect(page.getByTestId('selected-evidence').locator('.pill')).toContainText(research.manifest.targets[target].name);await expect(page.getByTestId('selected-evidence').locator('h3')).toHaveText(research.groups[String(g)]);
  await expect(line.locator('title')).toContainText(`MAE ${fmt(r.model_loss)} versus ${fmt(r.benchmark_loss)}`);
  const color=Math.abs(r.skill_pct)<1?'#97a7ac':r.skill_pct>0?'#126b87':'#ad4b22';await expect(line.locator('path').first()).toHaveAttribute('stroke',color);
 }
 const edge=page.getByTestId('edge-3-CPIAUCSL');await edge.focus();await page.keyboard.press('Enter');
 await expect(page.getByTestId('selected-evidence').locator('.pill')).toContainText(research.manifest.targets.CPIAUCSL.name);await expect(page.getByTestId('selected-evidence').locator('h3')).toHaveText(research.groups['3']);
 await page.screenshot({path:'../tmp/phase2-screenshots/network-desktop.png',fullPage:true});
 await page.getByRole('button',{name:'Open in atlas'}).click();await expect(page.getByTestId('cell-3-12')).toHaveAttribute('aria-pressed','true');
 await page.getByRole('button',{name:'Explore the factor'}).click();await expect(page.getByText('Fit ID:',{exact:false})).toContainText('CPIAUCSL_2022-01_3');
 await page.getByRole('tab',{name:'Signal network'}).click();await page.getByRole('button',{name:'Inspect this forecast'}).click();await expect(page.getByTestId('forecast-comparison')).toContainText('Zero change');
});

test('rolling uses mature outcomes and displays distinct retrospective dating',async({page})=>{
 await page.goto('/');await page.getByTestId('discovery-instability').click();await page.getByRole('button',{name:'Inspect this forecast'}).click();
 const r=rolling.filter((x:any)=>x.target==='UNRATE'&&x.horizon===12&&x.model_id==='global3'&&x.first_endpoint_mature_month<='2020-04').at(-1);
 expect(r.window_end).toBe('2019-04');await expect(page.getByTestId('mature-evidence')).toContainText('2016-05–2019-04');await expect(page.getByTestId('mature-evidence')).toContainText(fmt(r.ar_skill_rmse));
 await page.getByLabel('Chart dating').selectOption('origin');await expect(page.getByText('Neither view reconstructs',{exact:false})).toBeVisible();await page.screenshot({path:'../tmp/phase2-screenshots/lab-rolling.png',fullPage:true});
});

test('central replay hides outcome and influence until reveal; CPI examples are qualified',async({page})=>{
 await page.goto('/');await page.getByRole('button',{name:'Investigate April 2020'}).click();await expect(page.getByTestId('replay-contribution')).toHaveCount(0);await expect(page.getByTestId('actual-legend')).toHaveCount(0);await expect(page.getByTestId('forecast-comparison')).toContainText('38.4355');await expect(page.getByTestId('forecast-comparison')).toContainText('Withheld');
 await page.screenshot({path:'../tmp/phase2-screenshots/replay-hidden.png',fullPage:true});
 await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();await expect(page.getByTestId('replay-contribution')).toContainText('58.87%');await expect(page.getByTestId('replay-contribution')).toContainText('32.3355');await expect(page.getByTestId('forecast-comparison')).toContainText('-8.7000');
 await page.getByText('Retrospective sensitivity analysis',{exact:false}).click();await expect(page.getByTestId('replay-contribution')).toContainText('−40.01%');await page.screenshot({path:'../tmp/phase2-screenshots/replay-revealed.png',fullPage:true});
 for(const name of ['February 2022 CPI','October 2008 CPI']){await page.getByRole('button',{name,exact:true}).click();await expect(page.getByTestId('withheld-outcome')).toBeVisible();await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();await expect(page.getByTestId('cpi-interpretation')).toBeVisible();}
});

test('complete mobile demo works with external network blocked',async({page,baseURL})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await page.setViewportSize({width:390,height:844});await page.route('**/*',r=>r.request().url().startsWith(baseURL!)?r.continue():r.abort());await page.goto('/');
 for(const view of ['Research discoveries','Signal network','Predictive atlas','Factor inspector','Forecast lab','Historical replay']){
  await page.getByRole('tab',{name:view,exact:true}).click();if(view==='Factor inspector')await expect(page.getByText('Fit ID:',{exact:false})).toBeVisible();
  if(view==='Historical replay')await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await page.screenshot({path:`../tmp/phase2-screenshots/${view.replaceAll(' ','-').toLowerCase()}-mobile.png`,fullPage:true});
 }
 expect(errors).toEqual([]);
});
