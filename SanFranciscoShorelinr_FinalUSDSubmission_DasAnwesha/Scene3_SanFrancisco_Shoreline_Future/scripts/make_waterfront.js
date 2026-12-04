const fs=require('fs');
const path=require('path');
const out='San_Francisco_Waterfront';fs.mkdirSync(out,{recursive:true});
const colors={stone:[.68,.64,.56],trim:[.82,.78,.69],brick:[.48,.28,.21],roof:[.22,.25,.26],glass:[.11,.24,.28],metal:[.14,.15,.14],wood:[.36,.22,.13],clock:[.91,.86,.72]};
let groups;
function reset(){groups=Object.fromEntries(Object.keys(colors).map(k=>[k,{p:[],f:[]}]));}
function mesh(g,p,f){let a=groups[g],n=a.p.length;a.p.push(...p);a.f.push(...f.map(face=>face.map(i=>i+n)));}
function box(g,x,y,z,sx,sy,sz){let p=[];for(let k of [-1,1])for(let j of [-1,1])for(let i of [-1,1])p.push([x+i*sx/2,y+j*sy/2,z+k*sz/2]);mesh(g,p,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]);}
function beam(g,a,b,r,n=8){let d=b.map((v,i)=>v-a[i]),l=Math.hypot(...d);if(!l)return;d=d.map(v=>v/l);let ref=Math.abs(d[2])<.9?[0,0,1]:[0,1,0];let cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];let u=cross(d,ref),m=Math.hypot(...u);u=u.map(v=>v/m);let v=cross(d,u),p=[];for(let q of [a,b])for(let i=0;i<n;i++){let t=i*2*Math.PI/n;p.push(q.map((x,j)=>x+r*(u[j]*Math.cos(t)+v[j]*Math.sin(t))));}let f=[];for(let i=0;i<n;i++)f.push([i,(i+1)%n,(i+1)%n+n,i+n]);f.push([...Array(n).keys()].reverse(),[...Array(n).keys()].map(i=>i+n));mesh(g,p,f);}
function roof(x,y,z,L,W,H){let p=[[x-L/2,y-W/2,z],[x+L/2,y-W/2,z],[x+L/2,y+W/2,z],[x-L/2,y+W/2,z],[x-L/2,y,z+H],[x+L/2,y,z+H]];mesh('roof',p,[[0,1,5,4],[3,4,5,2],[0,4,3],[1,2,5],[0,3,2,1]]);}
function windowFront(x,y,z,w,h,trim='trim') {box('glass',x,y,z,w,.12,h); for(let dx of [-w/2,w/2])box(trim,x+dx,y-.09,z,.14,.22,h+.2);for(let dz of [-h/2,h/2])box(trim,x,y-.09,z+dz,w+.2,.22,.14);box(trim,x,y-.1,z,.09,.2,h);box(trim,x,y-.1,z,w,.2,.09);}
function save(name){let s='#usda 1.0\n(\n    defaultPrim = "Building"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "Building"\n{\n    def Scope "Materials"\n    {\n';for(let [n,c] of Object.entries(colors))s+=`        def Material "${n}" { token outputs:surface.connect = </Building/Materials/${n}/Shader.outputs:surface>\n            def Shader "Shader" { uniform token info:id = "UsdPreviewSurface"\n                color3f inputs:diffuseColor = (${c.join(', ')})\n                float inputs:roughness = 0.7\n                token outputs:surface }\n        }\n`;s+='    }\n';for(let [n,g] of Object.entries(groups)){if(!g.p.length)continue;for(const f of g.f)if(f.some(i=>i<0||i>=g.p.length))throw Error('Bad mesh');const num=x=>Number(x.toFixed(4));s+=`    def Mesh "${n}" (prepend apiSchemas = ["MaterialBindingAPI"]) {\n        uniform token subdivisionScheme = "none"\n        point3f[] points = [${g.p.map(p=>'('+p.map(num).join(', ')+')').join(', ')}]\n        int[] faceVertexCounts = [${g.f.map(f=>f.length).join(', ')}]\n        int[] faceVertexIndices = [${g.f.flat().join(', ')}]\n        rel material:binding = </Building/Materials/${n}>\n    }\n`; }s+='}\n';fs.writeFileSync(path.join(out,name+'.usda'),s);console.log(name,Object.values(groups).reduce((s,g)=>s+g.f.length,0));}
// Ferry terminal inspired by San Francisco's waterfront, modeled at approximate scale.
reset();box('stone',0,0,7.5,180,26,15);box('trim',0,0,1,182,28,2);box('trim',0,0,15.2,183,28,.8);roof(0,0,15.5,184,28,4);
for(let y of [-13.06,13.06])for(let x=-84;x<=84;x+=6){windowFront(x,y,8.5,3.6,7.5);box('trim',x-2.6,y,8,0.45,.6,13);box('trim',x,y,3,5.5,.5,.35);box('trim',x,y,13.5,5.5,.5,.35);}
for(let x of [-91,91])for(let y=-9;y<=9;y+=4.5){box('glass',x,y,8,0.14,2.9,7);box('trim',x,y,12,0.4,3.3,.4);}
box('stone',0,0,25,21,21,40);for(let z of [16,20,32,39,44])box('trim',0,0,z,22,22,1.2);for(let x of [-9,9])for(let y of [-10.7,10.7])box('trim',x,y,29,.8,.8,27);
for(let y of [-10.55,10.55]){for(let x of [-5,0,5])windowFront(x,y,29,2.5,11);beam('clock',[0,y-0.15,38],[0,y-0.4,38],4.4,48);beam('metal',[0,y-.45,38],[0,y-.53,38],.18,12);beam('metal',[0,y-.55,38],[0,y-.55,40.8],.12);beam('metal',[0,y-.55,38],[2.2,y-.55,37],.12);for(let i=0;i<12;i++){let a=i*Math.PI/6;box('metal',Math.sin(a)*3.55,y-.58,38+Math.cos(a)*3.55,.24,.12,.24);}}
box('stone',0,0,46,17,17,4);roof(0,0,48,19,19,7);beam('metal',[0,0,55],[0,0,60],.18);save('Ferry_Terminal_Inspired');
// Two-story masonry waterfront warehouse; every facade window has frames and mullions.
reset();box('brick',0,0,8,50,22,16);box('stone',0,0,.5,51,23,1);box('trim',0,0,16,51,23,.7);roof(0,0,16.2,52,24,3);
for(let y of [-11.07,11.07]){for(let x=-21;x<=21;x+=4.2){for(let z of [4.4,10.7])windowFront(x,y,z,2.6,4.5);box('trim',x,y,1.8,3,.4,.25);}for(let z of [7.5,14.6])box('stone',0,y,z,50,.35,.35);}
for(let x of [-24,24])for(let y of [-10,10])box('stone',x,y,8,1.2,1.2,16);
for(let y=-8;y<=8;y+=4){box('glass',25.06,y,9,.12,2.7,4.2);box('trim',25.1,y,11.3,.3,3,.25);}
for(let x of [-16,0,16]){box('metal',x,-11.5,2.7,3,.2,5.2);box('wood',x,-12.8,5.4,4,3,.22);for(let q of [-1.8,1.8])beam('metal',[x+q,-11.2,4.9],[x+q,-14,5.4],.1);}
save('Brick_Waterfront_Warehouse');
// Gabled pier shed with repeated structural frames, glazing and boardwalk.
reset();box('stone',0,0,.4,64,28,.8);box('wood',0,0,1,60,24,.4);for(let x=-29;x<=29;x+=1)box('wood',x,0,1.22,.025,24,.05);box('stone',0,0,5.6,58,20,8.8);roof(0,0,10,60,22,5);
for(let y of [-10.05,10.05]){for(let x=-27;x<=27;x+=4.5){windowFront(x,y,6.1,3.2,5.5);box('trim',x-2.1,y,5.5,.3,.35,9);}}
for(let x of [-29.05,29.05]){for(let y of [-7,-3.5,0,3.5,7]){box('glass',x,y,6,.12,2.4,5);box('trim',x,y,8.7,.3,2.8,.25);}for(let y of [-10,10])box('trim',x,y,5.5,.4,.4,9);}
for(let x=-28;x<=28;x+=7)for(let y of [-12,12]){beam('wood',[x,y,-3],[x,y,1],.4,10);box('metal',x,y,-.4,.9,.9,.2);}
save('Pier_Shed');
let stage=`#usda 1.0\n(\n    defaultPrim = "Waterfront"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "Waterfront"\n{\n    def Xform "FerryTerminal" (prepend references = @./Ferry_Terminal_Inspired.usda@) { double3 xformOp:translate = (0, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n    def Xform "Warehouse" (prepend references = @./Brick_Waterfront_Warehouse.usda@) { double3 xformOp:translate = (-135, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n    def Xform "PierShed" (prepend references = @./Pier_Shed.usda@) { double3 xformOp:translate = (145, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n}\n`;fs.writeFileSync(path.join(out,'Waterfront_Collection.usda'),stage);
// USDA declarations are newline-terminated, including those inside braces.
for(const f of fs.readdirSync(out).filter(f=>f.endsWith('.usda'))) {
  const p=path.join(out,f);fs.writeFileSync(p,fs.readFileSync(p,'utf8').replace(/\{ /g,'{\n    ').replace(/ \}/g,'\n    }'));
}
