import {test,expect} from '@playwright/test';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

test('static fallback opens without a server or external requests on desktop and mobile',async({page})=>{
 const failures:string[]=[];const errors:string[]=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route(/^https?:\/\//,r=>{failures.push(r.request().url());return r.abort();});
 for(const width of [1440,390]){
  await page.setViewportSize({width,height:900});
  const root=process.env.MACROSIGNAL_PACKAGE_ROOT??path.resolve('..');
  await page.goto(pathToFileURL(path.join(root,'report/demo_fallback.html')).href);
  await expect(page.locator('h1')).toBeVisible();
  await expect(page.getByText(/Unemployment fell/)).toBeHidden();
  await page.getByText('Reveal the outcome',{exact:true}).click();
  await expect(page.getByText(/Unemployment fell/)).toBeVisible();
  for(const value of ['58.87%','-40.01%','+6.20%'])await expect(page.locator('main')).toContainText(value);
  await page.locator('summary').last().click();
  await expect(page.locator('section')).toHaveCount(3);
  await expect(page.locator('svg')).toHaveCount(3);
  for(const value of ['+15.59%','-60.45%','-106.40%'])await expect(page.locator('main')).toContainText(value);
  expect(await page.locator('svg text').evaluateAll(nodes=>nodes.every(n=>{const t=n as SVGGraphicsElement;const b=t.getBBox();return b.x>=0&&b.x+b.width<=650;}))).toBe(true);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await page.screenshot({path:`../tmp/phase2-screenshots/fallback-${width}.png`,fullPage:true});
 }
 expect(failures).toEqual([]);expect(errors).toEqual([]);
});
