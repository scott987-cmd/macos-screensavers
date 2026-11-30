import {mount,linear,rect,ellipse,path,line,placed,randomSeed,wrap,cos,sin,TAU} from "../illustration.js";
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,0,625,[[0,"#ded1b6"],[.5,"#f1e5ca"],[1,"#b0b7a0"]]));
  ellipse(c,710,161,89,89,"#c15a46");
  path(c,"M0 363Q93 310 161 325T288 304Q351 279 417 304T574 326Q641 305 697 315T827 318Q902 285 1000 306V412H0Z","#bdc2ae");
  path(c,"M0 390Q90 370 190 382T394 356Q484 364 577 349T775 365Q871 349 1000 352V439H0Z","#96a697");
  rect(c,0,405,1000,220,linear(c,0,405,0,625,[[0,"#d9d6b9"],[1,"#a3b1a3"]]));
  const rnd=randomSeed(461);
  for(let i=0;i<250;i++){const x=rnd()*1000,y=407+rnd()*201;line(c,[[x,y],[x+4+rnd()*33,y]],"rgba(86,112,105,.22)",.65);}
  path(c,"M0 447Q82 423 151 437L246 443Q153 450 117 448T0 464Z","#8a9c86");
  path(c,"M760 408Q813 395 870 399L1000 382V410Z","#849984");
}
function crane(c,beat){
  // Long legs trail behind the tail. A fan of separate primaries shapes each wingtip.
  path(c,"M-24 1Q-48 7 -77 6m52 -4q-21 10 -50 12",null,"#49524b",2);
  line(c,[[-76,6],[-83,5]],"#343e3b",1);line(c,[[-76,12],[-83,14]],"#343e3b",1);
  function wing(flap,far){
    placed(c,-5,0,1,flap,.06,()=>{
      path(c,"M-29 5Q-46 -15 -62 -43Q-68 -57 -73 -68Q-45 -61 -30 -53Q-2 -39 13 -7Q14 4 -2 8Z",far?"#aaa99a":"#e6e0ce","#646c62",.8);
      for(let i=0;i<7;i++){
        const x=-48+i*3.6,y=-50+i*3;
        path(c,`M${x} ${y}q-13 -15 -${28-i} -${21+i}q3 14 19 30Z`,far?"#60655f":i%2?"#333b39":"#464b45");
      }
      for(let i=0;i<4;i++)path(c,`M${-30+i*7} -5q-6 -16 -22 -34`,null,"rgba(107,113,100,.35)",1);
    });
  }
  wing(.39+.58*sin(beat-.8),true);
  path(c,"M-41 4Q-31 -8 -12 -7Q7 -6 22 -2Q39 2 56 -3L62 -6Q66 -7 70 -3Q72 0 65 2Q41 8 20 7Q-3 15 -24 10Z","#ede7d2","#646e62",1.2);
  path(c,"M14 2Q36 5 56 -3L62 -5L66 1Q45 7 22 7Z","#414942");
  path(c,"M60 -5q5 -5 9 0l-4 2z","#af4435");path(c,"M68 -3l20 1-19 3Z","#827755");
  ellipse(c,67,-2,.9,.9,"#151f20");path(c,"M-15 6l-27 1 12 -7Z","#353d3b");wing(.32+.94*sin(beat),false);
}
const rnd=randomSeed(628);
const reeds=Array.from({length:83},()=>[rnd()*1050-25,45+rnd()*93,rnd()*23,1+rnd()*1.8]);
mount({seconds:36,base,frame(c,p,a){
  const flock=[[0,0,1.14],[136,-64,.79],[-136,52,.85],[-252,17,.59],[237,-27,.57]];
  for(const [i,bird] of flock.entries()){
    const [offset,y,size]=bird, x=wrap(405+offset+p*1480,1480)-220;
    placed(c,x,252+y+13*sin(a*2+i),size,size,-.045+.026*sin(a+i),()=>crane(c,a*(5+(i%2))+.91*i));
  }
  for(const [x,h,phase,s] of reeds){
    const tilt=12+6*sin(a*2+phase),y=637;
    path(c,`M${x} ${y}q4 -${h*.56} ${tilt} -${h}`,null,"#646d56",s);
    path(c,`M${x+5} ${y-h*.37}q-8 -19 -20 -26q14 5 22 22Z`,"#758064");
    placed(c,x+tilt,y-h,1,1,.27+.09*sin(a*2+phase),()=>{ellipse(c,0,-6,2.4,11,"#9a8d6c");for(let j=0;j<4;j++)line(c,[[0,-j*3],[4,-8-j*3]],"#c9bd98",.8);});
  }
}});
