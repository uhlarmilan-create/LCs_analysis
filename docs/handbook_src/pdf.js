const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file:///root/w/hb2/out/handbook.html', {waitUntil:'load'}); await p.waitForTimeout(1500);
  await p.pdf({path:'/root/w/hb2/out/LCs_analysis_Handbook_CZ.pdf', format:'A4', printBackground:true,
    margin:{top:'16mm',bottom:'18mm',left:'14mm',right:'14mm'}, displayHeaderFooter:true,
    headerTemplate:'<div style="font-size:7pt;color:#888;width:100%;text-align:right;padding-right:14mm">LCs_analysis – Příručka uživatele</div>',
    footerTemplate:'<div style="font-size:8pt;color:#666;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>', outline:true, tagged:true});
  await b.close();
})();
