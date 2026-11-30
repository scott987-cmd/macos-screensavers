// The establishing shot and the external tracking shot share one disk and one flying clock.
#include "flyby.hpp"
#include "gas.hpp"
struct ShotMap {
    int w,h; bool rim;std::vector<std::vector<Segment>> paths;std::vector<OpticalPixel> optics;std::vector<unsigned char> stars;
    ShotMap(int width,int height,bool close):rim(close){
        w=width+(rim?int(.28*width)+3:0);h=height+(rim?int(.12*height)+3:0);
        paths.resize(h);optics.resize(size_t(w)*h);stars.resize(size_t(w)*h*3);
        auto lens=Pass::observer();
        if(rim){
            double latitude=14.5*pi/180;
            lens={.94,15.5,sin(latitude),pi/2-latitude,1,0,5.5,1+sqrt(1-.94*.94)};
        }
        double roll=rim?-.23:Pass::roll,cr=cos(roll),sr=sin(roll);
        double step=rim?.81/width:2*Pass::extent/(Pass::camRadius*width);
        double cx=rim?w*.5:width*Pass::centerX,cy=rim?h*.5:height*Pass::centerY;
        std::atomic<int> row(0);std::vector<std::thread> workers;
        for(int i=0;i<8;i++)workers.emplace_back([&]{
            for(int y;(y=row++)<h;)for(int x=0;x<w;x++){
                double dx=(x+.5-cx)*step,dy=(cy-y-.5)*step;
                double px=cr*dx+sr*dy,py=-sr*dx+cr*dy;
                if(rim){
                    // Local optics track the approaching limb. Convert the ray from the
                    // moving camera to the zero-angular-momentum observer frame.
                    px-=.018;py+=.033;
                    double inv=1/sqrt(1+px*px+py*py),beta=.22,gamma=1/sqrt(1-beta*beta);
                    double nRad=-inv,nPhi=px*inv;
                    px=gamma*(nPhi-beta)/(-nRad);
                }
                RayContents path;
                Event hit=lens.ray(px,py,1,1.e20,&path);
                double boost=1;
                if(rim){
                    double nPhi=px/sqrt(1+px*px+py*py),beta=.22;
                    boost=(1+beta*nPhi)/sqrt(1-beta*beta);
                }
                auto &p=optics[size_t(y)*w+x];p.offset=paths[y].size();p.count=path.count;
                for(int k=0;k<path.count;k++)paths[y].emplace_back(path.hits[k],boost);
                if(hit.kind==2){p.escape=true;p.skyPhi=hit.phi;p.skyMu=hit.mu;}
                if(!rim && p.escape && !p.count){
                    auto c=sky(hit);for(int k=0;k<3;k++)stars[(size_t(y)*w+x)*3+k]=tone(c[k]*.78f);
                }
            }
        });
        for(auto &th:workers)th.join();
    }
    std::vector<unsigned char> expose(int width,int height,double progress,const GasMovie& gas)const{
        // The camera traverses a constant-radius arc. Axial symmetry permits reuse of
        // the transfer map, with emission longitude and the stellar sky advanced together.
        double az=0;
        if(rim){
            constexpr double r=15.5,a=.94,beta=.22;
            double mu=sin(14.5*pi/180),s=sqrt(1-mu*mu),sigma=r*r+a*a*mu*mu,delta=r*r-2*r+a*a;
            double A=pow(r*r+a*a,2)-a*a*delta*s*s;
            double omega=2*a*r/A+sqrt(sigma*delta/A)*beta/(sqrt(A/sigma)*s);
            az=-.49+omega*progress*35.52;
        }
        float lon=az*1536/(2*pi);
        double ox=rim?(w-width-2)*(.08+.84*progress):0;
        double oy=rim?(h-height-2)*(.18+.60*progress):0;
        int ix=ox,iy=oy;
        float ux=ox-ix,uy=oy-iy;
        int sw=width+(rim?1:0),sh=height+(rim?1:0);
        std::vector<unsigned char> raw(size_t(sw)*sh*3);
        std::atomic<int> row(0);std::vector<std::thread> workers;
        for(int j=0;j<8;j++)workers.emplace_back([&]{
            for(int y;(y=row++)<sh;)for(int x=0;x<sw;x++){
                size_t idx=size_t(y+iy)*w+x+ix;
                auto &p=optics[idx];auto dest=&raw[(size_t(y)*sw+x)*3];
                if(!rim && p.escape && !p.count){
                    for(int k=0;k<3;k++)dest[k]=stars[idx*3+k];
                }else atmosphereColor(p,p.count?&paths[y+iy][p.offset]:nullptr,gas,lon,az,dest);
            }
        });
        for(auto &th:workers)th.join();
        if(!rim)return raw;
        std::vector<unsigned char> result(size_t(width)*height*3);
        for(int y=0;y<height;y++)for(int x=0;x<width;x++)for(int k=0;k<3;k++){
            auto a=&raw[(size_t(y)*sw+x)*3+k];
            result[(size_t(y)*width+x)*3+k]=std::lround(std::lerp(std::lerp(float(a[0]),float(a[3]),ux),
                 std::lerp(float(a[3*sw]),float(a[3*sw+3]),ux),uy));
        }
        return result;
    }
};
constexpr double rimStart=14./40,rimEnd=23./40;
// Slower playback through periapsis, with continuous camera time at the loop boundary.
double orbitalPhase(double t){
    auto segment=[](double a,double b,double v0,double v1,double u,double duration){
        double u2=u*u,u3=u2*u;
        return (2*u3-3*u2+1)*a+(u3-2*u2+u)*duration*v0+(-2*u3+3*u2)*b+(u3-u2)*duration*v1;
    };
    if(t<rimStart)return segment(.085,.405,1.13,.83,t/rimStart,rimStart);
    if(t<rimEnd)return std::lerp(.405,.55,(t-rimStart)/(rimEnd-rimStart));
    double phase=segment(.55,1.085,1.06,1.13,(t-rimEnd)/(1-rimEnd),1-rimEnd);
    return phase>=1?phase-1:phase;
}
std::vector<unsigned char> wideFrame(int w,int h,double t,const Assets& assets,const Pass& pass){
    double flightPhase=orbitalPhase(t);
    static GasMovie gas(assets.dir);
    gas.prepare(std::fmod(flightPhase+1-.085,1.0));
    const double first=0,last=.895;
    auto pose=pass.at(std::lerp(first,last,flightPhase));
    bool close=t>=rimStart && t<rimEnd;
    std::vector<unsigned char> pixels;
    if(close){
        static ShotMap rim(w,h,true);
        pixels=rim.expose(w,h,(t-rimStart)/(rimEnd-rimStart),gas);
    }else{
        static ShotMap wide(w,h,false);
        pixels=wide.expose(w,h,0,gas);
    }
    double cr=cos(Pass::roll),sr=sin(Pass::roll),f=w*Pass::camRadius/(2*Pass::extent);
    double shipX=w*Pass::centerX+f*(cr*pose.x-sr*pose.y),shipY=h*Pass::centerY-f*(sr*pose.x+cr*pose.y);
    double depth=Pass::camRadius-pose.ship.r*sqrt(1-pose.ship.mu*pose.ship.mu)*cos(pose.ship.phi);
    composite(pixels,w,h,flightPhase,assets,false,shipX,shipY,close?0:.030*w*205/depth);
    int cw=w/8,ch=h/8,x0=w-cw-std::lround(w*.020),y0=h-ch-std::lround(h*.032);
    auto ship=pose.ship;
    double opacity=smooth(0,.018,flightPhase)*(1-smooth(.982,1,flightPhase));
    std::atomic<int> row(0);std::vector<std::thread> workers;
    for(int n=0;n<6;n++)workers.emplace_back([&]{
        for(int y;(y=row++)<ch;)for(int x=0;x<cw;x++){
            double px=(x+.5-.55*cw)*.92/cw,py=(.43*ch-y-.5)*.92/cw;
            RayContents path;
            auto e=pass.cockpit(ship,px,py,&path);
            OpticalPixel p;p.escape=e.kind==2;p.skyPhi=e.phi;p.skyMu=e.mu;p.count=path.count;
            std::array<Segment,24> layers;
            for(int i=0;i<path.count;i++)layers[i]=Segment(path.hits[i],1);
            unsigned char sky[3];atmosphereColor(p,layers.data(),gas,0,0,sky);
            auto fg=assets.cabin.sample((x+.5f)*assets.cabin.w/cw,(y+.5f)*assets.cabin.h/ch);
            int b=((y+y0)*w+x+x0)*3;
            bool edge=(x==0||x==cw-1||y==0||y==ch-1);
            for(int k=0;k<3;k++){
                double c=edge?40:sky[k]*(1-fg[3]/255.)+fg[k]*.83;
                pixels[b+k]=std::lround(std::lerp(double(pixels[b+k]),c,opacity));
            }
        }
    });
    for(auto &thread:workers)thread.join();return pixels;
}
