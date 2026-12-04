const fs=require('fs');
const path=require('path');
const out='San_Francisco_Skyline';fs.mkdirSync(out,{recursive:true});
const colors={stone:[.68,.64,.56],trim:[.82,.78,.69],brick:[.48,.28,.21],roof:[.22,.25,.26],glass:[.11,.24,.28],metal:[.14,.15,.14],wood:[.36,.22,.13],clock:[.91,.86,.72]};
let groups;
function reset(){groups=Object.fromEntries(Object.keys(colors).map(k=>[k,{p:[],f:[]}]));}
function mesh(g,p,f){let a=groups[g],n=a.p.length;a.p.push(...p);a.f.push(...f.map(face=>face.map(i=>i+n)));}
function box(g,x,y,z,sx,sy,sz){let p=[];for(let k of [-1,1])for(let j of [-1,1])for(let i of [-1,1])p.push([x+i*sx/2,y+j*sy/2,z+k*sz/2]);mesh(g,p,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]);}
function beam(g,a,b,r,n=8){let d=b.map((v,i)=>v-a[i]),l=Math.hypot(...d);if(!l)return;d=d.map(v=>v/l);let ref=Math.abs(d[2])<.9?[0,0,1]:[0,1,0];let cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];let u=cross(d,ref),m=Math.hypot(...u);u=u.map(v=>v/m);let v=cross(d,u),p=[];for(let q of [a,b])for(let i=0;i<n;i++){let t=i*2*Math.PI/n;p.push(q.map((x,j)=>x+r*(u[j]*Math.cos(t)+v[j]*Math.sin(t))));}let f=[];for(let i=0;i<n;i++)f.push([i,(i+1)%n,(i+1)%n+n,i+n]);f.push([...Array(n).keys()].reverse(),[...Array(n).keys()].map(i=>i+n));mesh(g,p,f);}
function roof(x,y,z,L,W,H){let p=[[x-L/2,y-W/2,z],[x+L/2,y-W/2,z],[x+L/2,y+W/2,z],[x-L/2,y+W/2,z],[x-L/2,y,z+H],[x+L/2,y,z+H]];mesh('roof',p,[[0,1,5,4],[3,4,5,2],[0,4,3],[1,2,5],[0,3,2,1]]);}
function windowFront(x,y,z,w,h,trim='trim') {let face=Math.sign(y)||1;box('glass',x,y,z,w,.12,h); for(let dx of [-w/2,w/2])box(trim,x+dx,y+face*.09,z,.14,.22,h+.2);for(let dz of [-h/2,h/2])box(trim,x,y+face*.09,z+dz,w+.2,.22,.14);box(trim,x,y+face*.1,z,.09,.2,h);box(trim,x,y+face*.1,z,w,.2,.09);}
function arch(x,y,z,r,mat='trim',thick=.13){for(let i=0;i<20;i++){let a=i*Math.PI/20,b=(i+1)*Math.PI/20;beam(mat,[x+r*Math.cos(a),y,z+r*Math.sin(a)],[x+r*Math.cos(b),y,z+r*Math.sin(b)],thick,8);}}
function cornice(x,y,z,L,W){for(let [dz,ex,h] of [[0,0,.35],[.35,.35,.3],[.65,.7,.25],[.9,1,.3]])box('trim',x,y,z+dz,L+ex,W+ex,h);}
function seams(L,W,z,H,step){for(let x=-L/2+1;x<L/2;x+=step){beam('metal',[x,-W/2,z],[x,0,z+H],.055,6);beam('metal',[x,0,z+H],[x,W/2,z],.055,6);}}
function save(name){let s='#usda 1.0\n(\n    defaultPrim = "Building"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "Building"\n{\n    def Scope "Materials"\n    {\n';for(let [n,c] of Object.entries(colors))s+=`        def Material "${n}" { token outputs:surface.connect = </Building/Materials/${n}/Shader.outputs:surface>\n            def Shader "Shader" { uniform token info:id = "UsdPreviewSurface"\n                color3f inputs:diffuseColor = (${c.join(', ')})\n                float inputs:roughness = 0.7\n                token outputs:surface }\n        }\n`;s+='    }\n';for(let [n,g] of Object.entries(groups)){if(!g.p.length)continue;for(const f of g.f)if(f.some(i=>i<0||i>=g.p.length))throw Error('Bad mesh');const num=x=>Number(x.toFixed(4));s+=`    def Mesh "${n}" (prepend apiSchemas = ["MaterialBindingAPI"]) {\n        uniform token subdivisionScheme = "none"\n        point3f[] points = [${g.p.map(p=>'('+p.map(num).join(', ')+')').join(', ')}]\n        int[] faceVertexCounts = [${g.f.map(f=>f.length).join(', ')}]\n        int[] faceVertexIndices = [${g.f.flat().join(', ')}]\n        rel material:binding = </Building/Materials/${n}>\n    }\n`; }s+='}\n';fs.writeFileSync(path.join(out,name+'.usda'),s);console.log(name,Object.values(groups).reduce((s,g)=>s+g.f.length,0));}
// Ferry terminal inspired by San Francisco's waterfront, modeled at approximate scale.
reset();box('stone',0,0,7.5,180,26,15);box('trim',0,0,1,182,28,2);box('trim',0,0,15.2,183,28,.8);roof(0,0,15.5,184,28,4);
for(let y of [-13.06,13.06])for(let x=-84;x<=84;x+=6){windowFront(x,y,8.5,3.6,7.5);box('trim',x-2.6,y,8,0.45,.6,13);box('trim',x,y,3,5.5,.5,.35);box('trim',x,y,13.5,5.5,.5,.35);}
for(let x of [-91,91])for(let y=-9;y<=9;y+=4.5){box('glass',x,y,8,0.14,2.9,7);box('trim',x,y,12,0.4,3.3,.4);}
box('stone',0,0,25,21,21,40);for(let z of [16,20,32,39,44])box('trim',0,0,z,22,22,1.2);for(let x of [-9,9])for(let y of [-10.7,10.7])box('trim',x,y,29,.8,.8,27);
for(let y of [-10.55,10.55]){let s=Math.sign(y);for(let x of [-5,0,5])windowFront(x,y,29,2.5,11);beam('clock',[0,y+s*.15,38],[0,y+s*.4,38],4.4,48);beam('metal',[0,y+s*.45,38],[0,y+s*.53,38],.18,12);beam('metal',[0,y+s*.55,38],[0,y+s*.55,40.8],.12);beam('metal',[0,y+s*.55,38],[2.2,y+s*.55,37],.12);for(let i=0;i<12;i++){let a=i*Math.PI/6;box('metal',Math.sin(a)*3.55,y+s*.58,38+Math.cos(a)*3.55,.24,.12,.24);}}
box('stone',0,0,46,17,17,4);roof(0,0,48,19,19,7);beam('metal',[0,0,55],[0,0,60],.18);
// Deep arcades, keystones, stair entrances and projecting entablatures.
for(let y of [-13.35,13.35]){let sign=Math.sign(y);for(let x=-84;x<=84;x+=6){
  arch(x,y,11.7,1.8,'trim',.17);box('trim',x,y,13.55,.48,.5,.65);
  for(let dx of [-2.6,2.6]){box('trim',x+dx,y,7.7,.35,.55,12.5);box('trim',x+dx,y,13.7,.7,.7,.5);box('trim',x+dx,y,1.7,.7,.7,.5);}
  for(let dz of [5,8,11])box('metal',x,y+sign*.16,dz,3.5,.12,.075);
}
for(let x of [-72,-36,0,36,72]){box('metal',x,y+sign*.22,3,3.4,.25,4.5);box('glass',x,y+sign*.38,3,2.9,.08,3.8);box('trim',x,y+sign*.5,5.35,4.2,.65,.5);for(let j=0;j<3;j++)box('stone',x,y+sign*(.8+j*.8),.12+j*.18,5,1.2,.24);}
}
cornice(0,0,15.1,183,28);seams(184,28,15.5,4,3);
// Clock tower: banding, decorative pilasters, corner caps and extra clocks.
for(let y of [-10.7,10.7]){let s=Math.sign(y);for(let x of [-8,-4,4,8]){box('trim',x,y+s*.2,28,.35,.45,21);box('trim',x,y+s*.3,18,.65,.65,.6);box('trim',x,y+s*.3,38,.65,.65,.6);}arch(0,y+s*.5,38,4.6,'trim',.12);}
for(let x of [-10.7,10.7]){let s=Math.sign(x);beam('clock',[x+s*.1,0,38],[x+s*.35,0,38],4.1,48);beam('metal',[x+s*.4,0,38],[x+s*.4,0,40.5],.1);beam('metal',[x+s*.4,0,38],[x+s*.4,2,37],.1);}
cornice(0,0,43,21,21);cornice(0,0,47,18,18);for(let x of [-8,8])for(let y of [-8,8]){box('trim',x,y,49,1.4,1.4,3);roof(x,y,50.5,1.8,1.8,1.3);}
save('Ferry_Terminal_Inspired');
// Two-story masonry waterfront warehouse; every facade window has frames and mullions.
reset();box('brick',0,0,8,50,22,16);box('stone',0,0,.5,51,23,1);box('trim',0,0,16,51,23,.7);roof(0,0,16.2,52,24,3);
for(let y of [-11.07,11.07]){for(let x=-21;x<=21;x+=4.2){for(let z of [4.4,10.7])windowFront(x,y,z,2.6,4.5);box('trim',x,y,1.8,3,.4,.25);}for(let z of [7.5,14.6])box('stone',0,y,z,50,.35,.35);}
for(let x of [-24,24])for(let y of [-10,10])box('stone',x,y,8,1.2,1.2,16);
for(let y=-8;y<=8;y+=4){box('glass',25.06,y,9,.12,2.7,4.2);box('trim',25.1,y,11.3,.3,3,.25);}
for(let x of [-16,0,16]){box('metal',x,-11.5,2.7,3,.2,5.2);box('wood',x,-12.8,5.4,4,3,.22);for(let q of [-1.8,1.8])beam('metal',[x+q,-11.2,4.9],[x+q,-14,5.4],.1);}
for(let y of [-11.2,11.2]){for(let x=-21;x<=21;x+=4.2){for(let z of [6.7,13]){arch(x,y,z,1.3,'stone',.11);box('stone',x,y,z+1.35,.4,.35,.45);}for(let z of [2,8.3])box('stone',x,y,z,3,.42,.24);}for(let x=-24;x<=24;x+=1.2)box('trim',x,y,15.8,.35,.55,.6);}
cornice(0,0,15.8,51,23);seams(52,24,16.2,3,2.2);
for(let x of [-19,17]){box('brick',x,3,20,2.3,2.3,6);box('stone',x,3,23,2.7,2.7,.5);}
// Iron fire escape adds a recognisable industrial silhouette.
for(let z of [7.8,13.8]){box('metal',10,-13,z,9,3.5,.18);for(let x of [5.7,14.3])for(let y of [-14.6,-11.5])box('metal',x,y,z+1,.1,.1,2);box('metal',10,-14.6,z+2,9,.12,.12);for(let x=6;x<14;x+=.8)box('metal',x,-14.6,z+1,.07,.07,2);}
for(let i=0;i<14;i++)box('metal',5.5+i*.6,-13.3,7.9+i*.42,.7,1,.08);
save('Brick_Waterfront_Warehouse');
// Gabled pier shed with repeated structural frames, glazing and boardwalk.
reset();box('stone',0,0,.4,64,28,.8);box('wood',0,0,1,60,24,.4);for(let x=-29;x<=29;x+=1)box('wood',x,0,1.22,.025,24,.05);box('stone',0,0,5.6,58,20,8.8);roof(0,0,10,60,22,5);
for(let y of [-10.05,10.05]){for(let x=-27;x<=27;x+=4.5){windowFront(x,y,6.1,3.2,5.5);box('trim',x-2.1,y,5.5,.3,.35,9);}}
for(let x of [-29.05,29.05]){for(let y of [-7,-3.5,0,3.5,7]){box('glass',x,y,6,.12,2.4,5);box('trim',x,y,8.7,.3,2.8,.25);}for(let y of [-10,10])box('trim',x,y,5.5,.4,.4,9);}
for(let x=-28;x<=28;x+=7)for(let y of [-12,12]){beam('wood',[x,y,-3],[x,y,1],.4,10);box('metal',x,y,-.4,.9,.9,.2);}
seams(60,22,10,5,1.4);
for(let y of [-10.2,10.2]){for(let x=-27;x<=27;x+=4.5){box('trim',x,y,9.3,3.5,.35,.3);for(let z of [4,6,8])box('metal',x,y+Math.sign(y)*.1,z,3.1,.12,.08);}for(let x=-25;x<=25;x+=10){box('metal',x,y+Math.sign(y)*.2,3,3.2,.2,4.7);for(let z=1;z<5;z+=.35)box('trim',x,y+Math.sign(y)*.36,z,3,.09,.06);}}
for(let x=-25;x<=25;x+=10)for(let y of [-11.2,11.2]){beam('metal',[x,y,1.2],[x,y,2.4],.18);box('metal',x,y,2.5,.8,.45,.15);}
save('Pier_Shed');
let stage=`#usda 1.0\n(\n    defaultPrim = "Waterfront"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "Waterfront"\n{\n    def Xform "FerryTerminal" (prepend references = @./Ferry_Terminal_Inspired.usda@) { double3 xformOp:translate = (0, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n    def Xform "Warehouse" (prepend references = @./Brick_Waterfront_Warehouse.usda@) { double3 xformOp:translate = (-135, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n    def Xform "PierShed" (prepend references = @./Pier_Shed.usda@) { double3 xformOp:translate = (145, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"] }\n}\n`;fs.writeFileSync(path.join(out,'Waterfront_Collection.usda'),stage);
// USDA declarations are newline-terminated, including those inside braces.
for(const f of fs.readdirSync(out).filter(f=>f.endsWith('.usda'))) {
  const p=path.join(out,f);fs.writeFileSync(p,fs.readFileSync(p,'utf8').replace(/\{ /g,'{\n    ').replace(/ \}/g,'\n    }'));
}

