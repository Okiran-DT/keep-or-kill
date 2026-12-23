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
