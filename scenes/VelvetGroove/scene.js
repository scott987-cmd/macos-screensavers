import {mount,linear,radial,rect,ellipse,path,line,placed,randomSeed,sin,cos,TAU,PI} from "../illustration.js";
const cx=410,cy=308,radius=254;
function metal(c,x,y,r) {
  return linear(c,x-r,y-r,x+r,y+r,[[0,"#6f7a75"],[.23,"#d5d7c9"],[.46,"#8a9894"],[.74,"#626e6b"],[1,"#bbbfb2"]]);
}
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,0,625,[[0,"#393833"],[1,"#262c2d"]]));
  rect(c,23,22,954,582,linear(c,18,10,956,607,[[0,"#a76d4c"],[.4,"#835139"],[1,"#5e4035"]]));
  const rnd=randomSeed(1002);
  for(let i=0;i<260;i++){
    const y=24+rnd()*577,x=24+rnd()*932,w=12+rnd()*172;
    if(x+w>976)continue;
    path(c,`M${x} ${y}q${w/2} -2 ${w} .3`,null,i%3?"rgba(62,41,32,.23)":"rgba(217,158,109,.24)",.7);
  }
  path(c,"M62 50H938V572H62Z",linear(c,60,50,936,570,[[0,"#54615f"],[.46,"#354344"],[1,"#263538"]]),"#a09175",2);
  for(const [x,y] of [[77,66],[921,66],[77,554],[921,554]]) {
    ellipse(c,x,y,3.5,3.5,"#89928a");line(c,[[x-2,y+1],[x+2,y-1]],"#43514c",.8);
  }
  ellipse(c,cx+1,cy+5,radius+10,radius+10,"#203033");
  for(const [r,col] of [[263,"#a9afa0"],[260,"#53605d"],[257,"#c5c7b7"],[254,"#151b20"]])ellipse(c,cx,cy,r,r,col);
  const disc=c.createConicGradient(0,cx,cy);
  for(const [i,col] of [[0,"#1b222c"],[.10,"#303743"],[.18,"#51505a"],[.24,"#252733"],[.37,"#10191e"],[.52,"#303d41"],[.61,"#555253"],[.67,"#242b32"],[.84,"#10191e"],[1,"#1b222c"]])disc.addColorStop(i,col);
  ellipse(c,cx,cy,radius,radius,disc);
  for(let i=84;i<250;i+=1.85){
    const k=sin(i*9.5);
    ellipse(c,cx,cy,i,i,null,0,k>.25?"rgba(212,207,189,.20)":"rgba(0,7,15,.4)",k>.63?.68:.48);
  }
  for(const r of [110,145,179,209,232])ellipse(c,cx,cy,r,r,null,0,"rgba(10,15,22,.64)",2.7);
  for(const [x,y,r] of [[783,170,48],[812,471,19],[870,471,15]]){ellipse(c,x+2,y+3,r+3,r+3,"#283435");ellipse(c,x,y,r,r,metal(c,x,y,r));ellipse(c,x,y,r-4,r-4,null,0,"#616b64",1);}
  line(c,[[812,469],[818,458]],"#e1dfcb",2);line(c,[[870,470],[866,460]],"#e1dfcb",1.6);
  rect(c,888,236,4,153,"#162626");
  for(let y=242;y<387;y+=9)rect(c,900,y,y%2?6:10,.75,"#aeb4a4");
  rect(c,878,296,23,15,metal(c,890,300,13));rect(c,879,301,20,2,"#4b5754");
}
function label(c){
  ellipse(c,0,0,73,73,"#e0cdb0");const circle=new Path2D();circle.arc(0,0,72,0,TAU);
  c.save();c.clip(circle);
  path(c,"M-75 -70H77V-20Q14 -42 -76 5Z","#944f48");
  for(let j=0;j<5;j++)path(c,`M-78 ${-28+j*3}Q-21 ${-61+j*4} 81 ${-34+j*4}`,null,"#c48265",1);
  c.restore();ellipse(c,0,0,67,67,null,0,"#9b795e",.7);
  c.fillStyle="#544942";c.textAlign="center";c.font="bold 10px Georgia, serif";c.fillText("SIDE A",0,32);
  c.font="7px Georgia, serif";c.fillText("33 ⅓ RPM",0,43);line(c,[[-14,21],[14,21]],"#9d8469",.65);
}
mount({seconds:32,base,frame(c,p,a){
  const spin=a*18;
  placed(c,cx,cy,1,1,spin,()=>label(c));
  for(let j=0;j<5;j++){
    const r=137+j*21,u=spin+.73*j;
    c.beginPath();c.arc(cx,cy,r,u,u+.09);c.strokeStyle="rgba(201,202,188,.18)";c.lineWidth=.65;c.stroke();
  }
  ellipse(c,cx,cy,6,6,metal(c,cx,cy,6));ellipse(c,cx-1,cy-1,1.6,1.6,"#fcf2cf");
  placed(c,783,170,1,1,.012*cos(a),()=>{
    const arm="M16 -26L-39 80Q-49 101 -76 116L-156 168";
    c.save();c.translate(5,6);path(c,arm,null,"rgba(0,0,0,.43)",11);c.restore();
    path(c,arm,null,"#647571",10);path(c,arm,null,"#c2ccbc",6);path(c,arm,null,"#eaead4",1.15);
    placed(c,-155,167,1,1,-.54,()=>{
      rect(c,-20,-6,35,12,"#263438");rect(c,-22,-3,11,9,"#b85846");rect(c,-21,4,7,2,"#e2c6a0");
      rect(c,-15,-7,24,2,"#acb7a9");line(c,[[-3,-5],[-7,-18],[-15,-19]],"#c7ccbc",1.7);
    });
    placed(c,11,-18,1,1,.48,()=>{rect(c,-12,-27,24,35,metal(c,0,-15,18));for(let j=-22;j<1;j+=4)rect(c,-12,j,24,.8,"#79877e");});
    ellipse(c,0,0,12,12,metal(c,0,0,12));ellipse(c,0,0,4,4,"#6d7d79");
  });
}});
