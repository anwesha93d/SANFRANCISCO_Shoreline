const fs=require('fs');
const out=['#usda 1.0','(','    defaultPrim = "WaterfrontLanding"','    metersPerUnit = 0.01','    upAxis = "Y"',')','','def Xform "WaterfrontLanding"','{'];
function c(n,p,s,color){out.push(`    def Cube "${n}" {`,`        double size = 1`,`        color3f[] primvars:displayColor = [(${color})]`,`        double3 xformOp:translate = (${p})`,`        double3 xformOp:scale = (${s})`,`        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]`,`    }`)}
const steel='0.58, 0.62, 0.62', deck='0.67, 0.61, 0.52', trim='0.26, 0.28, 0.28';
c('Deck_Structure','0, -14, 0','300, 24, 220',trim);
c('Paving','0, -1, 0','296, 2, 216',deck);
for(let x=-100;x<=100;x+=50)c(`Paving_Joint_X_${x+100}`,`${x}, 0.1, 0`,'0.8, 0.25, 216',trim);
for(let z=-50;z<=50;z+=50)c(`Paving_Joint_Z_${z+50}`,`0, 0.12, ${z}`,'296, 0.25, 0.8',trim);
for(const z of [-107,107]) {const side=z<0?'Outer':'Inner';for(let i=0;i<6;i++)c(`${side}_Post_${i}`,`${-145+i*58}, 52, ${z}`,'4, 104, 4',steel);for(const [tag,y] of [['Upper',105],['Mid',65],['Lower',28]])c(`${side}_Rail_${tag}`,`0, ${y}, ${z}`,'294, 4, 4',steel);}
for(const x of [-145,145])c(`Threshold_${x<0?'Deck':'Ramp'}`,`${x}, 0.25, 0`,'5, 0.5, 200',steel);
c('Underside_Beam_A','0, -31, -80','285, 12, 14',trim);c('Underside_Beam_B','0, -31, 80','285, 12, 14',trim);
out.push('}');fs.writeFileSync('Waterfront_Connection_Landing.usda',out.join('\n')+'\n');
