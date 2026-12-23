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
for(const change of [{"Run key":"one"},{Revision:"old"},{"Start Commit":"other"},
 {Challenge:"repair"},{"Checks Passed":"1/1"}])assert.ok(!compatible(a,{...b,...change}));
for(const change of [{"Time (s)":"NaN"},{"Checks Passed":"4/3"},{"Checks Passed":"2/3"},
 {"Checks Passed":"3/9999999"},{"Start Commit":"untracked"}])assert.ok(!validScore({...a,...change}));
assert.equal(summary(a,b).headline,"B WINS");
assert.equal(summary(a,fail).headline,"A WINS");
assert.equal(summary(a,{...b,Model:"A"}).headline,"CONTENDER B WINS");
assert.equal(summary(a,{...b,"Time (s)":"12.3"}).headline,"TIE · BOTH KEEP");
assert.equal(summary({...fail,Model:"A","Checks Passed":"1/3"},fail).headline,"BOTH KILL");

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
for(const svg of [single,matchup]){
 const match=svg.match(/id="shorts-content" transform="translate\(([0-9.]+) ([0-9.]+)\) scale\(([0-9.]+)\)"/);
 assert.ok(match);
 const [,x,y,scale]=match.map(Number);
 assert.ok(2*(y+846*scale)<1480 && 2*(x+504*scale)<870);
 assert.ok(svg.includes("KILL"));
}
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
