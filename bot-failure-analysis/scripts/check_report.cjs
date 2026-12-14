#!/usr/bin/env node
// Run the bundled renderer with the report's JSON. Never execute code supplied by a report.
'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const vm=require('node:vm');
const [, , input, png]=process.argv;
if(!input)throw new Error('Expected report.html and optional overview.png');
const html=fs.readFileSync(input,'utf8');
const template=fs.readFileSync(path.join(__dirname,'../assets/report.html'),'utf8');
const js=s=>s.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
assert.ok(js(html)===js(template),'Generated report differs from the bundled template');
const payload=html.match(/<script type="application\/json" id="report-data">([\s\S]*?)<\/script>/)[1];
const tabs=html.match(/<nav [^>]*>([\s\S]*?)<\/nav>/)[1];
const expected=['sankey','evidence','failures','path','inputs','schema'];
assert.deepEqual([...tabs.matchAll(/href="#([^"]+)"/g)].map(m=>m[1]),expected);
const top=html.split('<main class="bot-report">')[1].split('<canvas')[0];
assert.deepEqual([...top.matchAll(/<select id="([^"]+)"/g)].map(m=>m[1]),['turnWindow','turnFilter','failureFilter']);
assert.ok(!top.includes('id="stats"') && !top.includes('id="turnDetail"'));
const nodes=new Map();
class Element {
 constructor(id){
   Object.assign(this,{id,innerHTML:'',textContent:'',hidden:false,value:'',children:[],events:{},
    parentElement:{},style:{},classList:{add(){},remove(){}}});
 }
 replaceChildren(...items){this.children=items;this.value=items[0]?.value??''}
 querySelectorAll(){return []}
 addEventListener(name,fn){this.events[name]=fn}
 focus(){}
 scrollIntoView(){}
}
function get(id){
 if(!nodes.has(id))nodes.set(id,new Element(id));
 return nodes.get(id);
}
// Geometry checks can run with just Node. Use native text measurements for a PNG.
let createCanvas;
if(png) {
 try {
  const runtime=path.join(require('node:os').homedir(),'.cache','codex-runtimes','codex-primary-runtime','dependencies','node');
  const modulePath=require.resolve('@napi-rs/canvas',{paths:[__dirname,runtime]});
  ({createCanvas}=require(modulePath));
 }
 catch {throw new Error('PNG export needs @napi-rs/canvas. The HTML also offers Download overview (PNG).')}
}else{
 const drawing=new Proxy({measureText:t=>({width:String(t).length*8})},{get:(o,k)=>o[k]||(()=>{})});
 createCanvas=()=>({getContext:()=>drawing,style:{}});
}
nodes.set('turnCanvas',createCanvas(1,1));
get('compareGroup').value='with';
get('report-data').textContent=payload;
get('cohort').value=get('attemptScope').value='all';
get('turnDetail').querySelector=()=>({children:new Proxy([],{get:(_,i)=>({offsetTop:Number(i)*20})})});
const context=vm.createContext({
 document:{getElementById:get,querySelectorAll(){return []},createElement:t=>t==='canvas'?createCanvas(1,1):new Element()},
 Option:class{constructor(label,value){Object.assign(this,{label,value})}},
 URL,URLSearchParams,window:{addEventListener(){},devicePixelRatio:2},
 location:new URL('https://example.invalid/#sankey'),assert
});
const run=s=>vm.runInContext(s,context,{timeout:60000});
run(js(template));
const verify=function(){
 assert.equal(el('sankey').hidden,false);
 const matched=all.filter(a=>a.exchange?.matched===true);
 const paired=all.filter(a=>a.exchange?.paired===true);
 const firstView=matched.length?matched:paired.length?paired:d.dialogues.length?d.dialogues:all;
 assert.deepEqual(viewer.turnExamples.map(key).sort(),firstView.map(key).sort());
 if(matched.length)assert.equal(studies[defaultStudy].label,'Matched payer exchanges');
 for(const section of pages){openSection(section);assert.equal(el(section).hidden,false)}
 openSection('sankey');
 for(let k=0;k<studies.length;k++){
  if(!studies[k].cases.length && k!==2)continue;
  viewer=showTurnStudy(k);
  const {diagram,turnExamples,flowHeight,setTurnFocus,resetTurnFilters}=viewer;
  assert.equal(diagram.total,turnExamples.length);
  assert.equal(diagram.layers.length,4);
  assert.equal(new Set(turnExamples.map(key)).size,diagram.total);
  assert.equal(new Set(diagram.routes.flatMap(r=>r.ids)).size,diagram.total);
  if(k===2)assert.equal(diagram.total,c.failed);
  for(const layer of diagram.layers){
   assert.equal(layer.reduce((sum,node)=>sum+node.n,0),diagram.total);
   for(const [i,node] of layer.entries()){
    assert.ok(node.labelBox[0]+node.labelBox[2]<=1450,'Label overflows chart');
    assert.ok(node.y>=0 && node.y+node.h<=flowHeight);
    if(i)assert.ok(node.labelBox[1]>=layer[i-1].labelBox[1]+layer[i-1].labelBox[3],'Labels overlap');
   }
  }
  if(diagram.total){
   const route=diagram.routes[0];
   setTurnFocus({type:'path',id:route.id});
   assert.equal(viewer.getExamples().length,route.ids.length);
   assert.ok(viewer.getExamples().every(a=>JSON.stringify(a.flow)===route.id));
   const node=diagram.layers[2][0];
   setTurnFocus({type:'node',stage:2,key:node.key});
   assert.equal(viewer.getExamples().length,node.n);
   el('turnFilter').value=route.keys[1];el('turnFilter').onchange();
   assert.equal(viewer.diagram.total,turnExamples.filter(a=>a.flow[1]===route.keys[1]).length);
   resetTurnFilters();
   if(!studies[k].supplement){
    const flag=turnExamples.find(a=>caseFlags(a)?.length>1)?.flags?.[0]||turnExamples.map(caseFlags).find(f=>f?.length)?.[0];
    if(flag){
     el('failureFilter').value=flag;el('failureFilter').onchange();
     assert.equal(viewer.diagram.total,turnExamples.filter(a=>caseFlags(a)?.includes(flag)).length);
     resetTurnFilters();
    }
    if(k===2){
     el('ordinalFilter').value='retry';el('ordinalFilter').onchange();
     assert.equal(viewer.diagram.total,retries.length);
     if(retries.length){el('openTurnGroup').onclick();assert.equal(visibleRows.length,retries.length)}
     clearControls();openSection('sankey');resetTurnFilters();
    }
   }
  }
  el('turnFilter').value='__no_such_turn__';viewer.rebuildTurns();
  assert.equal(viewer.getExamples().length,0);
  resetTurnFilters();assert.equal(viewer.diagram.total,turnExamples.length);
 }
 for(const a of reviews.slice(0,3)){
  viewDetails(a);
  for(const i of a.pair)assert.ok(el('turnDetail').innerHTML.includes(esc(a.turns[i].text)));
 }
 for(const f of fieldSummary)assert.equal(f.supplied+f.blank+f.absent+f.unknown,c.failed);
 const child=qs.find(q=>q.parent && q.when && qs.some(p=>p.alias===q.parent&&!p.parent));
 if(child){
  setAnswer(child.parent,child.when);assert.ok(drawPath().has(child.alias));
  setAnswer(child.parent,'');assert.ok(!drawPath().has(child.alias));
 }
 viewer=showTurnStudy(defaultStudy);
};
run('('+verify.toString()+')()');
if(png){
 assert.notEqual(path.resolve(png),path.resolve(input));
 const image=run('reportOverview()');
 fs.writeFileSync(png,image.toBuffer('image/png'),{mode:0o600});
}
console.log('Checked six tabs, three filters, Sankey paths, evidence, retry counts and empty selections.');

