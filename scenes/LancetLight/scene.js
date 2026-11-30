import {mount,linear,rect,ellipse,path,line,placed,randomSeed,sin,cos} from "../illustration.js";
const glass=["#204f77","#3e8193","#92b6a6","#d1954f","#dbbb6d","#944a44","#3e646f"];
const opening=new Path2D("M-37 218V56Q-37 27 0 0Q37 27 37 56V218Z");
function panes(c,seed) {
  const rnd=randomSeed(seed),rows=10,cols=4, nodes=[];
  for(let j=0;j<=rows;j++){
    const row=[];
    for(let i=0;i<=cols;i++) row.push([-39+78*i/cols+(i>0&&i<cols?(rnd()-.5)*10:0),-4+225*j/rows+(j>0&&j<rows?(rnd()-.5)*13:0)]);
    nodes.push(row);
  }
  c.save();c.clip(opening);
  for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
    const cell=new Path2D();cell.moveTo(...nodes[j][i]);cell.lineTo(...nodes[j][i+1]);cell.lineTo(...nodes[j+1][i+1]);cell.lineTo(...nodes[j+1][i]);cell.closePath();
    path(c,cell,glass[Math.floor(rnd()*glass.length)],"#2d4144",1.3);
  }
  path(c,"M-1 216Q-5 170 4 136T-1 54Q-2 33 0 18",null,"#e3c273",2.2);
  for(let j=0;j<7;j++){
    const y=55+j*21,s=j%2?1:-1,x=3*sin(j);
    path(c,`M${x} ${y+13}q${s*4} -16 ${s*19} -22q${s} 14 0 14q${-s*8} 8 ${-s*19} 8Z`,j%3?"#d4ad60":"#a7ba9f","#48544a",1.1);
  }
  const honey="#ecd389";
  path(c,"M-34 213V57Q-34 30 0 5Q34 30 34 57V213Z",null,honey,1.5);
  for(let y=80;y<218;y+=46)line(c,[[-38,y],[38,y]],"#3e4849",2);
  c.restore();
}
const lights=[[369,133,.98,5],[500,66,1.30,17],[631,133,.98,45]];
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,980,560,[[0,"#29353d"],[.4,"#5b5c59"],[.66,"#706d60"],[1,"#303b42"]]));
  const rnd=randomSeed(54);
  for(let j=0;j<15;j++){
    const y=j*30;
    for(let i=-1;i<13;i++){
      const x=i*96+(j%2)*48;
      rect(c,x+1,y+1,94,28,`rgba(222,207,162,${rnd()*.055})`);
      line(c,[[x,y+29],[x+95,y+29]],"rgba(22,36,41,.24)",.7);
    }
  }
  for(const [x,y,k,seed] of lights){
    placed(c,x,y,k,k,0,()=>{
      for(const [w,col] of [[29,"#414b4c"],[23,"#aaa28a"],[16,"#716f61"],[9,"#40494b"],[4,"#c1af87"]])path(c,opening,null,col,w);
      panes(c,seed);
    });
  }
  for(const x of [108,255,745,892]){
    const y=(x===108||x===892)?72:0;
    rect(c,x-13,y,26,425-y,linear(c,x-14,0,x+14,0,[[0,"#343f46"],[.38,"#858173"],[.63,"#60645e"],[1,"#38434a"]]));
    rect(c,x-21,410,42,12,"#565b56");rect(c,x-25,421,50,10,"#373f43");
  }
  for(const [start,peak,end] of [[-42,108,255],[745,892,1042]]){
    path(c,`M${start} 421V185Q${start} 96 ${peak} 8Q${end} 96 ${end} 185V421`,null,"#77796f",9);
    path(c,`M${start} 421V185Q${start} 99 ${peak} 14Q${end} 99 ${end} 185V421`,null,"#414d50",3);
  }
  rect(c,0,431,1000,194,linear(c,200,430,410,625,[[0,"#6d716c"],[.42,"#858278"],[1,"#494f53"]]));
  for(let i=-5;i<=9;i++)line(c,[[493+(i-2)*79,431],[493+(i-2)*166,625]],"#535957",1);
  for(const y of [447,472,515,584])line(c,[[0,y],[1000,y]],"#575c59",1.3);
  rect(c,0,426,1000,6,"#414a4a");
}
const rnd=randomSeed(88),dust=Array.from({length:37},()=>[rnd()*580+190,rnd()*300+96,rnd()*6]);
mount({seconds:36,base,frame(c,p,a){
  const drift=57*sin(a), lift=8*cos(a);
  for(const [x,y,k,seed] of lights){
    const floorX=x-165+drift;
    c.save();c.globalCompositeOperation="screen";c.globalAlpha=.50;
    c.transform(k*.96,.014,-.79+.16*cos(a),-.32*k,floorX+15,555+lift+(k-1)*80);
    panes(c,seed);c.restore();
    const wash=linear(c,x,y+180,floorX,553,[[0,"rgba(248,219,159,0)"],[.35,"rgba(247,221,171,.065)"],[1,"rgba(249,224,176,.015)"]]);
    path(c,`M${x-31*k} ${y+75*k}l${62*k} -4L${floorX+60} 552l-89 -1Z`,wash);
  }
  for(const [x,y,q] of dust)ellipse(c,x+12*cos(a+q),y+10*sin(a*2+q),.8,.8,`rgba(244,224,178,${.14+.1*cos(a+q)})`);
}});
