// Foreground miniature photography, camera blocking and optical diffusion.
#include <png.h>
#include <filesystem>
#include <stdexcept>
struct Image {
    int w,h; std::vector<unsigned char> data;
    explicit Image(const std::string &path){
        png_image p{};p.version=PNG_IMAGE_VERSION;
        if(!png_image_begin_read_from_file(&p,path.c_str()))throw std::runtime_error(path);
        p.format=PNG_FORMAT_RGBA;w=p.width;h=p.height;data.resize(PNG_IMAGE_SIZE(p));
        if(!png_image_finish_read(&p,nullptr,data.data(),0,nullptr))throw std::runtime_error(p.message);
        png_image_free(&p);
        for(size_t i=0;i<data.size();i+=4)for(int c=0;c<3;c++)data[i+c]=(unsigned(data[i+c])*data[i+3]+127)/255;
    }
    void halfSize(){
        int nw=w/2,nh=h/2;std::vector<unsigned char> small(nw*nh*4);
        for(int j=0;j<nh;j++)for(int i=0;i<nw;i++)for(int k=0;k<4;k++){
            int p=(j*2*w+i*2)*4+k;
            small[(j*nw+i)*4+k]=(unsigned(data[p])+data[p+4]+data[p+4*w]+data[p+4*w+4]+2)/4;
        }
        w=nw;h=nh;data=std::move(small);
    }
    std::array<float,4> sample(float x,float y)const{
        int i=int(x),j=int(y);float u=x-i,v=y-j;
        if(x<0||y<0||i>=w-1||j>=h-1)return {};
        const unsigned char *p=&data[(j*w+i)*4];
        std::array<float,4> col;
        for(int k=0;k<4;k++)col[k]=(1-v)*((1-u)*p[k]+u*p[k+4])+v*((1-u)*p[4*w+k]+u*p[4*w+4+k]);
        return col;
    }
};
struct Assets{
    std::string dir; Image cabin;std::vector<Image> hull;
    Assets(std::string dir):dir(dir),cabin(dir+"/cabin.png"){
        for(int i=0;i<32;i++){char name[32];snprintf(name,sizeof name,"/hull%02d.png",i);hull.emplace_back(dir+name);hull.back().halfSize();}
    }
};
void diffuse(std::vector<float>& g,int w,int h,int rad,int passes){
    std::vector<float> tmp(w*h);
    for(int pass=0;pass<passes;pass++){
        for(int j=0;j<h;j++){
            float sum=0;
            for(int i=-rad;i<=rad;i++)sum+=g[j*w+std::clamp(i,0,w-1)];
            for(int i=0;i<w;i++){
                tmp[j*w+i]=sum/(2*rad+1);
                sum+=g[j*w+std::min(w-1,i+rad+1)]-g[j*w+std::max(0,i-rad)];
            }
        }
        for(int i=0;i<w;i++){
            float sum=0;
            for(int j=-rad;j<=rad;j++)sum+=tmp[std::clamp(j,0,h-1)*w+i];
            for(int j=0;j<h;j++){
                g[j*w+i]=sum/(2*rad+1);
                sum+=tmp[std::min(h-1,j+rad+1)*w+i]-tmp[std::max(0,j-rad)*w+i];
            }
        }
    }
}
void composite(std::vector<unsigned char> &pic,int w,int h,double t,const Assets& assets,bool plunge=false, double shipX=0,double shipY=0,double shipSize=0){
    int gw=(w+7)/8,gh=(h+7)/8;
    std::vector<float> bloom(gw*gh);
    for(int y=0;y<h;y+=2)for(int x=0;x<w;x+=2){
        auto i=(y*w+x)*3;float v=std::max(0.f,float(pic[i]*.6f+pic[i+1]*.4f)-55);
        bloom[y/8*gw+x/8]+=v*(1.f/16);
    }
    auto halo=bloom;diffuse(bloom,gw,gh,std::max(1,gw/125),2);diffuse(halo,gw,gh,std::max(2,gw/35),3);
    double phase=2*pi*t,U=(1-cos(phase))*.5;
    bool interior=plunge;
    float fade=plunge ? smooth(0,.05,t)*(1-smooth(.93,1,t)) : 1;
    float rotation=-.22+.39*t,cr=cos(rotation),sr=sin(rotation);
    float turn=std::clamp(float(31*t),0.f,31.f);int hull=int(turn);float blend=turn-hull;
    float head=sin(phase-.8);float cabinScale=1.05+.025*U;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        unsigned char *p=&pic[(y*w+x)*3];
        float bx=(x-3.5f)*.125f,by=(y-3.5f)*.125f;
        auto interp=[&](const std::vector<float>& v){
            bx=std::clamp(bx,0.f,float(gw-1));by=std::clamp(by,0.f,float(gh-1));int i=bx,j=by;
            return std::lerp(std::lerp(v[j*gw+i],v[j*gw+std::min(gw-1,i+1)],bx-i),std::lerp(v[std::min(gh-1,j+1)*gw+i],v[std::min(gh-1,j+1)*gw+std::min(gw-1,i+1)],bx-i),by-j);
        };
        float light=interp(bloom)*(plunge?.25f:.16f)+interp(halo)*(plunge?.62f:.31f);
        float dx=(x-w*.5f)/w,dy=(y-h*.5f)/h;
        float vignette=1-.22*(dx*dx+dy*dy);
        std::array<float,4> layer{};
        if(interior){
            auto &im=assets.cabin;
            float X=(dx/cabinScale+.5+.012*head)*im.w, Y=(dy/cabinScale+.5+.008*cos(phase))*im.h;
            layer=im.sample(X,Y);
        }else if(shipSize>0){
            float sx=(x-shipX)/shipSize,sy=(y-shipY)/shipSize;
            if(abs(sx)<.68 && abs(sy)<.68){
                auto &im=assets.hull[hull];
                float X=(sx*cr+sy*sr+.5f)*im.w,Y=(-sx*sr+sy*cr+.5f)*im.h;
                layer=im.sample(X,Y);
                auto next=assets.hull[std::min(31,hull+1)].sample(X,Y);
                for(int k=0;k<4;k++)layer[k]=std::lerp(layer[k],next[k],blend);
            }
        }
        float transparency=1-layer[3]/255.f;
        for(int k=0;k<3;k++){
            float glow=light*(k==0?1:k==1?.79f:.56f);
            float sky=p[k]+glow*(1-p[k]/290.f);
            float fg=layer[k]*(interior?.77f:.83f);
            p[k]=std::clamp((sky*transparency+fg)*vignette*fade,0.f,255.f);
        }
    }
}
