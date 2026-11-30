import {mount,linear,radial,rect,path,line,ellipse,placed,randomSeed,wrap,cos,sin,TAU,PI} from "../illustration.js";
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,930,625,[[0,"#294e51"],[.43,"#557a76"],[.68,"#709186"],[1,"#355d60"]]));
  const rnd=randomSeed(172);
  for(let i=0;i<71;i++){
    const x=rnd()*1080-40,y=rnd()*669-20,rx=5+rnd()**2*53,ry=rx*(.42+rnd()*.42);
    ellipse(c,x+3,y+4,rx,ry,"rgba(25,60,59,.18)");
    ellipse(c,x,y,rx,ry,linear(c,x-rx,y-ry,x+rx,y+ry,[[0,"rgba(167,179,149,.38)"],[.65,"rgba(91,123,111,.50)"],[1,"rgba(51,91,88,.43)"]]),-.24);
  }
  for(let i=0;i<17;i++){
    const x=rnd()*1000,y=450+rnd()*230,dx=42+rnd()*100;
    path(c,`M${x} ${y}q-28 -43 -${dx} -99q${dx*.75} 31 ${dx} 99Z`,"rgba(50,97,85,.29)");
  }
}
const shoal=[
  {x:488,y:281,rx:227,ry:123,start:.08,dir:1,k:1.21,coat:"#f0e7d1",ink:"#be5743",dark:true},
  {x:532,y:314,rx:239,ry:131,start:.57,dir:1,k:.98,coat:"#e4c375",ink:"#be783f",dark:false},
  {x:515,y:288,rx:310,ry:153,start:.21,dir:-1,k:.85,coat:"#eee4cf",ink:"#a94c39",dark:false},
  {x:500,y:360,rx:164,ry:117,start:.81,dir:1,k:.73,coat:"#d7d5bc",ink:"#565b55",dark:true},
];
function koi(c,beat,fish,shadow=false){
  const sway=sin(beat)*7, tip=sin(beat+.72)*14;
  const shape=new Path2D(`M50 0C50 -9 39 -17 22 -18C-6 -20 -34 ${sway-10} -52 ${sway-3}Q-58 ${sway} -65 ${tip-2}L-72 ${tip-11}Q-74 ${tip-2} -68 ${tip+1}Q-75 ${tip+8} -74 ${tip+13}L-60 ${tip+5}Q-53 ${sway+4} -46 ${sway+6}C-21 ${sway+12} -4 23 23 18Q46 15 50 0Z`);
  if(shadow){path(c,shape,"rgba(19,56,58,.30)");return;}
  for(const side of [-1,1]){
    placed(c,13,side*12,1,side,.10*side*sin(beat),()=>{
      path(c,"M0 -3Q-6 1 -19 13Q-18 20 -4 14Q6 10 8 2Z","#d0c8aa","#aaa992",.65);
      for(let j=0;j<3;j++)line(c,[[3,1],[-12+j*3,13-j]],"#acac97",.65);
    });
  }
  path(c,shape,fish.coat,"#939e8c",.8);
  c.save();c.clip(shape);
  placed(c,-10,sway*.22,1,1,.035*sin(beat),()=>{
    path(c,"M-31 -15Q-22 -18 -15 -13T-5 -6Q-3 0 -11 4Q-19 6 -19 12Q-28 16 -34 9Q-41 5 -37 -2Q-31 -6 -31 -15Z",fish.ink);
    path(c,"M2 -22Q10 -18 15 -20T25 -15Q31 -10 26 -6Q23 -3 20 0Q15 4 6 1Q1 -2 0 -10Z",fish.ink);
    path(c,"M37 -5Q45 -11 54 -5L59 5Q53 11 44 9Q36 8 37 -5Z",fish.ink);
    if(fish.dark){
      path(c,"M-8 -21Q1 -16 -1 -9Q-6 -5 -9 -10Q-13 -14 -16 -12Z","#444d47");
      path(c,"M17 8Q22 3 27 8Q30 15 23 20L13 19Z","#4e554e");
    }
  });
  for(let i=-6;i<6;i++)for(let j=-2;j<3;j++){
    const x=i*5+(j%2)*2,y=j*4+sway*Math.max(0,-i)/14;
    path(c,`M${x} ${y-2}q4 2 0 4`,null,"rgba(109,112,91,.26)",.62);
  }
  path(c,`M-39 ${sway}Q-10 -5 7 0Q-5 4 -39 ${sway+2}Z`,"rgba(120,129,110,.42)");c.restore();
  for(const side of [-1,1]){
    ellipse(c,33,side*12,2.3,2.1,"#353f38");ellipse(c,33.6,side*12-.4,.72,.72,"#f5eedb");
    path(c,`M46 ${side*4}q7 ${side*2} 8 ${side*7}`,null,"#c7c4a7",.85);
  }
}
const pads=[[70,104,57,-.5],[128,46,40,1.3],[35,177,36,2],[188,83,26,-1],[878,535,54,2.6],[933,487,38,.3],[812,576,30,-1.8],[998,554,54,1.8],[712,348,27,-.8],[748,335,15,1.9]];
function lily(c,x,y,r,rot){
  placed(c,x,y,1,.77,rot,()=>{
    const leaf=new Path2D();leaf.moveTo(0,0);leaf.arc(0,0,r,.25,TAU-.10);leaf.closePath();
    c.save();c.translate(5,6);path(c,leaf,"rgba(32,67,61,.23)");c.restore();
    path(c,leaf,linear(c,-r,-r,r,r,[[0,"#91a17c"],[.48,"#69856d"],[1,"#496e62"]]),"#a5b092",.8);
    for(let i=1;i<10;i++){const u=i*.62;path(c,`M0 0Q${r*.43*cos(u+.15)} ${r*.43*sin(u+.15)} ${.92*r*cos(u)} ${.92*r*sin(u)}`,null,"rgba(181,190,151,.48)",.75);}
  });
}
mount({seconds:36,base,frame(c,p,a){
  for(const [i,f] of shoal.entries()){
    const u=(f.start+f.dir*p)*TAU, x=f.x+f.rx*cos(u), y=f.y+f.ry*sin(u)+9*sin(2*u);
    const angle=Math.atan2(f.dir*(f.ry*cos(u)+18*cos(2*u)),-f.dir*f.rx*sin(u)),beat=(6+i%2)*a+i;
    placed(c,x+12,y+15,f.k,f.k,angle,()=>koi(c,beat,f,true));
    placed(c,x,y,f.k,f.k,angle,()=>koi(c,beat,f));
  }
  for(let i=0;i<7;i++){
    const q=wrap(p*2+i*.43),x=wrap(i*197+142,960),y=wrap(i*117+67,600);
    ellipse(c,x,y,4+q*37,2+q*16,null,.05,`rgba(217,226,196,${.29*(1-q)*sin(q*PI)})`,1.1);
  }
  for(const [x,y,r,rot] of pads)lily(c,x+2*sin(a+rot),y+1.7*cos(a+rot),r,rot+.025*sin(a+rot));
}});
