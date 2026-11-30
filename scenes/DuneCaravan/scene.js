import {mount,linear,rect,ellipse,path,line,placed,randomSeed,lerp,wrap,cos,sin,TAU} from "../illustration.js";
const ridge=x=>352+58*sin(x*.0042-.4)+19*sin(x*.0082+.5);
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,0,470,[[0,"#96a6ac"],[.39,"#d8c6ab"],[.8,"#f8dda8"],[1,"#e6bb86"]]));
  ellipse(c,214,184,42,42,"#fff0bd");
  path(c,"M0 311Q145 281 245 301T442 294Q596 259 677 284T846 274Q929 261 1000 275V410H0Z","#d2b08c");
  path(c,"M0 345Q99 328 218 335Q370 305 468 319Q626 351 772 302Q898 272 1000 302V440H0Z","#c99468");
  path(c,"M0 347Q121 355 249 335Q352 309 468 319Q428 325 384 341Q286 374 152 380L0 390Z","#dfaf78");
  const dune=new Path2D();dune.moveTo(-1,625);for(let x=-1;x<=1005;x+=3)dune.lineTo(x,ridge(x));dune.lineTo(1005,625);dune.closePath();
  path(c,dune,linear(c,120,360,700,660,[[0,"#f4cb8c"],[.37,"#e3aa65"],[.73,"#c7824e"],[1,"#a76243"]]));
  path(c,"M-10 517Q154 440 340 503Q477 555 583 519Q748 456 861 472Q940 488 1010 454V625H-10Z",linear(c,160,485,300,643,[[0,"#a65d41"],[.57,"#b36d46"],[1,"#c78150"]]));
  path(c,"M-10 518Q161 439 340 503Q468 552 583 519Q467 572 332 523Q145 461 -10 537Z","#eabb79");
  const rnd=randomSeed(237);
  for(let n=0;n<380;n++){
    const x=rnd()*1030-15,y=481+rnd()*155;
    if(y<520+23*sin(x*.01))continue;
    const w=5+rnd()*32;
    path(c,`M${x} ${y}q${w*.48} -2 ${w} 1`,null,rnd()>.5?"rgba(95,58,42,.21)":"rgba(244,190,123,.25)",.65);
  }
}
function camel(c,step){
  const torso="#624338", dark="#513c34";
  c.lineJoin="round";c.lineCap="round";
  for(let i=0;i<4;i++){
    const hip=(i<2?-14:13)+(i%2)*2, gait=step+(i%2)*Math.PI+(i<2?0:1.7);
    const kx=hip+4.6*sin(gait),ky=10+1.4*cos(gait),fx=hip+9*sin(gait+.6),fy=22-3*Math.max(0,cos(gait));
    line(c,[[hip,-1],[kx,ky],[fx,fy],[fx+3,fy]],i%2?torso:dark,i%2?2.5:2);
  }
  path(c,"M-22 -5Q-19 -14 -13 -13Q-10 -24 -5 -23Q0 -22 3 -14Q12 -13 17 -8Q25 -9 29 -27Q30 -34 36 -35L40 -35Q43 -32 49 -32L49 -29Q44 -25 38 -27Q35 -19 34 -10Q29 2 15 3Q7 10 -4 6Q-13 3 -19 4Z",torso);
  path(c,"M-20 -8q-6 3 -6 10t-3 7",null,dark,1.35);ellipse(c,-29,8,1.7,3,dark);
  path(c,"M-10 -12q7 3 17 0l-1 10q-9 2 -15 -2Z","#a74f40");line(c,[[-8,-5],[4,-3]],"#dfb576",1);
  path(c,"M-4 -16l1 -9 4 1 1 9z","#464746");ellipse(c,0,-27,2.7,3.2,"#4f4540");
  path(c,"M-3 -28q1 -5 6 -2l1 2z","#d2af7b");line(c,[[2,-20],[8,-16],[16,-17],[36,-29]],"#7d5b45",.75);
}
const walkers=[[-80,.90],[64,.86],[228,.98],[512,.83],[668,.80],[820,.87]];
mount({seconds:36,base,frame(c,p,a){
  for(const [i,[offset,size]] of walkers.entries()){
    const x=wrap(offset+p*1270,1270)-100,y=ridge(x)-2;
    // The afternoon sun casts the same silhouette onto the near face of the dune.
    c.save();c.translate(x,y);c.transform(size*.94,.12,-size*1.0,-.25*size,0,0);c.translate(0,-22);c.globalAlpha=.20;camel(c,a*16+i);c.restore();
    placed(c,x,y-22*size+sin(a*32+i)*.45,size,size,0,()=>camel(c,a*16+i));
  }
  for(let j=0;j<65;j++){
    const x=wrap(j*31.73+p*(j%3+1)*1060,1060)-30,y=ridge(x)+14+j%6*6+2*sin(a*2+j);
    line(c,[[x,y],[x+4+j%7,y-1]],"rgba(255,221,158,.48)",.72);
  }
}});
