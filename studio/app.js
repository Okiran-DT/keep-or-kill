"use strict";
const $=id=>document.getElementById(id), navy="#0D1526", slate="#16223B", copper="#C87A3B", brightCopper="#E0914C", green="#16A34A", red="#DC2626", white="#F4F1EA", grey="#94A3B8";
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const short=(s,n)=>Array.from(s).length>n?Array.from(s).slice(0,n-1).join("")+"…":s;
let run="",mode="",tall=false,busy=false,result=null,reveal=0,elapsed=0,since=0,info,notice;
const inactiveTick="#425779";
let comparing=false,cmpFmt="yt",boardRows=[];
const SUITES={"tide-code":"Tide · Code","pier-shop":"Pier Shop · Gauntlet","tide-lab":"Tide · Lab"};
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
// Shared 1280x720 and 540x960 broadcast artboards. Keep the live clock nodes stable.
const display=(x,y,value,size,color=white,anchor="middle",width=0,tilt=0)=>
 '<g transform="translate('+x+' '+y+') skewX('+tilt+')">'+
 text(0,0,value,size,color,400,anchor,0,"Anton,Impact,sans-serif").replace("<text ",'<text data-fit="'+width+'" ')+'</g>';
const tag=(x,y,value,size=16,color=grey,anchor="middle",width=0)=>
 text(x,y,value,size,color,700,anchor,1.5,"Space,Arial,sans-serif").replace("<text ",'<text data-fit="'+width+'" ');
