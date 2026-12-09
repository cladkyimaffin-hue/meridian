const {JSDOM}=require('jsdom'); const fs=require('fs'); const path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','desktop','index.html'),'utf8');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let fails=0; const ok=(c,m)=>{console.log((c?'  ✓ ':'  ✗ ')+m); if(!c) fails++;};
function mount(pre){ return new JSDOM(html,{runScripts:'dangerously',url:'http://portal.example:8091/',pretendToBeVisual:true,beforeParse(w){ w.scrollTo=function(){}; if(pre) pre(w);} }); }
const H='http://portal.example:8091';
async function setHash(w,h){ w.location.hash=h; await sleep(30); }
function click(w,el){ el.dispatchEvent(new w.MouseEvent('click',{bubbles:true,cancelable:true,button:0})); }
function linkInFrame(w,frame,href){ const d=frame.contentDocument; d.open(); d.write('<!doctype html><html><body><a id="x" href="'+href+'">x</a></body></html>'); d.close(); frame.dispatchEvent(new w.Event('load')); return d.getElementById('x'); }
(async()=>{
 let dom=mount(), w=dom.window, d=w.document;
 console.log('1. старт'); ok(!d.body.classList.contains('fm'),'открыта вкладка «Ярлыки»'); ok(d.querySelectorAll('.group').length===1 && d.querySelectorAll('.tile').length===3 && d.querySelectorAll('.tile[href]').length>=1,'одна панель, три ярлыка, хотя бы один из них ссылка');
 console.log('2. клик по ярлыку «Приходы»'); await setHash(w,'#r/wms-receipts');
 let tab=d.querySelector('.tab[data-key="wms-receipts"]'); ok(!!tab && tab.textContent.includes('Приходы'),'появилась вкладка «Приходы»');
 let fr=d.querySelector('#frames iframe'); ok(fr.classList.contains('cur') && /wms-receipts\/\?standalone=2$/.test(fr.getAttribute('src')),'фрейм показан, адрес отчёта верный'); ok(d.body.classList.contains('fm'),'режим вкладки (баннер скрыт)');
 console.log('3. переключение на «Ярлыки» и обратно: отчёт не сбрасывается'); await setHash(w,'#tiles');
 ok(!d.body.classList.contains('fm') && d.contains(fr) && !fr.classList.contains('cur'),'фрейм остался в памяти, но скрыт');
 const src0=fr.getAttribute('src'); await setHash(w,'#r/wms-receipts'); ok(d.querySelectorAll('#frames iframe').length===1 && d.querySelector('#frames iframe')===fr && fr.getAttribute('src')===src0,'тот же фрейм, без перезагрузки и без дубля');
 console.log('4. «← Главная» из отчёта, открытого с ярлыков'); let a=linkInFrame(w,fr,H+'/superset/dashboard/home/?standalone=2'); click(w,a); await sleep(30);
 ok(w.location.hash==='#tiles' && !!d.querySelector('.tab[data-key="wms-receipts"]'),'вернуло на «Ярлыки», вкладка отчёта осталась');
 console.log('5. «Подробно» и ссылка на отчёт внутри неё'); await setHash(w,'#detail'); let fd=[...d.querySelectorAll('#frames iframe')].find(f=>/home/.test(f.getAttribute('src')||''));
 ok(!!fd && fd.classList.contains('cur'),'вкладка «Подробно» загрузила главную'); a=linkInFrame(w,fd,'/superset/dashboard/wms-orders/?standalone=2'); click(w,a); await sleep(30);
 ok(w.location.hash==='#r/wms-orders' && !!d.querySelector('.tab[data-key="wms-orders"]'),'карточка открыла отдельную вкладку «Расход…»'); ok(/home/.test(fd.getAttribute('src')),'«Подробно» осталась на главной');
 console.log('6. «← Главная» из этой вкладки возвращает в «Подробно»'); let fo=d.querySelector('#frames iframe.cur'); a=linkInFrame(w,fo,'/superset/dashboard/home/?standalone=2'); click(w,a); await sleep(30);
 ok(w.location.hash==='#detail','вернуло на «Подробно»');
 console.log('7. закрытие активной вкладки'); await setHash(w,'#r/wms-orders'); click(w,d.querySelector('.tab[data-key="wms-orders"] .tb[data-a="x"]')); await sleep(30);
 ok(!d.querySelector('.tab[data-key="wms-orders"]') && d.querySelectorAll('#frames iframe').length===2 && w.location.hash==='#detail','вкладка и фрейм удалены, переход на «Подробно»');
 console.log('8. ↻ не закрывает и не меняет вкладки'); const n=d.querySelectorAll('.tab').length; click(w,d.querySelector('.tab[data-key="wms-receipts"] .tb[data-a="r"]')); await sleep(30); ok(d.querySelectorAll('.tab').length===n,'число вкладок прежнее');
 console.log('9. предел 8 отчётов'); const slugs=['wms-pulse','wms-attention','wms-stock-parallel','wms-stock-issues','wms-places','wms-inventory','wms-reconcile-receipts'];
 for(const s of slugs) await setHash(w,'#r/'+s); ok(d.querySelectorAll('.tab[data-key]').length-1===8,'открыто 8 отчётов (+«Подробно»)');
 await setHash(w,'#r/wms-km'); ok(!d.querySelector('.tab[data-key="wms-km"]') && !d.getElementById('msg').hidden,'девятый не открылся, показано сообщение');
 console.log('10. неизвестный адрес'); await setHash(w,'#r/nope'); ok(!d.body.classList.contains('fm'),'неизвестный отчёт → «Ярлыки»');
 console.log('11. восстановление списка после обновления страницы'); const saved=w.sessionStorage.getItem('wmsOpen');
 const w2=mount(x=>x.sessionStorage.setItem('wmsOpen',saved)).window; const d2=w2.document;
 ok(d2.querySelectorAll('.tab[data-key]').length-1===8 && ![...d2.querySelectorAll('#frames iframe')].some(f=>f.getAttribute('src')),'8 вкладок восстановлены, фреймы не грузятся до первого показа');
 console.log(fails?('\nПРОВАЛЕНО: '+fails):'\nВСЕ ПРОВЕРКИ ПРОЙДЕНЫ'); process.exit(fails?1:0);
})();
