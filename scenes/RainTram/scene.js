import {mount,linear,rect,path,line,ellipse,placed,randomSeed,wrap,sin,cos} from "../illustration.js";

function facade(c,x,w,top,rnd) {
  const colors=["#554a51","#6b5555","#474750","#765d56"];
  rect(c,x,top,w,455-top,colors[Math.floor(rnd()*4)]);
  rect(c,x+2,top-6,w-4,5,"#a08376");rect(c,x+w-6,top,6,455-top,"#373943");
  for(let y=top+22;y<336;y+=46){
    for(let u=x+11;u<x+w-12;u+=25){
      const glow=rnd()>.55;
      rect(c,u-2,y-2,18,28,"#343944");rect(c,u,y,14,23,glow?"#c7a078":"#666c73");
      rect(c,u+6,y,1.6,24,"#4b4648");rect(c,u,y+9,15,2,"#4e4749");rect(c,u-3,y+24,20,3,"#9b847a");
    }
  }
  rect(c,x+4,352,w-10,84,"#353c43");rect(c,x+8,358,w-21,9,"#c5a17e");
  for(let u=x+9;u<x+w-18;u+=18)rect(c,u,376,14,39,rnd()>.45?"#ba906e":"#746e69");
  path(c,`M${x+1} 375l7 -11h${w-16}l6 11Z`,"#5c4548");
}
function base(c) {
  rect(c,0,0,1000,625,linear(c,0,0,0,625,[[0,"#35434e"],[.6,"#ab9282"],[1,"#524b55"]]));
  const rnd=randomSeed(91);
  for(let i=-1;i<16;i++){
    const x=i*72,y=67+rnd()*122;rect(c,x,y,73,340,"#65646b");rect(c,x+8,y-8,16,10,"#68676c");
  }
  let x=-28;while(x<1000){const w=64+Math.floor(rnd()*59);facade(c,x,w,91+rnd()*110,rnd);x+=w;}
  rect(c,0,432,1000,193,linear(c,0,432,0,625,[[0,"#393b42"],[.24,"#666169"],[.68,"#536267"],[1,"#363f4b"]]));
  for(let i=0;i<650;i++){
    const x=rnd()*1000,y=438+rnd()*190, len=1+rnd()*19;
    rect(c,x,y,len,.5+rnd()*1.7,rnd()>.64?"rgba(237,187,135,.24)":"rgba(159,167,166,.24)");
  }
  for(const y of [466,478,553,579]){rect(c,0,y,1000,3,"#2a333b");rect(c,0,y,1000,1,"#b7a9a0");}
  for(const x of [137,547,928]) {
    line(c,[[x,439],[x-3,229]],"#373a42",4);path(c,`M${x-3} 258q0 -31 19 -27h10`,null,"#383c43",2.5);
    ellipse(c,x+26,231,7,4,"#ffe1a1");rect(c,x-5,247,7,6,"#867b71");
  }
  for(let i=0;i<3;i++)path(c,`M-20 ${198+i*23}Q260 ${282+i*13} 540 ${210+i*9}T1030 ${225+i*8}`,null,"#47474c",1.3);
  line(c,[[0,268],[1000,268]],"#43444b",1.2);
}
function coach(c){
  for(const x of [-91,78]){ellipse(c,x,67,12,12,"#262d32");ellipse(c,x,67,6,6,"#706c67");}
  path(c,"M-123 9Q-120 -4 -101 -5H89Q110 -5 119 8L125 54Q126 66 111 69H-107Q-122 68 -123 52Z","#296a65","#263c40",2);
  path(c,"M-123 12Q-118 0 -102 0H91Q106 0 114 12L119 40H-123Z","#ddc69c");
  for(let i=0;i<9;i++){
    const x=-111+i*24;rect(c,x,9,19,25,"#403f3f");
    rect(c,x+2,11,15,19,linear(c,x,8,x+14,32,[[0,"#b8c1b2"],[.58,"#f4d099"],[1,"#b79971"]]));
    if(i%3!==2){ellipse(c,x+8,26,3.3,4,"#736864");path(c,`M${x+2} 32q3 -9 12 0Z`,"#726763");}
    line(c,[[x+2,16],[x+16,16]],"#8e8c7c",1.1);
  }
  rect(c,-119,44,239,2.5,"#ecd4a3");rect(c,-113,61,231,2,"#174e51");
  for(const x of [-116,91]){line(c,[[x,9],[x,60]],"#515e59",1.4);ellipse(c,x+5,51,3.7,3.7,"#ffdf9c");}
  path(c,"M-122 7q0 -10 20 -15H91l22 8z","#394e4d");rect(c,-58,-12,98,5,"#424d4d");
  path(c,"M-6 -13l39 -48 -74 41 37 7",null,"#343d42",2.4);
}
const rnd=randomSeed(882);
const rain=Array.from({length:105},()=>[rnd()*1020,rnd()*650,3+Math.floor(rnd()*3),.4+rnd()]);
mount({seconds:32,base,frame(c,p,a){
  const x=wrap(p+.42)*1320-160, y=380;
  placed(c,x,482,1,-.53,0,()=>{c.globalAlpha=.23;coach(c);});
  for(let i=0;i<12;i++)rect(c,x-125,483+i*3,245,1.2,"rgba(79,84,93,.45)");
  placed(c,x,y,1,1,0,()=>coach(c));
  for(const [u,v,n,k] of rain){
    const y=wrap(v+p*650*n,650)-12, x=wrap(u-y*.14,1020)-10;
    line(c,[[x,y],[x-1.7*k,y+8*k]],"rgba(208,215,213,.27)",.65*k);
  }
  for(let i=0;i<15;i++){
    const r=wrap(p*8+i*.371);
    ellipse(c,wrap(i*167.37,1000),493+wrap(i*67.2,128),1+13*r,.4+1.8*r,null,0,`rgba(203,199,187,${(1-r)*.36})`,.6);
  }
}});
