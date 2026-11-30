// A past-directed pinhole camera in the zero-angular-momentum observer tetrad.
// Units G=M=c=1. Integrate inverse radius and cos(theta) in energy-scaled Mino time.
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>
#include <string>
using std::sin; using std::cos; using std::sqrt;
constexpr double pi=3.14159265358979323846;
double clamp(double x,double a=0,double b=1){return std::clamp(x,a,b);}
double smooth(double a,double b,double x){x=clamp((x-a)/(b-a));return x*x*(3-2*x);}
unsigned hash(unsigned n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
double random2(int x,int y,int seed=0){return hash(unsigned(x)*26492731u+unsigned(y)*13326293u+seed)*2.3283064365386963e-10;}
double noise(double x,double y,int seed=1){
    int i=floor(x),j=floor(y);double u=smooth(0,1,x-i),v=smooth(0,1,y-j);
    return std::lerp(std::lerp(random2(i,j,seed),random2(i+1,j,seed),u),std::lerp(random2(i,j+1,seed),random2(i+1,j+1,seed),u),v);
}
using RGB=std::array<double,3>;
struct State{double u,v,m,n,phi,X,dX,Y,dY;};
State add(State p,State k,double h){return {p.u+h*k.u,p.v+h*k.v,p.m+h*k.m,p.n+h*k.n,p.phi+h*k.phi,p.X+h*k.X,p.dX+h*k.dX,p.Y+h*k.Y,p.dY+h*k.dY};}
struct Event{int kind=-1;double r=0,phi=0,mu=0,g=1,delay=0;};
struct Crossing {Event light;int layer;};
struct RayContents {
    std::array<Crossing,24> hits;
    int count=0;
};
struct Lens{
    double a,r,mu,incline,extent,azimuth,inner,horizon; bool disk=true;
    Event ray(double x,double y,double accuracy=1,double targetDepth=1.e20,RayContents* path=nullptr)const{
        double s=sin(incline), sig=r*r+a*a*mu*mu, delta=r*r-2*r+a*a;
        double A=pow(r*r+a*a,2)-a*a*delta*s*s;
        double inv=1/sqrt(1+x*x+y*y),L=sqrt(A/sig)*s*x*inv;
        double E=-sqrt(sig*delta/A)+2*a*r*L/A,l=L/E;
        double q=sig*pow(y*inv/E,2)+mu*mu*(l*l/(s*s)-a*a);
        double c=a*a-l*l-q,K=q+(l-a)*(l-a);
        State p={1/r,inv*sqrt(delta*sig)/(r*r*abs(E)),mu,s*y*inv*sqrt(sig)/abs(E),azimuth,s,-mu*y*inv*sqrt(sig)/abs(E),0,-l/s};
        auto rates=[&](State f){
            double u=f.u,m=f.m,D=1-2*u+a*a*u*u;
            double accel=-(q+l*l+2*a*a*m*m);
            return State{f.v,(c+3*K*u-2*a*a*q*u*u)*u,f.n,(c-2*a*a*m*m)*m,
                -a*(2*u-a*l*u*u)/std::max(1e-8,D), f.dX,accel*f.X,f.dY,accel*f.Y};
        };
        const double base=accuracy*.053/std::max(2.,sqrt(std::abs(c))+1);
        double elapsed=0;
        auto timeRate=[&](State f){
            double radius=1/f.u, rr=radius*radius+a*a;
            return a*(l-a*(1-f.m*f.m))+rr*(rr-a*l)/(rr-2*radius);
        };
        for(int i=0;i<4200;i++){
            double h=targetDepth<1.e19 ? std::min(base,.015*p.u) : base;
            auto k1=rates(p),k2=rates(add(p,k1,h/2)),k3=rates(add(p,k2,h/2)),k4=rates(add(p,k3,h));
            auto next=add(add(add(add(p,k1,h/6),k2,h/3),k3,h/3),k4,h/6);
            if(targetDepth<1.e19){
                auto depth=[&](State q){
                    double az=q.phi-azimuth;
                    return (s*(q.X*cos(az)-q.Y*sin(az))+mu*q.m)/q.u;
                };
                double delay=h*(timeRate(p)+2*timeRate(add(p,k1,h/2))+2*timeRate(add(p,k2,h/2))+timeRate(add(p,k3,h)))/6;
                double d1=depth(p),d2=depth(next);
                if(d1>=targetDepth && d2<=targetDepth){
                    double f=(d1-targetDepth)/(d1-d2);
                    double phi=std::lerp(p.phi,next.phi,f)+atan2(std::lerp(p.Y,next.Y,f),std::lerp(p.X,next.X,f));
                    return {3,1/std::lerp(p.u,next.u,f),phi,std::lerp(p.m,next.m,f),1,elapsed+f*delay};
                }
                elapsed+=delay;
            }
            if(path && next.m!=p.m){
                // Visit every semi-transparent surface in ray order, also beyond a grazing
                // outer edge. More distant intersections contribute until an opaque core.
                constexpr double planes[5]={-.076,-.037,0.,.037,.076};
                for(int j=0;j<5;j++){
                    int i=next.m>p.m?j:4-j;double latitude=planes[i];
                    if((p.m<latitude)==(next.m<latitude))continue;
                    double f=(latitude-p.m)/(next.m-p.m),u=std::lerp(p.u,next.u,f);
                    if(u<=1/25. || u>=1/inner)continue;
                    double R=1/u,r32=R*sqrt(R),omega=1/(r32+a);
                    double az=std::lerp(p.phi,next.phi,f)+atan2(std::lerp(p.Y,next.Y,f),std::lerp(p.X,next.X,f));
                    double invUt=sqrt(1-3/R+2*a/r32)/(1+a/r32);
                    int layer=std::abs(i-2);
                    path->hits[path->count++]={{1,R,az,latitude,invUt/(abs(E)*(1-omega*l))},layer};
                    if((layer==0 && R>=6.75 && R<=16) || path->count==int(path->hits.size()))return {0};
                }
            }
            if(!path && disk && (p.m<0)!=(next.m<0)){
                double t=p.m/(p.m-next.m), u=std::lerp(p.u,next.u,t);
                if(u>1/25. && u<1/inner){
                    double R=1/u,omega=1/(pow(R,1.5)+a);
                    double invUt=sqrt(1-3/R+2*a/pow(R,1.5))/(1+a/pow(R,1.5));
                    return {1,R,(std::lerp(p.phi,next.phi,t)+atan2(std::lerp(p.Y,next.Y,t),std::lerp(p.X,next.X,t))),0,invUt/(abs(E)*(1-omega*l))};
                }
            }
            if(next.u>=1/(horizon+.0004))return {0};
            if(next.u<=0){
                double t=p.u/(p.u-next.u);
                return {2,0,(std::lerp(p.phi,next.phi,t)+atan2(std::lerp(p.Y,next.Y,t),std::lerp(p.X,next.X,t))),clamp(std::lerp(p.m,next.m,t),-1,1)};
            }
            p=next;
        }
        return {-1};
    }
};
Lens camera(double t,double a=.94){
    double angle=2*pi*t,approach=(1-cos(angle))*.5;
    double R=90-57*approach, incl=(87.4+1.15*sin(angle))*pi/180;
    // Cropping the overscan plates in the final edit restores the changing apparent size.
    return {a,R,cos(incl),incl,36.5-16.5*approach,.10*sin(angle),5.5,1+sqrt(1-a*a)};
}
RGB sky(Event e){
    double p=std::remainder(e.phi,2*pi),lat=asin(clamp(e.mu,-1,1));
    double x=cos(lat)*cos(p),y=cos(lat)*sin(p),z=e.mu;
    double band=z+.37*y-.07*x;
    double granular=.47*noise(y*23+x*6,z*23)+.32*noise(y*78+x*15,z*78)+.21*noise(y*220,z*220+x*32);
    double clouds=exp(-band*band/.023)*pow(granular,3.5);
    RGB c={.004+clouds*.22,.006+clouds*.26,.011+clouds*.34};
    // Equirectangular star catalogue, with deterministic positions and colour.
    for(int lev=0;lev<3;lev++){
        int grid=lev==0?166:lev==1?540:1400;
        double sx=(p+pi)/(2*pi)*(2*grid),sy=(lat+pi/2)/pi*grid;
        int ix=floor(sx),iy=floor(sy);int cell=(ix%(2*grid)+2*grid)%(2*grid);
        double h=random2(cell,iy,193+lev);
        if(h>.967-(lev==2?.06:0)){
            double dx=(sx-ix)-(.18+.64*random2(cell,iy,85)),dy=(sy-iy)-(.18+.64*random2(cell,iy,194));
            double sig=lev==0?.036:lev==1?.065:.11;
            double d=(dx*dx+dy*dy)/(sig*sig);
            double brightness=(exp(-d*.5)+.035*exp(-d*.06))*(lev==0?.85:lev==1?.6:.28)*(.35+.75*random2(cell,iy,33));
            c[0]+=brightness*(.66+.34*h);c[1]+=brightness*.92;c[2]+=brightness;
        }
    }
    return c;
}
RGB shade(Event e,double t){
    if(e.kind<=0)return {.0014,.0019,.0030};
    if(e.kind==2)return sky(e);
    double r=e.r,lr=log(r/5.5),omega=1/(pow(r,1.5)+.94);
    double phase=e.phi+4.2*lr-omega*8*sin(2*pi*t);
    // An advected filament field, anisotropic along the circular flow.
    double az=cos(phase),bz=sin(phase);
    double warp=noise(az*2.8+bz,lr*8+bz)*.75+noise(bz*7,lr*10+az)*.22;
    double layers=.48*noise(az*4+bz*2,lr*31+warp*6+bz)+.31*noise(bz*10+az*2,lr*96+warp*14+az)+.21*noise(az*18+bz*6,lr*251+19*warp);
    double cloud=noise(az*3.5+bz,lr*13+bz);
    double flux=pow(5.5/r,3)*std::max(0.,1-sqrt(5.5/r));
    double F=flux*7.0*pow(e.g,4)*pow(.24+1.65*layers,2.5)*(.52+.91*cloud)*(1-smooth(14,25,r));
    // Film palette: a compressive exposure curve and warmer cool zones.
    double I=1-exp(-2.7*sqrt(std::max(0.,F)));
    double heat=clamp(.22+.58*I+.24*clamp((e.g-.65)/.8));
    return {.006+1.16*I,.005+I*(.34+.72*heat),.006+I*(.16+.76*heat*heat)};
}
#include "infall.hpp"
#include "film.hpp"
#include "wide.hpp"
std::vector<unsigned char> renderFrame(int w,int h,double t,const Assets& assets,bool plunge=false){
    if(!plunge){
        static const Pass orbit;
        return wideFrame(w,h,t,assets,orbit);
    }
    auto lens=camera(t);
    double phase=2*pi*t, approach=.5-.5*cos(phase);
    Infall rain(plungeRadius(t));
    double roll=(-8+6*sin(phase+.2))*pi/180;
    double cr=cos(roll), sr=sin(roll);
    double cx=.57+.075*sin(phase+.65), cy=.48-.055*approach;
    double scale=1.06+.19*approach;
    std::vector<unsigned char> pixels(w*h*3);std::atomic<int> row(0);std::vector<std::thread> workers;
    constexpr int grid=4;
    int cols=(w+grid-1)/grid+1,rows=(h+grid-1)/grid+1;
    std::vector<Event> map(cols*rows);
    double step=2*lens.extent/(lens.r*w*scale);
    auto trace=[&](int x,int y){
        if(plunge){
            double px=(x+.5-w*.52)*2/w,py=(h*.44-y-.5)*2/w;
            double roll=.09*sin(pi*t);
            return rain.ray((px*cos(roll)+py*sin(roll))*1.04,(-px*sin(roll)+py*cos(roll))*1.04,.30+1.7*smooth(.18,.95,t));
        }
        double dx=(x+.5-w*cx)*step,dy=(h*cy-y-.5)*step;
        return lens.ray(cr*dx+sr*dy,-sr*dx+cr*dy);
    };
    for(int i=0;i<8;i++)workers.emplace_back([&]{int j;while((j=row++)<rows)for(int x=0;x<cols;x++)map[j*cols+x]=trace(x*grid,j*grid);});
    for(auto &th:workers)th.join();
    workers.clear();row=0;
    for(int n=0;n<8;n++)workers.emplace_back([&]{
        int y;
        while((y=row++)<h)for(int x=0;x<w;x++){
            int idx=(y/grid)*cols+x/grid;
            Event a=map[idx], b=map[idx+1], c=map[idx+cols], d=map[idx+cols+1],ev=a;
            // Interpolate only within a smooth optical branch. At sharp boundaries
            // and near the critical curve, trace that sensor pixel individually.
            if(b.kind!=a.kind || c.kind!=a.kind || d.kind!=a.kind ||
               abs(a.phi-b.phi)+abs(a.phi-c.phi)+abs(a.phi-d.phi)>.10 ||
               abs(a.r-b.r)+abs(a.r-c.r)+abs(a.r-d.r)>.8){
                ev=trace(x,y);
            }else if(a.kind>0){
                float tx=(x%grid)/float(grid),ty=(y%grid)/float(grid);
                auto mix=[&](double Event::*field){return std::lerp(std::lerp(a.*field,b.*field,tx),std::lerp(c.*field,d.*field,tx),ty);};
                ev.r=mix(&Event::r);ev.phi=mix(&Event::phi);ev.mu=mix(&Event::mu);ev.g=mix(&Event::g);
            }
            auto color=shade(ev,t);
            for(int k=0;k<3;k++)pixels[(y*w+x)*3+k]=std::lround(255*clamp(color[k]));
        }
    });
    for(auto &th:workers)th.join();
    composite(pixels,w,h,t,assets,plunge);return pixels;
}
int main(int argc,char**argv){
    if(argc==2 && std::string(argv[1])=="--pass-check"){
        Pass pass;
        auto nearest=std::min_element(pass.knots.begin(),pass.knots.end(),[](auto &a,auto &b){return a.ship.r<b.ship.r;});
        printf("pericentre arrival fraction %.6f\n",(nearest->arrival-pass.knots.front().arrival)/(pass.knots.back().arrival-pass.knots.front().arrival));
        for(double t:{0.,.1,.25,.5,.75,.9,1.}){
            auto p=pass.at(t);double u=(p.x*cos(Pass::roll)-p.y*sin(Pass::roll))*Pass::camRadius/(2*Pass::extent);
            double v=(p.x*sin(Pass::roll)+p.y*cos(Pass::roll))*Pass::camRadius/(2*Pass::extent);
            printf("t %.2f r %.3f screen x %.4f y %.4f arrival %.3f\n",t,p.ship.r,Pass::centerX+u,Pass::centerY-v*1.6,p.arrival);
        }
        printf("max radial first-integral residual %.3g; target angular residual %.3g\n",pass.maxConstraint,pass.maxResidual);
        return pass.maxConstraint<1e-8 && pass.maxResidual<1e-6 ? 0:1;
    }
    if(argc==2 && std::string(argv[1])=="--check"){
        auto l=camera(0,0);l.disk=false;double theory=3*sqrt(3.)*sqrt(1-2/l.r)/l.r;
        double lo=0,hi=.5;for(int i=0;i<45;i++){double mid=(lo+hi)/2;if(l.ray(tan(mid),0,.25).kind==0)lo=mid;else hi=mid;}
        printf("Schwarzschild shadow half-angle: numeric %.8f rad, analytic %.8f rad\n",lo,asin(theory));
        auto k=camera(.35);int differences=0,compared=0;double maxRad=0,worstG=0;
        for(int j=-15;j<=15;j++)for(int i=-25;i<=25;i++){
            auto p=k.ray(i*.012,j*.012),q=k.ray(i*.012,j*.012,.5);
            if(p.kind!=q.kind){differences++;continue;}if(p.kind!=1)continue;
            compared++;maxRad=std::max(maxRad,abs(p.r-q.r)/q.r);worstG=std::max(worstG,abs(p.g-q.g)/q.g);
        }
        printf("Kerr step halving: %d disc rays, %d changes of end state, max fractional r %.5g, g %.5g\n",compared,differences,maxRad,worstG);
        // Independently project the double roots R(r)=R'(r)=0 of the
        // radial potential onto the same finite-distance ZAMO's screen.
        auto vacuum=camera(.46);vacuum.disk=false;
        double spin=vacuum.a,R=vacuum.r,mu=vacuum.mu,sine=sin(vacuum.incline);
        double S=R*R+spin*spin*mu*mu,D=R*R-2*R+spin*spin;
        double A=pow(R*R+spin*spin,2)-spin*spin*D*sine*sine;
        double lapse=sqrt(S*D/A),drag=2*spin*R/A,maxCritical=0;int boundaryRays=0;
        for(double rp=vacuum.horizon+.01;rp<4;rp+=.045){
            double l=(rp*rp*(rp-3)+spin*spin*(rp+1))/(spin*(1-rp));
            double q=pow(rp,3)*(4*spin*spin-rp*pow(rp-3,2))/(spin*spin*pow(rp-1,2));
            double polar=q+mu*mu*(spin*spin-l*l/(sine*sine));
            if(polar<0)continue;
            double absE=lapse/(1-drag*l);
            double nPhi=-l*absE/(sqrt(A/S)*sine);
            double nTheta=sqrt(polar/S)*absE;
            double inward=sqrt(1-nPhi*nPhi-nTheta*nTheta);
            for(int sign:{-1,1}){
                double x=nPhi/inward,y=sign*nTheta/inward;
                double low=.98,high=1.02;
                for(int j=0;j<26;j++){
                    double mid=(low+high)/2;
                    if(vacuum.ray(x*mid,y*mid,.5).kind==0)low=mid;else high=mid;
                }
                maxCritical=std::max(maxCritical,abs(.5*(low+high)-1));
                boundaryRays++;
            }
        }
        printf("Kerr analytic critical curve: %d directions, max fractional screen radius error %.5g\n",boundaryRays,maxCritical);
        return checkInfall() && abs(lo-asin(theory))<1e-5 && differences<4 && maxRad<.02 && boundaryRays>70 && maxCritical<.001 ? 0:1;
    }
    if(argc<6){fprintf(stderr,"kerr WIDTH HEIGHT ASSET_DIR phase output.ppm | WIDTH HEIGHT ASSET_DIR movie FRAME_COUNT\n");return 2;}
    int w=atoi(argv[1]),h=atoi(argv[2]);Assets assets(argv[3]);
    bool plunge=std::string(argv[4])=="plunge";
    if(std::string(argv[4])=="movie" || plunge){
        int count=atoi(argv[5]);
        for(int frame=0;frame<count;frame++){
            auto image=renderFrame(w,h,double(frame)/count,assets,plunge);
            if(fwrite(image.data(),1,image.size(),stdout)!=image.size())return 3;
            if(frame%24==0)fprintf(stderr,"frame %d/%d\n",frame,count);
        }
    }else{
        auto pixels=renderFrame(w,h,atof(argv[4][0]=='p' ? argv[4]+1 : argv[4]),assets,argv[4][0]=='p');
        FILE *f=fopen(argv[5],"wb");if(!f)return 2;fprintf(f,"P6\n%d %d\n255\n",w,h);fwrite(pixels.data(),1,pixels.size(),f);return fclose(f);
    }
}
