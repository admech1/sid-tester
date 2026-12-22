#include <bits/stdc++.h>
using namespace std;
struct P{string r;double bx,by;int fix;double x,y;int rot;double g[4];vector<pair<string,array<double,2>>> pin;};
int n,m;double W,H;vector<P> p;struct N{double w;vector<array<int,2>> v;};vector<N> nt;vector<vector<int>> pn;vector<double> nc;
mt19937_64 R(7);double U(){return uniform_real_distribution<double>(0,1)(R);}
const double M=0.5;
void pos(const P&a,int k,double&x,double&y){double u=a.pin[k].second[0],v=a.pin[k].second[1];// y down, rot CCW on screen
 int r=((a.rot%360)+360)%360; double c=r==0?1:r==180?-1:0,s=r==90?1:r==270?-1:0; x=a.x+u*c+v*s; y=a.y-u*s+v*c;}
double hp(int i){double a=1e9,b=-1e9,c=1e9,d=-1e9;for(auto&q:nt[i].v){double x,y;pos(p[q[0]],q[1],x,y);a=min(a,x);b=max(b,x);c=min(c,y);d=max(d,y);}return nt[i].w*(b-a+d-c);}
void ext(const P&a,double&w,double&h){if(a.rot%180){w=a.by;h=a.bx;}else{w=a.bx;h=a.by;}w+=M;h+=M;}
vector<array<double,4>> keep;
double ov1(double x,double y,double w,double h,double X,double Y,double A,double B){double a=min(x+w,X+A)-max(x-w,X-A),b=min(y+h,Y+B)-max(y-h,Y-B);return(a>0&&b>0)?a*b+0.3*min(a,b):0;}
double ov(int i){double w,h,s=0;ext(p[i],w,h);for(int j=0;j<n;j++)if(j!=i){double a,b;ext(p[j],a,b);s+=ov1(p[i].x,p[i].y,w,h,p[j].x,p[j].y,a,b);}
 for(auto&k:keep)s+=ov1(p[i].x,p[i].y,w,h,(k[0]+k[2])/2,(k[1]+k[3])/2,(k[2]-k[0])/2,(k[3]-k[1])/2);return s;}
bool in(P&a){double w,h;ext(a,w,h);w-=M;h-=M;return a.x-w>=a.g[0]&&a.x+w<=a.g[2]&&a.y-h>=a.g[1]&&a.y+h<=a.g[3];}
int main(int c,char**v){if(c>2)R.seed(atoi(v[2]));double IT=c>3?atof(v[3]):3e7;ifstream f(v[1]);f>>W>>H>>n;p.resize(n);for(auto&a:p){int k;f>>a.r>>a.bx>>a.by>>a.fix>>a.x>>a.y>>a.rot;for(double&g:a.g)f>>g;f>>k;a.pin.resize(k);for(auto&q:a.pin)f>>q.first>>q.second[0]>>q.second[1];
 if(!a.fix){a.x=round((a.g[0]+a.g[2]))/2;a.y=round((a.g[1]+a.g[3]))/2;}}
 f>>m;nt.resize(m);pn.resize(n);for(int i=0;i<m;i++){int k;f>>nt[i].w>>k;while(k--){int a;string b;f>>a>>b;int t=0;while(p[a].pin[t].first!=b)t++;nt[i].v.push_back({a,t});if(pn[a].empty()||pn[a].back()!=i)pn[a].push_back(i);}}
 double z;while(f>>z){array<double,4>k;k[0]=z;f>>k[1]>>k[2]>>k[3];keep.push_back(k);}
 nc.resize(m);for(int i=0;i<m;i++)nc[i]=hp(i);
 vector<int> mv;for(int i=0;i<n;i++)if(!p[i].fix)mv.push_back(i);
 for(double it=0;it<IT;it++){double t=it/IT,T=30*pow(0.002,t),L=2+60*t*t,S=max(0.5,30*(1-t)*(1-t));int i=mv[R()%mv.size()],j=-1;P a=p[i],b;
  double r=U();if(r<.12){j=mv[R()%mv.size()];if(j==i)continue;b=p[j];}
  double o0=ov(i)+(j>=0?ov(j):0),h0=0,h1=0;auto touched=pn[i];if(j>=0)for(int q:pn[j])if(find(touched.begin(),touched.end(),q)==touched.end())touched.push_back(q);
  if(j>=0){swap(p[i].x,p[j].x);swap(p[i].y,p[j].y);}else if(r<.3)p[i].rot=(p[i].rot+90*(1+R()%3))%360;else{p[i].x=round((p[i].x+(U()*2-1)*S)*4)/4;p[i].y=round((p[i].y+(U()*2-1)*S)*4)/4;if(U()<.15)p[i].rot=(R()%4)*90;}
  auto undo=[&]{p[i]=a;if(j>=0)p[j]=b;};
  if(!in(p[i])||(j>=0&&!in(p[j]))){undo();continue;}
  double o1=ov(i)+(j>=0?ov(j):0);vector<double> nn;for(int q:touched){h0+=nc[q];nn.push_back(hp(q));h1+=nn.back();}
  double d=h1-h0+L*(o1-o0);if(d<=0||U()<exp(-d/T)){for(size_t k=0;k<touched.size();k++)nc[touched[k]]=nn[k];}else undo();}
 double s=0,o=0;for(double q:nc)s+=q;for(int i:mv)o+=ov(i);fprintf(stderr,"wl %.1f ov %.3f\n",s,o);for(auto&a:p)printf("%s %.3f %.3f %d\n",a.r.c_str(),a.x,a.y,a.rot);}
