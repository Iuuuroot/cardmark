import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
// Per-interface clipping audit (v3.10.80): every sheet +
// main + stats, three viewports, tall-content stress.
// Usage: CHROME_BIN=/path/to/chrome node tests/ui_audit.mjs
// Exit 1 when any clipping/overflow issue is found.
import { fileURLToPath } from "node:url";
const root=join(fileURLToPath(new URL(".",import.meta.url)),"..","mobile");
const types={".html":"text/html",".js":"text/javascript",".css":"text/css",".json":"application/json",".png":"image/png",".svg":"image/svg+xml"};
const server=createServer(async(req,res)=>{const p=normalize(join(root,req.url==="/"?"index.html":decodeURIComponent(req.url.split("?")[0])));try{const b=await readFile(p);res.writeHead(200,{"content-type":types[extname(p)]||"text/plain"});res.end(b)}catch{res.writeHead(404);res.end()}});
await new Promise(r=>server.listen(0,"127.0.0.1",r));
const port=server.address().port;
const CHROME=process.env.CHROME_BIN;if(!CHROME){console.error("CHROME_BIN not set");process.exit(2)}
await mkdir("/tmp/shots",{recursive:true});
async function run(W,H,dark,forced){
 const chrome=spawn(CHROME,["--headless","--no-sandbox","--disable-gpu","--remote-debugging-port=0",`--window-size=${W},${H}`,"about:blank"],{stdio:["ignore","pipe","pipe"]});
 let wsUrl=null;chrome.stderr.on("data",d=>{const m=String(d).match(/DevTools listening on (ws:\/\/\S+)/);if(m)wsUrl=m[1]});
 for(let i=0;i<100&&!wsUrl;i++)await new Promise(r=>setTimeout(r,100));
 const ws=new WebSocket(wsUrl);await new Promise(r=>ws.addEventListener("open",r,{once:true}));
 let seq=0;const pending=new Map();
 ws.addEventListener("message",ev=>{const m=JSON.parse(ev.data);if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}});
 const send=(method,params={},sessionId)=>new Promise(res=>{const id=++seq;pending.set(id,res);ws.send(JSON.stringify({id,method,params,sessionId}))});
 const {result:{targetId}}=await send("Target.createTarget",{url:`http://127.0.0.1:${port}/`});
 const {result:{sessionId}}=await send("Target.attachToTarget",{targetId,flatten:true});
 await send("Runtime.enable",{},sessionId);await send("Page.enable",{},sessionId);
 if(dark)await send("Emulation.setEmulatedMedia",{features:[{name:"prefers-color-scheme",value:"dark"}]},sessionId);
 if(forced)await send("Emulation.setEmulatedMedia",{features:[{name:"forced-colors",value:"active"}]},sessionId);
 const ev=async e=>{const{result}=await send("Runtime.evaluate",{expression:e,awaitPromise:true,returnByValue:true},sessionId);if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails).slice(0,500));return result.result.value};
 await new Promise(r=>setTimeout(r,1800));
 const scan=`(rootEl)=>{
   const issues=[];const rr=rootEl.getBoundingClientRect();
   for(const el of rootEl.querySelectorAll('*')){
     const r=el.getBoundingClientRect();if(!r.width&&!r.height)continue;
     const cs=getComputedStyle(el);
     const sel=el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+'.'+[...el.classList].join('.');
     if(el.scrollHeight>el.clientHeight+2&&(cs.overflowY==='hidden'||cs.overflowY==='clip')&&cs.textOverflow!=='ellipsis'&&!el.classList.contains('nf-digit'))
       issues.push(sel+' vclip '+el.clientHeight+'<'+el.scrollHeight);
     if(el.scrollWidth>el.clientWidth+2&&(cs.overflowX==='hidden'||cs.overflowX==='clip')&&cs.textOverflow!=='ellipsis'&&!el.classList.contains('seg-indicator'))
       issues.push(sel+' hclip '+el.clientWidth+'<'+el.scrollWidth);
     if(r.right>innerWidth+2||r.left<-2){
       let inHScroll=false;
       for(let a=el.parentElement;a;a=a.parentElement){
         const o=getComputedStyle(a).overflowX;
         if(o==='auto'||o==='scroll'){inHScroll=true;break}}
       if(!inHScroll)issues.push(sel+' offscreen L'+Math.round(r.left)+' R'+Math.round(r.right));}
     // icon clipped by parent with overflow hidden
     if(el.tagName==='svg'||el.classList.contains('svg-icon')){
       const p=el.parentElement,pr=p.getBoundingClientRect(),pcs=getComputedStyle(p);
       if((pcs.overflow==='hidden'||pcs.overflowY==='hidden')&&(r.top<pr.top-1||r.bottom>pr.bottom+1||r.left<pr.left-1||r.right>pr.right+1))
         issues.push(sel+' icon-clipped-by .'+[...p.classList].join('.'));
     }
   }
   return [...new Set(issues)].slice(0,20);
 }`;
 const report={};
 const shot=async name=>{const s=await send("Page.captureScreenshot",{format:"png"},sessionId);await writeFile(`/tmp/shots/${name}-${W}x${H}${dark?'-dark':''}.png`,Buffer.from(s.result.data,"base64"))};
 // main screen
 report['main']=await ev(`(${scan})(document.body)`);
 // v3.10.74 deck-name squeeze guard: meta label + star
 // must never crush the deck name below 120px.
 report['deck-geometry']=await ev(`(()=>{const n=document.getElementById('deck-name');const m=document.getElementById('deck-meta');return{nameW:n?n.clientWidth:0,metaDisplay:m?getComputedStyle(m).display:'none'}})()`);
 // v3.10.74 icon-row guard: five card-action buttons
 // must stay inside the viewport (fixed 56px each cut
 // the hint button off at 320px).
 // v3.10.91 deck-row guard: with a long deck name the
 // name column keeps >=120px on very narrow screens
 // (99px at 320px before padding/gap/star reclaim),
 // star stays at the 44px touch floor.
 report['deck-row-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const n=document.getElementById('deck-name');
   const old=n.textContent;
   n.textContent='Advanced Biochemistry and Cellular Metabolism Comprehensive Review Deck (24)';
   await sleep(150);
   const star=document.getElementById('star');
   const out={nameW:Math.round(n.getBoundingClientRect().width),
     starW:star?Math.round(star.getBoundingClientRect().width):0,
     innerW:innerWidth};
   n.textContent=old;await sleep(80);
   return out})()`);
 report['icon-row-geometry']=await ev(`(()=>{const b=[...document.querySelectorAll('#hint-next .icon-btn')];return{count:b.length,minLeft:b.length?Math.round(Math.min(...b.map(x=>x.getBoundingClientRect().left))):0,maxRight:b.length?Math.round(Math.max(...b.map(x=>x.getBoundingClientRect().right))):0,minBtnW:b.length?Math.round(Math.min(...b.map(x=>x.getBoundingClientRect().width))):0,innerW:innerWidth}})()`);
 await shot('main');
 // every sheet force-show + scan (content as-is)
 const ids=await ev(`[...document.querySelectorAll('[id$="-sheet"],#sheet')].map(s=>s.id)`);
 for(const id of ids){
   report[id]=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
     document.querySelectorAll('[id$="-sheet"],#sheet').forEach(s=>{s.hidden=true;s.classList.remove('show')});
     const sh=document.getElementById(${JSON.stringify(id)});sh.hidden=false;sh.classList.add('show');
     await sleep(100);const card=sh.querySelector('.sheet-card')||sh;
     const iss=(${scan})(card);
     // direct children compressed below content?
     for(const c of card.children){if(c.classList.contains('sheet-grabber')||c.classList.contains('deck-sheet-head')||c.tagName==='H2')continue;if(c.scrollHeight>c.clientHeight+2&&getComputedStyle(c).overflowY!=='auto'&&getComputedStyle(c).overflowY!=='scroll')iss.push('child .'+[...c.classList].join('.')+' compressed '+c.clientHeight+'<'+c.scrollHeight)}
     return iss})()`);
 }
 // real open mode sheet
 await ev(`document.querySelectorAll('[id$="-sheet"],#sheet').forEach(s=>{s.hidden=true;s.classList.remove('show')});document.getElementById('modes-open')?.click();true`);
 await new Promise(r=>setTimeout(r,700));
 report['mode-sheet-real']=await ev(`(${scan})(document.querySelector('#mode-sheet .sheet-card'))`);
 report['modes-geometry']=await ev(`(()=>{const m=document.querySelector('#mode-sheet .modes');const ind=m.querySelector('.seg-indicator');const on=m.querySelector('.mode.scope.on');
   return {modesH:m.clientHeight,modesScrollH:m.scrollHeight,chipW:on.offsetWidth,indTransform:ind?ind.style.transform:null,indRect:ind?(()=>{const r=ind.getBoundingClientRect();return{w:Math.round(r.width),h:Math.round(r.height)}})():null}})()`);
 report['mode-tile-geometry']=await ev(`(()=>{const t=document.querySelector('.mode-tile');const sub=document.querySelector('.mode-tile-sub');return{tileW:t?Math.round(t.getBoundingClientRect().width):0,subW:sub?Math.round(sub.getBoundingClientRect().width):0,innerW:innerWidth}})()`);
 await shot('mode-sheet');
 // v3.10.74 seg guard: capsule rect must match the active
 // chip rect within 2px on every edge — on open, after
 // clicking a wrapped-row scope, back, and at big font.
 report['seg-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const nav=document.querySelector('#mode-sheet .modes');
   const check=()=>{const ind=nav.querySelector('.seg-indicator');
     const on=nav.querySelector('.mode.scope.on');
     if(!ind||!on)return{err:'missing'};
     const a=ind.getBoundingClientRect(),b=on.getBoundingClientRect();
     return{on:on.dataset.mode,
       dx:Math.round(Math.abs(a.x-b.x)),dy:Math.round(Math.abs(a.y-b.y)),
       dw:Math.round(Math.abs(a.width-b.width)),
       dh:Math.round(Math.abs(a.height-b.height)),
       fallback:nav.classList.contains('seg-fallback')}};
   const out={open:check()};
   nav.querySelector('.mode.scope[data-mode="leeches"]').click();
   await sleep(550);out.leeches=check();
   nav.querySelector('.mode.scope[data-mode="all"]').click();
   await sleep(550);out.back=check();
   document.documentElement.style.fontSize='21px';
   window.dispatchEvent(new Event('resize'));
   await sleep(550);out.bigfont=check();
   document.documentElement.style.fontSize='';
   window.dispatchEvent(new Event('resize'));
   await sleep(300);
   return out})()`);
 // v3.10.384 FSRS schedule guard: in-page Good-only
 // intervals must match the FSRS-4.5 desktop sequence
 // (D0(G)=w4-(G-3)*w5; the old (g-1) form gave
 // 4/20/83/302/971).
 report['fsrs-schedule']=await ev(`(()=>{try{
   const rec={};let day=new Date('2026-12-30T12:00:00');
   const seq=[];
   for(let i=0;i<5;i++){fsrsUpdate(rec,3,day);
     seq.push(rec.interval);
     day=new Date(day.getTime()+rec.interval*864e5);}
   return{seq,diff:rec.fsrs_difficulty};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 search-fold guard: full-width / decomposed /
 // ß queries must find their cards in-page, with no NFKC
 // false positives.
 report['search-fold']=await ev(`(()=>{try{
   const cards=[{q:'apple',a:'x',tags:[],hint:''},
     {q:'café',a:'x',tags:[],hint:''},
     {q:'straße',a:'x',tags:[],hint:''},
     {q:'①',a:'x',tags:[],hint:''}];
   const n=q=>searchCards(cards,q).length;
   return{fw:n('ａｐｐｌｅ'),dec:n('café'),
     ss:n('strasse'),circled:n('1')};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 suspended guard: scope counts and forecast
 // must not count a suspended due card in-page.
 report['suspended-counts']=await ev(`(()=>{try{
   const cards=[0,1,2].map(i=>({q:'q'+i,a:'a',tags:[],hint:''}));
   const stats={[cardId(cards[0])]:{due:'2026-12-30',
     suspended:true,wrong:5,right:0}};
   const today=new Date('2026-12-30T12:00:00');
   const scope=scopeCounts(cards,stats,today);
   return{all:scope.all,due:scope.due,
     fc:dueForecast(cards,stats,14,today)[0].due};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 match-cross guard: no duplicate tile text.
 report['match-cross']=await ev(`(()=>{try{
   const cards=[{q:'apple',a:'fruit',tags:[],hint:''},
     {q:'fruit',a:'食物',tags:[],hint:''},
     {q:'banana',a:'yellow',tags:[],hint:''}];
   const b=matchBoard(cards,3,()=>0.5);
   const texts=b.tiles.map(t=>t.text);
   return{pairs:b.pairs,unique:new Set(texts).size,
     tiles:texts.length};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 deck-escape guard: multiline answer with
 // blank/marker lines round-trips in-page.
 report['deck-escape']=await ev(`(()=>{try{
   const cards=[{q:'multi',a:'ans\\n\\nblank\\n---',hint:'',tags:[]}];
   const back=parseDeck(formatDeck(cards));
   return{n:back.length,a:back[0]&&back[0].a};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 half-up guard: SM-2 .5 products round up.
 report['half-up']=await ev(`(()=>{try{
   const today=new Date('2026-12-30T12:00:00');
   const r1={reps:2,interval:1,ease:2.5};
   sm2Update(r1,3,today);
   const r2={reps:5,interval:365,ease:1.3};
   sm2Update(r2,3,today);
   return{a:r1.interval,b:r2.interval};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 mc-buildable guard: linear counting pass —
 // same-answer deck builds nothing, distinct answers build,
 // and 4,000 cards stay far under the old quadratic 2.9s.
 report['mc-buildable']=await ev(`(()=>{try{
   const same=[{q:'a',a:'x',tags:[],hint:''},
     {q:'b',a:'x',tags:[],hint:''}];
   const diff=[{q:'a',a:'x',tags:[],hint:''},
     {q:'b',a:'y',tags:[],hint:''}];
   const big=Array.from({length:4000},(_,i)=>
     ({q:'q'+i,a:'a'+(i%1000),tags:[],hint:''}));
   const t0=performance.now();
   const n=mcBuildableCards(big,big).length;
   return{same:mcBuildableCards(same,same).length,
     diff:mcBuildableCards(diff,diff).length,
     big:n,ms:Math.round(performance.now()-t0)};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 plan-projection guard: reviews due just
 // before the target push the finish to their due date,
 // and the plan is resting (on_track), not done.
 report['plan-projection']=await ev(`(()=>{try{
   const cards=Array.from({length:10},(_,i)=>
     ({q:'q'+i,a:'a'+i,tags:[],hint:''}));
   const stats={};for(const c of cards)stats[cardId(c)]=
     {right:5,wrong:0,reps:3,interval:30,ease:2.5,
      due:'2027-01-09',last:'2026-12-10'};
   const info=studyPlanForecast(cards,stats,{},
     {target_date:'2027-01-10',daily_new:10,daily_review:30},
     new Date(2026,11,30,12));
   return{finish:info.projectedFinish,slack:info.slackDays,
     status:info.status};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 score-rounding guard: exam 1/8 is 13
 // (half-up), matching desktop after its banker's fix.
 report['score-rounding']=await ev(`(()=>{try{
   return{score:examReport(8,{a:true},60,600).score};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 day-parser guard: basic/datetime/week-date
 // dues are not due-now; impossible days still heal to due.
 report['day-parser']=await ev(`(()=>{try{
   const today=new Date(2026,11,30,12);
   return{basic:isDue({due:'20270109'},today),
     dt:isDue({due:'2027-01-09T00:30+08:00'},today),
     week:validDayKey('2027-W01-5'),
     junk:isDue({due:'2027-02-31'},today),
     w53:validDayKey('2027-W53-1')};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 bool-healing guard: "false" strings neither
 // star nor suspend; ease null heals to 2.5, not 1.3.
 report['bool-healing']=await ev(`(()=>{try{
   const cards=[{q:'a',a:'x',tags:[],hint:''},
     {q:'b',a:'y',tags:[],hint:''}];
   const stats={};
   stats[cardId(cards[0])]={suspended:'false',right:1};
   stats[cardId(cards[1])]={suspended:'true',right:1};
   return{scope:practiceScopeCards(cards,stats,'all').length,
     fav:cleanBool('false'),yes:cleanBool('yes'),
     ease:cleanStats({k:{ease:null}}).k.ease};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 cached-key guard: duplicate scan is
 // null-safe, edit-aware, and warm-fast on 4,000 cards.
 report['cached-key']=await ev(`(()=>{try{
   const big=Array.from({length:4000},(_,i)=>
     ({q:'question '+i,a:'a'+i,tags:[],hint:''}));
   duplicateQuestions(big);
   const t0=performance.now();
   const n=duplicateQuestions(big).length;
   const ms=Math.round(performance.now()-t0);
   const c={q:'hello',a:'x',tags:[],hint:''};
   const before=duplicateQuestions(
     [null,c,{q:'HELLO',a:'y',tags:[],hint:''}]).length;
   c.q='changed';
   const after=duplicateQuestions(
     [c,{q:'HELLO',a:'y',tags:[],hint:''}]).length;
   return{n,ms,before,after};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 scheduling-day guard: basic-format last day
 // still freezes same-day SM-2 and yields FSRS elapsed.
 report['scheduling-day']=await ev(`(()=>{try{
   const today=new Date(2026,11,30,12);
   const sm2=sm2Update({reps:2,interval:6,ease:2.5,right:2,
     wrong:0,last_reviewed:'20261230',due:'20270105'},3,today);
   const fsrs=fsrsUpdate({reps:3,interval:15,ease:2.5,right:3,
     wrong:0,fsrs_stability:15,fsrs_difficulty:5.16,
     last_reviewed:'20261215',due:'20261230'},3,today);
   return{reps:sm2.reps,interval:sm2.interval,
     stability:fsrs.fsrs_stability,
     target:cleanStudyPlan(
       {target_date:'20270110',daily_new:5}).target_date};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 edit-distance guard: symmetric raw distance.
 report['edit-distance']=await ev(`(()=>{try{
   return{long:editDistance('a'.repeat(10),'aa'),
     swap:editDistance('aa','a'.repeat(10)),
     trans:editDistance('appel','apple'),
     limited:editDistance('kitten','sitting',1)};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 count-cap guard: corrupt huge counts heal
 // to the desktop MAX_SAFE_COUNT.
 report['count-cap']=await ev(`(()=>{try{
   const rec=cleanStats({k:{right:1e20,wrong:-5}}).k;
   return{right:rec.right,wrong:rec.wrong,
     daily:cleanDaily({'2026-12-30':
       {reviewed:1e20,correct:5}})['2026-12-30'].reviewed};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 retention/scale guard: null heals to default.
 report['retention-scale']=await ev(`(()=>{try{
   return{ret:cleanRetention(null),scale:cleanFsrsScale(null),
     retArr:cleanRetention([0.9]),scaleArr:cleanFsrsScale([0.9]),
     ret90:cleanRetention(90),ret85:cleanRetention(0.85)};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 reminder/goal guard: explicit off stays off.
 report['reminder-goal']=await ev(`(()=>{try{
   return{zero:cleanStudyPlan({daily_new:5,reminder:0}).reminder,
     nul:cleanStudyPlan({daily_new:5,reminder:null}).reminder,
     missing:cleanStudyPlan({daily_new:5}).reminder,
     goal:cleanDailyGoal(true)};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 import-hash guard: comment/data/tag rules.
 report['import-hash']=await ev(`(()=>{try{
   const a=parseImportText('# comment\\nq\\ta\\nq2\\ta2\\n');
   const b=parseImportText('#hashtag question\\tanswer\\n');
   const c=parseImportText('apple #fruit red\\tans\\n');
   return{comment:a.cards.length,hash:b.cards[0]?.q,
     mid:c.cards[0]?.q,warn:a.warnings.length};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.384 fsrs-optimize guard: fractional grade lapses.
 report['fsrs-optimize']=await ev(`(()=>{try{
   const a=fsrsOptimize([{fsrs_log:Array(60).fill([10,1.5,20])}]);
   const b=fsrsOptimize([{fsrs_log:Array(60).fill([10,3,20,99])}]);
   return{scale:a.scale,samples:b.samples};
 }catch(e){return{err:String(e)}}})()`);
 // v3.10.74 closing fallthrough guard: while a sheet
 // fades out, elementFromPoint over the card area must
 // hit the closing container, never the page behind.
 report['closing-hit']=await ev(`(async()=>{
   const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.getElementById('mode-close').click();
   await sleep(40);
   const el=document.elementFromPoint(innerWidth/2,
     innerHeight-80);
   const host=el&&el.closest('[id$="-sheet"],#sheet');
   await sleep(400);
   return host?host.id+':'+host.className
     :'FALLTHROUGH:'+(el?el.tagName+'.'+el.className:'null')})()`);
 // v3.10.74 plan-switch guard: the reminder label must
 // start right of the switch track (left 8 + 42 wide),
 // never under it (centered nowrap text overlapped the
 // track at 320px).
 report['plan-switch-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('plan-sheet');sh.hidden=false;sh.classList.add('show');
   const sw=document.getElementById('plan-reminder-switch');
   if(!sw.textContent.trim())sw.textContent='Local reminder (on app open) \u2713';
   await sleep(150);
   const r=sw.getBoundingClientRect();
   const range=document.createRange();range.selectNodeContents(sw);
   const tr=range.getBoundingClientRect();
   const out={btnLeft:Math.round(r.left),textLeft:Math.round(tr.left),
     trackRight:Math.round(r.left+50),justify:getComputedStyle(sw).justifyContent,
     wrap:getComputedStyle(sw).whiteSpace};
   sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 // v3.10.74 fsrs-optimize guard: the long English label
 // must wrap inside the pill, never overflow its edges
 // (global .pill nowrap pushed ~310px of text through a
 // ~272px button at 320px). Palette hints are short fixed
 // strings and must stay on one line (38% max-width
 // wrapped them and doubled row height).
 report['fsrs-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('goal-sheet');sh.hidden=false;sh.classList.add('show');
   const btn=document.getElementById('fsrs-optimize');
   const old=btn.textContent;btn.textContent='Optimize FSRS from my review history';
   await sleep(150);
   const r=btn.getBoundingClientRect();
   const range=document.createRange();range.selectNodeContents(btn);
   const tr=range.getBoundingClientRect();
   const out={btnLeft:Math.round(r.left),btnRight:Math.round(r.right),
     textLeft:Math.round(tr.left),textRight:Math.round(tr.right),
     wrap:getComputedStyle(btn).whiteSpace};
   btn.textContent=old;sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 report['palette-hint-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}));
   await sleep(500);
   const hints=[...document.querySelectorAll('.palette-hint')];
   const out={count:hints.length,
     maxH:hints.length?Math.round(Math.max(...hints.map(h=>h.getBoundingClientRect().height))):0,
     wrap:hints.length?getComputedStyle(hints[0]).whiteSpace:'none'};
   document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
   await sleep(300);
   return out})()`);
 // v3.10.75 deck-list/palette squeeze guards: the
 // name/label column keeps a 150px floor (cover+star+
 // check crushed it to 96px at 320px/21px; palette hint
 // nowrap left the label 99px) — star/hint wrap instead.
 report['deck-list-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   document.getElementById('deck-open')?.click();await sleep(600);
   const main=document.querySelector('.deck-item-main');
   const out={mainW:main?Math.round(main.getBoundingClientRect().width):0};
   document.getElementById('deck-close')?.click();await sleep(300);
   return out})()`);
 report['palette-label-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}));
   await sleep(500);
   const lab=document.querySelector('.palette-label');
   const out={labelW:lab?Math.round(lab.getBoundingClientRect().width):0};
   document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
   await sleep(300);
   return out})()`);
 // stress: fill every sheet card with tall content, ensure no child compresses
 report['stress']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));const bad=[];
   for(const sh of document.querySelectorAll('[id$="-sheet"],#sheet')){
     document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
     sh.hidden=false;sh.classList.add('show');await sleep(60);
     const card=sh.querySelector('.sheet-card');if(!card)continue;
     const filler=document.createElement('div');filler.style.height='900px';filler.textContent='x';card.appendChild(filler);
     await sleep(60);
     for(const c of card.children){if(c===filler||c.classList.contains('sheet-grabber')||c.classList.contains('deck-sheet-head')||c.tagName==='H2')continue;
       if(c.clientHeight>0&&c.scrollHeight>c.clientHeight+2&&!['auto','scroll'].includes(getComputedStyle(c).overflowY))
         bad.push(sh.id+' .'+[...c.classList].join('.')+' '+c.clientHeight+'<'+c.scrollHeight)}
     filler.remove();
   }return bad})()`);
 // stats page real open
 await ev(`document.querySelectorAll('[id$="-sheet"],#sheet').forEach(s=>{s.hidden=true;s.classList.remove('show')});document.getElementById('stats-open')?.click();true`);
 await new Promise(r=>setTimeout(r,700));
 report['stats']=await ev(`(()=>{const el=document.querySelector('#stats-page,.stats-page,[id*=stats]');return el?(${scan})(el):'no stats el'})()`);
 // v3.10.74 week-chart guard: at html 21px every week
 // column must stay inside the viewport (the seventh
 // column used to be pushed offscreen at 360px).
 report['week-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.documentElement.style.fontSize='21px';
   window.dispatchEvent(new Event('resize'));await sleep(350);
   const cols=[...document.querySelectorAll('.week-col')];
   const out={cols:cols.length,
     maxRight:cols.length?Math.round(Math.max(...cols.map(c=>c.getBoundingClientRect().right))):0,
     innerW:innerWidth};
   document.documentElement.style.fontSize='';
   window.dispatchEvent(new Event('resize'));await sleep(200);
   return out})()`);
 // v3.10.80 forecast/home-deck guards: visible forecast
 // weekday labels must not overlap (14 en labels in a
 // ~208px card did), home deck name wraps (2-line clamp)
 // instead of single-line ellipsis in a 95px column.
 report['forecast-geometry']=await ev(`(()=>{const days=[...document.querySelectorAll('.stats-forecast .week-day')]
   .filter(d=>getComputedStyle(d).visibility!=='hidden');
   let overlap=0;for(let i=1;i<days.length;i++){const a=days[i-1].getBoundingClientRect(),b=days[i].getBoundingClientRect();
     if(b.left<a.right-1)overlap++}
   return{visible:days.length,overlap}})()`);
 report['home-deck-geometry']=await ev(`(()=>{const n=document.getElementById('deck-name');
   const cs=getComputedStyle(n);
   return{wrap:cs.whiteSpace,clamp:cs.webkitLineClamp}})()`);
 // v3.10.80 stats-hero guard: the date/goal column must
 // keep >=120px beside the ring (crushed to ~110px at
 // 320px, goal text wrapped one phrase per line).
 report['stats-hero-geometry']=await ev(`(()=>{const d=document.querySelector('.stats-date');
   const r=document.querySelector('.stats-ring-wrap');
   return{dateW:d?Math.round(d.getBoundingClientRect().width):0,
     ringW:r?Math.round(r.getBoundingClientRect().width):0}})()`);
 // v3.10.80 modes-open guard: long English label +
 // status must keep the label on one line inside the
 // viewport (label wrapped "Practice / modes" at 320px).
 report['modes-open-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const btn=document.getElementById('modes-open');
   const lab=document.getElementById('modes-open-label');
   const cur=document.getElementById('modes-open-current');
   const ol=lab.textContent,oc=cur.textContent;
   lab.textContent='Practice modes';cur.textContent='Now: Multiple choice';
   await sleep(150);
   const br=btn.getBoundingClientRect(),lr=lab.getBoundingClientRect();
   const out={labelH:Math.round(lr.height),labelW:Math.round(lr.width),
     btnRight:Math.round(br.right),innerW:innerWidth};
   lab.textContent=ol;cur.textContent=oc;await sleep(100);
   return out})()`);
 // v3.10.80 badges guard: cell must keep >=80px
 // (3 columns crushed it to 61px at 320px).
 report['badges-geometry']=await ev(`(()=>{const c=document.querySelector('.badge-cell');const d=document.querySelector('.badge-detail');return{cellW:c?Math.round(c.getBoundingClientRect().width):0,detailW:d?Math.round(d.getBoundingClientRect().width):0}})()`);
 // v3.10.87 heatmap guard: the 12-week grid must fit
 // the panel without horizontal scrolling (252px grid
 // in a ~240px panel at 320px hid the today cell),
 // and the achievements count stays on one line.
 report['heatmap-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const hm=document.querySelector('.stats-panel .heatmap');
   const bc=document.getElementById('badges-count');
   const old=bc?bc.textContent:'';
   if(bc)bc.textContent='7 of 12 unlocked';
   await sleep(120);
   const out={scrollW:hm?hm.scrollWidth:0,clientW:hm?hm.clientWidth:0,
     countH:bc?Math.round(bc.getBoundingClientRect().height):0,
     countWrap:bc?getComputedStyle(bc).whiteSpace:'none'};
   if(bc)bc.textContent=old;
   return out})()`);
 // v3.10.81 match-tile guard: tile text column must
 // keep >=90px on narrow screens (3 columns left 52px
 // at 320px, words broke mid-word). Measured on a
 // temporary grid with the real classes.
 report['match-tile-geometry']=await ev(`(()=>{const g=document.createElement('div');
   g.className='match-grid';g.style.visibility='hidden';
   g.innerHTML='<button class="match-tile"><span class="match-tile-text">adenosine triphosphate synthesis</span></button>';
   document.body.appendChild(g);
   const t=g.querySelector('.match-tile-text');
   const out={textW:Math.round(t.getBoundingClientRect().width),
     cols:getComputedStyle(g).gridTemplateColumns.split(' ').length,
     innerW:innerWidth};
   g.remove();return out})()`);
 // v3.10.82 browser-actions guard: batch pills keep
 // >=100px each with long English labels (flex:1 1 0
 // crushed them to ~80px, labels broke mid-word).
 report['browser-actions-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('browser-sheet');sh.hidden=false;sh.classList.add('show');
   const btns=['browser-fav','browser-add-tag','browser-delete'].map(id=>document.getElementById(id));
   const old=btns.map(b=>b.textContent);
   btns[0].textContent='Star selected';btns[1].textContent='Add tags';btns[2].textContent='Delete selected';
   await sleep(150);
   const out={minW:Math.round(Math.min(...btns.map(b=>b.getBoundingClientRect().width))),
     maxH:Math.round(Math.max(...btns.map(b=>b.getBoundingClientRect().height)))};
   btns.forEach((b,i)=>b.textContent=old[i]);
   sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 // v3.10.88 chip guard: mastery/sort pills stay at
 // the 44px floor on narrow screens (48px pills
 // wrapped to four rows at 320px/21px).
 report['chip-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('browser-sheet');sh.hidden=false;sh.classList.add('show');
   const chips=[...sh.querySelectorAll('.browser-sort .pill')];
   const old=chips.map(b=>b.textContent);
   const labels=['All (no filter)','Not studied yet','Learning','Mastered','Sort: review first','Sort: weakest first','Sort: newest first','Sort: question A-Z'];
   chips.forEach((b,i)=>b.textContent=labels[i]||b.textContent);
   await sleep(150);
   const tops=[...new Set(chips.map(b=>Math.round(b.getBoundingClientRect().top)))];
   const out={rows:tops.length,
     maxH:Math.round(Math.max(...chips.map(b=>b.getBoundingClientRect().height))),
     innerW:innerWidth};
   chips.forEach((b,i)=>b.textContent=old[i]);
   sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 // v3.10.83 cover-actions guard: three-button sheet
 // action rows keep >=100px per pill (flex:1 1 0
 // crushed cover Reset/Cancel/Done to 75px each and
 // "Reset to default" broke mid-word at 320px).
 report['cover-actions-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('cover-sheet');sh.hidden=false;sh.classList.add('show');
   const btns=['cover-reset','cover-cancel','cover-save'].map(id=>document.getElementById(id));
   const old=btns.map(b=>b.textContent);
   btns[0].textContent='Reset to default';btns[1].textContent='Cancel';btns[2].textContent='Done';
   await sleep(150);
   const out={minW:Math.round(Math.min(...btns.map(b=>b.getBoundingClientRect().width))),
     maxH:Math.round(Math.max(...btns.map(b=>b.getBoundingClientRect().height)))};
   btns.forEach((b,i)=>b.textContent=old[i]);
   sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 // v3.10.84 folder-actions guard: primary pill takes
 // the full first row, Edit/Delete share the second
 // (390px used to wrap Practice+cramped Edit, then a
 // full-width Delete). Measured on a temporary row
 // with the real classes.
 report['folder-actions-geometry']=await ev(`(()=>{const g=document.createElement('div');
   g.className='folder-actions';g.style.visibility='hidden';
   g.innerHTML='<button class="pill black">Practice whole folder</button><button class="pill ghost">Edit</button><button class="pill ghost">Delete</button>';
   document.body.appendChild(g);
   const b=[...g.querySelectorAll('.pill')].map(x=>x.getBoundingClientRect());
   const out={primaryW:Math.round(b[0].width),rowW:Math.round(g.getBoundingClientRect().width),
     editW:Math.round(b[1].width),deleteW:Math.round(b[2].width),
     sameRow:Math.abs(b[1].top-b[2].top)<2,primaryAbove:b[0].bottom<=b[1].top+2};
   g.remove();return out})()`);
 // v3.10.85 grade-label guard: the longest grade
 // label must stay inside its pill (57px pill vs
 // ~67px of text at 320px overflowed the left edge).
 report['grade-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const g=document.getElementById('grades');
   const btns=[...g.querySelectorAll('.grade')];
   const old=btns.map(b=>b.textContent);
   const labels=['1 \u518d\u4f86\u4e00\u6b21','2 \u56f0\u96e3','3 \u826f\u597d','4 \u7c21\u55ae'];
   btns.forEach((b,i)=>b.textContent=labels[i]);
   const wasHidden=g.hidden;g.hidden=false;g.style.display='grid';
   await sleep(150);
   let worst=0,minW=999;
   for(const b of btns){const r=b.getBoundingClientRect();
     const range=document.createRange();range.selectNodeContents(b);
     const tr=range.getBoundingClientRect();
     worst=Math.max(worst,Math.round(tr.width-r.width));
     minW=Math.min(minW,Math.round(r.width))}
   btns.forEach((b,i)=>b.textContent=old[i]);
   g.style.display='';g.hidden=wasHidden;
   return{count:btns.length,minW,overflow:worst}})()`);
 // v3.10.86 sheet-head guard: the longest title
 // stays on one line beside the Back pill (wrapped
 // to 160x60 at 320px), exam exit meets 44px.
 // v3.10.92: title must not ellipsize either
 // (scrollWidth 164 > clientWidth 160 at 320px).
 report['sheet-head-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('shortcuts-sheet');sh.hidden=false;sh.classList.add('show');
   const h=sh.querySelector('.deck-sheet-head h2');
   const old=h.textContent;h.textContent='Keyboard shortcuts';
   await sleep(150);
   const hr=h.getBoundingClientRect();
   const pill=sh.querySelector('.deck-sheet-head .pill').getBoundingClientRect();
   const bar=document.getElementById('exam-bar');
   const wasHidden=bar.hidden;bar.hidden=false;
   await sleep(100);
   const exitH=Math.round(document.getElementById('exam-exit').getBoundingClientRect().height);
   bar.hidden=wasHidden;
   const out={titleH:Math.round(hr.height),titleW:Math.round(hr.width),titleScrollW:h.scrollWidth,
     gap:Math.round(pill.top<hr.bottom&&pill.bottom>hr.top?pill.left-hr.right:0),exitH};
   h.textContent=old;sh.hidden=true;sh.classList.remove('show');
   return out})()`);
 // v3.10.89 toast guard: a long message must use the
 // full max-width, not the right half of the viewport
 // (left:50% shrink-to-fit measured 153x111 at 320px).
 report['toast-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const t=document.getElementById('toast');
   const old=t.textContent;
   t.textContent='Too few pairable cards (need 2+ short Q/A pairs)';
   t.classList.add('show');await sleep(400);
   const r=t.getBoundingClientRect();
   const out={w:Math.round(r.width),h:Math.round(r.height),
     left:Math.round(r.left),right:Math.round(r.right),
     innerW:innerWidth};
   t.classList.remove('show');t.textContent=old;await sleep(100);
   return out})()`);
 // v3.10.90 split-placeholder guard: the split sheet
 // name/notes fields must show placeholders on open
 // (they were blank with no visible label).
 report['split-placeholder-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.getElementById('split-open')?.click();await sleep(500);
   const out={namePh:document.getElementById('split-name').placeholder,
     textPh:document.getElementById('split-text').placeholder};
   document.getElementById('split-cancel')?.click();await sleep(300);
   return out})()`);
 // plan-card guard: the text column keeps >=150px
 // on narrow screens with the long English subtitle
 // (125px at 320px wrapped it to four lines).
 report['plan-card-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const main=document.querySelector('.plan-main');
   const sub=document.getElementById('plan-sub');
   const title=document.getElementById('plan-today');
   const os=sub.textContent,ot=title.textContent;
   title.textContent='Study plan';
   sub.textContent='No study plan yet \u2014 tap to set a target date and daily quotas';
   await sleep(150);
   const out={mainW:Math.round(main.getBoundingClientRect().width),
     subH:Math.round(sub.getBoundingClientRect().height),
     ringW:Math.round(document.querySelector('.plan-ring-wrap').getBoundingClientRect().width),
     innerW:innerWidth};
   sub.textContent=os;title.textContent=ot;await sleep(80);
   return out})()`);
 // banner guard: mode-sheet banner text column
 // keeps >=155px on narrow screens with the long
 // English labels (140px at 320px, three-line sub).
 report['banner-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('mode-sheet');sh.hidden=false;sh.classList.add('show');
   const txt=document.querySelector('#mistakes-practice .starred-banner-text');
   const strong=txt.querySelector('strong'),small=document.getElementById('mistakes-count');
   const os=strong.textContent,oc=small.textContent;
   strong.textContent='Mistake book';
   small.textContent='Auto-collected misses \u00b7 0 cards (two correct in a row to graduate)';
   await sleep(150);
   const out={textW:Math.round(txt.getBoundingClientRect().width),
     bannerH:Math.round(document.getElementById('mistakes-practice').getBoundingClientRect().height),
     innerW:innerWidth};
   strong.textContent=os;small.textContent=oc;
   sh.hidden=true;sh.classList.remove('show');await sleep(80);
   return out})()`);
 // textarea guard: edit-field heights are exact line
 // counts (fractional 5.4em/3.6em peeked a half line
 // with descenders clipped at the bottom border).
 report['textarea-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   const sh=document.getElementById('sheet');sh.hidden=false;sh.classList.add('show');
   await sleep(150);
   const m=id=>{const e=document.getElementById(id);const cs=getComputedStyle(e);
     return{h:Math.round(e.getBoundingClientRect().height),
       line:parseFloat(cs.lineHeight),
       pad:parseFloat(cs.paddingTop)+parseFloat(cs.paddingBottom)}};
   const out={q:m('f-q'),hint:m('f-hint')};
   sh.hidden=true;sh.classList.remove('show');await sleep(80);
   return out})()`);
 // landscape home guard: short landscape screens
 // use width (dashboard 4 columns, today start
 // inline) instead of portrait 2x2 + full-width
 // start row pushing the study card past y=860.
 report['landscape-geometry']=await ev(`(()=>{const d=document.querySelector('.dashboard');
   const t=document.querySelector('.today-card');
   const c=document.getElementById('card');
   return{innerW:innerWidth,innerH:innerHeight,
     cols:getComputedStyle(d).gridTemplateColumns.split(' ').length,
     dashH:Math.round(d.getBoundingClientRect().height),
     todayH:Math.round(t.getBoundingClientRect().height),
     cardTop:c?Math.round(c.getBoundingClientRect().top+scrollY):0,
     matchCols:(()=>{const g=document.createElement('div');g.className='match-grid';g.style.visibility='hidden';document.body.appendChild(g);const n=getComputedStyle(g).gridTemplateColumns.split(' ').length;g.remove();return n})(),
     statsCols:(()=>{const e=document.querySelector('.stats-metrics');return e?getComputedStyle(e).gridTemplateColumns.split(' ').length:0})(),
     sheetW:(()=>{const e=document.createElement('div');e.className='sheet-card';e.style.visibility='hidden';document.body.appendChild(e);const w=Math.round(e.getBoundingClientRect().width);e.remove();return w})(),
     modeCols:(()=>{const e=document.createElement('div');e.className='mode-grid';e.style.visibility='hidden';document.body.appendChild(e);const n=getComputedStyle(e).gridTemplateColumns.split(' ').length;e.remove();return n})(),
     moreCols:(()=>{const e=document.createElement('div');e.className='more-group';e.style.visibility='hidden';document.body.appendChild(e);const n=getComputedStyle(e).gridTemplateColumns.split(' ').length;e.remove();return n})()}})()`);
 report['body-geometry']=await ev(`(()=>({innerW:innerWidth,innerH:innerHeight,bodyW:Math.round(document.body.getBoundingClientRect().width)}))()`);
 await shot('stats');
 // forced-colors guard: boundaries and selected state
 // must survive Windows High Contrast (borderless pills
 // and the selected chip used to compute to canvas bg,
 // 0px border; seg/progress/heatmap invisible).
 if(forced)report['forced-geometry']=await ev(`(()=>{const cs=s=>getComputedStyle(document.querySelector(s));
   const mk=cls=>{const e=document.createElement('button');e.className=cls;e.textContent='x';document.body.appendChild(e);const c=getComputedStyle(e);const o={bg:c.backgroundColor,color:c.color,bw:c.borderTopWidth,bs:c.borderTopStyle};e.remove();return o};
   const heat=l=>{const e=document.createElement('div');e.className='heat-cell '+l;document.body.appendChild(e);const bg=getComputedStyle(e).backgroundColor;e.remove();return bg};
   return{match:matchMedia('(forced-colors: active)').matches,
     pill:mk('pill ghost'),black:mk('pill black'),grade:mk('grade'),
     right:mk('mc-option right'),wrong:mk('mc-option wrong'),
     segBg:cs('.seg-indicator').backgroundColor,
     fillBg:cs('#bar-fill').backgroundColor,
     bodyBg:cs('body').backgroundColor,
     heat0:heat('l0'),heat3:heat('l3')}})()`);
 report['learned-ui-geometry']=await ev(`(()=>{const cs=s=>getComputedStyle(document.querySelector(s));const card=document.querySelector('#card');const before=getComputedStyle(card,'::before');const root=getComputedStyle(document.documentElement);return{open:root.getPropertyValue('--motion-open').trim(),close:root.getPropertyValue('--motion-close').trim(),grainOpacity:before.opacity,grainPointer:before.pointerEvents,cardShadow:cs('#card').boxShadow,forced:matchMedia('(forced-colors: active)').matches,grainDisplay:before.display}})()`);
 report['motion-geometry']=await ev(`(()=>{const r=getComputedStyle(document.documentElement);const card=document.querySelector('#mode-sheet .sheet-card');const stats=document.getElementById('stats-page');const cs=getComputedStyle(card);const ss=getComputedStyle(stats);return{open:r.getPropertyValue('--motion-open').trim(),close:r.getPropertyValue('--motion-close').trim(),sheetCurve:r.getPropertyValue('--ease-sheet').trim(),cardTrans:cs.transitionDuration,cardProp:cs.transitionProperty,statsAnim:ss.animationName,statsDur:ss.animationDuration}})()`);
 report['micro-geometry']=await ev(`(()=>{const t=document.getElementById('toast');const seg=document.querySelector('.seg-indicator');const grade=document.querySelector('.grade');return{toastDur:getComputedStyle(t).transitionDuration,segDur:getComputedStyle(seg).transitionDuration,gradeDur:getComputedStyle(grade).transitionDuration}})()`);
 // v3.10.384 keyboard/search guard: shown sheet lifts by
 // --kb (bottom aligns visual viewport), browser filter
 // re-renders do not replay row entrance, empty rises.
 report['kb-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.querySelectorAll('[id$="-sheet"],#sheet').forEach(x=>{x.hidden=true;x.classList.remove('show')});
   document.getElementById('browser').click();await sleep(700);
   const card=document.querySelector('#browser-sheet .sheet-card');
   document.documentElement.style.setProperty('--vvh','500px');
   document.documentElement.style.setProperty('--kb','344px');
   document.body.classList.add('kb-open');await sleep(500);
   const r=card.getBoundingClientRect();
   const kb={bottom:Math.round(r.bottom),top:Math.round(r.top),dur:getComputedStyle(card).transitionDuration};
   document.documentElement.style.removeProperty('--vvh');
   document.documentElement.style.removeProperty('--kb');
   document.body.classList.remove('kb-open');await sleep(600);
   const inp=document.getElementById('browser-search');
   inp.value='a';inp.dispatchEvent(new Event('input',{bubbles:true}));await sleep(220);
   const rows=[...document.querySelectorAll('#browser-list .browser-item')];
   const replay=rows.length?rows[0].getAnimations().length:-1;
   const op=rows.length?getComputedStyle(rows[0]).opacity:'0';
   inp.value='zzzz';inp.dispatchEvent(new Event('input',{bubbles:true}));await sleep(220);
   const empty=document.querySelector('#browser-list .empty-state');
   const emptyAnim=empty?empty.getAnimations().map(a=>a.animationName):[];
   inp.value='';inp.dispatchEvent(new Event('input',{bubbles:true}));await sleep(400);
   document.getElementById('browser-close').click();await sleep(500);
   return{kb,replay,op,emptyAnim,innerH:innerHeight}})()`);
 // v3.10.384 theme/stats guard: surfaces crossfade together,
 // stats sections/badge cells rise, badge bar grows, drop
 // overlay fades, shake unified.
 report['theme-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.getElementById('theme').click();await sleep(70);
   const pick=s=>{const c=getComputedStyle(document.querySelector(s));return{bg:c.backgroundColor,trans:c.transitionDuration}};
   const mid={card:pick('#card'),dash:pick('.dashboard'),body:pick('body'),cls:document.documentElement.classList.contains('theme-switching')};
   await sleep(600);
   const settled={cls:document.documentElement.classList.contains('theme-switching'),cardBg:pick('#card').bg};
   document.getElementById('theme').click();await sleep(600);
   const btn=[...document.querySelectorAll('button')].find(x=>/stats/i.test(x.id));
   (document.getElementById('stats-open')||btn)?.click();await sleep(150);
   const anim=s=>{const e=document.querySelector(s);return e?getComputedStyle(e).animationName+' '+getComputedStyle(e).animationDuration+' '+getComputedStyle(e).animationDelay:null};
   const stats={hero:anim('.stats-hero'),panel:anim('.stats-panel'),badge:anim('.badge-cell'),badgeBar:anim('.badge-bar i'),week:anim('.week-bar')};
   await sleep(800);
   document.getElementById('stats-close')?.click();await sleep(600);
   const drop=document.getElementById('drop-overlay');drop.hidden=false;await sleep(60);
   const dropAnim=getComputedStyle(drop).animationName+'/'+getComputedStyle(drop.querySelector('.drop-card')).animationName;
   drop.hidden=true;
   const typed=document.getElementById('typed-input');typed.classList.add('shake');await sleep(30);
   const shake=getComputedStyle(typed).animationDuration;typed.classList.remove('shake');
   return{mid,settled,stats,dropAnim,shake}})()`);
 // v3.10.384 gesture guard: swipe follows without the
 // dead-zone jump, sheet drag anchors at intent (no ~7px
 // jump), chrome is long-press non-selectable.
 report['gesture-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const reveal=document.getElementById('reveal');
   if(reveal&&!reveal.hidden)reveal.click();await sleep(450);
   const card=document.getElementById('card');const r=card.getBoundingClientRect();
   const cx=r.left+r.width/2,cy=r.top+60;
   const pe=(el,type,x,y,id)=>el.dispatchEvent(new PointerEvent(type,{pointerId:id,pointerType:'touch',isPrimary:true,clientX:x,clientY:y,bubbles:true,cancelable:true,button:0}));
   pe(card,'pointerdown',cx,cy,21);
   const swipe=[];
   for(const dx of [8,9,20]){pe(card,'pointermove',cx+dx,cy,21);await sleep(20);
     swipe.push(parseFloat(card.style.getPropertyValue('--swipe-x'))||0);}
   pe(card,'pointerup',cx+20,cy,21);await sleep(550);
   document.getElementById('modes-open').click();await sleep(750);
   const sheet=document.getElementById('mode-sheet');
   const scard=sheet.querySelector('.sheet-card');
   const grab=sheet.querySelector('.sheet-grabber');
   const gr=grab.getBoundingClientRect();
   const gx=gr.left+gr.width/2,gy=gr.top+gr.height/2;
   pe(grab,'pointerdown',gx,gy,22);
   const drag=[];
   for(const dy of [8,20,44]){pe(grab,'pointermove',gx,gy+dy,22);await sleep(20);
     drag.push(parseFloat(scard.style.transform.split('calc(')[1])||0);}
   pe(grab,'pointerup',gx,gy+44,22);await sleep(900);
   const settled=scard.style.transform;
   document.getElementById('mode-close').click();await sleep(600);
   const sel=q=>{const e=document.querySelector(q);return e?getComputedStyle(e).userSelect:null};
   return{swipe,drag,settled,gradeSel:sel('.grade'),
     headerSel:sel('header'),inputSel:sel('#search')}})()`);
 // v3.10.384 scroll/edge guard: sheet grabber+head stick
 // while content scrolls under, stats back sticks, and a
 // left-edge drag follows then pops the page.
 report['scroll-geometry']=await ev(`(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   document.getElementById('more-open')?.click();await sleep(750);
   const sheet=document.getElementById('more-sheet');
   const card=sheet.querySelector('.sheet-card');
   const grab=sheet.querySelector('.sheet-grabber');
   const head=card.querySelector('.deck-sheet-head');
   card.scrollTop=600;await sleep(350);
   const ct=card.getBoundingClientRect().top;
   const sheetStick={grab:Math.round(grab.getBoundingClientRect().top-ct),
     head:Math.round(head.getBoundingClientRect().top-ct),
     scrolled:card.classList.contains('head-scrolled'),
     scrollTop:card.scrollTop};
   card.scrollTop=0;await sleep(200);
   document.getElementById('more-close')?.click();await sleep(600);
   document.getElementById('stats-open').click();await sleep(800);
   const sp=document.getElementById('stats-page');
   const back=document.getElementById('stats-back');
   sp.scrollTop=500;await sleep(350);
   const statsStick={backTop:Math.round(back.getBoundingClientRect().top),
     scrolled:sp.classList.contains('head-scrolled')};
   sp.scrollTop=0;await sleep(200);
   const pr=sp.getBoundingClientRect();
   const ex=pr.left+8,ey=innerHeight/2;
   const pe=(type,x,y)=>sp.dispatchEvent(new PointerEvent(type,{pointerId:23,pointerType:'touch',isPrimary:true,clientX:x,clientY:y,bubbles:true,cancelable:true,button:0}));
   pe('pointerdown',ex,ey);
   pe('pointermove',ex+30,ey);await sleep(30);
   pe('pointermove',ex+90,ey);await sleep(30);
   const midX=parseFloat(sp.style.transform.split('(')[1])||0;
   pe('pointermove',ex+220,ey);await sleep(30);
   pe('pointerup',ex+220,ey);await sleep(800);
   return{sheetStick,statsStick,midX,edgeClosed:sp.hidden}})()`);
 report['advance-geometry']=await ev(`(()=>{const r=getComputedStyle(document.documentElement);const o=document.querySelector('.mc-option');return{enter:r.getPropertyValue('--advance-in').trim(),exit:r.getPropertyValue('--advance-out').trim(),spring:r.getPropertyValue('--spring-ios').trim()}})()`);
 // stats page if openable
 const statsBtn=await ev(`(()=>{const b=[...document.querySelectorAll('button')].find(x=>/stats|統計/i.test(x.id+' '+x.textContent));return b?b.id||b.textContent.trim():null})()`);
 report['stats-btn']=statsBtn;
 chrome.kill();
 return report;
}
let failures=0;
for(const [w,h,d,f] of [[390,844,false],[360,740,true],[412,915,true],[360,640,true],[844,390,false],[768,1024,false],[280,653,false],[390,844,false,true]]){
  console.log(`\n=== ${w}x${h}${d?' dark':''}${f?' forced-colors':''} ===`);
  const r=await run(w,h,d,f);
  for(const [k,v] of Object.entries(r)){
    console.log(k,JSON.stringify(v));
    if(Array.isArray(v))failures+=v.filter(x=>!String(x).includes('sheet-grabber')).length;
    if(k==='closing-hit'&&!String(v).startsWith('mode-sheet')){console.log('SHEET CLOSING FALLTHROUGH',v);failures++}
    if(k==='fsrs-schedule'&&(v.err||JSON.stringify(v.seq)!=='[4,15,49,146,393]'||Math.abs(v.diff-5.1618)>0.001)){console.log('FSRS SCHEDULE DRIFT',v);failures++}
    if(k==='suspended-counts'&&(v.err||v.all!==2||v.due!==2||v.fc!==0)){console.log('SUSPENDED LEAK',v);failures++}
    if(k==='match-cross'&&(v.err||v.pairs!==2||v.unique!==v.tiles)){console.log('MATCH CROSS AMBIGUITY',v);failures++}
    if(k==='deck-escape'&&(v.err||v.n!==1||v.a!=='ans\n\nblank\n---')){console.log('DECK ESCAPE LOST',v);failures++}
    if(k==='half-up'&&(v.err||v.a!==3||v.b!==475)){console.log('HALF-UP LOST',v);failures++}
    if(k==='mc-buildable'&&(v.err||v.same!==0||v.diff!==2||v.big!==4000||v.ms>1000)){console.log('MC BUILDABLE QUADRATIC',v);failures++}
    if(k==='plan-projection'&&(v.err||v.finish!=='2027-01-09'||v.slack!==1||v.status!=='on_track')){console.log('PLAN PROJECTION DRIFT',v);failures++}
    if(k==='score-rounding'&&(v.err||v.score!==13)){console.log('SCORE ROUNDING DRIFT',v);failures++}
    if(k==='day-parser'&&(v.err||v.basic||v.dt||v.week!=='2027-01-08'||!v.junk||v.w53!==null)){console.log('DAY PARSER DRIFT',v);failures++}
    if(k==='bool-healing'&&(v.err||v.scope!==1||v.fav||!v.yes||v.ease!==2.5)){console.log('BOOL HEALING DRIFT',v);failures++}
    if(k==='cached-key'&&(v.err||v.n!==0||v.ms>200||v.before!==1||v.after!==0)){console.log('CACHED KEY LOST',v);failures++}
    if(k==='scheduling-day'&&(v.err||v.reps!==2||v.interval!==6||Math.abs(v.stability-49.6475)>0.001||v.target!=='2027-01-10')){console.log('SCHEDULING DAY DRIFT',v);failures++}
    if(k==='edit-distance'&&(v.err||v.long!==8||v.swap!==8||v.trans!==1||v.limited!==2)){console.log('EDIT DISTANCE DRIFT',v);failures++}
    if(k==='count-cap'&&(v.err||v.right!==1000000000||v.wrong!==0||v.daily!==1000000000)){console.log('COUNT CAP LOST',v);failures++}
    if(k==='retention-scale'&&(v.err||v.ret!==0.9||v.scale!==1||v.retArr!==0.9||v.scaleArr!==1||v.ret90!==0.9||v.ret85!==0.85)){console.log('RETENTION SCALE DRIFT',v);failures++}
    if(k==='reminder-goal'&&(v.err||v.zero||v.nul||!v.missing||v.goal!==1)){console.log('REMINDER GOAL DRIFT',v);failures++}
    if(k==='import-hash'&&(v.err||v.comment!==2||v.hash!=='#hashtag question'||v.mid!=='apple #fruit red'||v.warn!==0)){console.log('IMPORT HASH DRIFT',v);failures++}
    if(k==='fsrs-optimize'&&(v.err||v.scale!==0.5||v.samples!==0)){console.log('FSRS OPTIMIZE DRIFT',v);failures++}
    if(k==='search-fold'&&(v.err||v.fw!==1||v.dec!==1||v.ss!==1||v.circled!==0)){console.log('SEARCH FOLD LOST',v);failures++}
    if(k==='modes-geometry'&&v.modesH<v.modesScrollH-2){console.log('MODES ROW COMPRESSED',v);failures++}
    if(k==='deck-geometry'&&w>=320&&v.nameW<120){console.log('DECK NAME SQUEEZED',v);failures++}
    if(k==='deck-row-geometry'&&v.innerW<=360&&(v.nameW<120||v.starW<44)){console.log('DECK ROW SQUEEZED',v);failures++}
    if(k==='icon-row-geometry'&&(v.count<5||v.minLeft<-2||v.maxRight>v.innerW+2||v.minBtnW<44)){console.log('ICON ROW OFFSCREEN',v);failures++}
    if(k==='week-geometry'&&(v.cols<7||v.maxRight>v.innerW+2)){console.log('WEEK CHART OFFSCREEN',v);failures++}
    if(k==='plan-switch-geometry'&&(v.textLeft<v.trackRight-2||!['flex-start','flow-start','start'].includes(v.justify)||v.wrap==='nowrap')){console.log('PLAN SWITCH LABEL OVERLAP',v);failures++}
    if(k==='fsrs-geometry'&&(v.textLeft<v.btnLeft-2||v.textRight>v.btnRight+2||v.wrap==='nowrap')){console.log('FSRS OPTIMIZE LABEL OVERFLOW',v);failures++}
    if(k==='deck-list-geometry'&&v.mainW<140){console.log('DECK LIST COLUMN SQUEEZED',v);failures++}
    if(k==='palette-label-geometry'&&v.labelW<140){console.log('PALETTE LABEL SQUEEZED',v);failures++}
    if(k==='forecast-geometry'&&(v.visible<7||v.overlap>0)){console.log('FORECAST LABELS OVERLAP',v);failures++}
    if(k==='home-deck-geometry'&&(v.wrap==='nowrap'||String(v.clamp)!=='2')){console.log('HOME DECK NAME ELLIPSIS',v);failures++}
    if(k==='modes-open-geometry'&&(v.labelH>40||v.btnRight>v.innerW+2)){console.log('MODES OPEN LABEL WRAPPED',v);failures++}
    if(k==='stats-hero-geometry'&&v.dateW<130){console.log('STATS HERO COLUMN SQUEEZED',v);failures++}
    if(k==='badges-geometry'&&v.cellW<80){console.log('BADGE CELL SQUEEZED',v);failures++}
    if(k==='heatmap-geometry'&&(v.scrollW>v.clientW+2||v.countH>30||v.countWrap!=='nowrap')){console.log('HEATMAP OVERFLOW',v);failures++}
    if(k==='browser-actions-geometry'&&v.minW<100){console.log('BROWSER ACTIONS SQUEEZED',v);failures++}
    if(k==='chip-geometry'&&v.innerW<=430&&(v.maxH>46||v.rows>4)){console.log('FILTER CHIPS TALL',v);failures++}
    if(k==='cover-actions-geometry'&&v.minW<100){console.log('COVER ACTIONS SQUEEZED',v);failures++}
    if(k==='folder-actions-geometry'&&(!v.sameRow||!v.primaryAbove||v.primaryW<v.rowW-2||v.editW<100||v.deleteW<100)){console.log('FOLDER ACTIONS WRAP',v);failures++}
    if(k==='match-tile-geometry'&&v.innerW<=430&&(v.cols!==2||v.textW<90)){console.log('MATCH TILE SQUEEZED',v);failures++}
    if(k==='mode-tile-geometry'&&v.innerW<=360&&v.tileW<200){console.log('MODE TILE SQUEEZED',v);failures++}
    if(k==='grade-geometry'&&(v.count<4||v.overflow>2)){console.log('GRADE LABEL OVERFLOW',v);failures++}
    if(k==='sheet-head-geometry'&&(v.titleH>40||v.titleScrollW>v.titleW+2||v.gap<-2||v.exitH<44)){console.log('SHEET HEAD WRAPPED',v);failures++}
    if(k==='toast-geometry'&&(v.w<Math.min(v.innerW*0.6,340)||v.left<-2||v.right>v.innerW+2)){console.log('TOAST SQUEEZED',v);failures++}
    if(k==='plan-card-geometry'&&v.innerW<=360&&v.mainW<150){console.log('PLAN CARD TEXT SQUEEZED',v);failures++}
    if(k==='banner-geometry'&&v.innerW<=360&&v.textW<155){console.log('BANNER TEXT SQUEEZED',v);failures++}
    if(k==='split-placeholder-geometry'&&(!v.namePh||!v.textPh)){console.log('SPLIT PLACEHOLDER MISSING',v);failures++}
    if(k==='textarea-geometry'&&(Math.abs(v.q.h-(3*v.q.line+v.q.pad+2))>3||Math.abs(v.hint.h-(2*v.hint.line+v.hint.pad+2))>3)){console.log('TEXTAREA HALF LINE',v);failures++}
    if(k==='landscape-geometry'&&v.innerW>v.innerH&&v.innerH<=500&&(v.cols!==4||v.dashH>130||v.todayH>120||v.matchCols!==4||v.statsCols!==4||v.sheetW<700||v.modeCols!==4||v.moreCols!==2)){console.log('LANDSCAPE HOME TALL',v);failures++}
    if(k==='body-geometry'&&v.innerW>600&&v.innerH>500&&v.bodyW>560){console.log('BODY CAP DEFEATED',v);failures++}
    if(k==='palette-hint-geometry'&&(v.count<1||v.maxH>30||v.wrap!=='nowrap')){console.log('PALETTE HINT WRAPPED',v);failures++}
    if(k==='learned-ui-geometry'&&(!v.open||!v.close||parseFloat(v.open)<=parseFloat(v.close)||v.grainPointer!=='none'||(!v.forced&&(parseFloat(v.grainOpacity)<=0||parseFloat(v.grainOpacity)>0.08||!v.cardShadow.includes('inset')))||(v.forced&&v.grainDisplay!=='none'))){console.log('LEARNED UI PRINCIPLES LOST',v);failures++}
    if(k==='motion-geometry'&&(v.open!=='460ms'||v.close!=='280ms'||!v.sheetCurve.includes('cubic-bezier')||v.cardTrans!=='0.46s'||v.cardProp!=='transform'||v.statsAnim!=='page-rise'||v.statsDur!=='0.46s')){console.log('SHEET/PAGE RHYTHM LOST',v);failures++}
    if(k==='micro-geometry'&&(v.toastDur!=='0.24s, 0.2s'||v.segDur!=='0.38s, 0.2s'||!v.gradeDur.startsWith('0.34s'))){console.log('MICRO RHYTHM LOST',v);failures++}
    if(k==='kb-geometry'&&(Math.abs(v.kb.bottom-(v.innerH-344))>3||!v.kb.dur.startsWith('0.32s')||v.replay!==0||v.op!=='1'||!v.emptyAnim.includes('list-rise'))){console.log('KB/SEARCH RHYTHM LOST',v);failures++}
    if(k==='theme-geometry'&&(!v.mid.cls||v.settled.cls||!v.mid.card.trans.includes('0.32s')||!String(v.stats.hero).startsWith('list-rise')||!String(v.stats.badge).startsWith('list-rise')||!String(v.stats.badgeBar).startsWith('badge-grow')||v.dropAnim!=='drop-fade/list-rise'||v.shake!=='0.32s')){console.log('THEME/STATS RHYTHM LOST',v);failures++}
    if(k==='gesture-geometry'&&(v.swipe[0]!==0||v.swipe[1]!==1||v.swipe[2]!==12||v.drag[0]>2||v.drag[1]<8||v.drag[1]>16||v.drag[2]<30||v.drag[2]>40||v.settled!==''||v.gradeSel!=='none'||v.headerSel!=='none'||v.inputSel==='none')){console.log('GESTURE FOLLOW LOST',v);failures++}
    if(k==='scroll-geometry'&&(v.sheetStick.scrollTop<100||v.sheetStick.grab<10||v.sheetStick.grab>40||v.sheetStick.head<30||v.sheetStick.head>70||!v.sheetStick.scrolled||v.statsStick.backTop<0||v.statsStick.backTop>60||!v.statsStick.scrolled||v.midX<30||v.midX>70||!v.edgeClosed)){console.log('SCROLL/EDGE LOST',v);failures++}
    if(k==='advance-geometry'&&(v.enter!=='420ms'||v.exit!=='200ms'||!v.spring.includes('cubic-bezier'))){console.log('ADVANCE RHYTHM LOST',v);failures++}
    if(k==='forced-geometry'&&(!v.match||v.pill.bw==='0px'||v.grade.bw==='0px'||v.black.bg===v.pill.bg||v.segBg===v.bodyBg||v.fillBg===v.bodyBg||v.heat0===v.heat3||v.right.bs===v.wrong.bs)){console.log('FORCED COLORS STATE LOST',v);failures++}
    if(k==='seg-geometry'){for(const [step,g] of Object.entries(v)){
      if(g.err||g.fallback||g.dx>2||g.dy>2||g.dw>2||g.dh>2){
        console.log('SEG INDICATOR MISALIGNED',step,g);failures++}}}
  }
}
server.close();
console.log(failures?`UI AUDIT FAILED: ${failures} issue(s)`:"UI AUDIT OK");
process.exit(failures?1:0);
