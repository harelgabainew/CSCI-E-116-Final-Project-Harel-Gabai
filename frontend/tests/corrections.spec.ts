import {expect,test,type Page} from '@playwright/test';
import fs from 'node:fs';

const choose=(page:Page,label:string,value:string)=>page.getByLabel(label,{exact:true}).selectOption(value);
const tab=(page:Page,name:string)=>page.getByRole('tab',{name,exact:true}).click();
const model=(page:Page,value:string)=>page.getByTestId('model-select').selectOption(value);
const origin=(page:Page)=>page.getByLabel('Forecast origin',{exact:true});
const button=(page:Page,name:string)=>page.getByRole('button',{name});
test.beforeEach(async({page})=>{await page.goto('/');await expect(page.getByTestId('guide-forecasts')).toBeVisible()});

test('Global1 cannot inherit another component from the shared Global3 fit',async({page})=>{
  const fit=JSON.parse(fs.readFileSync('public/data/factors/INDPRO_2022-01_global.json','utf8'));
  await tab(page,'Factor inspector');
  await model(page,'global3');
  const picker=page.getByLabel('Component',{exact:true});
  await expect(picker.locator('option')).toHaveCount(3);
  const plots=()=>page.locator('.two-charts .recharts-line-curve, .two-charts .recharts-bar-rectangle path')
    .evaluateAll(nodes=>nodes.map(n=>n.getAttribute('d')));
  await expect(page.locator('.two-charts .recharts-line-curve')).toHaveCount(1);
  const pc1=await plots();
  expect(pc1.length).toBeGreaterThan(1);
  for(const i of [1,2]){
    await picker.selectOption(String(i));
    await expect(page.locator('.factor-stats')).toContainText((100*fit.components[i].metadata.variance_ratio).toFixed(1)+'%');
    expect(await plots()).not.toEqual(pc1);
  }
  await model(page,'global1');
  await expect(picker).toHaveCount(0);
  await expect(page.locator('.factor-stats')).toContainText('20.5%');
  await expect.poll(plots).toEqual(pc1);
  await choose(page,'Underlying indicator','AAA');
  const weight=fit.components[0].weights.find((w:{series_id:string})=>w.series_id==='AAA').weight;
  await expect(page.getByTestId('indicator-evidence')).toContainText('PC 1 weight '+weight.toFixed(5));
  await expect(page.locator('.constituents tbody tr')).toHaveCount(1);
  const pending=page.waitForEvent('download');
  await button(page,'Export all PC1 weights').click();
  const download=await pending;
  expect(download.suggestedFilename()).toBe('INDPRO_2022-01_global-PC1-weights.csv');
  const rows=fs.readFileSync((await download.path())!,'utf8').trim().split('\n').slice(1);
  expect(rows).toHaveLength(124);
  expect(rows.every(line=>line.startsWith('"INDPRO_2022-01_global","1",'))).toBe(true);
  await model(page,'global3');
  await expect(picker.locator('option')).toHaveCount(3);
  await expect(picker).toHaveValue('0');
  await model(page,'joint8');
  for(let i=0;i<8;i++){
    await choose(page,'Joint-model component',String(i));
    await expect(page.locator('.view .technical')).toContainText('INDPRO_2022-01_'+(i+1));
  }
});

test('aggregate evidence preserves a date or offers the first eligible origin explicitly',async({page})=>{
  await tab(page,'Predictive atlas');
  await expect(button(page,'Open in atlas')).toHaveCount(0);
  await choose(page,'Origin period','2020-2021');
  await expect(page.locator('.origin-warning')).toContainText('2023-01 falls outside');
  await button(page,'Inspect this forecast · 2023-01').click();
  await expect(origin(page)).toHaveValue('2023-01');
  await tab(page,'Predictive atlas');
  await button(page,'Use first eligible origin · 2020-01').click();
  await expect(page.locator('.origin-warning')).toHaveCount(0);
  await button(page,'Explore the factor · 2020-01').click();
  await expect(page.locator('.view .technical')).toContainText('INDPRO_2019-01_4');
  await origin(page).selectOption('2021-09');
  await tab(page,'Signal network');
  await expect(page.locator('.origin-warning')).toHaveCount(0);
  await button(page,'Inspect this forecast · 2021-09').click();
  await expect(origin(page)).toHaveValue('2021-09');
  await origin(page).selectOption('2026-09');
  await tab(page,'Signal network');
  await choose(page,'Origin period','all');
  await expect(page.locator('.origin-warning')).toContainText('unscored');
  await button(page,'Use first eligible origin · 2007-01').click();
  await button(page,'Open in atlas').click();
  await expect(button(page,'Inspect this forecast · 2007-01')).toBeVisible();
  for(const m of ['ar','zero']){
    await model(page,m);
    await expect(button(page,'Explore the factor')).toHaveCount(0);
    await expect(page.getByTestId('selected-evidence')).toContainText('uses no PCA factor');
  }
});

