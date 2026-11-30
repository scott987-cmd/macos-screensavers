import {mount,linear,radial,rect,path,line,ellipse,randomSeed,cos,sin,TAU} from "../illustration.js";

const horizon=351, light=[744,187];
function base(c) {
  rect(c,0,0,1000,625,linear(c,0,0,0,500,[[0,"#233954"],[.43,"#81879b"],[.67,"#efb89e"],[.79,"#eec9a7"],[1,"#935c55"]]));
  ellipse(c,232,287,29,29,"#fce1b0");
  const rnd=randomSeed(142);
  for(let i=0;i<43;i++) {
    const x=rnd()*1050,y=150+rnd()*189,w=12+rnd()*170;
    path(c,`M${x} ${y}q${w*.35} -5 ${w} -1q-${w*.4} 3 -${w} 1`,"rgba(249,209,185,.21)");
  }
  path(c,"M0 331 Q55 317 90 326 T186 327 Q245 321 314 336 T415 338 Q481 322 538 334 L602 351H0Z","#7c7987");
  rect(c,0,horizon,1000,274,linear(c,0,horizon,0,625,[[0,"#92a5a9"],[.14,"#617f8c"],[.55,"#325666"],[1,"#172f3e"]]));
}
function lantern(c) {
  path(c,"M696 369 L725 213 H761 L779 372Z",linear(c,707,0,770,5,[[0,"#8b7973"],[.34,"#ded0b4"],[.62,"#f6e0bc"],[1,"#7c7674"]]),"#474856",1.2);
  path(c,"M717 257 L724 222 L762 222 L765 254Z","#9f5042");
  path(c,"M703 332 L708 303 L771 300 L775 330Z","#9a4f42");
  for(const [x,y] of [[743,236],[741,280],[738,341]]) {
    path(c,`M${x-3} ${y+4}v-7q3 -4 6 0v7z`,"#39434b");
  }
  rect(c,720,207,47,7,"#323a44"); rect(c,725,170,37,35,"#313f49");
  rect(c,729,174,29,26,linear(c,727,0,761,0,[[0,"#cba779"],[.5,"#fff0ba"],[1,"#bc8d63"]]));
  for(let i=0;i<4;i++) rect(c,727+i*10,171,1.7,31,"#434751");
  path(c,"M719 171 L742 151 L768 171Z","#343c49"); line(c,[[743,152],[743,143]],"#3e4350",1.4);
  rect(c,714,202,58,3,"#343d48"); line(c,[[716,202],[716,194],[770,194],[770,202]],"#37434b",1.3);
  for(let x=721;x<770;x+=8) line(c,[[x,195],[x,204]],"#37434b",1);
}
function sea(c,a) {
  for(let j=0;j<42;j++) {
    const d=(j+1)/43,y=horizon+270*d*d, span=9+43*d, amp=.23+d*3;
    for(let i=-1;i<1000/span+1;i++){
      const x=i*span+9*sin(j*24+i*7)+6*d*cos(a*2+j*.8);
      const height=y+amp*sin(i*.8+j+a*(1+j%2));
      const sun=Math.exp(-((x-232)**2)/(2*(10+d*97)**2));
      c.strokeStyle=sun>.43?`rgba(249,202,148,${.16+sun*.45})`:(j+i)%3?"rgba(205,223,219,.21)":"rgba(24,57,75,.43)";
      c.lineWidth=.5+1.4*d;
      c.beginPath(); c.moveTo(x,height); c.quadraticCurveTo(x+span*.22,height-amp,x+span*.59,height+.36*amp); c.stroke();
    }
  }
}
mount({seconds:32,base,frame(c,p,a){
  sea(c,a);
  const reach=760*cos(a), endX=light[0]+reach, endY=light[1]+47*sin(a);
  const beam=linear(c,light[0],light[1],endX+.01,endY,[[0,"rgba(255,232,170,.52)"],[.55,"rgba(255,224,167,.17)"],[1,"rgba(255,235,195,0)"]]);
  path(c,`M744 187 L${endX} ${endY-52} L${endX} ${endY+52}Z`,beam);
  path(c,"M570 424L611 400 646 394 681 367 705 363 717 352 765 351 799 363 829 360 868 379 923 375 1000 344V625H760L758 486 624 468Z","#4d5661");
  path(c,"M570 424L646 394 680 371 667 410 716 388 754 394 707 433 765 423 785 462 682 451Z","#787a7a");
  lantern(c);
  path(c,"M770 357v-33h43v36z","#cebfaa");path(c,"M764 326l27-17 31 17z","#824b43");
  path(c,"M760 625L725 592 793 562 778 545 842 497 875 488 914 451 959 446 1000 427V625Z","#243b48");
  for(let i=0;i<6;i++) {
    const y=463+i*14, x=539+i*11, w=165-i*9;
    path(c,`M${x+10*sin(a+i)} ${y}q${w*.28} 2 ${w*.6} -6t${w*.4} -2`,null,`rgba(216,226,217,${.23+.15*sin(a+i)})`,1.6);
  }
  ellipse(c,744,186,16,16,radial(c,744,186,16,[[0,"#fff4c8"],[.16,"rgba(255,238,187,.85)"],[1,"rgba(255,221,157,0)"]]));
}});
