import {mount,linear,radial,rect,ellipse,path,line,placed,randomSeed,cos,sin,TAU,PI} from "../illustration.js";
const plate=(c,x,y,w)=>linear(c,x,y,x+w,y+w*.3,[[0,"#453d34"],[.23,"#a29a83"],[.47,"#6e7167"],[.72,"#343f3e"],[1,"#898a77"]]);
function screw(c,x,y,r,angle){
  ellipse(c,x+1,y+2,r+2,r+2,"#252c2c");
  ellipse(c,x,y,r,r,linear(c,x-r,y-r,x+r,y+r,[[0,"#e7e3c5"],[.38,"#9caaa1"],[.65,"#5d6b69"],[1,"#cfcdc0"]]));
  placed(c,x,y,1,1,angle,()=>{rect(c,-r*.78,-1.5,r*1.56,3,"#3b4546");rect(c,-r*.78,1.2,r*1.56,.9,"#c3c5b8");});
}
function ruby(c,x,y,r){
  ellipse(c,x,y,r+3,r+3,"#414441");
  ellipse(c,x,y,r,r,radial(c,x-r*.25,y-r*.28,r*1.3,[[0,"#fa99a9"],[.27,"#b72750"],[.7,"#69203b"],[1,"#2f202c"]]));
  ellipse(c,x,y,r*.28,r*.28,"#d8cead");
}
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,1000,625,[[0,"#2d3431"],[.46,"#111c20"],[1,"#3a3c31"]]));
  const rnd=randomSeed(733);
  for(let j=0;j<10;j++)for(let i=0;i<17;i++){
    const x=62*i+30*(j%2),y=70*j;
    for(let k=0;k<5;k++){
      c.beginPath();c.arc(x,y,21+k*3,.3,4.2);c.lineWidth=.7;c.strokeStyle="rgba(192,190,161,.12)";c.stroke();
    }
  }
  for(let i=0;i<530;i++){const x=rnd()*1000,y=rnd()*625;line(c,[[x,y],[x+3+rnd()*21,y-1]],"rgba(218,207,175,.06)",.8);}
  const body="M-15 48Q165 -4 340 -17L548 -15Q529 28 461 52L312 108Q207 146 185 262L159 380Q145 433 102 451L-15 492Z";
  path(c,body,plate(c,0,0,480),"#c2b496",3);path(c,"M1000 483Q961 439 875 438Q837 440 807 488Q767 558 654 579L619 625H1000Z",plate(c,700,430,270),"#c2b496",3);
  for(const s of [[35,94,14,.45],[223,62,10,-.65],[89,365,12,1.1],[923,499,15,.52],[821,582,10,-.27]])screw(c,...s);
}
const gold=["#70502b","#d4aa5a","#fff0ae","#b48344","#684728","#e4c57e"];
function wheel(c,x,y,n,angle,spokes) {
  const r=n*3.2, rim=new Path2D();
  for(let i=0;i<n;i++){
    const offsets=[[-.50,-3.6],[-.28,-3.6],[-.17,4.4],[.13,4.4],[.29,-3.6]];
    for(const [s,h] of offsets){
      const a=(i+s)*TAU/n+angle,px=x+(r+h)*cos(a),py=y+(r+h)*sin(a);
      if(i===0 && s===-.5)rim.moveTo(px,py);else rim.lineTo(px,py);
    }
  }rim.closePath();rim.moveTo(x+r-12,y);rim.arc(x,y,r-12,0,TAU,true);
  const metal=linear(c,x-r,y-r,x+r,y+r,gold.map((color,i)=>[i/5,color]));
  c.save();c.shadowColor="rgba(0,0,0,.72)";c.shadowBlur=7;c.shadowOffsetY=5;
  c.fillStyle=metal;c.fill(rim,"evenodd");c.restore();
  c.strokeStyle="#f0cd81";c.lineWidth=1;c.stroke(rim);
  for(let i=0;i<spokes;i++)placed(c,x,y,1,1,angle+i*TAU/spokes,()=>{
    path(c,`M12 -9Q${r*.52} -6 ${r-11} -15l3 10Q${r*.6} 4 12 10Z`,metal,"#7c603a",1.2);
  });
  ellipse(c,x,y,r*.21,r*.21,metal);ellipse(c,x,y,r*.145,r*.145,null,0,"#655237",1.4);
  ruby(c,x,y,r*.076);
}
// At the contact line, a tooth centre of one wheel faces a gap in the other.
function meshOffset(angle, driverTeeth, driverOffset, drivenTeeth) {
  const turns = ((angle-driverOffset)*driverTeeth + (angle+PI)*drivenTeeth)/TAU - .5;
  return (turns % 1)*TAU/drivenTeeth;
}
const secondOffset=meshOffset(Math.atan2(94,238),48,0,32);
const thirdOffset=meshOffset(Math.atan2(-99,149),32,secondOffset,24);
mount({seconds:32,base,frame(c,p,a){
  wheel(c,312,321,48,2*a,6);wheel(c,550,415,32,-3*a+secondOffset,5);wheel(c,699,316,24,4*a+thirdOffset,5);
  // The balance rocks around a fixed pivot; the thin spiral is its hairspring.
  const bx=763,by=143,b=sin(a*24)*.82;
  ellipse(c,bx,by,82,82,null,0,"#392d23",12);ellipse(c,bx,by,80,80,null,0,"#d2a362",6);
  for(let i=0;i<3;i++)placed(c,bx,by,1,1,b+i*TAU/3,()=>{rect(c,-3,0,6,79,"#ab865a");ellipse(c,0,76,8,6,"#f1cb83");});
  c.beginPath();
  for(let i=0;i<=180;i++){const u=i/180,h=u*TAU*3.5+b*(1-u),r=8+u*43;const x=bx+r*cos(h),y=by+r*sin(h);if(i)c.lineTo(x,y);else c.moveTo(x,y);}
  c.lineWidth=1.35;c.strokeStyle="#b9c2b7";c.stroke();ruby(c,bx,by,7);
  const bridge="M33 520Q71 478 145 492L249 510Q281 517 303 485L363 403Q376 385 392 393Q409 401 400 424L344 551Q331 581 282 578L126 565L52 590Z";
  path(c,bridge,plate(c,38,505,360),"#c4b79b",2.5);screw(c,96,535,14,-.33);screw(c,361,448,6,1.3);
}});
