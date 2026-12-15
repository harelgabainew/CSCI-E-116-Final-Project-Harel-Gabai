import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const research=JSON.parse(fs.readFileSync('public/data/research.json','utf8'));

test('all outcomes and horizons match actual metrics; signs, period and exports work',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();await expect(page.getByRole('heading',{name:'When does a domain reduce forecast error?'})).toBeVisible();
 await page.getByLabel('Origin period',{exact:true}).selectOption('all');
 for(const target of ['INDPRO','CPIAUCSL','UNRATE']){
  await page.getByLabel('Outcome',{exact:true}).selectOption(target);
  for(const h of [1,3,6,12]){
   await page.getByTestId(`cell-2-${h}`).click();
   const metric=research.metrics.find((r:any)=>r.target===target&&r.horizon===h&&r.model_id==='domain_2'&&r.period==='all');
   await expect(page.getByTestId('selected-loss')).toHaveText(metric.rmse.toFixed(4));
   await expect(page.getByLabel('Horizon',{exact:true})).toHaveValue(String(h));
  }
 }
 await page.getByLabel('Outcome',{exact:true}).selectOption('INDPRO');await page.getByTestId('cell-2-1').click();
 await expect(page.getByTestId('selected-evidence')).toContainText('Higher RMSE');
 await page.getByLabel('Origin period',{exact:true}).selectOption('2020-2021');await expect(page.getByTestId('selected-evidence')).toContainText('24');
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Export this comparison'}).click();expect((await download).suggestedFilename()).toContain('INDPRO');
 await page.getByRole('button',{name:'Reset',exact:true}).click();await page.getByRole('tab',{name:'Predictive atlas'}).click();await page.screenshot({path:'../tmp/phase2-screenshots/legacy-atlas-desktop.png',fullPage:true});expect(errors).toEqual([]);
});

test('lab and replay keep forecasts fixed and conceal outcomes; latest remains unscored',async({page})=>{
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();await page.getByRole('tab',{name:'Historical replay'}).click();
 await expect(page.getByTestId('withheld-outcome')).toBeVisible();await expect(page.getByTestId('actual-legend')).toHaveCount(0);await expect(page.getByTestId('revealed-outcome')).toHaveCount(0);
 const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Download comparison'}).click();
 const concealed=fs.readFileSync((await (await pending).path())!,'utf8');
 const fields=concealed.split('\n')[0].split(',').map(s=>s.replaceAll('"',''));
 for(const row of concealed.split('\n').slice(1)){
  const cells=row.split(',');expect(cells[fields.indexOf('actual')]).toBe('""');expect(cells[fields.indexOf('error')]).toBe('""');
 }
 const before=await page.getByTestId('forecast-predictions').textContent();
 await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();await expect(page.getByTestId('revealed-outcome')).toBeVisible();
 expect(await page.getByTestId('forecast-predictions').textContent()).toBe(before);
 await page.screenshot({path:'../tmp/phase2-screenshots/legacy-replay-desktop.png',fullPage:true});
 await page.getByRole('button',{name:'Next origin',exact:true}).click();await expect(page.getByTestId('withheld-outcome')).toBeVisible();
 await page.getByRole('tab',{name:'Forecast lab'}).click();await page.getByLabel('Forecast origin',{exact:true}).selectOption(research.eligibility.latest);await page.getByLabel('Horizon',{exact:true}).selectOption('1');
 await expect(page.getByTestId('latest-notice')).toContainText('Historical-origin projection');await expect(page.getByTestId('revealed-outcome')).toHaveCount(0);
 await page.getByLabel('Horizon',{exact:true}).selectOption('12');await expect(page.getByTestId('latest-notice')).toContainText('beyond');
 await expect(page.getByText('Empirical interval:',{exact:false})).toBeVisible();await page.screenshot({path:'../tmp/phase2-screenshots/legacy-lab-latest.png',fullPage:true});
});

test('inspector uses the selected exact fit and component, with honest no-factor states',async({page})=>{
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();await page.getByRole('tab',{name:'Factor inspector'}).click();
 await expect(page.getByText('Fit ID:',{exact:false})).toContainText('INDPRO_2022-01_4');
 const factor=JSON.parse(fs.readFileSync('public/data/factors/INDPRO_2022-01_4.json','utf8'));
 const top=factor.components[0].weights[0];await expect(page.getByRole('cell',{name:top.weight.toFixed(5),exact:true})).toBeVisible();
 await page.screenshot({path:'../tmp/phase2-screenshots/legacy-inspector-desktop.png',fullPage:true});
 await page.getByLabel('Economic domain / model',{exact:true}).selectOption('global3');await expect(page.getByLabel('Component',{exact:true})).toBeVisible();await page.getByLabel('Component',{exact:true}).selectOption('2');
 await expect(page.getByText('Fit ID:',{exact:false})).toContainText('INDPRO_2022-01_global');
 await page.getByLabel('Economic domain / model',{exact:true}).selectOption('ar');await expect(page.getByRole('heading',{name:'This benchmark has no factor'})).toBeVisible();
});

test('narrow layout stays within viewport and operates without external network',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
 await page.goto('/');await page.getByRole('tab',{name:'Predictive atlas'}).click();await expect(page.getByTestId('cell-8-12')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 await page.screenshot({path:'../tmp/phase2-screenshots/legacy-atlas-mobile.png',fullPage:true});
 await page.getByRole('tab',{name:'Forecast lab'}).click();await expect(page.getByTestId('forecast-chart')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 await page.getByRole('tab',{name:'Historical replay'}).click();await page.getByRole('button',{name:'Reveal outcome',exact:true}).click();await expect(page.getByTestId('revealed-outcome')).toBeVisible();
 await page.screenshot({path:'../tmp/phase2-screenshots/legacy-replay-mobile.png',fullPage:true});
});
