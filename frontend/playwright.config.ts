import {defineConfig} from '@playwright/test';
const port=process.env.MACROSIGNAL_TEST_PORT??'4173';
export default defineConfig({testDir:'./tests',timeout:180000,workers:1,use:{baseURL:`http://127.0.0.1:${port}`,channel:'msedge',headless:true,viewport:{width:1440,height:1100}},reporter:[['list'],['json',{outputFile:'../docs/frontend_test_results.json'}]],webServer:{command:`npm run preview -- --port ${port} --strictPort`,url:`http://127.0.0.1:${port}`,reuseExistingServer:true,timeout:30000}});
