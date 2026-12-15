import {test,expect} from '@playwright/test';
import fs from 'node:fs';

const ledger=fs.readFileSync('../artifacts/macrosignal-202611-v1/scored_forecasts.csv','utf8').trim().split(/\r?\n/);
const header=ledger.shift()!.split(',');
const rows=ledger.filter(line=>/^INDPRO,12,2023-01,2024-01,(domain_4|ar|zero),/.test(line))
  .map(line=>Object.fromEntries(line.split(',').map((v,i)=>[header[i],v])));
const signed=(v:number)=>(v>0?'+':'')+v.toFixed(3);

test('AI motivation and retrospective forecasts match the original ledger through reveal and CSV',async({page})=>{
  await page.goto('/');
  const hero=page.locator('.economy');
  await expect(hero).toContainText('does not measure AI adoption or AI investment directly');
  await expect(hero).toContainText('cannot simulate adoption or identify its causal effects');
  await expect(hero).toContainText('Jan 2023 → Jan 2024 · 12 months');
  await expect(hero).toContainText('log points');
  expect(rows.length).toBe(3);
  const ordered=['domain_4','ar','zero'].map(m=>rows.find(r=>r.model_id===m)!);
  const labels=await hero.locator('.guide-row b').allTextContents();
  expect(labels).toEqual(ordered.map(r=>signed(+r.yhat)));
  await page.getByRole('button',{name:'Replay January 2023'}).click();
  await expect(page.getByTestId('withheld-outcome')).toBeVisible();
  await expect(page.getByTestId('guide-result')).toHaveCount(0);
  for(const [i,r] of ordered.entries()){
    const cells=page.getByTestId('forecast-predictions').locator('tbody tr').nth(i).locator('td');
    await expect(cells.nth(0)).toHaveText(signed(+r.yhat));
    await expect(cells.nth(1)).toHaveText((+r.implied_endpoint).toFixed(3));
  }
  await page.getByRole('button',{name:'Reveal outcome'}).click();
  const result=page.getByTestId('revealed-outcome');
  await expect(result).toContainText(signed(+ordered[0].actual));
  for(const r of rows)await expect(result).toContainText(signed(+r.error));
  await expect(page.getByTestId('guide-result')).toContainText('Zero change came closest');
  await page.screenshot({path:'../tmp/final-refinement-screenshots/production.png',fullPage:true});
  const pending=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download comparison'}).click();
  const csv=fs.readFileSync((await (await pending).path())!,'utf8').replaceAll('"','').split('\n');
  const keys=csv.shift()!.split(',');
  expect(csv.length).toBe(3);
  for(const [i,line] of csv.entries()){
    const fields=line.split(',');
    for(const key of ['actual','error','implied_endpoint','y_origin','yhat','interval_low','interval_high'])
      expect(+fields[keys.indexOf(key)]).toBeCloseTo(+ordered[i][key],11);
    for(const key of ['model_id','target','origin','endpoint','horizon','unit','fit_ids'])
      expect(fields[keys.indexOf(key)]).toBe(ordered[i][key]);
  }
  await page.getByRole('button',{name:'January 2023 production'}).click();
  await expect(page.getByTestId('withheld-outcome')).toBeVisible();
  await page.getByRole('button',{name:'Reveal outcome'}).click();
  await page.getByRole('button',{name:/Compare across/}).click();
  await expect(page.getByTestId('selected-skill')).toContainText('+2.92');
});

test('recent origins, benchmarks, evidence links and reset preserve the intended sample',async({page})=>{
  await page.goto('/');
  const button=(name:string)=>page.getByRole('button',{name});
  const tab=(name:string)=>page.getByRole('tab',{name});
  const select=(name:string)=>page.getByLabel(name,{exact:true});
  await button('Compare all three outcomes').click();
  await expect(page.locator('.selection-line')).toContainText('Jan 2022 – Aug 2025');
  await expect(page.getByTestId('selected-evidence')).toContainText('41');
  await expect(page.getByTestId('selected-skill')).toContainText('+2.92');
  await select('Benchmark').selectOption('zero');
  await expect(page.getByTestId('selected-skill')).toContainText('-95.27');
  await select('Loss function').selectOption('mae');
  await select('Horizon').selectOption('3');
  await page.getByTestId('edge-2-UNRATE').press('Enter');
  await button('Reset').click();
  await tab('Predictive atlas').click();
  for(const [label,value] of [['Outcome','INDPRO'],['Economic domain / model','domain_4'],['Horizon','12'],['Origin period','2022-onward'],['Loss function','rmse'],['Benchmark','ar']])
    await expect(select(label)).toHaveValue(value);
  await button('Explore the factor').click();
  await expect(page.locator('.technical').first()).toContainText('INDPRO_2022-01_4');
  await tab('Forecast lab').click();
  await expect(select('Forecast origin')).toHaveValue('2023-01');
  await select('Forecast origin').selectOption('2026-09');
  await tab('Research discoveries').click();
  await button('Investigate April 2020').click();
  await expect(select('Forecast origin')).toHaveValue('2020-04');
  await expect(page.getByTestId('withheld-outcome')).toBeVisible();
  await button('Reset').click();
  await button('Compare forecasts ·').click();
  await expect(page.getByTestId('cell-4-12')).toHaveAttribute('aria-pressed','true');
});
