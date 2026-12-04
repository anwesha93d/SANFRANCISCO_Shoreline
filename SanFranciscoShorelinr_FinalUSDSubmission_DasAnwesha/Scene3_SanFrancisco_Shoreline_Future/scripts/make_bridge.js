const fs = require('fs');
const groups={steel:{p:[],f:[]},road:{p:[],f:[]},concrete:{p:[],f:[]},marking:{p:[],f:[]}};
function mesh(g,pts,faces){let a=groups[g], n=a.p.length; a.p.push(...pts); a.f.push(...faces.map(f=>f.map(i=>i+n)));}
function box(g,x,y,z,sx,sy,sz){let p=[]; for(let k of [-1,1])for(let j of [-1,1])for(let i of [-1,1])p.push([x+i*sx/2,y+j*sy/2,z+k*sz/2]); mesh(g,p,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]);}
function tube(g,a,b,r, sides=8){let d=b.map((v,i)=>v-a[i]),l=Math.hypot(...d); if(l<0.001)return; d=d.map(v=>v/l); let ref=Math.abs(d[2])<.9?[0,0,1]:[0,1,0]; let cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]; let u=cross(d,ref),ul=Math.hypot(...u);u=u.map(v=>v/ul);let v=cross(d,u),p=[]; for(let q of [a,b])for(let i=0;i<sides;i++){let t=2*Math.PI*i/sides;p.push(q.map((x,j)=>x+r*(u[j]*Math.cos(t)+v[j]*Math.sin(t))));}let f=[];for(let i=0;i<sides;i++)f.push([i,(i+1)%sides,(i+1)%sides+sides,i+sides]);f.push([...Array(sides).keys()].reverse(),[...Array(sides).keys()].map(i=>i+sides));mesh(g,p,f);}
// Dimensions are approximate meters. The bridge runs along X, with Z up.
box('road',0,0,66,2100,23,1.4);
for(let y of [-12.7,12.7]) box('steel',0,y,66,2100,2.4,1.5);
// Open side trusses, longitudinal chords, transverse floor beams and lateral bracing.
for(let y of [-14,14]){
  for(let z of [54,64]) box('steel',0,y,z,2100,1,1);
  for(let x=-1050;x<1050;x+=15){
    tube('steel',[x,y,54],[x+15,y,64],.42,8);
    tube('steel',[x,y,64],[x+15,y,54],.42,8);
    box('steel',x,y,59,0.7,0.8,10);
    box('steel',x+7.5,y,59,1.5,1,1.5);
  }
}
for(let x=-1050;x<=1050;x+=15){box('steel',x,0,64,1,28,1); if(x<1050){tube('steel',[x,-14,54],[x+15,14,54],.3,6);tube('steel',[x,14,54],[x+15,-14,54],.3,6);}}
for(let y of [-9,-5.4,-1.8,1.8,5.4,9])for(let x=-1150;x<1150;x+=24)box('marking',x,y,66.75,10,.17,.08);
// Approaches continue the roadway beyond the suspended deck at each end.
for(let side of [-1,1]){
  let cx=side*1110;
  box('road',cx,0,66,120,23,1.4);
  for(let y of [-12.7,12.7])box('steel',cx,y,66,120,2.4,1.5);
  for(let y of [-14,14]){
    for(let z of [54,64])box('steel',cx,y,z,120,1,1);
    for(let i=0;i<8;i++){
      let x=side*(1050+i*15), nx=side*(1050+(i+1)*15);
      tube('steel',[x,y,54],[nx,y,64],.42,8);
      tube('steel',[x,y,64],[nx,y,54],.42,8);
      box('steel',x,y,59,.7,.8,10);
    }
    for(let z of [67.4,68.4,69.5])box('steel',cx,Math.sign(y)*13.7,z,120,.18,.18);
    for(let i=1;i<=48;i++)box('steel',side*(1050+i*2.5),Math.sign(y)*13.7,68.4,.12,.14,2.2);
  }
  // Cross-frame closes the truss and links both sides at its termination.
  for(let x of [side*1050,side*1170]){
    for(let z of [54,64])box('steel',x,0,z,1,29,1);
    tube('steel',[x,-14,54],[x,14,64],.5,8);
    tube('steel',[x,14,54],[x,-14,64],.5,8);
  }
  box('concrete',side*1164,0,26,22,34,52);
  box('concrete',side*1164,0,53,26,38,4);
}
for(let x of [-640,640]){
  box('concrete',x,0,3,34,45,6); box('concrete',x,0,8,29,40,4);
  for(let y of [-13,13]){
    box('steel',x,y,118,8,7,216);
    for(let z=15;z<222;z+=9){box('steel',x,y,z,8.3,7.3,.35);}
    for(let dx of [-3.4,3.4])box('steel',x+dx,y,118,.4,7.5,216);
  }
  for(let z of [18,49,83,115,147,179,211]){
    box('steel',x,0,z,7,27,2.2);
    if(z<200){
      for(let dx of [-2.4,2.4]){
        tube('steel',[x+dx,-9.5,z+1],[x+dx,9.5,z+31],.65,8);
        tube('steel',[x+dx,9.5,z+1],[x+dx,-9.5,z+31],.65,8);
      }
      box('steel',x,0,z+16,7,3,3);
    }
  }
  box('steel',x,0,225,10,34,5);
  for(let y of [-13,13])box('steel',x,y,228,11,10,3);
}
function cableZ(x){let q=Math.abs(x); if(q<=640)return 78+146*(q/640)**2; let t=(q-640)/410; return 224-149*t+3*Math.sin(Math.PI*t);}
for(let y of [-15,15]){
  for(let x=-1050;x<1050;x+=5)tube('steel',[x,y,cableZ(x)],[x+5,y,cableZ(x+5)],1.15,12);
  for(let x=-1035;x<=1035;x+=15){let z=cableZ(x);if(z>69){
    for(let dx of [-.45,.45])tube('steel',[x+dx,y,67],[x+dx,y,z],.16,8);
    box('steel',x,y,z,2.2,2.6,1.4);
    box('steel',x,Math.sign(y)*14.5,66.6,2,2,1.3);
    tube('steel',[x,Math.sign(y)*14,64],[x,y,67],.35,8);
  }}
  for(let side of [-1,1]){
    // Carry the cable beyond the roadway end and into an anchorage outside the deck.
    let a=[side*1050,y,cableZ(side*1050)], b=[side*1110,Math.sign(y)*21,66];
    tube('steel',a,b,1.15,12);
    box('concrete',side*1110,Math.sign(y)*21,57,30,11,20);
    box('steel',side*1107,Math.sign(y)*20.7,67,5,4,2);
  }
}
// Pedestrian barriers, top and intermediate rails with closely spaced pickets.
for(let y of [-13.7,13.7]){
  for(let z of [67.4,68.4,69.5])box('steel',0,y,z,2100,.18,.18);
  for(let x=-1050;x<=1050;x+=2.5)box('steel',x,y,68.4,.12,.14,2.2);
  for(let x=-1050;x<=1050;x+=15)box('steel',x,y,68.4,.35,.35,2.7);
}
const fmt=n=>Number(n.toFixed(4)).toString();
for (const [name,g] of Object.entries(groups)) {
  if (g.p.some(p=>p.length!==3 || p.some(n=>!Number.isFinite(n))) ||
      g.f.some(f=>f.length<3 || f.some(i=>!Number.isInteger(i)||i<0||i>=g.p.length))) {
    throw new Error(`Invalid geometry in ${name}`);
  }
}
let s='#usda 1.0\n(\n    defaultPrim = "GoldenGateBridge"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n\ndef Xform "GoldenGateBridge"\n{\n';
const colors={steel:[.66,.16,.10],road:[.12,.13,.14],concrete:[.38,.37,.34],marking:[.86,.82,.65]};
s+='    def Scope "Materials"\n    {\n';for(let [name,c] of Object.entries(colors))s+=`        def Material "${name}"\n        {\n            token outputs:surface.connect = </GoldenGateBridge/Materials/${name}/Shader.outputs:surface>\n            def Shader "Shader"\n            {\n                uniform token info:id = "UsdPreviewSurface"\n                color3f inputs:diffuseColor = (${c.join(', ')})\n                float inputs:roughness = 0.65\n                token outputs:surface\n            }\n        }\n`;s+='    }\n';
for(let [name,g] of Object.entries(groups)){s+=`    def Mesh "${name}" (\n        prepend apiSchemas = ["MaterialBindingAPI"]\n    )\n    {\n        uniform token subdivisionScheme = "none"\n        point3f[] points = [${g.p.map(p=>'('+p.map(fmt).join(', ')+')').join(', ')}]\n        int[] faceVertexCounts = [${g.f.map(f=>f.length).join(', ')}]\n        int[] faceVertexIndices = [${g.f.flat().join(', ')}]\n        rel material:binding = </GoldenGateBridge/Materials/${name}>\n    }\n`;}
s+='}\n';fs.writeFileSync('Golden_Gate_Bridge_Connected.usda',s);console.log(Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,{vertices:v.p.length,faces:v.f.length}])));
