// Timelike Kerr flyby. Proper time advances the Mino velocities via dτ/dλ = Σ.
struct ShipEvent {
    double r, radial, mu, polar, phi, time;
    ShipEvent advance(const ShipEvent& k,double h) const {
        return {r+h*k.r,radial+h*k.radial,mu+h*k.mu,polar+h*k.polar,phi+h*k.phi,time+h*k.time};
    }
};
struct ApparentShip {ShipEvent ship;double x,y,arrival;};
struct Pass {
    static constexpr double spin=.94,energy=1.026,peri=14.5,camRadius=220;
    static constexpr double extent=36.5, roll=-9*pi/180, centerX=.535,centerY=.54;
    const double peakMu=sin(47*pi/180);
    double L,Q,maxConstraint=0,maxResidual=0;
    std::vector<ApparentShip> knots;
    static Lens observer(){
        const double incl=84*pi/180;
        return {spin,camRadius,cos(incl),incl,extent,0,5.5,1+sqrt(1-spin*spin)};
    }
    double carter(double l)const{return peakMu*peakMu*(l*l/(1-peakMu*peakMu)-spin*spin*(energy*energy-1));}
    double potential(double r,double l)const{
        double delta=r*r-2*r+spin*spin,S=energy*(r*r+spin*spin)-spin*l;
        return S*S-delta*(r*r+pow(l-spin*energy,2)+carter(l));
    }
    ShipEvent derivative(ShipEvent p)const{
        double r=p.r,m=p.mu,rr=r*r+spin*spin,delta=rr-2*r,S=energy*rr-spin*L;
        double sigma=r*r+spin*spin*m*m,K=pow(L-spin*energy,2)+Q;
        double aE=spin*spin*(energy*energy-1);
        return {p.radial/sigma,(2*r*energy*S-(r-1)*(r*r+K)-r*delta)/sigma,
            p.polar/sigma,((aE-Q-L*L)*m-2*aE*m*m*m)/sigma,
            (spin*(S/delta-energy)+L/(1-m*m))/sigma,
            (spin*(L-spin*energy*(1-m*m))+rr*S/delta)/sigma};
    }
    ShipEvent step(ShipEvent p,double h)const{
        auto k1=derivative(p),k2=derivative(p.advance(k1,h/2)),k3=derivative(p.advance(k2,h/2)),k4=derivative(p.advance(k3,h));
        return p.advance(k1,h/6).advance(k2,h/3).advance(k3,h/3).advance(k4,h/6);
    }
    ApparentShip project(ShipEvent p) {
        auto lens=observer();
        double h=p.r*sqrt(1-p.mu*p.mu), side=h*sin(p.phi),forward=h*cos(p.phi);
        double depth=lens.r-forward*sin(lens.incline)-p.r*p.mu*lens.mu;
        double x=side/depth,y=(p.r*p.mu*sin(lens.incline)-forward*lens.mu)/depth;
        double targetZ=lens.r-depth;
        double skyY=p.r*p.mu*sin(lens.incline)-forward*lens.mu;
        auto residual=[&](Event q){
            if(q.kind!=3)throw std::runtime_error("ship is not visible along the trial ray");
            double h=q.r*sqrt(1-q.mu*q.mu),f=h*cos(q.phi);
            return std::array<double,2>{h*sin(q.phi)-side,q.r*q.mu*sin(lens.incline)-f*lens.mu-skyY};
        };
        Event hit;double err=0;
        for(int i=0;i<16;i++){
            hit=lens.ray(x,y,.35,targetZ);
            auto v=residual(hit);err=std::hypot(v[0],v[1])/p.r;
            if(err<1.e-8)break;
            const double d=1.e-6;
            auto vx=residual(lens.ray(x+d,y,.35,targetZ)),vy=residual(lens.ray(x,y+d,.35,targetZ));
            double A=(vx[0]-v[0])/d,B=(vy[0]-v[0])/d,C=(vx[1]-v[1])/d,D=(vy[1]-v[1])/d;
            double det=A*D-B*C;
            x-=(D*v[0]-B*v[1])/det;y-=(A*v[1]-C*v[0])/det;
        }
        maxResidual=std::max(maxResidual,err);
        if(err>1.e-6)throw std::runtime_error("unresolved direct ship image");
        return {p,x,y,p.time+hit.delay};
    }
    Pass(){
        double lo=0,hi=45;
        for(int i=0;i<70;i++){double mid=(lo+hi)/2;if(potential(peri,mid)>0)lo=mid;else hi=mid;}
        L=(lo+hi)/2;Q=carter(L);
        ShipEvent p={peri,0,peakMu,0,-.09,0},back=p;
        for(int j=0;j<500;j++)back=step(back,-.25);
        for(int j=0;j<=1000;j++){
            if(j%5==0){
                knots.push_back(project(back));
                maxConstraint=std::max(maxConstraint,abs(potential(back.r,L)-back.radial*back.radial)/pow(back.r,4));
            }
            back=step(back,.25);
        }
        for(size_t i=1;i<knots.size();i++)
            if(knots[i].arrival<=knots[i-1].arrival)throw std::runtime_error("nonmonotonic photon arrival");
    }
    ApparentShip at(double phase)const{
        double time=std::lerp(knots.front().arrival,knots.back().arrival,clamp(phase));
        auto b=std::lower_bound(knots.begin()+1,knots.end(),time,[](const ApparentShip &s,double v){return s.arrival<v;});
        auto a=b-1;double f=(time-a->arrival)/(b->arrival-a->arrival);
        auto mix=[&](double ShipEvent::*k){return std::lerp(a->ship.*k,b->ship.*k,f);};
        return {{mix(&ShipEvent::r),mix(&ShipEvent::radial),mix(&ShipEvent::mu),mix(&ShipEvent::polar),mix(&ShipEvent::phi),mix(&ShipEvent::time)},
                std::lerp(a->x,b->x,f),std::lerp(a->y,b->y,f),time};
    }
    Event cockpit(const ShipEvent& p,double x,double y,RayContents* path=nullptr)const{
        double r=p.r,m=p.mu,s=sqrt(1-m*m),sigma=r*r+spin*spin*m*m,delta=r*r-2*r+spin*spin;
        Lens local={spin,r,m,acos(m),1,p.phi,5.5,1+sqrt(1-spin*spin)};
        double A=pow(r*r+spin*spin,2)-spin*spin*delta*s*s;
        std::array<double,3> U={p.radial/sqrt(sigma*delta),-p.polar/(s*sqrt(sigma)),L/(s*sqrt(A/sigma))};
        double gamma=sqrt(1+U[0]*U[0]+U[1]*U[1]+U[2]*U[2]),d=1/sqrt(1+x*x+y*y);
        // Point the cabin lens at the apparent inward radial direction after aberration.
        double aim[3];for(int k=0;k<3;k++)aim[k]=((k==0?-1.:0.)+U[k]*(1-U[0]/(gamma+1)))/(gamma-U[0]);
        double sideNorm=sqrt(1-aim[2]*aim[2]);
        double right[3]={-aim[2]*aim[0]/sideNorm,-aim[2]*aim[1]/sideNorm,sideNorm};
        double up[3]={-aim[1]/sideNorm,aim[0]/sideNorm,0};
        std::array<double,3> n;for(int k=0;k<3;k++)n[k]=d*(aim[k]+x*right[k]+y*up[k]);
        double dot=U[0]*n[0]+U[1]*n[1]+U[2]*n[2],factor=dot/(gamma+1)-1;
        for(int i=0;i<3;i++)n[i]+=factor*U[i];
        auto hit=local.ray(n[2]/(-n[0]),n[1]/n[0],1,1.e20,path);
        if(path)for(int i=0;i<path->count;i++)path->hits[i].light.g/=gamma-dot;
        hit.g/=gamma-dot;return hit;
    }
};