function stripe(x,y,w,h,c,cut=10){
 return '<path d="M'+(x+cut)+' '+y+'h'+(w-cut)+'l-'+cut+' '+h+'h-'+(w-cut)+'Z" fill="'+c+'"/>';
}
function frame(vertical,title,badge){
 const w=vertical?540:1280,h=vertical?960:720,p=vertical?36:54,y=vertical?76:66;
 let s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Keep or Kill scorecard">'+
 '<defs><linearGradient id="field" x2="1" y2=".55"><stop stop-color="#21375b"/><stop offset=".55" stop-color="#0d1526"/><stop offset="1" stop-color="#111f38"/></linearGradient>'+
 '<pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse">'+circle(2,2,1,"#425a80")+'</pattern></defs>'+
 rect(0,0,w,h,"url(#field)")+'<g opacity=".22">'+stripe(-300,0,w*.7,h,"url(#dots)",h*.42)+stripe(w*.56,0,w*.8,h,"url(#dots)",h*.42)+'</g>';
 for(const side of [0,1]){
  s+='<g transform="translate('+(side?w:0)+' '+(side?h:0)+') rotate('+(side?180:0)+')">';
  for(let i=0;i<4;i++)s+=stripe(-120+i*26,0,120,225,i===0?brightCopper:i===1?copper:"#31476a",105);
  s+='</g>';
 }
 // Leave the Shorts action rail and bottom overlays clear. Only the backdrop bleeds.
 if(vertical)s+='<g id="shorts-content" transform="translate(48.6 32) scale(.82)">';
 s+=display(p,y,"KEEP",32,white,"start",0,-9)+display(p+69,y-4,"OR",18,brightCopper,"start",0,-9)+display(p+97,y,"KILL",32,white,"start",0,-9);
 s+=tag(w-p,y-4,badge,vertical?14:17,brightCopper,"end",vertical?260:310);
 if(!vertical)s+=tag(w/2,y-5,title.toUpperCase(),19,white,"middle",540);
 s+=rect(p,y+17,w-p*2,1,"#445675")+rect(p,y+16,145,3,brightCopper);
 if(vertical)s+=tag(w/2,120,title.toUpperCase(),16,white,"middle",445);
 return s;
}
function paint(s,vertical){
 $("monitor").innerHTML=s+(vertical?"</g>":"")+"</svg>";
 for(const node of $("monitor").querySelectorAll("text[data-fit]")){
  const width=Number(node.dataset.fit);
  if(!width)continue;
  const measured=node.getComputedTextLength();
  if(measured>width)node.setAttribute("font-size",Number(node.getAttribute("font-size"))*width/measured);
 }
}
function segments(x,y,w,h,colors){
 const gap=5,bar=(w-gap*(colors.length-1))/colors.length;
 return colors.map((c,i)=>stripe(x+i*(bar+gap),y,bar,h,c,4)).join("");
}
// Viewer-only content. The agent prompt, workspace and clock are independent.
let briefPage=0;
const icons={
 mug:'<path d="M18 31h60v34q0 19-19 19H37Q18 84 18 65zM78 39h6a13 13 0 0 1 0 26h-6M34 20l-3-9m19 9-3-9m19 9-3-9"/><path d="M39 66l7-20h5l6 20z" fill="#e0914c"/>',
 clock:'<circle cx="50" cy="50" r="38"/><path d="M50 23v29l18 9"/>',
 music:'<path d="M32 72V29l47-13v44M32 41l47-13"/><ellipse cx="21" cy="76" rx="12" ry="9"/><ellipse cx="68" cy="64" rx="12" ry="9"/>',
 folder:'<path d="M9 81V21h31l12 12h39v48zM9 46h82M36 62h28"/>',
 list:'<rect x="15" y="11" width="70" height="78" rx="8"/><path d="M29 31h4m11 0h27M29 50h4m11 0h27M29 69h4m11 0h27"/>',
 search:'<circle cx="42" cy="42" r="29"/><path d="M64 64l24 24M30 43l9 9 15-19"/>',
 code:'<path d="M28 28L7 50l21 22m44 0 21-22-21-22M59 13L41 87"/>',
 flag:'<path d="M22 90V10l64 25-64 24M11 90h24"/>',
 film:'<rect x="8" y="19" width="84" height="62" rx="6"/><path d="M41 36v28l24-14zM21 19v62m58-62v62"/>',
 picture:'<rect x="8" y="15" width="84" height="70" rx="6"/><circle cx="65" cy="35" r="8"/><path d="M10 70l22-24 23 22 14-12 21 20"/>',
 wave:'<path d="M9 44v12m13-23v34m14-54v74m14-59v44m14-51v58m14-42v26m13-19v12"/>'
};
function briefLines(value,limit){
 const words=value.split(" ");
 if(value.length<=limit)return [value];
 let best=1;
 for(let i=1;i<words.length;i++){
  const width=j=>Math.max(words.slice(0,j).join(" ").length,words.slice(j).join(" ").length);
  if(width(i)<width(best))best=i;
 }
 return [words.slice(0,best).join(" "),words.slice(best).join(" ")];
}
function drawBrief(){
 const ch=info.challenges[mode],b=info.briefs[mode],v=tall,w=v?540:1280,c=w/2,p=v?36:54;
 const count=ch.labels.length;
 let s=frame(v,ch.title+"  /  "+ch.tier,briefPage===1?"THE JOB   01 / 02":"THE CHECKS   02 / 02");
 const icon=(x,y,size)=>'<g transform="translate('+(x-size/2)+' '+(y-size/2)+') scale('+size/100+')" fill="none" stroke="'+brightCopper+'" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">'+icons[b.icon]+'</g>';
 if(briefPage===1){
  const lines=briefLines(b.headline,v?18:32);
  lines.forEach((line,i)=>s+=display(c-4,(v?250:230)+(i-(lines.length-1)/2)*(v?74:91),line.toUpperCase(),v?51:64,white,"middle",w-110,-7));
  const y=v?470:409;
  s+=rect(p,y-(v?108:92),w-2*p,v?216:184,slate)+rect(p,y-(v?108:92),w-2*p,4,copper);
  if(v){
   s+=circle(c,y-106,50,navy)+icon(c,y-106,70);
   s+=display(c,y-9,b.left,44,white,"middle",425);
   s+=display(c,y+90,b.right,50,brightCopper,"middle",425);
   s+='<path d="M270 478v22m-9-9 9 9 9-9" fill="none" stroke="'+grey+'" stroke-width="4"/>';
  }else{
   s+=display(304,y+30,b.left,77,white,"middle",425);
   s+=icon(c,y-18,102)+'<path d="M618 462h44m-11-11 11 11-11 11" fill="none" stroke="'+grey+'" stroke-width="5"/>';
   s+=display(976,y+30,b.right,77,brightCopper,"middle",425);
  }
  const caption=briefLines(b.goal,v?30:86);
  caption.forEach((line,i)=>s+=tag(c,(v?653:582)+i*36,line,v?23:31,white,"middle",w-92));
  s+=tag(c,v?806:666,"ONE PROMPT   /   "+count+(count===1?" CHECK":" CHECKS"),v?16:21,brightCopper);
 }else{
  s+=display(c-4,v?220:187,"WHAT HAS TO WORK?",v?48:74,white,"middle",w-110,-7);
  const cols=!v&&count>4?2:1,rows=Math.ceil(count/cols),step=Math.min(v?74:90,(v?450:337)/rows);
  const width=cols===2?570:v?468:875;
  b.checks.forEach((label,i)=>{
   const lonely=i===count-1&&count%2===1;
   const x=cols===1||lonely?c-width/2:p+(i%2)*602;
   const mid=(v?469:381)+(Math.floor(i/cols)-(rows-1)/2)*step;
   s+=rect(x,mid-step/2+3,width,step-6,slate)+rect(x,mid-step/2+3,4,step-6,copper);
   s+=tag(x+34,mid+7,String(i+1).padStart(2,"0"),v?18:21,brightCopper);
   s+=tag(x+69,mid+9,label,v?23:28,white,"start",width-86);
  });
  if(count===1){
   s+=icon(c,v?327:270,v?115:95);
   briefLines(b.cue,v?33:70).forEach((line,i)=>s+=tag(c,(v?586:486)+i*34,line,v?22:25,grey,"middle",w-105));
  }
  const y=v?723:574;
  s+=stripe(p,y,w-2*p,80,brightCopper,16);
  s+=display(c-3,y+58,count+" / "+count+" FOR KEEP",46,navy,"middle",w-135,-7);
  s+=tag(c,y+110,"ANY MISSED CHECK EARNS KILL",v?15:18,white);
 }
 paint(s,v);
}
function showBrief(page){
 if(!info||busy||since||comparing)return;
 briefPage=page;
 sync();
}
$("brief").onclick=()=>showBrief(1);
$("brief-prev").onclick=()=>showBrief(1);
$("brief-next").onclick=()=>showBrief(briefPage===1?2:0);
$("brief-exit").onclick=()=>showBrief(0);
$("brief-copy").onclick=()=>copy(info.briefs[mode].cue);

