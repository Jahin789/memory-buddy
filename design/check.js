// Measures the mock-ups in index.html. Run: node design/check.js [folder for screenshots]   (needs playwright)
const {chromium}=require('playwright'),path=require('path'),out=process.argv[2];
(async()=>{const b=await chromium.launch(),url='file://'+path.join(__dirname,'index.html');let bad=0;
const measure=(p,z)=>p.evaluate(z=>{const r={person:{font:99,target:999,line:9},care:{font:99,target:999,line:9},clipped:[],tall:0};
 document.querySelectorAll('figure .phone').forEach(f=>{const k=f.classList.contains('person')?'person':'care',m=r[k];
  if(f.scrollWidth>f.clientWidth+1)r.clipped.push(f.id);r.tall=Math.max(r.tall,f.offsetHeight);
  f.querySelectorAll('*').forEach(e=>{const s=getComputedStyle(e);if([...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())){m.font=Math.min(m.font,parseFloat(s.fontSize));
    if(['p','kind','text'].some(c=>e.classList.contains(c)))m.line=Math.min(m.line,parseFloat(s.lineHeight)/parseFloat(s.fontSize));
    if(e.scrollWidth>e.clientWidth+1&&s.display!='inline')r.clipped.push(f.id+':'+e.textContent.slice(0,20))}
   if(/BUTTON|INPUT/.test(e.tagName)){const q=e.getBoundingClientRect();m.target=Math.min(m.target,Math.round(q.height),Math.round(q.width))}})});
 r.page=document.documentElement.scrollWidth-innerWidth;return r},z);
const p=await b.newPage({viewport:{width:1280,height:900}});await p.goto(url);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
let r=await measure(p);console.log('normal',JSON.stringify(r),'fonts',await p.evaluate(()=>[...new Set([...document.fonts].filter(f=>f.status=='loaded').map(f=>f.family))].join()));
if(r.person.font<22||r.person.target<48||r.person.line<1.599||r.care.font<14||r.care.target<44||r.clipped.length||r.page>0)bad=1;
if(out){await p.screenshot({path:out+'/top.png'});for(const [n,i] of [['person',1],['slate',2]]){await p.locator('.shots').nth(i-1).screenshot({path:`${out}/${n}.png`})}
 await p.addStyleTag({content:'html{filter:grayscale(1)}'});await p.locator('.shots').first().screenshot({path:out+'/gray.png'})}
const z=await b.newPage({viewport:{width:390,height:844}});await z.goto(url);await z.addStyleTag({content:'html{font-size:200%}'});await z.evaluate(()=>document.fonts.ready);await z.waitForTimeout(300);
r=await measure(z);console.log('200% text, 390px phone',JSON.stringify(r));if(r.clipped.length)bad=1;
const m=await b.newPage({viewport:{width:360,height:780},colorScheme:'dark'});await m.goto(url);await m.waitForTimeout(300);r=await measure(m);console.log('360px dark',JSON.stringify(r));if(r.clipped.length||r.page>0)bad=1;if(out){await m.screenshot({path:out+'/dark.png'});await m.locator('.rings').scrollIntoViewIfNeeded();await m.locator('#p9').screenshot({path:out+'/dark9.png'})}
const q=await b.newPage({reducedMotion:'reduce'});await q.goto(url);const a=await q.locator('.breath').first().evaluate(e=>getComputedStyle(e).animationName);console.log('reduced motion animation:',a);if(a!='none')bad=1;
await b.close();console.log(bad?'NEEDS WORK':'ALL PASS');process.exit(bad)})()
