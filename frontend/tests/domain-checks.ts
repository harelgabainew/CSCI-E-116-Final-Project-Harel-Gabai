import {expect,type Page} from '@playwright/test';
import fs from 'node:fs';

const data=JSON.parse(fs.readFileSync('public/data/research.json','utf8'));

export async function checkDomainChoices(page:Page){
  const select=(label:string)=>page.getByLabel(label,{exact:true});
  const model=page.getByRole('combobox',{name:/^Economic domain/});
  const indicator=select('Underlying indicator');
  const chart=page.getByTestId('guide-forecasts');
  const evidence=page.getByTestId('indicator-evidence');
  await expect(model.locator('option')).toHaveCount(13);
  for(const t of ['INDPRO','CPIAUCSL','UNRATE']){
    await select('Outcome').selectOption(t);
    for(const group of Object.keys(data.groups)){
      const id='domain_'+group;
      await model.selectOption(id);
      const f=data.forecasts.find((r:any)=>r.target===t&&r.model_id===id&&r.horizon===12&&r.origin==='2023-01');
      await expect(chart).toContainText(data.groups[group]);
      await expect(chart.locator('b').first()).toHaveText((f.yhat>0?'+':'')+f.yhat.toFixed(3));
      await expect(chart).toContainText(t==='UNRATE'?'percentage points':'log points');
      const fit=JSON.parse(fs.readFileSync('public/data/factors/'+f.fit_ids+'.json','utf8'));
      const weights=fit.components[0].weights;
      const choices=await indicator.locator('optgroup option').evaluateAll(options=>options.map(o=>(o as HTMLOptionElement).value));
      expect(choices.sort()).toEqual(weights.map((w:any)=>w.series_id).sort());
      expect(choices).not.toContain(t);
      await indicator.selectOption(weights[0].series_id);
      await expect(evidence).toContainText(weights[0].weight.toFixed(5));
    }
  }
  await model.selectOption('domain_3');
  await select('Horizon').selectOption('6');
  await select('Forecast origin').selectOption('2019-11');
  await indicator.selectOption('HOUST');
  await expect(evidence).toContainText('2019-05');
  await page.getByRole('button',{name:'Inspect factor',exact:true}).click();
  await expect(page.locator('.constituents tbody tr')).toHaveCount(1);
  await expect(page.locator('.constituents tbody tr')).toContainText('HOUST');
  await page.getByRole('button',{name:'Show all indicators'}).click();
  await expect(page.locator('.constituents tbody tr')).toHaveCount(data.eligibility.group_counts.UNRATE['3']);
  await page.getByRole('tab',{name:'Research discoveries'}).click();
  await model.selectOption('joint8');
  await indicator.selectOption('VIXCLSx');
  await page.getByRole('button',{name:'Inspect factor',exact:true}).click();
  await expect(select('Joint-model component')).toHaveValue('7');
  await expect(page.locator('.constituents tbody tr')).toContainText('VIXCLSx');
  await page.getByRole('tab',{name:'Research discoveries'}).click();
  for(const m of ['global1','global3','ar','zero']){
    await model.selectOption(m);
    if(m.startsWith('global'))await expect(indicator.locator('optgroup option')).toHaveCount(124);
    else{
      await expect(indicator).toBeDisabled();
      await expect(chart.locator('.guide-row')).toHaveCount(2);
    }
  }
  await model.selectOption('domain_8');
  await select('Forecast origin').selectOption(data.eligibility.latest);
  await page.getByRole('button',{name:'Open projection'}).click();
  await expect(page.getByTestId('latest-notice')).toBeVisible();
  await page.getByRole('tab',{name:'Research discoveries'}).click();
  await page.getByRole('button',{name:'Full test · 221 origins'}).click();
  await expect(select('Origin period')).toHaveValue('all');
  await expect(model).toHaveValue('domain_8');
  await page.getByRole('tab',{name:'Signal network'}).click();
  await model.selectOption('domain_3');
  await select('Outcome').selectOption('CPIAUCSL');
  await expect(page.getByTestId('edge-3-CPIAUCSL')).toHaveAttribute('aria-pressed','true');
  await page.getByRole('button',{name:'Select Labor market',exact:true}).click();
  await page.getByRole('button',{name:'Select Unemployment',exact:true}).press('Enter');
  await expect(page.getByTestId('edge-2-UNRATE')).toHaveAttribute('aria-pressed','true');
  await expect(model).toHaveValue('domain_2');
  await expect(select('Outcome')).toHaveValue('UNRATE');
  await page.getByRole('button',{name:'Reset',exact:true}).click();
  await expect(indicator).toHaveValue('');
  await expect(model).toHaveValue('domain_4');
}