function draw(){
 if(!info)return;
 if(comparing)return drawCompare();
 if(briefPage)return drawBrief();
 const w=tall?540:1280,ch=info.challenges[mode],items=ch.labels,n=items.length;
 const shown=result?result.checks.slice(0,reveal):[],passed=shown.filter(v=>v.passed).length,done=shown.length===n;
 const color=done?(passed===n?green:red):brightCopper,status=done?"FINAL":busy?"CHECKING":since?"LIVE":elapsed?"STOPPED":"READY";
 const title=ch.title+"  /  "+ch.tier;
 let s=frame(tall,title,status+"   •   "+(run||"Studio").toUpperCase());
 const model=$("model").value.trim()||"MODEL PENDING";
 const cx=tall?270:318,cy=tall?339:392,r=tall?126:165;
 s+=display(cx-4,tall?188:202,model.toUpperCase(),tall?59:74,white,"middle",tall?435:495,-8);
 s+='<g id="dial">';
 for(let i=0;i<=100;i++){
  const major=i%10===0;
  s+='<g transform="rotate('+(-125+i*2.5)+' '+cx+' '+cy+')">'+rect(cx-(major?2.5:1.4),cy-r,major?5:2.8,major?21:10,i<=Math.floor(100*(ms()%60000)/60000)?color:inactiveTick,1)+'</g>';
 }
 s+='</g>';
 s+=tag(cx,cy-(tall?44:65),"ELAPSED",tall?13:17,grey);
 s+='<g id="clock">'+text(cx,cy+(tall?22:34),time(ms()),(tall?52:76)*8/time(ms()).length,white,400,"middle",0,"Anton,Impact,sans-serif")+'</g>';
 s+=tag(cx,cy+(tall?66:104),"MIN  ·  SEC  ·  CS",tall?11:14,grey);
 const x=tall?36:604,width=tall?468:622,y=tall?475:153;
 const step=(tall?235:370)/n,fs=Math.min(tall?19:27,step*.57);
 s+=tag(x,y,"CHECKS",tall?15:19,brightCopper,"start")+display(x+width,y+2,(shown.length?passed:"–")+" / "+n,tall?28:43,white,"end");
 items.forEach((item,i)=>{
  const mid=y+12+step*(i+.5),ok=shown[i]?.passed,c=ok===undefined?grey:ok?green:red;
  const height=Math.min(tall?68:106,step-4);
  s+=rect(x,mid-height/2,width,height,"#1c2d4b")+rect(x,mid-height/2,4,height,c);
  s+=tag(x+16,mid+fs*.32,String(i+1).padStart(2,"0"),fs*.8,grey,"start");
  s+=text(x+56,mid+fs*.34,item,fs,white,600,"start",0,"Space,Arial").replace("<text ",'<text data-fit="'+(width-165)+'" ');
  if(ok===undefined)s+=tag(x+width-26,mid+fs*.32,"—",fs,grey);
  else s+=display(x+width-20,mid+fs*.38,ok?"PASS":"FAIL",fs*1.05,ok?"#4ade80":"#ff635f","end",85,-8);
 });
 const bar=tall?736:564,p=tall?36:54;
 s+=segments(p,bar,w-2*p,8,items.map((_,i)=>shown[i]?(shown[i].passed?green:red):"#425779"));
 const y0=bar+22,bh=tall?88:100;
 s+=stripe(p,y0,w-2*p,bh,color,20);
 const ink=done?white:navy;
 s+=display(w/2-5,y0+bh*.79,done?(passed===n?"KEEP":"KILL"):busy?"VERIFYING":since?"ON THE CLOCK":elapsed?"TIME LOCKED":run?"READY TO RUN":"STANDBY",tall?59:70,ink,"middle",tall?388:680,-10);
 if(!tall){
  const count=done?passed+" OF "+n+" PASSED":n+(n===1?" CHECK":" CHECKS");
  s+=tag(179,y0+57,count,17,ink,"middle",195)+tag(w-179,y0+57,ch.tier.toUpperCase(),17,ink);
 }
 paint(s,tall);
}
function parseScore(row){
 const [a,b]=String(row["Checks Passed"]||"0/1").split("/").map(Number);
 return {passed:a||0,total:b||1,sec:Number(row["Time (s)"]||0),measured:Number(row["Measured (s)"]||row["Time (s)"]||0),keep:row.Verdict==="KEEP"};
}
function validScore(r){
 const st=parseScore(r);
 return /^[0-9]+\/[1-9][0-9]?$/.test(r["Checks Passed"])&&st.passed<=st.total&&
  r.Verdict===(st.passed===st.total?"KEEP":"KILL")&&r["Time (s)"]&&Number.isFinite(st.sec)&&st.sec>=0&&
  r.Model&&r.Run&&r.Revision&&r["Start Commit"]&&r["Start Commit"]!=="untracked"&&r["Run key"]&&r["Run key"]!=="legacy";
}
function compatible(a,b){
 return a&&b&&a.Challenge===b.Challenge&&a["Run key"]!==b["Run key"]&&a.Revision===b.Revision&&
  a["Start Commit"]===b["Start Commit"]&&parseScore(a).total===parseScore(b).total;
}
function cmpPool(){
 const cm=$("cmp-mode").value,firstOnly=$("cmp-first").checked,curRev=$("cmp-rev").checked;
 return boardRows.filter(r=>validScore(r)&&(!cm||r.Challenge===cm)&&(!firstOnly||r.Attempt==="First")&&(!curRev||r.Revision===info.revision));
}
function cmpPair(){
 const pool=cmpPool(),a=pool[$("cmp-a").value],b=pool[$("cmp-b").value];
 return [a||null,compatible(a,b)?b:null,pool];
}
function cmpVerdictSummary(a,b){
 const sa=parseScore(a),sb=parseScore(b);
 const name=r=>a.Model.toUpperCase()===b.Model.toUpperCase()?"CONTENDER "+(r===a?"A":"B"):r.Model.toUpperCase();
 if(sa.keep&&!sb.keep)return {headline:name(a)+" WINS",sub:"ONLY PASSING RUN · "+a["Checks Passed"]+" vs "+b["Checks Passed"],color:green};
 if(sb.keep&&!sa.keep)return {headline:name(b)+" WINS",sub:"ONLY PASSING RUN · "+b["Checks Passed"]+" vs "+a["Checks Passed"],color:green};
 if(sa.keep&&sb.keep){
  const diff=Math.abs(sa.sec-sb.sec).toFixed(2);
  if(sa.sec===sb.sec)return {headline:"TIE · BOTH KEEP",sub:"IDENTICAL "+sa.sec.toFixed(2)+"s TIME",color:green};
  const win=sa.sec<sb.sec?a:b;
  return {headline:name(win)+" WINS",sub:"BOTH KEEP · "+diff+"s FASTER",color:green};
 }
 if(sa.passed!==sb.passed){
  const lead=sa.passed>sb.passed?a:b;
  return {headline:"BOTH KILL",sub:name(lead)+" LED BY "+Math.abs(sa.passed-sb.passed)+" CHECK"+(Math.abs(sa.passed-sb.passed)===1?"":"S"),color:red};
 }
 return {headline:"BOTH KILL",sub:"TIED AT "+a["Checks Passed"]+" CHECKS",color:red};
}
// A row represents one saved attempt. Keep the selection separate from its rank.
let ranked=false,selectedRuns=[];
const modelKey=r=>r.Model.trim().toLowerCase();
const cohortKey=r=>JSON.stringify([r.Challenge,r["Start Commit"],r.Revision,parseScore(r).total]);
function firstCompatibleIndex(pool){
 if(pool.length<2)return -1;
 if(compatible(pool[0],pool[1]))return 0;
 const earliest=new Map();
 let best=-1;
 // A later row can complete a pair whose first contender is earlier.
 for(let i=0;i<pool.length;i++){
  const key=cohortKey(pool[i]),first=earliest.get(key);
  if(first===undefined)earliest.set(key,i);
  else if(pool[first]["Run key"]!==pool[i]["Run key"]&&(best<0||first<best)){
   best=first;
   if(best===0)break;
  }
 }
 return best;
}
function canAdd(rows,r){
 return rows.length<6&&validScore(r)&&rows.every(other=>compatible(r,other)&&modelKey(other)!==modelKey(r));
}
function defaultLineup(pool){
 const rows=[];
 for(const r of pool){
  if(canAdd(rows,r))rows.push(r);
  if(rows.length===6)break;
 }
 return rows;
}
function rankOrder(a,b){
 const x=parseScore(a),y=parseScore(b);
 return Number(y.keep)-Number(x.keep)||y.passed-x.passed||x.sec-y.sec;
}
function rankRuns(rows){
 if(rows.length<3||rows.length>6||!rows.every((r,i)=>canAdd(rows.slice(0,i),r)))return [];
 const sorted=[...rows].sort((a,b)=>rankOrder(a,b)||modelKey(a).localeCompare(modelKey(b),"en"));
 let place=1;
 return sorted.map((row,i)=>{
  if(i&&rankOrder(sorted[i-1],row))place=i+1;
  return {row,place};
 });
}
function rankSummary(results){
 const first=results[0].row;
 if(first.Verdict!=="KEEP")return "NO KEEP";
 const tied=results.filter(r=>r.place===1);
 return tied.length>1?tied.length+"-WAY TIE FOR FIRST":first.Model.toUpperCase()+" WINS";
}
function rankedDraft(results,title){
 const lines=results.map(({row:r,place})=>{
  const st=parseScore(r),star=st.sec!==st.measured?"*":"";
  return place+". "+r.Model+" "+r["Checks Passed"]+" "+r["Time (s)"]+"s"+star+" +"+r["Fix Prompts"]+" "+r.Verdict;
 });
 const corrected=results.some(({row})=>parseScore(row).sec!==parseScore(row).measured);
 return ["Keep or Kill · "+title,"+ follow-ups"+(corrected?" · * corrected time":""),...lines,"",rankSummary(results)].join("\n");
}
function rankGroups(pool){
 const groups=new Map();
 for(const row of pool){
  if(!validScore(row))continue;
  const key=cohortKey(row);
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(row);
 }
 return [...groups.values()].sort((a,b)=>defaultLineup(b).length-defaultLineup(a).length);
}
function setupRanked(reset=false){
 const groups=rankGroups(cmpPool()),menu=$("rank-group"),prev=menu.value;
 menu.replaceChildren();
 groups.forEach(rows=>{
  const r=rows[0];
  menu.add(new Option(r.Revision.slice(0,8)+" / "+r["Start Commit"].slice(0,8)+" · "+rows.length+" runs",cohortKey(r)));
 });
 $("rank-group-label").hidden=groups.length<2;
 if(groups.some(rows=>cohortKey(rows[0])===prev))menu.value=prev;
 const pool=groups.find(rows=>cohortKey(rows[0])===menu.value)||[];
 if(reset||menu.value!==prev)selectedRuns=defaultLineup(pool);
 const list=$("rank-list");
 list.replaceChildren();
 function update(){
  for(const [i,input] of [...list.querySelectorAll("input")].entries()){
   input.checked=selectedRuns.includes(pool[i]);
   input.disabled=!input.checked&&!canAdd(selectedRuns,pool[i]);
  }
  $("rank-count").textContent=selectedRuns.length+" / 6 selected";
  $("cmp-copy").disabled=$("png").disabled=!rankRuns(selectedRuns).length;
  draw();
 }
 pool.forEach(r=>{
  const label=document.createElement("label"),input=document.createElement("input"),desc=document.createElement("span");
  input.type="checkbox";
  desc.textContent=r.Model+" · "+r["Checks Passed"]+" · "+r["Time (s)"]+"s";
  const note=document.createElement("small");
  note.textContent=[r.Run,r.Tool,r["Fix Prompts"]+" follow-ups",r.Verdict].filter(Boolean).join(" · ");
  desc.append(note);label.append(input,desc);list.append(label);
  input.onchange=()=>{
   if(!input.checked)selectedRuns=selectedRuns.filter(row=>row!==r);
   else if(canAdd(selectedRuns,r))selectedRuns.push(r);
   update();
  };
 });
 update();
}
function drawRanked(){
 const v=cmpFmt==="short",feed=cmpFmt==="x",w=v?540:1280,p=v?36:54;
 const ch=info.challenges[$("cmp-mode").value],results=rankRuns(selectedRuns);
 let s=frame(v,ch.title+"  /  "+ch.tier,"RANKED SCOREBOARD");
 if(!results.length){
  s+=display(w/2,371,"SELECT 3–6 MODELS",v?48:78,white,"middle",w-105,-7);
  s+=tag(w/2,427,"SAME CHALLENGE, START AND GRADER",v?15:20,brightCopper,"middle",w-110);
  return paint(s,v);
 }
 const count=results.length,top=v?153:feed?233:143,end=v?689:feed?661:567;
 const step=(end-top)/count;
 const heading=feed?165:v?758:644;
 const keep=results.filter(entry=>entry.row.Verdict==="KEEP").length;
 const corrected=results.some(({row})=>parseScore(row).sec!==parseScore(row).measured);
 s+=display(w/2-4,heading,rankSummary(results),v?52:feed?75:64,keep?"#4ade80":"#ff635f","middle",w-108,-8);
 s+=tag(w/2,v?799:694,keep+" / "+count+" KEEP   ·   GRADER "+results[0].row.Revision.slice(0,8)+(corrected?"   ·   * CORRECTED TIME":""),v?14:16,grey,"middle",w-94);
 if(!v){
  for(const [x,title] of [[102,"RANK"],[177,"MODEL"],[625,"CHECKS"],[801,"TIME"],[965,"FIXES"],[1120,"VERDICT"]])
   s+=tag(x,top-18,title,16,brightCopper,x===177?"start":"middle");
 }
 results.forEach(({row:r,place},i)=>{
  const st=parseScore(r),color=st.keep?green:red,first=place===1&&st.keep;
  const y=top+step*i,h=step-8,mid=y+h/2;
  const stamp=st.sec.toFixed(2)+"s"+(st.sec===st.measured?"":"*");
  const size=Math.min(v?36:feed?48:44,h*.58);
  const fixes=r["Fix Prompts"];
  s+=rect(p,y,w-2*p,h,first?"#263959":i%2?slate:"#1c2d4b");
  s+=stripe(p,y,v?64:93,h,first?brightCopper:"#304668",12);
  s+=display(v?68:100,mid+size*.42,place,size,first?navy:white);
  if(v){
   s+=display(112,mid-1,r.Model.toUpperCase(),size,white,"start",258);
   s+=tag(112,mid+23,r["Checks Passed"]+"  /  "+stamp+"  /  +"+fixes,16,"#bfcee3","start",257);
   s+=stripe(379,mid-23,113,46,color,9)+display(433,mid+13,r.Verdict,31,white,"middle",95,-6);
  }else{
   const baseline=mid+size*.43;
   s+=display(177,baseline,r.Model.toUpperCase(),size,white,"start",365);
   s+=display(625,baseline,r["Checks Passed"],size,white,"middle",124);
   s+=display(801,baseline,stamp,size,white,"middle",162);
   s+=display(965,baseline,fixes,size,white,"middle",80);
   s+=stripe(1025,y+5,190,h-10,color,12)+display(1118,baseline,r.Verdict,size,white,"middle",158,-7);
  }
 });
 if(v)s+=tag(w/2,142,"CHECKS  /  TIME  /  + FOLLOW-UPS",12,brightCopper);
 paint(s,v);
}

