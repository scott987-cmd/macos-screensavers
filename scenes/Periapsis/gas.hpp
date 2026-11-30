// Look up the advected temperature tracer and its compressed folds in disk coordinates.
#include <fstream>
struct GasMovie {
    unsigned w,h,count,overlap;
    std::vector<unsigned char> data,frame;
    explicit GasMovie(const std::string& dir) {
        std::ifstream file(dir+"/disk-flow.bin",std::ios::binary);
        uint32_t dims[4]={};file.read((char*)dims,sizeof dims);
        w=dims[0];h=dims[1];count=dims[2];overlap=dims[3];
        if(w!=1536||h!=384||count!=216||overlap!=36)throw std::runtime_error("regenerate disk-flow.bin with disk_flow.py");
        frame.resize(size_t(w)*h*2);data.resize(frame.size()*(count+overlap));
        if(!file.read((char*)data.data(),data.size()))throw std::runtime_error("incomplete gas field");
    }
    void prepare(double phase) {
        double q=overlap+phase*count;unsigned i=std::min((unsigned)q,count+overlap-1);
        float f=q-i,blend=smooth(count,count+overlap,q);
        auto raw=[&](unsigned n){return data.data()+frame.size()*std::min(n,count+overlap-1);};
        auto a=raw(i),b=raw(i+1);
        if(i<count){
            for(size_t j=0;j<frame.size();j++)frame[j]=a[j]+f*(b[j]-a[j])+.5f;
        }else{
            auto c=raw(i-count),d=raw(i-count+1);
            for(size_t j=0;j<frame.size();j++)
                frame[j]=std::lerp(a[j]+f*(b[j]-a[j]),c[j]+f*(d[j]-c[j]),blend)+.5f;
        }
    }
    std::array<float,2> sample(float x,float y)const {
        x-=w*std::floor(x/w);y=std::clamp(y,0.f,float(h-2));
        int i=std::min(int(x),int(w)-1),j=int(y);float u=x-i,v=y-j;
        auto a=frame.data()+2*(j*w+i),b=frame.data()+2*(j*w+(i+1)%w);
        std::array<float,2> result;
        for(int k=0;k<2;k++)result[k]=std::lerp(std::lerp(float(a[k]),float(b[k]),u),
             std::lerp(float(a[2*w+k]),float(b[2*w+k]),u),v)/255.f;
        return result;
    }
};
struct FireSample {
    float longitude=0,radius=0,exposure=0,heat=0,opacity=0;
    static FireSample from(Event e) {
        if(e.kind!=1)return {};
        double R=e.r,flux=pow(5.5/R,3)*std::max(0.,1-sqrt(5.5/R))*(1-smooth(14,25,R));
        return {float(e.phi*1536/(2*pi)),float(384*(.075+.85*log(R/5.5)/log(25/5.5))),
                float(4.6*sqrt(flux)*e.g*e.g),float(clamp(.27+.43*e.g+.42*sqrt(flux))),float(smooth(5.5,6.75,R)*(1-smooth(16,25,R)))};
    }
};
// Mix radiance along the sampled ray, then apply the display curve once.
struct OpticalPixel {
    uint32_t offset=0;
    uint8_t count=0;bool escape=false;
    float skyPhi=0,skyMu=0;
};
struct Segment {
    uint16_t longitude,radius;
    __fp16 exposure,heat,opacity;
    uint16_t layer;
    Segment()=default;
    Segment(Crossing c,double boost){
        c.light.g*=boost;auto f=FireSample::from(c.light);
        double turns=f.longitude/1536.;
        longitude=uint16_t(std::lround((turns-floor(turns))*65535));
        radius=uint16_t(std::lround(clamp(f.radius/384.)*65535));exposure=f.exposure;
        heat=f.heat;opacity=f.opacity;layer=c.layer;
    }
    FireSample sample()const{return {longitude*(1536.f/65535),radius*(384.f/65535),exposure,heat,opacity};}
};
using Light=std::array<float,3>;
inline Light illuminate(FireSample hit,const GasMovie& gas,float longitude,int altitude,float &alpha){
    auto v=gas.sample(hit.longitude+longitude+altitude*4.8f,hit.radius+altitude*1.7f);
    float dye=v[0],fold=v[1],hot=dye*dye;
    float power=hit.exposure*(.055f+2.35f*hot+.93f*fold*(.22f+dye));
    float heat=std::clamp(.45f*hit.heat+.58f*dye+.30f*fold,0.f,1.f);
    alpha=altitude==0?1.f:std::clamp((hot*(.35f+.85f*fold)-.065f)*(altitude==1?1.14f:.70f),0.f,.69f);
    float blue=.065f+.70f*heat*heat;
    return {power*1.54f,power*(.38f+.71f*heat),power*blue};
}
inline unsigned char tone(float linear){
    static const auto curve=[](){
        std::array<unsigned char,8193> lut{};
        for(int i=0;i<=8192;i++)lut[i]=std::lround(255*(1-std::exp(-i/1024.f)));
        return lut;
    }();
    return curve[std::clamp(int(linear*1024.f+.5f),0,8192)];
}
inline void atmosphereColor(const OpticalPixel& p,const Segment* path,const GasMovie& gas,float phi,float skyAngle,unsigned char* out){
    Light sum{.0014f,.0021f,.0033f};
    if(p.escape){
        auto c=sky({2,0,p.skyPhi+skyAngle,p.skyMu});
        for(int k=0;k<3;k++)sum[k]=float(c[k])*.78f;
    }
    for(int i=int(p.count)-1;i>=0;i--){
        auto hit=path[i].sample();float alpha;int layer=path[i].layer;
        auto light=illuminate(hit,gas,phi,layer,alpha);
        float emission=layer==0?1:1.03f+.09f*layer;
        for(int k=0;k<3;k++)sum[k]=std::lerp(sum[k],light[k]*emission,alpha*hit.opacity);
    }
    for(int k=0;k<3;k++)out[k]=tone(sum[k]);
}
