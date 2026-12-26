// Load Studio with a minimal, offline DOM. Leave initialization pending.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const context = {
  window:{addEventListener(){}}, document:{getElementById:()=>({}),querySelector:()=>({})},
  requestAnimationFrame(){},fetch:()=>new Promise(()=>{})
};
vm.runInNewContext(fs.readFileSync(__dirname+"/studio/app.js","utf8"),context);
const {validScore,compatible,cmpVerdictSummary:summary}=context;
const a={Model:"A",Run:"speed-001",Challenge:"speed",Revision:"current","Start Commit":"baseline",
 "Run key":"one","Checks Passed":"3/3","Time (s)":"12.3",Verdict:"KEEP"};
const b={...a,Model:"B",Run:"speed-002","Run key":"two","Time (s)":"10"};
const fail={...b,"Checks Passed":"2/3",Verdict:"KILL"};
assert.ok(validScore(a)&&validScore(fail)&&compatible(a,b));
const {firstCompatibleIndex}=context;
const retry={...a,Model:"Different tool",Attempt:"Assisted"};
const old={...a,Revision:"old"};
const oldPair={...b,Revision:"old"};
assert.equal(firstCompatibleIndex([]),-1);
assert.equal(firstCompatibleIndex([a]),-1);
assert.equal(firstCompatibleIndex([a,retry]),-1);
assert.equal(firstCompatibleIndex([a,{...b,Model:a.Model}]),0);
assert.equal(firstCompatibleIndex([a,old,oldPair,b]),0);
assert.equal(firstCompatibleIndex([a,old,retry,oldPair]),1);
// With no match the previous nested search read every revision for every row.
let reads=0;
const unmatched=Array.from({length:500},(_,i)=>({
 ...a,"Run key":String(i),get Revision(){reads++;return String(i)}
}));
assert.equal(firstCompatibleIndex(unmatched),-1);
assert.ok(reads<unmatched.length*4);
for(const change of [{"Run key":"one"},{Revision:"old"},{"Start Commit":"other"},
 {Challenge:"repair"},{"Checks Passed":"1/1"}]){
 assert.ok(!compatible(a,{...b,...change}));
 assert.equal(firstCompatibleIndex([a,{...b,...change}]),-1);
}
for(const change of [{"Time (s)":"NaN"},{"Checks Passed":"4/3"},{"Checks Passed":"2/3"},
 {"Checks Passed":"3/9999999"},{"Start Commit":"untracked"}])assert.ok(!validScore({...a,...change}));
assert.equal(summary(a,b).headline,"B WINS");
assert.equal(summary(a,fail).headline,"A WINS");
assert.equal(summary(a,{...b,Model:"A"}).headline,"CONTENDER B WINS");
assert.equal(summary(a,{...b,"Time (s)":"12.3"}).headline,"TIE · BOTH KEEP");
assert.equal(summary({...fail,Model:"A","Checks Passed":"1/3"},fail).headline,"BOTH KILL");

const {rankRuns,rankGroups,defaultLineup,rankSummary,rankedDraft}=context;
const contender=(Model,score,time)=>({...a,Model,Run:"speed-"+Model,"Run key":Model,
 "Time (s)":String(time),"Checks Passed":score+"/3",Verdict:score===3?"KEEP":"KILL",
 "Fix Prompts":"0",Attempt:"First"});
const pool=[contender("C",2,14),contender("A",3,23),contender("B",3,18),
 contender("F",1,5),contender("E",2,12),contender("D",2,14)];
const rankedRows=rankRuns(pool);
assert.deepEqual(Array.from(rankedRows,x=>[x.row.Model,x.place]),
 [["B",1],["A",2],["E",3],["C",4],["D",4],["F",6]]);
assert.equal(rankSummary(rankedRows),"B WINS");
assert.equal(rankSummary(rankRuns([pool[1],pool[2],contender("G",3,18)])),"2-WAY TIE FOR FIRST");
assert.equal(rankSummary(rankRuns(pool.filter(r=>r.Verdict==="KILL"))),"NO KEEP");
assert.ok(rankedDraft(rankedRows,"Speedrun").endsWith("\n\nB WINS"));
for(const n of [3,4,5,6])assert.equal(rankRuns(pool.slice(0,n)).length,n);
assert.equal(rankRuns(pool.slice(0,2)).length,0);
const seven=[...pool,contender("G",1,10)];
assert.equal(rankRuns(seven).length,0);
assert.equal(defaultLineup(seven).length,6);
for(const change of [{"Run key":"A"},{Model:" a "},{Revision:"old"},{"Start Commit":"other"},
 {Challenge:"repair"},{"Checks Passed":"2/4"},{"Time (s)":"NaN"}]){
 const mixed=[pool[1],pool[2],{...pool[0],...change}];
 assert.equal(rankRuns(mixed).length,0);
 assert.equal(defaultLineup(mixed).length,2);
}
assert.equal(rankGroups([...pool,{...a,Revision:"old"}]).length,2);
context.samples=[...pool,{...pool[0],Attempt:"Assisted"},{...pool[0],Revision:"old"}];
const filters={"cmp-mode":{value:"speed"},"cmp-first":{checked:true},"cmp-rev":{checked:true}};
context.document.getElementById=id=>filters[id];
vm.runInNewContext('info={revision:"current"};boardRows=samples',context);
assert.equal(context.cmpPool().length,6);
filters["cmp-first"].checked=false;
assert.equal(context.cmpPool().length,7);
filters["cmp-rev"].checked=false;
assert.equal(context.cmpPool().length,8);