// An independent, editable skyline massing scene, inspired by downtown SF.
reset();
box('stone',0,320,-2,1100,700,4);
// Embarcadero roadway, sidewalks and lane markings.
box('roof',0,40,.1,1100,22,.2);
for(let x=-535;x<535;x+=22)box('clock',x,40,.24,10,.18,.03);
for(let y of [27,53])box('trim',0,y,.15,1100,4,.3);
// Build individual facades with physical window recess surrounds and fins.
function tower(x,y,w,d,h,wall,step=4){
  box(wall,x,y,h/2,w,d,h);box('trim',x,y,1,w+1,d+1,2);
  for(let side of [-1,1]){
    for(let xx=-w/2+step/2;xx<w/2-1;xx+=step){
      for(let z=5;z<h-2;z+=3.5)box('glass',x+xx,y+side*(d/2+.07),z,step*.7,.12,2.6);
      box('metal',x+xx+step*.4,y+side*(d/2+.15),h/2,.14,.2,h-3);
    }
    for(let z=3;z<h;z+=3.5)box('trim',x,y+side*(d/2+.18),z,w,.22,.12);
    for(let yy=-d/2+step/2;yy<d/2-1;yy+=step)for(let z=5;z<h-2;z+=3.5)box('glass',x+side*(w/2+.07),y+yy,z,.12,step*.7,2.6);
  }
  box('trim',x,y,h,w+1,d+1,.8);box('roof',x,y,h+1,w*.65,d*.6,1.3);
}
const buildings=[[-480,150,55,45,95,'brick'],[-400,155,60,50,120,'stone'],[-320,150,50,42,80,'brick'],[-245,155,50,46,125,'stone'],[-160,150,55,45,105,'brick'],[-75,150,56,45,82,'stone'],[25,155,55,50,118,'stone'],[110,150,52,44,92,'brick'],[195,150,56,48,140,'stone'],[280,155,53,45,105,'stone'],[360,150,60,50,85,'brick'],[450,155,60,48,125,'stone'],[-480,250,65,54,140,'stone'],[-385,250,60,48,170,'brick'],[-285,255,66,54,195,'stone'],[-185,250,60,53,145,'stone'],[-80,260,65,55,190,'stone'],[40,255,62,55,145,'brick'],[150,255,56,48,185,'stone'],[265,255,60,55,160,'stone'],[370,250,60,50,195,'stone'],[470,255,65,55,140,'brick'],[-450,390,64,55,170,'stone'],[-330,390,70,60,200,'stone'],[-210,385,64,54,155,'brick'],[-80,400,60,52,160,'stone'],[80,390,60,50,180,'stone'],[205,400,60,50,155,'brick'],[345,385,62,55,165,'stone'],[465,380,66,54,135,'stone']];
for(let b of buildings)tower(...b);
// Tapered Transamerica-inspired tower with a visible pointed crown.
function frustum(x,y,z0,z1,w0,d0,w1,d1,mat){let p=[];for(let [z,w,d] of [[z0,w0,d0],[z1,w1,d1]])for(let [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]])p.push([x+a*w/2,y+b*d/2,z]);mesh(mat,p,[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]);}
frustum(-130,305,0,238,60,60,4,4,'trim');frustum(-130,305,238,260,4,4,.1,.1,'metal');
for(let z=8;z<235;z+=5){let w=60*(1-z/238)+4*(z/238);for(let i=-3;i<=3;i++){let xx=i*w/9;box('glass',-130+xx,305-w/2-.08,z,Math.max(.3,w/14),.16,2.6);box('glass',-130+xx,305+w/2+.08,z,Math.max(.3,w/14),.16,2.6);}}
// Rounded, vertically articulated Salesforce-inspired tower.
function roundTower(x,y,r,h){let n=40,p=[],faces=[];for(let j=0;j<=20;j++){let z=h*j/20,rr=r*(1-.12*(j/20)**4);for(let i=0;i<n;i++){let a=2*Math.PI*i/n;p.push([x+rr*Math.cos(a),y+rr*Math.sin(a),z]);}}for(let j=0;j<20;j++)for(let i=0;i<n;i++){let a=j*n+i,b=j*n+(i+1)%n;faces.push([a,b,b+n,a+n]);}faces.push([...Array(n).keys()].reverse(),[...Array(n).keys()].map(i=>i+20*n));mesh('glass',p,faces);for(let i=0;i<n;i++){let a=2*Math.PI*i/n;beam('metal',[x+r*Math.cos(a),y+r*Math.sin(a),2],[x+r*.88*Math.cos(a),y+r*.88*Math.sin(a),h],.17,6);}for(let z=4;z<h;z+=4){let rr=r*(1-.12*(z/h)**4);for(let i=0;i<n;i++){let a=2*Math.PI*i/n,b=2*Math.PI*(i+1)/n;beam('trim',[x+rr*Math.cos(a),y+rr*Math.sin(a),z],[x+rr*Math.cos(b),y+rr*Math.sin(b),z],.07,6);}}}
roundTower(90,330,29,280);
save('Skyline_Buildings');
// Fix newline-terminated USDA statements in the new asset.
{const p=path.join(out,'Skyline_Buildings.usda');fs.writeFileSync(p,fs.readFileSync(p,'utf8').replace(/\{ /g,'{\n    ').replace(/ \}/g,'\n    }'));}
let scene=`#usda 1.0\n(\n    defaultPrim = "City"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "City"\n{\n    def Xform "Skyline" (prepend references = @./Skyline_Buildings.usda@)\n    {\n    }\n    def Xform "FerryTerminal" (prepend references = @./Ferry_Terminal_Inspired.usda@)\n    {\n    }\n    def Xform "Warehouse" (prepend references = @./Brick_Waterfront_Warehouse.usda@)\n    {\n        double3 xformOp:translate = (-150, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"]\n    }\n    def Xform "PierShed" (prepend references = @./Pier_Shed.usda@)\n    {\n        double3 xformOp:translate = (150, 0, 0)\n        uniform token[] xformOpOrder = ["xformOp:translate"]\n    }\n}\n`;
fs.writeFileSync(path.join(out,'Skyline_Source.usda'),scene);
