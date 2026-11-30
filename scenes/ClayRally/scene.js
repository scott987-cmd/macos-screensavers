import {mount,linear,radial,rect,path,line,ellipse,placed,randomSeed,lerp,wrap,cos,sin,TAU,PI} from "../illustration.js";
const left=139,right=861,top=146,bottom=479,mid=500;
function base(c){
  rect(c,0,0,1000,625,"#536c66");
  rect(c,0,66,1000,497,linear(c,0,66,970,560,[[0,"#c5815c"],[.44,"#c17550"],[1,"#a55a41"]]));
  const rnd=randomSeed(743);c.save();c.beginPath();c.rect(0,66,1000,497);c.clip();
  for(let i=0;i<350;i++){let x=rnd()*1030,y=67+rnd()*496,s=rnd()*22+2;line(c,[[x,y],[x+s,y-1]],"rgba(98,46,38,.12)",.7);}
  for(const [bx,by] of [[139,220],[139,392],[861,249],[861,371]]){
    for(let i=0;i<65;i++){const x=bx+(rnd()-.5)*60,y=by+(rnd()-.5)*92;line(c,[[x,y],[x+8*rnd(),y+3]],"rgba(225,174,123,.34)",1.5);}
  }c.restore();
  for(const y of [top,184,440,bottom])line(c,[[left,y],[right,y]],"#efe4c6",2.7);
  for(const x of [left,right])line(c,[[x,top],[x,bottom]],"#efe4c6",2.7);
  for(const x of [305,695])line(c,[[x,184],[x,440]],"#efe4c6",2.5);
  line(c,[[305,312.5],[695,312.5]],"#efe4c6",2.5);
  for(const x of [left,right])line(c,[[x,312.5],[x+(x===left?5:-5),312.5]],"#efe4c6",2.4);
  path(c,"M500 128L520 140 520 502 500 491Z","rgba(65,55,52,.17)");
  for(let y=133;y<491;y+=6)line(c,[[500,y],[519,y+10]],"rgba(64,58,48,.2)",.65);
  line(c,[[500,131],[500,491]],"#443f37",3.6);line(c,[[499,131],[499,491]],"#e8dec3",1.4);
  for(const y of [130,492])ellipse(c,500,y,3.8,3.8,"#474b42");
  for(const x of [62,898]){
    for(let j=0;j<3;j++)rect(c,x,29+j*5,43,2.5,"#b6ae91");
    for(let j=0;j<2;j++)rect(c,x+4+j*31,27,2,18,"#3c524f");
  }
  rect(c,0,548,1000,1.5,"#ae7255");rect(c,0,67,1000,2,"#a66a4c");
}
const shots=[[135,212],[865,394],[135,382],[865,224],[135,265],[865,361],[135,413],[865,269]];
function player(c,x,y,facing,shirt,pace,swing){
  placed(c,x,y,facing,1,0,()=>{
    const step=sin(pace)*3;
    ellipse(c,6*facing,7,13,5.8,"rgba(75,48,40,.27)",.43*facing);
    for(const d of [-1,1]){
      const u=-6+d*step;
      line(c,[[0,d*3],[u-2,d*5.8],[u-6,d*6.4]],"#795e47",2.8);
      line(c,[[u-7,d*6.4],[u-3,d*6.4]],"#eae1cb",2.8);
    }
    ellipse(c,-1,0,6.7,8.1,shirt,.10);
    placed(c,1,5.3,1,1,swing,()=>{
      line(c,[[0,0],[4,4],[9,4]],"#d5ac7d",2.8);line(c,[[8,4],[14,4]],"#48453f",1.9);
      ellipse(c,20,4,6.7,4.3,"rgba(250,225,180,.2)",0,"#e0c596",1.4);
      for(let n=-1;n<=1;n++)line(c,[[16,4+n*1.4],[24,4+n*1.4]],"#d8b98c",.5);
    });
    line(c,[[1,-6],[5,-9],[8,-6]],"#d3a87c",2.8);
    ellipse(c,1,-1,3.8,4.2,"#51443d");path(c,"M0 -5q5 -1 7 4l-3 2-4 -3Z","#f2ddba");
  });
}
mount({seconds:32,base,frame(c,p,a){
  const seq=p*shots.length,n=Math.floor(seq),u=seq-n,A=shots[n],B=shots[(n+1)%shots.length];
  const last=shots[(n+shots.length-1)%shots.length],future=shots[(n+2)%shots.length];
  const smooth=t=>t*t*(3-2*t);
  const hitter=lerp(A[1],future[1],smooth(u*.5)),receiver=lerp(last[1],B[1],smooth(.5+u*.5));
  for(const side of [0,1]){
    const hitting=n%2===side, y=hitting?hitter:receiver;
    const contact=hitting?u:1-u;
    const swing=.1+1.25*cos(contact*PI*4)*Math.exp(-contact*11);
    player(c,side?882:118,y,side?-1:1,side?"#eee6cf":"#356565",a*36+side,swing);
  }
  // Two ballistic arcs meet on the clay at 71 percent of each shot.
  const bounce=.71, v=u<bounce?u/bounce:(u-bounce)/(1-bounce);
  const z=(u<bounce?45:15)*4*v*(1-v)+(u<bounce?7*(1-v):7*v);
  const x=lerp(A[0],B[0],u),y=lerp(A[1],B[1],u);
  if(u>bounce && u<bounce+.14){const q=(u-bounce)/.14;ellipse(c,lerp(A[0],B[0],bounce),lerp(A[1],B[1],bounce),2+6*q,1+2*q,null,0,`rgba(253,203,139,${.70*(1-q)})`,1);}
  ellipse(c,x+z*.41,y+z*.44,2+z*.032,1.6+z*.025,"rgba(69,52,39,.34)");
  ellipse(c,x-z*.08,y-z*.15,3.1,3.1,"#ebf18b",0,"#a9995f",.65);
}});