test('replay borrows a scored date only until the user chooses one',async({page})=>{
  await tab(page,'Forecast lab');await origin(page).selectOption('2026-09');
  await tab(page,'Historical replay');
  await expect(page.getByTestId('replay-preview')).toContainText('Replay requires a scored origin');
  await expect(origin(page)).toHaveValue('2023-01');
  await expect(page.getByTestId('withheld-outcome')).toBeVisible();
  await page.locator('.methods > summary').click();
  await expect(page.getByRole('link',{name:'Forecast ledger'})).toHaveAccessibleDescription(/includes realized outcomes/);
  await button(page,'Reveal outcome').click();await tab(page,'Forecast lab');
  await expect(origin(page)).toHaveValue('2026-09');
  await tab(page,'Historical replay');
  await expect(page.getByTestId('withheld-outcome')).toBeVisible();
  await origin(page).selectOption('2021-03');
  await expect(page.getByTestId('replay-preview')).toHaveCount(0);
  await tab(page,'Forecast lab');await expect(origin(page)).toHaveValue('2021-03');
  await origin(page).selectOption('2026-09');await tab(page,'Historical replay');
  await button(page,'Next origin').click();await tab(page,'Forecast lab');
  await expect(origin(page)).toHaveValue('2023-02');
});

test('the study-wide count breakdowns and the original coverage are separate from illustrations',async({page})=>{
  await expect(page.getByTestId('study-result')).toContainText('221 matched test origins');
  for(const [which,expected] of [
    ['benchmark-counts',[[32,16,0],[32,8,8],[32,24,0],[96,48,8]]],
    ['sign-counts',[[32,28],[32,30],[32,31],[96,89]]]
  ] as const){
    const panel=page.getByTestId(which);await panel.locator('summary').click();
    expect(await panel.locator('tbody tr, tfoot tr').evaluateAll(rows=>rows.map(row=>
      Array.from(row.querySelectorAll('td'),td=>Number(td.textContent))))).toEqual(expected);
  }
  await expect(page.getByTestId('discovery-instability')).toContainText('excluded from the count');
  await page.locator('.methods > summary').click();
  await expect(page.locator('.model-equation')).toContainText('G(t,h)');
  await expect(page.locator('.method-grid')).toContainText('five preceding changes');
  await tab(page,'Forecast lab');await model(page,'zero');await choose(page,'Outcome','UNRATE');
  const note=page.locator('.interval-note');
  await note.locator('summary').click();
  for(const [h,published,alternative] of [['1','81.0%','82.8%'],['3','73.3%','74.7%'],['6','69.2%','70.6%'],['12','58.8%','59.7%']]){
    await choose(page,'Horizon',h);
    await expect(note.locator('p').first()).toContainText('full-test coverage for this model/task is '+published);
    await expect(note.locator('tbody tr').filter({hasText:published})).toContainText(alternative);
  }
});

test('all 2,880 Atlas cell foregrounds meet 4.5 to 1 against the rendered fill',async({page})=>{
  await tab(page,'Predictive atlas');
  let count=0,minimum=Infinity;
  for(const loss of ['mae','rmse'])for(const benchmark of ['ar','zero','both']){
    await choose(page,'Loss function',loss);await choose(page,'Benchmark',benchmark);
    for(const period of ['all','2007-2009','2010-2019','2020-2021','2022-onward']){
      await choose(page,'Origin period',period);
      for(const t of ['INDPRO','CPIAUCSL','UNRATE']){
        await choose(page,'Outcome',t);
        const ratios=await page.locator('.heatmap button').evaluateAll(cells=>cells.map(el=>{
          const lum=(rgb:string)=>{
            const [r,g,b]=rgb.match(/\d+/g)!.map(x=>Number(x)/255).map(x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4));
            return .2126*r+.7152*g+.0722*b;
          };
          const style=getComputedStyle(el);
          const [lo,hi]=[lum(style.color),lum(style.backgroundColor)].sort((a,b)=>a-b);
          return (hi+.05)/(lo+.05);
        }));
        minimum=Math.min(minimum,...ratios);count+=ratios.length;
      }
    }
  }
  console.log('Atlas cells',count,'minimum contrast',minimum);
  expect(count).toBe(2880);expect(minimum).toBeGreaterThanOrEqual(4.5);
});

test('keyboard focus preserves sign, tabs wrap, and long labels fit at each width',async({page})=>{
  const tabs=page.getByRole('tab');
  await tabs.first().press('ArrowLeft');await expect(tabs.last()).toBeFocused();
  await page.keyboard.press('Home');await expect(tabs.first()).toBeFocused();
  await page.keyboard.press('End');await expect(tabs.last()).toBeFocused();
  await page.keyboard.press('ArrowRight');await page.keyboard.press('ArrowRight');
  await expect(tabs.nth(1)).toHaveAttribute('aria-selected','true');
  await expect(page.getByRole('combobox',{name:'Economic domain',exact:true})).toBeVisible();
  const edge=page.getByTestId('edge-2-UNRATE');
  const color=()=>edge.locator('path').first().evaluate(e=>getComputedStyle(e).stroke);
  const before=await color();await edge.focus();await page.keyboard.press('Enter');expect(await color()).toBe(before);
  await tab(page,'Predictive atlas');await choose(page,'Horizon','1');
  await expect(page.locator('.pill')).toContainText('1 month');await expect(page.locator('.view')).not.toContainText('1 months');
  await button(page,'Reset').click();await tab(page,'Factor inspector');
  for(const width of [1440,1280,390]){
    await page.setViewportSize({width,height:844});
    const ticker=page.locator('.two-charts svg text').filter({hasText:'DPCERA3M086SBEA'});
    await expect(ticker).toBeVisible();
    await expect.poll(()=>ticker.evaluate(node=>node.getBoundingClientRect().left-node.closest('svg')!.getBoundingClientRect().left)).toBeGreaterThanOrEqual(0);
    if(width===390)await expect(page.locator('.constituents .scroll-cue')).toBeVisible();
  }
});
