import {mount,linear,rect,path,line,ellipse,placed,randomSeed,wrap,cos,sin,TAU} from "../illustration.js";
function spruce(c,x,y,h,color){
  path(c,`M${x} ${y-h}l${h*.11} ${h*.37}l-${h*.047} -1l${h*.11} ${h*.31}l-${h*.06} -2l${h*.12} ${h*.32}h-${h*.46}l${h*.12} -${h*.32}l-${h*.06} 2l${h*.10} -${h*.31}l-${h*.04} 1Z`,color);
}
function base(c){
  rect(c,0,0,1000,625,linear(c,0,0,0,490,[[0,"#6ca1b5"],[.67,"#cfe0dc"],[1,"#e3e9de"]]));
  path(c,"M0 291L78 269 129 219 170 238 221 199 262 244 318 202 377 228 436 176 504 222 575 189 653 242 726 192 798 222 854 188 906 214 954 167 1000 201V413H0Z","#acbec3");
  path(c,"M-30 401L96 289 148 296 227 207 244 214 327 145 352 157 442 62 471 101 493 115 528 154 553 148 641 253 723 286 831 396Z","#f2efdb");
  path(c,"M442 62L433 112 446 105 424 152 400 158 402 180 369 201 351 239 296 270 284 291 234 327 426 263 545 250 589 282 652 279 553 148 528 154 493 115 471 101Z","#7693a2");
  path(c,"M442 62L466 111 480 122 518 182 493 159 485 168 463 131 450 145 456 117 435 145Z","#dce4dc");
  path(c,"M326 146L314 180 288 207 283 229 269 230 211 293 272 255 280 259 321 220 351 192 352 157Z","#93a9af");
  path(c,"M518 376L619 274 653 260 702 203 732 194 780 128 813 150 835 183 855 179 924 246 966 228 1010 182V421Z","#eff1e6");
  path(c,"M780 128L769 166 739 204 742 216 726 231 732 238 676 304 787 258 808 268 855 238 883 248 924 246 855 179 835 183 813 150Z","#829ba7");
  path(c,"M0 374Q120 324 211 344L338 303 431 330 560 295 695 341 808 313 1000 347V489H0Z","#849c9e");
  path(c,"M0 432L119 402 241 411 329 376 399 385 539 346 635 373 826 345 1000 381V492H0Z","#cdd9d2");
  const rnd=randomSeed(377);
  for(let i=0;i<300;i++){
    const x=rnd()*1050-15,y=408+30*sin(x*.005)+rnd()*37,h=6+rnd()*19;spruce(c,x,y,h,"#718c8d");
  }
  path(c,"M0 469Q144 431 286 463T541 461Q648 442 775 453T1000 442V625H0Z","#edf0e1");
  path(c,"M0 559Q154 522 260 543T512 543Q725 477 1000 501V625H0Z","#bbcfce");
  for(let i=0;i<72;i++){const x=rnd()*1100-40,y=569+36*cos(x*.006)+rnd()*64; spruce(c,x,y,15+rnd()*46,"#526e71");}
  for(const x of [109,878]){
    const y=cableY(x),bottom=493+22*cos(x);
    path(c,`M${x-5} ${y}L${x-12} ${bottom}h6l6 -88l7 88h6L${x+4} ${y}Z`,"#52636a");
    for(let n=0;n<5;n++){const yy=y+26+n*(bottom-y-35)/5;line(c,[[x-6,yy],[x+7,yy+26],[x-6,yy+49]],"#617179",1.7);}
    line(c,[[x-16,y+1],[x+16,y+1]],"#354b56",4);
  }
}
const cableY=x=>188+.096*x+.00018*x*(1000-x);
function cabin(c,body){
  path(c,"M-5 0h13v3H1v17l-6 8",null,"#324953",2.6);
  rect(c,-17,26,34,4,"#354952");
  path(c,"M-21 32Q-20 28 -14 28H14Q20 28 21 32L24 54Q24 60 18 62Q0 67 -18 61Q-23 60 -23 54Z",body,"#344b54",1.3);
  path(c,"M-16 32h12v17h-15zM-1 32h9v17h-9zM11 32h5l4 17h-9Z","#c4d7d4");
  path(c,"M-16 34l8 -1 -7 15h-4Z","#e9eee0");rect(c,-22,51,44,2,"#eed9a5");
  line(c,[[8,32],[8,61]],"#526568",.9);ellipse(c,5,54,1,1,"#e9d8af");
}
mount({seconds:32,base,frame(c,p,a){
  for(const shift of [-4,2]){
    c.beginPath();for(let x=0;x<=1000;x+=10){const y=cableY(x)+shift;if(x)c.lineTo(x,y);else c.moveTo(x,y);}c.strokeStyle=shift<0?"#65777c":"#374f5b";c.lineWidth=shift<0?1:1.6;c.stroke();
  }
  for(const [offset,dir,k,color] of [[.25,1,1.22,"#ad463b"],[.84,-1,.97,"#d2a64c"],[.72,1,1.04,"#ad463b"]]){
    const x=wrap(offset+dir*p)*1190-95,y=cableY(x)+(dir>0?2:-4);
    placed(c,x,y,k,k,.025*sin(a*3+offset*11),()=>cabin(c,color));
  }
}});
