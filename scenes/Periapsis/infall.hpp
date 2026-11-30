// Kerr ingoing coordinates (v,r,theta,phi_tilde) are regular at the future horizon.
// E=1, Lz=Q=0 timelike rain observer. Its proper-time radial velocity is -S/Sigma.
struct Infall {
    double a=.94,theta=77*pi/180,r,mu,s,sigma,S,delta,P,gtt,gtf,grf,gff,erNorm,erPhi,phi;
    double horizon=1+sqrt(1-a*a),lower=1-sqrt(1-a*a);
    explicit Infall(double radius):r(radius){
        mu=cos(theta);s=sin(theta);sigma=r*r+a*a*mu*mu;
        double area=r*r+a*a;
        S=sqrt(2*r*area);delta=area-2*r;
        P=area/(area+S); // covariant radial component of observer four-velocity
        gtt=2*r/sigma-1;gtf=-2*r*a*s*s/sigma;grf=-a*s*s;gff=(area+2*r*a*a*s*s/sigma)*s*s;
        // (P,1,0,0) is orthogonal to the observer. Orthogonalize against d/dphi.
        erPhi=-(gtf*P+grf)/gff;
        erNorm=sqrt(gtt*P*P+2*P-erPhi*erPhi*gff);
        phi=ingoingOffset(16);
        int n=96;double dr=(r-16)/n;
        for(int i=0;i<n;i++){
            double v=16+(i+.5)*dr, A=v*v+a*a;
            phi+=a*dr/(A+sqrt(2*v*A));
        }
    }
    double ingoingOffset(double radius)const{
        return a/(horizon-lower)*log(abs((radius-horizon)/(radius-lower)));
    }
    Event direction(double nr,double nt,double nf,double accuracy=1,bool vacuum=false)const{
        // The past-directed unit-energy photon has k = -U + nr*er + nt*et + nf*ef.
        double Er=-(gtt*P+1+gtf*erPhi)/erNorm;
        double E=-1+nr*Er-nf*gtf/sqrt(gff);
        double L=nf*sqrt(gff),pTheta=nt*sqrt(sigma);
        double Q=pTheta*pTheta+mu*mu*(L*L/(s*s)-a*a*E*E);
        double C=a*a*E*E-L*L-Q,K=Q+(L-a*E)*(L-a*E);
        double rDot=S+sigma*nr/erNorm;
        State p={1/r,-rDot/(r*r),mu,-s*pTheta,phi,s,mu*pTheta,0,L/s};
        auto rate=[&](State f){
            double u=f.u,m=f.m,D=1-2*u+a*a*u*u,pe=E*(1+a*a*u*u)-a*L*u*u;
            // Rationalize (pe-v)/D on rays crossing the future horizon.
            double quotient=abs(pe+f.v)>abs(pe-f.v) ? K*u*u/(pe+f.v) : (pe-f.v)/(abs(D)>1e-14?D:copysign(1e-14,D));
            double angular=-(Q+L*L+2*a*a*E*E*m*m);
            return State{f.v,(C+3*K*u-2*a*a*Q*u*u)*u,f.n,(C-2*a*a*E*E*m*m)*m,
                a*(quotient-E),f.dX,angular*f.X,f.dY,angular*f.Y};
        };
        double h=.047*accuracy/std::max({1.,abs(E),sqrt(abs(C)),sqrt(abs(K))});
        for(int i=0;i<3500;i++){
            auto k1=rate(p),k2=rate(add(p,k1,h/2)),k3=rate(add(p,k2,h/2)),k4=rate(add(p,k3,h));
            auto n=add(add(add(add(p,k1,h/6),k2,h/3),k3,h/3),k4,h/6);
            auto az=[&](double f){return std::lerp(p.phi,n.phi,f)+atan2(std::lerp(p.Y,n.Y,f),std::lerp(p.X,n.X,f));};
            if(!vacuum && (p.m<0)!=(n.m<0)){
                double f=p.m/(p.m-n.m),u=std::lerp(p.u,n.u,f);
                if(u>1/25. && u<1/5.5){
                    double R=1/u,R32=pow(R,1.5),omega=1/(R32+a);
                    double invUt=sqrt(1-3/R+2*a/R32)/(1+a/R32);
                    double g=invUt/(-E+omega*L);
                    if(g>0)return {1,R,az(f)-ingoingOffset(R),0,g};
                }
            }
            if(n.u<=0){
                if(E>=0)return {0};
                double f=p.u/(p.u-n.u);
                return {2,0,az(f),clamp(std::lerp(p.m,n.m,f),-1,1)};
            }
            // Exclude the other exterior/past horizon of the maximally extended metric.
            if(n.u>=1/lower || (p.u<1/horizon && n.u>=1/horizon) ||
                (p.u>=1/horizon && n.u<1/horizon && E*(horizon*horizon+a*a)-a*L>=0))return {0};
            p=n;
        }
        return {-1};
    }
    Event ray(double x,double y,double angle)const{
        double inv=1/sqrt(1+x*x+y*y);
        return direction((-cos(angle)+x*sin(angle))*inv,-y*inv,(sin(angle)+x*cos(angle))*inv);
    }
};
double plungeRadius(double t){
    // The trajectory is sampled in radius; the edit dwells on the crossing.
    double end=1.04;
    return end+(16-end)*pow(std::max(0.,1-t),2.95);
}
bool checkInfall(){
    Infall rain(16);double A=pow(rain.r*rain.r+rain.a*rain.a,2)-rain.a*rain.a*rain.delta*rain.s*rain.s;
    double beta=-rain.S/sqrt(A),gamma=1/sqrt(1-beta*beta);
    Lens zamo={rain.a,rain.r,rain.mu,rain.theta,1,rain.phi-rain.ingoingOffset(rain.r),5.5,rain.horizon};
    int agree=0,diskCount=0;double worstR=0,worstAz=0;
    for(int j=-8;j<=8;j++)for(int i=-12;i<=12;i++){
        double x=i*.038,y=j*.031,inv=1/sqrt(1+x*x+y*y);
        double radial=gamma*(-inv-beta);
        auto a=rain.direction(-inv,-y*inv,x*inv,.5);
        auto b=zamo.ray(x*inv/(-radial),y*inv/(-radial),.5);
        agree+=a.kind==b.kind;
        if(a.kind==1 && b.kind==1){
            diskCount++;worstR=std::max(worstR,abs(a.r/b.r-1));
            worstAz=std::max(worstAz,abs(std::remainder(a.phi-b.phi,2*pi)));
        }
    }
    int sources[3]={};int unresolved=0;
    for(int k=0;k<3;k++){
        Infall surface(rain.horizon+(k-1)*.00001);
        for(int j=-8;j<=8;j++)for(int i=0;i<48;i++){
            double u=j/9.,v=sqrt(1-u*u),ang=2*pi*(i+.5)/48;
            auto e=surface.direction(v*cos(ang),u,v*sin(ang));
            if(e.kind==1||e.kind==2)sources[k]++;
            if(e.kind<0 || !std::isfinite(e.phi))unresolved++;
        }
    }
    printf("Infall: exterior cross-coordinate match %d/425 (%d disk), max relative r %.5g, azimuth %.5g rad. Luminous rays at H-epsilon,H,H+epsilon: %d,%d,%d of 816; unresolved %d.\n",agree,diskCount,worstR,worstAz,sources[0],sources[1],sources[2],unresolved);
    return agree==425 && diskCount>0 && worstR<.003 && worstAz<.005 && sources[0]>0 && unresolved==0;
}
