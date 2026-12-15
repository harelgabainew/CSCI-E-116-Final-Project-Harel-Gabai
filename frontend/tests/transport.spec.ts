import {test,expect} from '@playwright/test';
import fs from 'node:fs';

test('lossless hosted history encoding preserves inspector evidence and exports',async({page})=>{
 let transformed=0;
 await page.route('**/data/factors/*.json',async route=>{
  const name=new URL(route.request().url()).pathname.split('/').at(-1)!;
  const factor=JSON.parse(fs.readFileSync(`public/data/factors/${name}`,'utf8'));
  for(const c of factor.components)c.history=c.history.map((r:any)=>[r.month,r.score]);
  transformed++;await route.fulfill({json:factor});
 });
 await page.goto('/');await page.getByRole('tab',{name:'Factor inspector'}).click();
 await expect(page.getByText('Fit ID:',{exact:false})).toContainText('INDPRO_2022-01_4');
 await page.getByLabel('Economic domain / model',{exact:true}).selectOption('global3');
 await page.getByLabel('Component',{exact:true}).selectOption('2');
 const original=JSON.parse(fs.readFileSync('public/data/factors/INDPRO_2022-01_global.json','utf8'));
 const weight=original.components[2].weights[0];
 await expect(page.getByRole('cell',{name:weight.weight.toFixed(5),exact:true})).toBeVisible();
 expect(await page.locator('.recharts-line-curve').count()).toBeGreaterThan(0);
 const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Export all PC3 weights'}).click();
 const text=fs.readFileSync((await (await pending).path())!,'utf8');expect(text).toContain(String(weight.weight));
 expect(transformed).toBe(2);
});