// Inspect both artboards without a browser. The full background stays outside
// the scaled group reserved for text and scores.
const monitor={querySelectorAll:()=>[]};
context.document.getElementById=id=>id==="monitor"?monitor:{value:"speed"};
context.performance={now:()=>61001};
context.pair=[a,fail];
vm.runInNewContext(`
 info={challenges:{speed:{title:"Speedrun",tier:"Medium",labels:["Path","Schema","Exporter"]}}};
 mode="speed";cmpPair=()=>pair;
 result={checks:[{passed:true},{passed:true},{passed:false}]};reveal=3;
`,context);
function render(code){
 vm.runInNewContext(code,context);
 return monitor.innerHTML;
}
const single=render('tall=true;draw()');
const matchup=render('cmpFmt="short";drawCompare()');
const portrait=render('ranked=true;selectedRuns=samples.slice(0,6);drawCompare()');
assert.ok(portrait.includes("B WINS"));
assert.ok(portrait.includes("RANKED SCOREBOARD"));
vm.runInNewContext("ranked=false",context);
for(const svg of [single,matchup,portrait]){
 const match=svg.match(/id="shorts-content" transform="translate\(([0-9.]+) ([0-9.]+)\) scale\(([0-9.]+)\)"/);
 assert.ok(match);
 const [,x,y,scale]=match.map(Number);
 assert.ok(Math.abs(x+270*scale-270)<0.01);
 // Read bounds from the actual banner and verdict paths inside the safe-zone group.
 const content=svg.slice(match.index);
 const bars=[...content.matchAll(/<path d="M([\d.]+) ([\d.]+)h([\d.]+)l-[\d.]+ ([\d.]+)h-/g)];
 assert.ok(bars.length);
 for(const bar of bars){
  const [,left,top,width,height]=bar.map(Number);
  assert.ok(y+(top+height)*scale<740 && x+(left+width)*scale<=468);
 }
 const labels=[...content.matchAll(/<g transform="translate\(([\d.]+) ([\d.]+)\) skewX\([^)]+\)"><text [^>]+>([^<]+)<\/text>/g)];
 assert.ok(labels.some(([, ,cy,label])=>Number(cy)>100 && label==="KILL"));
 for(const [,cx,cy] of labels){
  assert.ok(y+Number(cy)*scale<740 && x+Number(cx)*scale<=468);
 }
}
assert.match(matchup,/>A WINS<\/text>/);
const passing=render('result.checks[2].passed=true;draw()');
assert.match(passing,/<text data-fit="388" [^>]*>KEEP<\/text>/);
const youtube=render('cmpFmt="yt";drawCompare()');
const feed=render('cmpFmt="x";drawCompare()');
assert.notEqual(youtube,feed);
assert.ok(!feed.includes("shorts-content"));
const tickBar={getAttribute:()=>"",setAttribute(key,value){this[key]=value}};
const dial={dataset:{},children:[...Array(101)].map(()=>({firstElementChild:tickBar}))};
context.document.getElementById=id=>id==="dial"?dial:{firstElementChild:{}};
vm.runInNewContext("since=1;tick(61001)",context);
assert.equal(tickBar.fill,"#425779");
assert.ok(single.includes('fill="'+tickBar.fill+'"'));

// Every viewer card uses the same frame and font handling as score exports.
const briefs=JSON.parse(fs.readFileSync(__dirname+"/studio/briefs.json","utf8"));
context.document.getElementById=id=>id==="monitor"?monitor:{};
context.briefs=briefs;
vm.runInNewContext("info.briefs=briefs;comparing=false",context);
for(const [key,brief] of Object.entries(briefs)){
 context.key=key;
 for(const vertical of [true,false]){
  context.vertical=vertical;
  const job=render("mode=key;info.challenges[key]={title:key,tier:'Test',labels:briefs[key].checks};tall=vertical;briefPage=1;draw()");
  assert.ok(job.includes("THE JOB")&&!job.includes("undefined"),key);
  assert.equal(job.includes("shorts-content"),vertical);
  const checks=render("briefPage=2;draw()");
  assert.ok(checks.includes(brief.checks.length+" / "+brief.checks.length+" FOR KEEP"),key);
  assert.ok(!checks.includes("undefined"),key);
 }
}
