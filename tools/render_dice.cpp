// Original game die model. No textures or image inputs.
// g++ -std=c++17 -O3 -fopenmp render_dice.cpp -l:libwebp.so.7 -o render && ./render
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdio>
#include <cstdint>
using namespace std;
extern "C" size_t WebPEncodeLosslessRGBA(const uint8_t*, int, int, int, uint8_t**);
extern "C" void WebPFree(void*);

struct V {
    double x=0,y=0,z=0;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(double b) const {return {x*b,y*b,z*b};}
    V operator/(double b) const {return *this*(1/b);}
    double dot(V b) const {return x*b.x + y*b.y + z*b.z;}
    double length()const {return sqrt(dot(*this));}
    V unit() const {return *this / length();}
    V rx(double a) const {return {x,y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)};}
    V ry(double a) const {return {x*cos(a)+z*sin(a),y,z*cos(a)-x*sin(a)};}
    V rz(double a) const {return {x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z};}
};
double sat(double a){return clamp(a,0.,1.);}
V blend(V a,V b,double f){return a+(b-a)*sat(f);}
constexpr double rad=M_PI/180., bevel=.405, flat=1-bevel, camera=10.;
struct Die {
    double yaw,pitch,roll;
    bool second;
    V view(V p) const {
        // First die +X=2 +Y=1 +Z=3. Proper rotation to +X=6 +Y=5 +Z=4.
        if(second)p={-p.y,-p.x,-p.z};
        return p.ry(yaw*rad).rx(pitch*rad).rz(roll*rad);
    }
    V local(V p) const {
        p=p.rz(-roll*rad).rx(-pitch*rad).ry(-yaw*rad);
        return second ? V{-p.y,-p.x,-p.z}:p;
    }
    double support(V w) const {
        V n=local(w);
        return flat*(abs(n.x)+abs(n.y)+abs(n.z))+bevel*n.length();
    }
    double edge(V d) const {
        double slope=.1;
        for(int i=0;i<10;i++)slope=support(d+V{0,0,slope})/camera;
        return slope*camera;
    }
    static V box(V p){
        return p-V{clamp(p.x,-flat,flat),clamp(p.y,-flat,flat),clamp(p.z,-flat,flat)};
    }
    static double pips(V p, V n, V &offset) {
        double ax=abs(n.x),ay=abs(n.y),az=abs(n.z);
        int face;
        V u,v;
        if(ax>=ay && ax>=az) {
            face=n.x>0 ? 2 : 5;u={0,0,-1};v={0,1,0};
        } else if (ay>=az) {
            face=n.y>0 ? 1 : 6;u={0,0,1};v={-1,0,0};
        } else {
            face=n.z>0 ? 3 : 4;u={1,0,0};v={0,1,0};
        }
        double x=p.dot(u),y=p.dot(v), d=1e6;
        double s=face==2?.315:.415;
        auto pip=[&](double a, double b) {
            double dx=x-a*s,dy=y-b*s;
            double r=dx*dx+dy*dy;
            if(r<d){offset=u*dx+v*dy;d=r;}
        };
        if(face%2)pip(0,0);
        if(face==2){pip(-1,-1);pip(1,1);}else if(face>=3){pip(-1,1);pip(1,-1);}
        if(face>=4){pip(1,1);pip(-1,-1);}
        if(face==6){pip(-1,0);pip(1,0);}
        double r=face==1?.214:face==2?.18:face==6?.142:.157;
        offset=offset/r;
        return sqrt(d)/r;
    }
    V shade(V p,V n,V eye) const {
        V off;
        double rho=pips(p,n,off);
        V nw=view((n+p*.125).unit()),po=view(p),o=view(off);
        V top={254,229,185},left={245,129,69},right={211,168,166};
        V body=blend(right,left,sat(-nw.x*1.4));
        body=blend(body,top,.37+nw.y*.75);
        body=body+V{12,13,14}*(.6*po.y-.25*po.x+.2);
        // Large overhead studio softbox, and rose-gold backlights.
        auto shine=[&](V half,double exponent){
            return pow(sat(half.unit().dot(nw)),exponent);
        };
        body=body+V{9,14,20}*shine({-.2,.77,.55},11);
        body=body+V{25,33,26}*shine({.67,.2,.75},19);
        body=body+V{21,17,9}*shine({-.65,-.18,.7},15);
        double facing=sat(nw.dot(eye));
        double rim=pow(1-facing,2.5);
        body=body+V{100,84,97}*rim;
        body=blend(body,{255,196,107},pow(1-facing,2.1)*(.5-po.y*.36));
        body=body+V{42,82,48}*sat(.4-po.y*.65)*pow(1-facing,1.8);
        body=blend(body,{255,253,202},pow(1-facing,6)*2.55);
        body=body+V{48,39,52}*shine({-.78,.62,.19},30);
        body=body+V{19,37,54}*shine({.56,.8,.17},32);
        if(rho>=1.2)return body;
        // Inset gold enamel inside the circular wells.
        double light=sat(.52-o.y*.79+o.x*.28);
        double pit=sat((rho-.47)*1.9);
        V gold=blend({193,69,7},{255,174,7},.25+nw.y*.55+.38*light);
        gold=blend(gold,{255,214,43},light*(.33+.45*sat(nw.y)));
        gold=blend(gold,{143,31,1},pit*(1-light)*.79);
        gold=gold+V{25,48,60}*pow(sat(light),5)*pit;
        V lip=blend({182,71,16},{255,250,184},light*1.5+.2);
        lip=lip+V{38,34,59}*pow(light,3);
        return blend(blend(gold,lip,(rho-.918)*13),body,(rho-1.019)*8.1);
    }
    bool ray(double x, double y,V& result) const {
        V eye={0,0,camera};
        V dir=(V{x,y,0}-eye).unit();
        V origin=local(eye),d=local(dir);
        double t=camera-1.8;
        for(int i=0;i<96 && t<camera+1.8;i++){
            V p=origin+d*t;
            V normal=box(p);
            double gap=normal.length()-bevel;
            if(gap<1.e-6){
                result=shade(p,normal.unit(),dir*(-1));return true;
            }
            t+=gap;
        }
        return false;
    }
    void draw(const char* name)const {
        double a=edge({-1,0,0}),b=edge({1,0,0}),c=edge({0,-1,0}),d=edge({0,1,0});
        double w=max(a+b,c+d)*1.024,dx=(b-a)/2,dy=(d-c)/2;
        int side=420,ss=4;
        vector<uint8_t> data(side*side*4);
        auto byte=[](double x){return uint8_t(round(clamp(x,0.,255.)));};
        #pragma omp parallel for schedule(dynamic)
        for(int i=0;i<side;i++)for(int j=0;j<side;j++){
            V col;int count=0;
            for(int a=0;a<ss;a++)for(int b=0;b<ss;b++){
                V s;
                if(ray(dx+w*((j+(a+.5)/ss)/side-.5),dy+w*(.5-(i+(b+.5)/ss)/side),s)){
                    col=col+s;count++;
                }
            }
            if(!count)continue;
            int k=(i*side+j)*4;
            col=col/count;
            data[k]=byte(col.x);data[k+1]=byte(col.y);data[k+2]=byte(col.z);data[k+3]=byte(255.*count/(ss*ss));
        }
        uint8_t* encoded=nullptr;
        size_t size=WebPEncodeLosslessRGBA(data.data(),side,side,4*side,&encoded);
        FILE* out=fopen(name,"wb");
        fwrite(encoded,1,size,out);fclose(out);WebPFree(encoded);
    }
};
int main(){
    Die{-49,32,18,false}.draw("die-upper.webp");
    Die{-42,31,-14,true}.draw("die-lower.webp");
}
