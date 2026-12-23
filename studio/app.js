"use strict";
const $=id=>document.getElementById(id), navy="#0D1526", slate="#16223B", copper="#C87A3B", brightCopper="#E0914C", green="#16A34A", red="#DC2626", white="#F4F1EA", grey="#94A3B8";
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const short=(s,n)=>Array.from(s).length>n?Array.from(s).slice(0,n-1).join("")+"…":s;
let run="",mode="",tall=false,busy=false,result=null,reveal=0,elapsed=0,since=0,info,notice;
const ms=()=>elapsed+(since?performance.now()-since:0);
function time(t){
 const n=Math.floor(t/10),pad=x=>String(x).padStart(2,"0");
 return pad(Math.floor(n/6000))+":"+pad(Math.floor(n/100)%60)+"."+pad(n%100);
}
function msg(s){clearTimeout(notice);$("toast").textContent=s;notice=setTimeout(()=>$("toast").textContent="",3500)}
async function api(action,other={}){
 const res=await fetch("/api",{method:"POST",headers:{"X-Studio":"__TOKEN__","Content-Type":"application/json"},body:JSON.stringify({action,run,mode,...other})});
 const data=await res.json();if(!res.ok)throw Error(data.error||"Studio unavailable");return data;
}
window.addEventListener("unhandledrejection",e=>msg(e.reason.message));
const rect=(x,y,w,h,c,r=0,stroke="")=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+c+'"'+(stroke?' stroke="'+stroke+'" stroke-width="1.5"':'')+'/>';
const text=(x,y,s,size,c=white,weight=700,anchor="start",space=0,font="Segoe UI,Arial")=>'<text x="'+x+'" y="'+y+'" fill="'+c+'" font-size="'+size+'" font-family="'+font+'" font-weight="'+weight+'" text-anchor="'+anchor+'" letter-spacing="'+space+'">'+esc(s)+'</text>';
const circle=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
function draw(){
 if(!info)return;
 const w=tall?540:1280,h=tall?960:720,p=tall?28:52,cx=tall?270:302,cy=tall?306:360,r=tall?154:208;
 const items=info.challenges[mode].labels,n=items.length,shown=result?result.checks.slice(0,reveal):[],passed=shown.filter(v=>v.passed).length;
 const done=shown.length===n,accent=done?(passed===n?green:red):brightCopper;
 const status=done?"FINAL":busy?"CHECKING":since?"LIVE":elapsed?"STOPPED":"READY";
 let s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Keep or Kill benchmark">'+
 '<defs><radialGradient id="glow"><stop stop-color="#16223B"/><stop offset="1" stop-color="#0D1526"/></radialGradient><pattern id="mesh" width="28" height="28" patternUnits="userSpaceOnUse">'+circle(1,1,1,"#1E2E4D")+'</pattern></defs>'+
 rect(0,0,w,h,navy)+circle(cx,cy,r*1.45,"url(#glow)")+rect(0,0,w,h,"url(#mesh)");
 if(tall)s+='<g transform="translate(11 36) scale(.88)">';
 const top=tall?53:73;
 s+='<g transform="translate('+p+' '+top+') skewX(-12)">'+rect(4,-28,8,29,copper)+rect(17,-28,8,29,brightCopper)+rect(30,-28,8,29,copper)+text(51,0,"KEEP",32,white,1000,"start",-1,"Arial")+text(150,0,"OR",20,grey,900)+text(190,0,"KILL",32,white,1000,"start",-1,"Arial")+'</g>';
 s+=rect(w-p-143,top-32,143,39,slate,19,copper)+circle(w-p-122,top-13,5,since?red:accent)+text(w-p-63,top-6,status,16,white,700,"middle",1.3);
 s+=rect(p,top+25,w-2*p,2,copper);
 const model=$("model").value.trim()||"Model pending";
 const titleSize=Math.min(27,(tall?475:545)/Math.min(27,Array.from(model).length));
 if(tall)s+=text(270,115,short(model,25),titleSize,white,750,"middle");
 else s+=text(w/2,top-5,short(model,27),titleSize,white,700,"middle");
 s+='<g id="dial">';
 for(let i=0;i<=100;i++){
  const major=i%10===0;
  s+='<g transform="rotate('+(-135+i*2.7)+' '+cx+' '+cy+')">'+rect(cx-(major?3:1.7),cy-r,major?6:3.4,major?26:14,i<=Math.floor(100*(ms()%60000)/60000)?accent:"#243454",2)+'</g>';
 }
 s+='</g>';
 const size=(tall?58:80)*Math.min(1,8/time(ms()).length);
 s+=text(cx,cy-(tall?47:65),"ELAPSED TIME",tall?14:17,grey,700,"middle",3);
 s+='<g id="clock">'+text(cx,cy+18,time(ms()),size,white,700,"middle",-3,"Consolas,monospace")+'</g>';
 s+=text(cx,cy+(tall?60:78),info.challenges[mode].title.toUpperCase(),tall?19:23,accent,800,"middle",2);
 s+=text(cx,cy+r-9,run?run.toUpperCase():"NEW SESSION",tall?15:18,grey,600,"middle",2,"Consolas,monospace");
 const x=tall?p:596,width=w-p-x,y=tall?488:164,step=Math.floor((tall?315:406)/Math.max(3,n));
 s+=text(x,y,"CHECKS",tall?16:19,grey,700,"start",3)+text(w-p,y,(shown.length?passed:"–")+" / "+n,tall?22:26,accent,800,"end");
 items.forEach((item,i)=>{
  const yy=y+15+step*i,rh=step-6,mid=yy+rh/2,ok=shown[i]?.passed,color=ok===undefined?brightCopper:ok?green:red;
  s+=rect(x,yy,width,rh,slate,9);
  s+=rect(x,yy+6,4,rh-12,ok===undefined?copper:color,2);
  s+=text(x+18,mid+6,"0"+(i+1),tall?16:18,color,700,"start",0,"Consolas,monospace");
  s+=text(x+58,mid+7,item,tall?20:24,white,600);
  if(ok===undefined){
   s+=text(w-p-19,mid+6,"—",tall?16:19,grey,800,"end",1);
  }else{
   const pw=tall?68:82,ph=tall?24:30,px=w-p-14-pw,py=mid-ph/2;
   s+=rect(px,py,pw,ph,color,6)+text(px+pw/2,mid+(tall?5:6),ok?"PASS":"FAIL",tall?14:16,white,800,"middle",1);
  }
 });
 if(n===1){
  s+=text(x,y+step+70,info.challenges[mode].tier.toUpperCase(),tall?18:22,brightCopper,700);
  s+=text(x,y+step+118,"One check for a KEEP",tall?22:28,white,700);
 }
 const bottom=tall?851:607,bar=(w-2*p-7*(n-1))/n;
 for(let i=0;i<n;i++)s+=rect(p+i*(bar+7),bottom,bar,7,shown[i]?(shown[i].passed?green:red):"#243454",3);
 s+=text(p,bottom+(tall?50:65),done?passed+" OF "+n+" PASSED":busy?"VERIFYING":since?"ON THE CLOCK":elapsed?"TIME LOCKED":"AWAITING RUN",tall?17:22,grey,700,"start",1.4);
 const bw=tall?154:210,bh=tall?50:66,bx=w-p-bw,by=bottom+(tall?16:20);
 s+=rect(bx,by,bw,bh,done?accent:slate,tall?10:12,done?"":copper);
 s+=text(bx+bw/2,by+(tall?36:49),done?(passed===n?"KEEP":"KILL"):"— —",tall?32:44,done?white:grey,1000,"middle",-1,"Arial");
 $("monitor").innerHTML=s+(tall?"</g>":"")+"</svg>";
}
function sync(){
 $("mode").value=mode;
 $("zero").disabled=!run||busy||(!since&&!elapsed);
 const active=!!since;
 for(const id of ["history","create","mode","model"])$(id).disabled=busy||active;
 for(const id of ["path","open","review","verify","start"])$(id).disabled=!run||busy;
 $("copy").disabled=!info;
 $("start").textContent=active?"■   Stop":elapsed?"▶   Resume":"▶   Start";
 $("verify").textContent=busy?"Checking…":"✓   Verify";
 $("save").disabled=!result?.ticket||busy;
 $("workspace").textContent=run||"Workspace";
 $("review").textContent=result?"Details & diff":"View diff";
 $("hint").textContent=!run?"Create a run, then give the agent only its new folder.":active?"Stop at the first submission. Review edits before verifying.":result?"Verification complete. Export a PNG or inspect the checks.":"Inspect changes before verifying. Speedrun and Ripple execute local Python.";
 $("wide").classList.toggle("selected",!tall);$("tall").classList.toggle("selected",tall);
 document.body.classList.toggle("portrait",tall);draw();
}
function reset(id=""){run=id;elapsed=since=reveal=0;result=null;sync()}
function timer(){
 if(!run||busy)return;
 if(since){elapsed=ms();since=0}else{since=performance.now();result=null}
 sync();
}
let lastTick=0;
function tick(now){
 if(since && now-lastTick>=30){
  const t=ms(),stamp=time(t),clock=$("clock").firstElementChild;
  clock.textContent=stamp;
  if(stamp.length>8)clock.setAttribute("font-size",(tall?58:80)*8/stamp.length);
  const dial=$("dial"),last=Math.floor(100*(t%60000)/60000);
  if(dial.dataset.last!==String(last)){
   for(let i=0;i<dial.children.length;i++){
    const bar=dial.children[i].firstElementChild,color=i<=last?brightCopper:"#243454";
    if(bar.getAttribute("fill")!==color)bar.setAttribute("fill",color);
   }
   dial.dataset.last=last;
  }
  lastTick=now;
 }
 requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
let audio=null,sound=false;
$("sound").onclick=async()=>{
 if(!sound){
  audio??=new AudioContext();
  await audio.resume();
 }
 sound=!sound;
 $("sound").setAttribute("aria-pressed",String(sound));
 $("sound").textContent=sound?"Sound on":"Sound off";
 tone(600);
};
function tone(hz,delay=0,length=.095){
 if(!sound)return;
 const osc=audio.createOscillator(),gain=audio.createGain(),at=audio.currentTime+delay;
 osc.frequency.value=hz;gain.gain.setValueAtTime(0,at);
 gain.gain.linearRampToValueAtTime(.06,at+.008);
 gain.gain.exponentialRampToValueAtTime(.0001,at+length);
 osc.connect(gain).connect(audio.destination);osc.start(at);osc.stop(at+length);
}
$("zero").onclick=()=>{
 if(confirm("Reset the stopwatch and clear any unsaved result? Your workspace and saved scores stay intact."))reset(run)
};
const dialog=document.querySelector("dialog"),content=$("content");
function modal(title){$("title").textContent=title;content.replaceChildren();dialog.showModal()}
function add(tag,s,cls=""){let e=document.createElement(tag);e.textContent=s;e.className=cls;content.append(e);return e}
$("close").onclick=()=>dialog.close();
$("create").onclick=async()=>{
 busy=true;sync();try{reset(await api("new"))}finally{busy=false;sync()}
};
$("history").onclick=async()=>{
 info=await api("init");modal("Open a workspace · timer resets");
 if(!info.runs.length)add("p","Create your first run to see it here.");
 for(const id of info.runs)add("button",id).onclick=()=>{mode=$("mode").value=id.split("-")[0];reset(id);dialog.close()};
};
$("mode").onchange=e=>{mode=e.target.value;reset()};
$("model").oninput=draw;
$("wide").onclick=()=>{tall=false;sync()};
$("tall").onclick=()=>{tall=true;sync()};
$("open").onclick=()=>api("open");
async function copy(value){try{await navigator.clipboard.writeText(value);msg("Copied")}catch{modal("Select and copy");add("pre",value)}}
$("copy").onclick=()=>copy(info.challenges[mode].prompt);
$("path").onclick=async()=>copy(await api("path"));
$("start").onclick=timer;
$("verify").onclick=async()=>{
 if(!run||busy)return;
 if(since)timer();
 busy=true;result=null;reveal=0;sync();
 try{
  result=await api("verify");
  for(const row of result.checks){await new Promise(r=>setTimeout(r,260));reveal++;draw();tone(row.passed?660:220)}
  const keep=result.verdict==="KEEP";
  tone(keep?784:196,.13);tone(keep?1046:131,.27,.25);
 }finally{busy=false;sync()}
};
$("review").onclick=async()=>{
 const files=await api("diff");modal(run+" · Review");
 if(result)for(const row of result.checks)add("p",(row.passed?"PASS  ":"FAIL  ")+row.detail,row.passed?"good":"bad");
 for(const [name,diff] of Object.entries(files)){
  add("h4",name+(diff?"":"  ·  Unchanged"));
  if(diff){const pre=add("pre","");for(const line of diff.split("\n")){
   let span=document.createElement("span");span.className=line.startsWith("+")?"good":line.startsWith("-")?"bad":"";span.textContent=line+"\n";pre.append(span)
  }}
 }
};
const profile={tool:"",plan:""};
$("save").onclick=()=>{
 const model=$("model").value.trim();
 if(!model){$("model").focus();return msg("Enter the model name first")}
 modal("Save result · "+run);
 const raw=Number((elapsed/1000).toFixed(2));
 add("p",model+"   /   "+result.score+" of "+result.total+"   /   Measured "+raw+" s");
 const form=add("form","","entry");
 function field(label,id,type="text",value=""){
  const wrap=document.createElement("label"),input=document.createElement("input");
  wrap.textContent=label;input.type=type;input.name=id;input.value=value;
  if(type==="number"){input.min="0";input.step=id==="fixes"?"1":"0.01";input.required=true}
  wrap.append(input);form.append(wrap);return input;
 }
 const now=new Date();
 field("Test date","day","date",new Date(now-now.getTimezoneOffset()*60000).toISOString().slice(0,10));
 field("Tool / harness","tool","text",profile.tool);
 field("Plan","plan","text",profile.plan);
 field("Follow-up prompts · 0 for first attempt","fixes","number",0);
 const seconds=field("Scored seconds","corrected","number",raw);
 const reason=field("Reason if time changed","reason");
 seconds.oninput=()=>{reason.required=seconds.valueAsNumber!==raw};
 field("Notes","notes").parentElement.className="span";
 const warning=add("p","","bad"),button=add("button","Save to leaderboard");
 form.append(warning,button);
 form.onsubmit=async e=>{
  e.preventDefault();
  const data=Object.fromEntries(new FormData(form));
  button.disabled=true;
  try{
   await api("save",{...data,model,seconds:raw,fixes:Number(data.fixes),corrected:Number(data.corrected),ticket:result.ticket});
   profile.tool=data.tool;profile.plan=data.plan;result.ticket=null;
   dialog.close();sync();$("board").click();
  }catch(err){warning.textContent=err.message}finally{button.disabled=false}
 };
};
$("board").onclick=async()=>{
 if(!info)return;
 const rows=await api("board");modal("Leaderboard");
 if(!rows.length)return add("p","No scores saved yet. Verify a run and save its score here.");
 function menu(label,options){
  const el=add("select","","filter");el.setAttribute("aria-label",label);
  for(const [value,text] of options)el.add(new Option(text,value));
  el.onchange=render;return el;
 }
 const challenge=menu("Challenge",[["","All challenges"],...Object.entries(info.challenges).map(([id,c])=>[id,c.title])]);
 const attempt=menu("Attempt",[["","All attempts"],["First","First only"],["Assisted","Assisted only"],["Legacy","Legacy"]]);
 const order=menu("Sort",[["new","Newest saved"],["fast","Fastest KEEP"]]);
 const current=menu("Revision",[["","All revisions"],["current","Current grader"]]);
 const holder=add("div","","scores"),detail=add("pre","");
 function render(){
  holder.replaceChildren();detail.textContent="";
  let list=rows.filter(r=>(!challenge.value||r.Challenge===challenge.value)&&(!attempt.value||r.Attempt===attempt.value)&&(!current.value||r.Revision===info.revision));
  if(order.value==="fast")list=list.filter(r=>r.Verdict==="KEEP").sort((a,b)=>Number(a["Time (s)"])-Number(b["Time (s)"]));
  if(!list.length){holder.textContent="No matching results.";return}
  const table=document.createElement("table");holder.append(table);
  const header=table.insertRow();
  for(const name of ["Model","Tool","Run","Attempt","First","Score","Fixes","Time","Verdict","Date"]){
   const cell=document.createElement("th");cell.textContent=name;header.append(cell)
  }
  for(const row of list){
   const tr=table.insertRow(),link=document.createElement("button");tr.insertCell().append(link);
   link.textContent=row.Model;
   link.onclick=()=>{detail.textContent=Object.entries(row).filter(([k,v])=>v&&k!=="Run key").map(([k,v])=>k+"   "+v).join("\n");detail.scrollIntoView({block:"nearest"})};
   for(const val of [row.Tool,row.Run,row.Attempt,row["First score"],row["Checks Passed"],row["Fix Prompts"],row["Time (s)"]+"s"+(Number(row["Time (s)"])!==Number(row["Measured (s)"])?"*":""),row.Verdict,row.Date]){
    const el=tr.insertCell();el.textContent=val||"—";el.className=val==="KEEP"?"good":val==="KILL"?"bad":"";
   }
  }
 }
 add("small","Select a model for notes and revision. * indicates corrected time. Compare matching challenges and revisions.");render();
};
$("png").onclick=()=>{
 const svg=$("monitor").firstElementChild;
 if(!svg)return;
 const source=svg.cloneNode(true),w=tall?1080:1920,h=tall?1920:1080;
 source.setAttribute("width",w);source.setAttribute("height",h);
 const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(source)],{type:"image/svg+xml"})),im=new Image();
 im.onload=()=>{const c=document.createElement("canvas");c.width=w;c.height=h;c.getContext("2d").drawImage(im,0,0);URL.revokeObjectURL(url);const a=document.createElement("a");a.href=c.toDataURL();a.download=(run||"keep-or-kill")+"-"+(w>h?"wide":"short")+".png";a.click()};
 im.onerror=()=>msg("Could not render PNG");im.src=url;
};
function air(){
 const active=document.body.classList.toggle("air");
 $("toast").textContent="";
 if(active)document.documentElement.requestFullscreen?.().catch(()=>{});
 else if(document.fullscreenElement)document.exitFullscreen();
}
$("full").onclick=air;
document.onfullscreenchange=()=>{if(!document.fullscreenElement)document.body.classList.remove("air")};
$("monitor").ondblclick=air;
document.onkeydown=e=>{
 if(dialog.open||e.repeat||e.altKey||e.ctrlKey||e.metaKey)return;
 if(e.key==="Escape"&&document.body.classList.contains("air"))return air();
 if(!document.body.classList.contains("air")&&["INPUT","SELECT"].includes(e.target.tagName))return;
 if(e.code==="Space"){e.preventDefault();timer()}
 if(e.code==="KeyV")$("verify").click();
 if(e.code==="KeyF")air();
};
async function initialize(){
 const setup=document.querySelector("aside"),bar=document.querySelector("header");
 setup.inert=true;bar.inert=true;
 try{
  info=await api("init");
  for(const [id,challenge] of Object.entries(info.challenges)){
   $("mode").add(new Option([challenge.title,challenge.tier,challenge.labels.length].join(" · "),id))
  }
  mode=$("mode").value;
  $("revision").textContent="GRADER "+info.revision.slice(0,10);
  setup.inert=false;bar.inert=false;sync();
 }catch(err){
  msg(err.message||"Could not connect to Studio");
 }
}
const ready=initialize();