function drawCompare(){
 if(ranked)return drawRanked();
 const v=cmpFmt==="short",isX=cmpFmt==="x",w=v?540:1280,[a,b]=cmpPair(),ch=info.challenges[$("cmp-mode").value];
 let s=frame(v,ch.title+"  /  "+ch.tier,"HEAD-TO-HEAD");
 if(!a||!b){
  s+=display(w/2,371,"PICK YOUR MATCHUP",v?50:86,white,"middle",w-100,-8);
  s+=tag(w/2,427,"TWO SEPARATE RUNS  /  SAME START + GRADER",v?14:20,brightCopper,"middle",w-90);
  return paint(s,v);
 }
 const summary=cmpVerdictSummary(a,b);
 function card(row,x,y,width,height,side){
  const st=parseScore(row),color=st.keep?green:red,cx=x+width/2;
  const sub=[row.Tool,row.Plan].filter(Boolean).join("  /  ")||row.Date||row.Run;
  const stamp=st.sec.toFixed(2)+"s"+(st.sec!==st.measured?"*":"");
  const f=row["Fix Prompts"],fix=f==="0"?"FIRST PASS":f+(f==="1"?" FOLLOW-UP":" FOLLOW-UPS");
  s+=rect(x,y,width,height,"#192a48")+rect(x,y,width,4,color);
  s+=tag(x+22,y+(v?26:36),side+"  /  "+row.Run.toUpperCase(),v?12:15,grey,"start",width*.48);
  s+=tag(x+width-22,y+(v?26:36),fix,v?12:15,brightCopper,"end",width*.39);
  s+=display(cx-4,y+(v?79:122),row.Model.toUpperCase(),v?50:79,white,"middle",width-86,-8);
  s+=tag(cx,y+(v?102:157),sub.toUpperCase(),v?13:17,grey,"middle",width-80);
  const sy=y+(v?132:211),dy=v?44:75;
  s+=rect(cx,sy-9,1,dy+13,"#445675");
  for(const [i,label,val] of [[0,"TIME",stamp],[1,"CHECKS",row["Checks Passed"]]]){
   const mx=x+width*(i ? .735 : .265);
   s+=tag(mx,sy,label,v?12:16,grey)+display(mx,sy+dy,val,v?40:67,white,"middle",width*.39);
  }
  s+=segments(x+24,y+(v?190:309),width-48,v?6:9,Array.from({length:st.total},(_,i)=>i<st.passed?color:"#425779"));
  const bh=v?46:78;
  s+=stripe(x,y+height-bh,width,bh,color,14)+display(cx-3,y+height-(v?8:14),row.Verdict,v?38:63,white,"middle",0,-9);
 }
 if(v){
  card(a,36,140,468,253,"A");card(b,36,427,468,253,"B");
 }else{
  const top=isX?238:111;
  card(a,54,top,560,425,"A");card(b,666,top,560,425,"B");
 }
 const vy=v?410:isX?451:324;
 s+=circle(w/2,vy,v?24:44,navy)+circle(w/2,vy,v?20:38,brightCopper)+display(w/2-2,vy+(v?10:18),"VS",v?23:43,navy,"middle",0,-9);
 const bottom=v?747:isX?166:617;
 s+=display(w/2-5,bottom,summary.headline,v?54:isX?82:72,summary.color===red?"#ff635f":"#4ade80","middle",w-110,-8);
 s+=tag(w/2,bottom+(v?34:40),summary.sub,v?16:22,white,"middle",w-100);
 const corrected=[a,b].some(r=>parseScore(r).sec!==parseScore(r).measured);
 s+=tag(w/2,isX?699:bottom+(v?63:73),"GRADER "+a.Revision.slice(0,10)+(corrected?"  /  * CORRECTED TIME":""),v?12:14,grey);
 paint(s,v);
}
function syncCompareSelectors(){
 if(!info)return;
 const cm=$("cmp-mode");
 const prevMode=cm.value;
 cm.replaceChildren();
 const counts=Object.create(null);
 for(const r of boardRows.filter(validScore))counts[r.Challenge]=(counts[r.Challenge]||0)+1;
 for(const [id,ch] of Object.entries(info.challenges)){
  const n=counts[id]||0;
  cm.add(new Option(ch.title+" ("+n+")",id));
 }
 if(prevMode&&info.challenges[prevMode])cm.value=prevMode;
 else{
  const best=Object.keys(info.challenges).sort((x,y)=>(counts[y]||0)-(counts[x]||0))[0];
  cm.value=(counts[best]>=2?best:mode)||best;
 }
 syncCompareContenders({reset:true});
}
function syncCompareContenders({swap=false,reset=false}={}){
 $("cmp-yt").classList.toggle("selected",cmpFmt==="yt");
 $("cmp-x").classList.toggle("selected",cmpFmt==="x");
 $("cmp-short").classList.toggle("selected",cmpFmt==="short");
 document.body.classList.toggle("portrait",comparing?cmpFmt==="short":tall);
 $("pair-panel").hidden=$("cmp-swap").hidden=ranked;
 $("rank-panel").hidden=!ranked;
 $("cmp-two").setAttribute("aria-pressed",String(!ranked));
 $("cmp-ranked").setAttribute("aria-pressed",String(ranked));
 $("cmp-hint").textContent=ranked?"Pick 3–6 distinct models. Uncheck a run to replace it. Matching starts and graders are grouped.":"Choose two separate runs with the same challenge, starting files and grader.";
 if(ranked)return setupRanked(reset);
 const pool=cmpPool(),sa=$("cmp-a"),sb=$("cmp-b");
 const previous=el=>el.selectedOptions[0]?.dataset.key;
 const pa=previous(swap?sb:sa),pb=previous(swap?sa:sb);
 function fill(el,prev,include){
  el.replaceChildren();
  pool.forEach((r,i)=>{
   if(!include(r))return;
   const option=new Option([short(r.Model,18),r.Tool,r["Checks Passed"],r["Time (s)"]+"s",r.Run,r.Attempt].filter(Boolean).join(" · "),String(i));
   option.dataset.key=JSON.stringify([r["Run key"],r.Model,r.Tool,r["Fix Prompts"]]);
   el.add(option);
   if(option.dataset.key===prev)el.value=String(i);
  });
 }
 fill(sa,pa,()=>true);
 if(!pa||previous(sa)!==pa){
  const first=firstCompatibleIndex(pool);
  if(first>=0)sa.value=String(first);
 }
 fill(sb,pb,b=>compatible(pool[sa.value],b));
 $("png").disabled=$("cmp-copy").disabled=$("cmp-swap").disabled=!cmpPair()[1];
 draw();
}
function sync(){
 $("mode").value=mode;
 $("brief-panel").hidden=!briefPage;
 $("run-actions").hidden=$("run-controls").hidden=!!briefPage;
 $("brief").disabled=busy||!!since;
 if(briefPage){
  $("brief-cue").textContent=info.briefs[mode].cue;
  $("brief-prev").disabled=briefPage===1;
  $("brief-next").textContent=briefPage===1?"The checks →":"Back to run";
 }
 if(!comparing)$("png").disabled=false;
 $("single-panel").hidden=comparing;
 $("compare-panel").hidden=!comparing;
 $("compare").setAttribute("aria-pressed",String(comparing));
 $("zero").disabled=!run||busy||(!since&&!elapsed);
 const active=!!since,ch=info?.challenges?.[mode];
 for(const id of ["history","create","mode","model","compare"])$(id).disabled=busy||active;
 for(const id of ["path","open","review","verify","start"])$(id).disabled=!run||busy;
 if(ch&&!ch.available)$("verify").disabled=true;
 if(ch?.missing_tools.includes("git"))$("create").disabled=true;
 $("copy").disabled=!info;
 $("start").textContent=active?"■   Stop":elapsed?"▶   Resume":"▶   Start";
 $("verify").textContent=busy?"Checking…":"✓   Verify";
 $("save").disabled=!result?.ticket||busy;
 $("workspace").textContent=run||"Workspace";
 $("review").textContent=result?"Details & diff":"View diff";
 $("hint").textContent=ch&&!ch.available?"Missing tools for this challenge: "+ch.missing_tools.join(", ")+".":!run?"Create a run, then give the agent only its new folder.":active?"Stop at the first submission. Review edits before verifying.":result?"Verification complete. Export a PNG or inspect the checks.":"Inspect changes before verifying. Code and Lab challenges execute local scripts.";
 $("wide").classList.toggle("selected",!tall);$("tall").classList.toggle("selected",tall);
 document.body.classList.toggle("portrait",comparing?cmpFmt==="short":tall);draw();
}
function reset(id=""){briefPage=0;run=id;elapsed=since=reveal=0;result=null;sync()}
function timer(){
 if(!run||busy||briefPage)return;
 if(since){elapsed=ms();since=0}else{since=performance.now();result=null}
 sync();
}
let lastTick=0;
function tick(now){
 if(since && !comparing && now-lastTick>=30){
  const t=ms(),stamp=time(t),clock=$("clock")?.firstElementChild;
  if(!clock){requestAnimationFrame(tick);return}
  clock.textContent=stamp;
  if(stamp.length>8)clock.setAttribute("font-size",(tall?52:76)*8/stamp.length);
  const dial=$("dial"),last=Math.floor(100*(t%60000)/60000);
  if(dial.dataset.last!==String(last)){
   for(let i=0;i<dial.children.length;i++){
    const bar=dial.children[i].firstElementChild,color=i<=last?brightCopper:inactiveTick;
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
 const source=svg.cloneNode(true);
 // SVG images cannot fetch external fonts when rasterized into a canvas.
 const style=document.createElementNS(source.namespaceURI,"style");
 style.textContent=Array.from(document.styleSheets[0].cssRules)
  .filter(rule=>rule.type===CSSRule.FONT_FACE_RULE).map(rule=>rule.cssText).join("\n");
 source.prepend(style);
 const [w,h,tag]=comparing
  ?(cmpFmt==="short"?[1080,1920,"short"]:cmpFmt==="x"?[1600,900,"x"]:[1920,1080,"youtube"])
  :(tall?[1080,1920,"short"]:[1920,1080,"wide"]);
 source.setAttribute("width",w);source.setAttribute("height",h);
 const [ra,rb]=comparing&&!ranked?cmpPair():[null,null];
 const slug=s=>String(s||"").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")||"model";
 const filename=!comparing&&briefPage?mode+"-brief-"+briefPage+"-"+tag+".png":comparing&&ranked?`${$("cmp-mode").value}-ranked-${selectedRuns.length}-${tag}.png`:
  ra&&rb?`${$("cmp-mode").value}-${slug(ra.Model)}-vs-${slug(rb.Model)}-${tag}.png`:(run||"keep-or-kill")+"-"+tag+".png";
 const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(source)],{type:"image/svg+xml"})),im=new Image();
 im.onload=()=>{
  const c=document.createElement("canvas");c.width=w;c.height=h;c.getContext("2d").drawImage(im,0,0);URL.revokeObjectURL(url);
  const a=document.createElement("a");a.href=c.toDataURL();
  a.download=filename;
  a.click();
 };
 im.onerror=()=>msg("Could not render PNG");im.src=url;
};
$("compare").onclick=async()=>{
 if(!info||busy||since)return;
 if(!comparing){
  const rows=await api("board");
  if(busy||since)return;
  briefPage=0;boardRows=rows;comparing=true;syncCompareSelectors();
 }else comparing=false;
 sync();
};
$("cmp-refresh").onclick=async()=>{boardRows=await api("board");syncCompareSelectors();msg("Scores refreshed")};
for(const id of ["cmp-mode","cmp-first","cmp-rev","rank-group"]){
 $(id).onchange=()=>syncCompareContenders({reset:true});
}
$("cmp-two").onclick=()=>{ranked=false;syncCompareContenders()};
$("cmp-ranked").onclick=()=>{if(!ranked){ranked=true;syncCompareContenders({reset:true})}};
$("cmp-a").onchange=syncCompareContenders;
$("cmp-b").onchange=draw;
$("cmp-yt").onclick=()=>{cmpFmt="yt";syncCompareContenders()};
$("cmp-x").onclick=()=>{cmpFmt="x";syncCompareContenders()};
$("cmp-short").onclick=()=>{cmpFmt="short";syncCompareContenders()};
$("cmp-swap").onclick=()=>{syncCompareContenders({swap:true})};
$("cmp-copy").onclick=()=>{
 if(ranked){
  const results=rankRuns(selectedRuns);
  if(results.length)return copy(rankedDraft(results,info.challenges[$("cmp-mode").value].title));
  return;
 }
 const [a,b]=cmpPair();if(!a||!b)return;
 const cm=$("cmp-mode").value,ch=info.challenges[cm],sum=cmpVerdictSummary(a,b);
 const fmtRow=r=>`${r.Model}${r.Tool?" ("+r.Tool+(r.Plan?", "+r.Plan:"")+")":""}: ${r["Checks Passed"]} checks · ${r["Time (s)"]}s${parseScore(r).sec!==parseScore(r).measured?" (corrected)":""} · ${r["Fix Prompts"]} follow-ups (${r.Verdict})`;
 const text=`Keep or Kill · ${ch.title} (${ch.tier}, ${parseScore(a).total} checks)\n\nA · ${fmtRow(a)}\nB · ${fmtRow(b)}\n\nGrader ${String(a.Revision||info.revision).slice(0,10)}\n\n${sum.headline}`;
 copy(text);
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
 if(!comparing&&e.code==="KeyB"){showBrief(briefPage?0:1);return}
 if(briefPage){
  if(e.code==="Space"||e.code==="ArrowRight"){e.preventDefault();showBrief(briefPage===1?2:0)}
  if(e.code==="ArrowLeft")showBrief(1);
  if(e.code==="Escape")showBrief(0);
  if(e.code==="KeyF")air();
  return;
 }
 if(!comparing&&e.code==="Space"){e.preventDefault();timer()}
 if(!comparing&&e.code==="KeyV")$("verify").click();
 if(e.code==="KeyF")air();
};
async function initialize(){
 const setup=document.querySelector("aside"),bar=document.querySelector("header");
 setup.inert=true;bar.inert=true;
 try{
  info=await api("init");
  await Promise.allSettled([document.fonts.load("400 40px Anton"),document.fonts.load("700 20px Space")]);
  const groups={};
  for(const [id,challenge] of Object.entries(info.challenges)){
   const key=challenge.suite||"pier-shop";
   if(!groups[key]){
    const og=document.createElement("optgroup");og.label=SUITES[key]||key;
    $("mode").append(og);groups[key]=og;
   }
   const suffix=challenge.available?"":" (missing "+challenge.missing_tools.join(", ")+")";
   groups[key].append(new Option([challenge.title,challenge.tier,challenge.labels.length].join(" · ")+suffix,id));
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
