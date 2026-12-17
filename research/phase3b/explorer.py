"""Embed the recorded trees and step trajectories in a standalone HTML file."""

import json
from pathlib import Path

runs = []
for f in sorted(Path("traces").glob("*.json")):
    d = json.loads(f.read_text())
    runs.append(
        {
            k: d[k]
            for k in (
                "n",
                "method",
                "root",
                "ub",
                "lb",
                "elapsed",
                "status",
                "tree",
                "trajectory",
                "pricing",
                "nodes",
                "probes",
                "cut_s",
                "sop_s",
                "rss",
            )
        }
    )
assert len(runs) == 62
html = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Recorded rail search trees and bounds</title>
<style>
body{margin:4% auto;max-width:1120px;padding:0 22px;font:16px/1.5 system-ui;color:#142f46;background:#f4f7f8}
h1{font-size:30px;margin:.3em 0}h2{font-size:18px}small{color:#007566;letter-spacing:1.5px;font-weight:700}
label{display:inline-block;margin:12px 20px 10px 0}select{font:inherit;margin-left:8px;color:#15314a;background:white;border:1px solid #9eb6c7;padding:6px;border-radius:5px}
main{display:grid;grid-template-columns:1fr 1fr;gap:16px}article{background:white;padding:4px 18px 16px;border:1px solid #d8e2e7;border-radius:10px}p{color:#496174}
#summary{font-variant-numeric:tabular-nums;padding:14px 0 19px}svg{width:100%;display:block}text{font-family:system-ui;fill:#163653;font-size:13px;text-anchor:middle}
table{background:white;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:6px 18px;border-bottom:1px solid #dee6eb;text-align:right}
@media(max-width:760px){main{grid-template-columns:1fr}body{font-size:14px}}
</style>
<small>RAIL OPERATIONS &nbsp; / &nbsp; PHASE 3B</small>
<h1>Recorded search trees and bound trajectories</h1>
<label>Trains<select id="size"></select></label><label>Method<select id="method"></select></label>
<div id="summary"></div>
<main><article><h2>Search nodes · delay in minutes</h2><div id="tree"></div><p id="note"></p></article>
<article><h2>Global bounds · delay in minutes</h2><div id="plot"></div>
<p><b style="color:#007565">Lower bound</b> &nbsp; <b style="color:#ae4237">Feasible upper bound</b><br>Elapsed solve time in milliseconds. The feasible convoy was available from the start.</p></article></main>
<p id="effort"></p>
<details><summary>Recorded improvements</summary><table><thead><tr><th>Time (ms)</th><th>Lower (min)</th><th>Upper (min)</th></tr></thead><tbody id="events"></tbody></table></details>
<script>
const runs=DATA, $=id=>document.getElementById(id), fmt=x=>+x.toFixed(3);
const labels={bp:"Traditional branch-and-price",strong:"Strong branching",clique:"Clique cuts",wheel:"Clique, odd-hole and wheel cuts",exact_sop:"Exact SOP DP",weak_sop:"Relaxed SOP · p = 1",sop:"Relaxed SOP · p = n − 1",combined:"Cuts plus relaxed SOP",split:"Linear split",joint:"Joint-state DP",milp:"Compact MILP"};
const sz=$('size'),method=$('method');
for(let n of [2,4,6,8,12,16]) sz.add(new Option(n,n));
sz.value=4;
function options(){
 let prev=method.value;method.innerHTML='';
 for(let [k,name] of Object.entries(labels)) if(runs.some(d=>d.n==sz.value&&d.method===k)) method.add(new Option(name,k));
 method.value=Array.from(method.options).some(x=>x.value===prev)?prev:'bp';render()
}
const text=(x,y,s)=>'<text x="'+x+'" y="'+y+'">'+s+'</text>';
const line=(a,b,c,d,color)=>'<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" stroke-width="1.5"/>';
const svg=s=>'<svg viewBox="0 0 500 275">'+s+'</svg>';
function render(){
 let d=runs.find(r=>r.n==sz.value&&r.method===method.value), tr=d.tree;
 $('summary').innerHTML='<b>'+d.status.replace('_',' ')+'</b> &nbsp; · &nbsp; Root '+fmt(d.root*10)+' &nbsp; · &nbsp; Final interval ['+fmt(d.lb*10)+', '+d.ub*10+'] min &nbsp; · &nbsp; Gap '+fmt(100*(1-d.lb/d.ub))+'% &nbsp; · &nbsp; '+d.nodes+' processed nodes &nbsp; · &nbsp; '+d.probes+' probes';
 let graph='';
 function visit(j,x,y,dx){
   let node=tr[j],s=node.status;
   if(node.split){
     let [i,k,t]=node.split,section=(i%2?['YB','XY','AX']:['AX','XY','YB'])[k];
     s=(i%2?'W':'E')+(1+Math.floor(i/2))+' on '+section+' at '+(t*10)+'?'
   }else s=node.status==='bound'?'Pruned after probe':'Fathomed';
   tr.forEach((v,k)=>{if(v.parent===j){
     let z=x+(v.side?dx:-dx);
     graph+=line(x,y+24,z,y+76,'#8ba7ba')+text((x+z)/2+(v.side?16:-16),y+54,v.side?'Yes':'No');
     visit(k,z,y+100,dx/2)
   }});
   graph+='<rect x="'+(x-60)+'" y="'+(y-20)+'" width="120" height="46" rx="7" fill="'+(node.split?'#e1edf9':'#dff3ea')+'"/>'+text(x,y-3,'#'+j+'  ·  '+fmt(node.lb/1e7))+text(x,y+15,s)
 }
 if(tr.length)visit(0,250,35,124);
 $('tree').innerHTML=tr.length?svg(graph):'';
 $('note').textContent=tr.length?'The labels come from the branch-and-price trace. Each displayed split tests a section entry at a specific minute.':d.method==='milp'?'HiGHS reports a node count and global bound events. Its log does not give a parent for every processed node.':'The joint-state DP advances by time layers. It has no branching tree.';
 let x=t=>55+421*t/d.elapsed,y=v=>230-197*v/d.ub,plot='';
 for(let k=0;k<=4;k++){
   plot+=line(55,y(d.ub*k/4),476,y(d.ub*k/4),'#d5dfe5')+text(27,y(d.ub*k/4)+4,fmt(10*d.ub*k/4))+text(x(d.elapsed*k/4),254,fmt(d.elapsed*250*k))
 }
 for(let i of [2,1]){
   let last=d.trajectory[0][i],points='55,'+y(last);
   for(let e of d.trajectory){points+=' '+x(e[0])+','+y(last)+' '+x(e[0])+','+y(e[i]);last=e[i]}
   plot+='<polyline fill="none" stroke="'+(i===1?'#007565':'#ae4237')+'" stroke-width="2.6" points="'+points+'"/>'
 }
 $('plot').innerHTML=svg(plot);
 $('effort').textContent='Solve '+fmt(d.elapsed*1000)+' ms   ·   '+d.pricing+' train pricing calls   ·   Cut separation '+fmt(d.cut_s*1000)+' ms   ·   SOP '+fmt(d.sop_s*1000)+' ms   ·   Peak RSS '+fmt(d.rss)+' MiB';
 $('events').innerHTML=d.trajectory.map(([t,l,u])=>'<tr><td>'+fmt(t*1000)+'</td><td>'+fmt(l*10)+'</td><td>'+fmt(u*10)+'</td></tr>').join('')
}
sz.onchange=options;method.onchange=render;options()
</script></html>"""
Path("figures/search.html").write_text(
    html.replace("DATA", json.dumps(runs, separators=(",", ":")))
)