$("library").onclick=async()=>{
 const catalog=await api("catalog"),keys=Object.keys(catalog).sort();
 function detail(key){
  const entry=catalog[key];
  content.replaceChildren();
  add("button","← Back to results").onclick=list;
  add("h3",key,"good");add("p",entry.purpose+"  Reader · "+entry.reader);
  for(const [label,paths] of [["Inputs",entry.inputs],["Used by",keys.filter(k=>catalog[k].inputs.includes(key))]]){
   add("h4",label);
   if(!paths.length)add("p",label==="Inputs"?"Original source":"No catalog dependents");
   for(const p of paths)add("button",p).onclick=()=>detail(p)
  }
  content.scrollTop=0;
 }
 let q="";
 function list(){
  content.replaceChildren();
  const box=add("input","","lookup");
  box.placeholder="Find a file, format or tool";box.value=q;box.setAttribute("aria-label",box.placeholder);
  function filter(){
   q=box.value;
   while(content.lastChild!==box)content.lastChild.remove();
   const found=keys.filter(k=>[k,catalog[k].purpose,catalog[k].reader].join(" ").toLowerCase().includes(q.trim().toLowerCase()));
   add("p",found.length+" of "+keys.length+" files · Select a file to explore dependencies.");
   for(const key of found){
    const button=add("button",key,"fixture"),desc=document.createElement("span");
    desc.textContent=catalog[key].purpose;button.append(desc);button.onclick=()=>detail(key);
   }
   content.scrollTop=0
  }
  box.oninput=filter;filter();box.focus()
 }
 modal("Pier Shop · File library");list()
};
