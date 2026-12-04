const fs = require('fs');
let a = ['#usda 1.0','(','    defaultPrim = "ModernOverlook"','    metersPerUnit = 0.01','    upAxis = "Y"',')','','def Xform "ModernOverlook"','{'];
const mats={deck:[0.67,0.61,0.52],edge:[0.26,0.28,0.28],steel:[0.58,0.62,0.62],wood:[0.39,0.22,0.12],soil:[0.14,0.11,0.08],green:[0.19,0.32,0.14],light:[0.95,0.75,0.38]};
let ind=1;
const line=s=>a.push('    '.repeat(ind)+s);
function group(n,f){line(`def Xform "${n}" {`);ind++;f();ind--;line('}');}
function cube(n,p,s,c){line(`def Cube "${n}" {`);ind++;line('double size = 1');line(`color3f[] primvars:displayColor = [(${mats[c].join(', ')})]`);line(`double3 xformOp:translate = (${p.join(', ')})`);line(`double3 xformOp:scale = (${s.join(', ')})`);line('uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]');ind--;line('}');}
function cyl(n,p,r,h,c){line(`def Cylinder "${n}" {`);ind++;line('uniform token axis = "Y"');line(`double radius = ${r}`);line(`double height = ${h}`);line(`color3f[] primvars:displayColor = [(${mats[c].join(', ')})]`);line(`double3 xformOp:translate = (${p.join(', ')})`);line('uniform token[] xformOpOrder = ["xformOp:translate"]');ind--;line('}');}
group('MovingAssembly',()=>{
 cube('DeckStructure',[0,-12,0],[700,24,400],'edge');
 cube('DeckPaving',[0,1,0],[690,4,390],'deck');
 for(let x=-300,i=0;x<=300;x+=50,i++)cube(`PavingJointX_${i}`,[x,3.1,0],[0.8,0.25,390],'edge');
 for(let z=-150,i=0;z<=150;z+=50,i++)cube(`PavingJointZ_${i}`,[0,3.2,z],[690,0.25,0.8],'edge');
 group('Railings',()=>{
  for(const [side,z] of [['Front',-195],['Rear',195]]){
   for(let x=-340,i=0;x<=340;x+=68,i++)cyl(`${side}_Post_${i}`,[x,55,z],2.5,105,'steel');
   for(const [n,y] of [['Top',108],['Mid',65],['Lower',28]])cube(`${side}_${n}`,[0,y,z],[685,4,4],'steel');
  }
  for(let z=-195,i=0;z<=195;z+=65,i++)cyl(`LeftPost_${i}`,[-345,55,z],2.5,105,'steel');
  for(const [n,y] of [['Top',108],['Mid',65],['Lower',28]])cube(`Left_${n}`,[-345,y,0],[4,4,390],'steel');
  for(const [i,z] of [-195,-135,135,195].entries())cyl(`EntryPost_${i}`,[345,55,z],2.5,105,'steel');
  for(const [i,z] of [-165,165].entries())for(const [n,y] of [['Top',108],['Mid',65],['Lower',28]])cube(`EntryRail_${i}_${n}`,[345,y,z],[4,4,60],'steel');
 });
 group('Furniture',()=>{
  for(const [i,x] of [-190,80].entries()){
   cube(`BenchSeat_${i}`,[x,48,-65],[130,7,42],'wood');
   cube(`BenchBack_${i}`,[x,77,-82],[130,55,6],'wood');
   for(const [j,dx] of [-50,50].entries())cube(`BenchLeg_${i}_${j}`,[x+dx,25,-65],[7,46,7],'steel');
  }
  for(const [i,x] of [-240,175].entries()){
   cube(`Planter_${i}`,[x,28,100],[100,52,55],'wood');
   cube(`Soil_${i}`,[x,55,100],[90,3,45],'soil');
   for(let j=0;j<7;j++){const dx=(j-3)*12;cube(`Plant_${i}_${j}`,[x+dx,73+(j%3)*4,100+(j%2?7:-7)],[4,32+(j%3)*8,4],'green');}
  }
 });
 group('Lighting',()=>{for(const [i,p] of [[-310,-155],[310,-155],[-310,155],[310,155]].entries()){
  cyl(`LightPost_${i}`,[p[0],65,p[1]],4,125,'edge');cube(`Lamp_${i}`,[p[0],135,p[1]],[16,17,16],'light');cube(`LampCap_${i}`,[p[0],145,p[1]],[19,3,19],'edge');
 }});
});
group('FixedGuidePiles',()=>{for(const [i,p] of [[-240,-120],[240,-120],[-240,120],[240,120]].entries()){
 cyl(`Pile_${i}`,[p[0],-115,p[1]],18,230,'steel');cyl(`Collar_${i}`,[p[0],-28,p[1]],23,18,'edge');
}});
a.push('}');fs.writeFileSync('Waterfront_Modern_Overlook.usda',a.join('\n')+'\n');
