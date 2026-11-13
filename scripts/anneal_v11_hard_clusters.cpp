// Integer geometry heuristic with incremental pair-cache updates for all required entries. A zero score must still pass independent Python
// verification; nonzero output is an invalid hint, never a placed PCB.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iostream>
#include <random>
#include <vector>
#include <tuple>
#include <stdexcept>
using namespace std;
struct Rect { int s,l,t,r,b; };
struct Option { vector<Rect> rects; vector<array<int,4>> cells; int w,h; array<int,3> rotations; };
struct Pose { int o,x,y; };
struct Point { int e; vector<array<int,3>> offsets; };
struct Pair { int a,b,limit; };
vector<vector<Option>> entries; vector<Point> points; vector<Pair> pairs;
vector<array<int,2>> hard_pairs;
vector<Pose> state,best; vector<vector<int>> clusters;
mt19937 rng(47041985);
int ri(int n) { return int(rng()%n); }
double unit() {return double(rng())/double(rng.max());}
array<int,3> point(const Point& p) {
    if(p.e<0)return p.offsets[0];
    const auto& q=state[p.e];auto v=p.offsets[q.o];v[0]+=q.x;v[1]+=q.y;return v;
}
double paircost(int i,int j) {
    auto a=state[i],b=state[j];double c=0;
    for(auto r:entries[i][a.o].rects)for(auto s:entries[j][b.o].rects)if(r.s==s.s){
        int dx=min(a.x+r.r,b.x+s.r)-max(a.x+r.l,b.x+s.l);
        int dy=min(a.y+r.b,b.y+s.b)-max(a.y+r.t,b.y+s.t);
        if(dx>0&&dy>0)c+=.25+double(dx)*dy/1e6+min(dx,dy)/20000.0;
    }
    return c;
}
// Preserve internal functional-cluster geometry as a hard condition.
bool hard_clear() {
    for(auto q:hard_pairs)if(paircost(q[0],q[1])!=0)return false;
    return true;
}
vector<array<int,4>> hard_origins(int i,const Pose& pose) {
    auto cells=entries[i][pose.o].cells;
    for(auto pair:hard_pairs){
        int j=pair[0]==i?pair[1]:(pair[1]==i?pair[0]:-1);if(j<0)continue;
        auto other=state[j];
        for(auto a:entries[i][pose.o].rects)for(auto b:entries[j][other.o].rects){
            if(a.s!=b.s)continue;
            array<int,4> forbidden={other.x+b.l-a.r+1,other.y+b.t-a.b+1,
                other.x+b.r-a.l-1,other.y+b.b-a.t-1};
            vector<array<int,4>> next;
            for(auto c:cells){
                int l=max(c[0],forbidden[0]),t=max(c[1],forbidden[1]);
                int r=min(c[2],forbidden[2]),bottom=min(c[3],forbidden[3]);
                if(l>r||t>bottom){next.push_back(c);continue;}
                if(c[0]<l)next.push_back({c[0],c[1],l-1,c[3]});
                if(r<c[2])next.push_back({r+1,c[1],c[2],c[3]});
                if(c[1]<t)next.push_back({l,c[1],r,t-1});
                if(bottom<c[3])next.push_back({l,bottom+1,r,c[3]});
            }
            cells=move(next);if(cells.empty())return cells;
        }
    }
    return cells;
}
double functional() {
    double c=0;
    for(auto p:pairs){auto a=point(points[p.a]),b=point(points[p.b]);
        int excess=max(0,abs(a[0]-b[0])+abs(a[1]-b[1])-p.limit);
        c+=excess/1000.0+double(excess)*excess/1e6;
        if(a[2]!=b[2])c+=100;
    }
    return c;
}
double energy(vector<double>* blame=nullptr) {
    double c=functional();
    if(blame)blame->assign(state.size(),.01);
    for(int i=0;i<int(state.size());++i)for(int j=0;j<i;++j){
        double v=paircost(i,j);c+=v;if(blame){(*blame)[i]+=v;(*blame)[j]+=v;}
    }
    return c;
}
bool project(int i,Pose& pose) {
    auto& cs=entries[i][pose.o].cells;if(cs.empty())return false;
    long long distance=1LL<<60;Pose chosen=pose;
    for(auto r:cs){int x=clamp(pose.x,r[0],r[2]),y=clamp(pose.y,r[1],r[3]);
        long long v=llabs(x-pose.x)+llabs(y-pose.y);
        if(v<distance){distance=v;chosen={pose.o,x,y};}
    }
    pose=chosen;return true;
}
bool project_functional(int i,Pose& pose) {
    // L1 distance diamonds become intervals in u=x+y and v=x-y. Intersect
    // them exactly with each fixed-feasible origin cell, retaining integer
    // coordinates and parity. Other members of a moved cluster are checked
    // after the entire cluster moves, instead of being projected sequentially.
    int ulo=-1000000,uhi=1000000,vlo=-1000000,vhi=1000000;
    for(auto rule:pairs){auto pa=points[rule.a],pb=points[rule.b];
        bool aa=pa.e==i,bb=pb.e==i;if(!aa&&!bb)continue;
        if(aa&&bb){auto a=pa.offsets[pose.o],b=pb.offsets[pose.o];
            if(a[2]!=b[2]||abs(a[0]-b[0])+abs(a[1]-b[1])>rule.limit)return false;
            continue;
        }
        auto p=aa?pa:pb;auto other=point(aa?pb:pa);auto v=p.offsets[pose.o];
        if(other[2]!=v[2])return false;
        int x=other[0]-v[0],y=other[1]-v[1];
        ulo=max(ulo,x+y-rule.limit);uhi=min(uhi,x+y+rule.limit);
        vlo=max(vlo,x-y-rule.limit);vhi=min(vhi,x-y+rule.limit);
    }
    if(ulo>uhi||vlo>vhi)return false;
    long long distance=1LL<<60;Pose bestpose=pose;
    for(auto r:hard_origins(i,pose)){
        int left=max({r[0],ulo-r[3],vlo+r[1],int(ceil((ulo+vlo)/2.0))});
        int right=min({r[2],uhi-r[1],vhi+r[3],int(floor((uhi+vhi)/2.0))});
        if(left>right)continue;
        int x=clamp(pose.x,left,right),low=max({r[1],ulo-x,x-vhi}),high=min({r[3],uhi-x,x-vlo});
        if(low>high)continue;
        int y=clamp(pose.y,low,high);long long d=llabs(x-pose.x)+llabs(y-pose.y);
        if(d<distance){distance=d;bestpose={pose.o,x,y};}
    }
    if(distance==(1LL<<60))return false;
    pose=bestpose;return true;
}
Pose random_pose(int i){
    int o;do{o=ri(entries[i].size());}while(entries[i][o].cells.empty());
    auto r=entries[i][o].cells[ri(entries[i][o].cells.size())];
    return {o,r[0]+ri(r[2]-r[0]+1),r[1]+ri(r[3]-r[1]+1)};
}
bool relocate_cluster(int i) {
    const auto& group=clusters[i];int turns=ri(4);
    int minx=1000000,miny=1000000,maxx=-1000000,maxy=-1000000;
    for(int j:group){auto q=state[j];auto& o=entries[j][q.o];minx=min(minx,q.x);miny=min(miny,q.y);maxx=max(maxx,q.x+o.w);maxy=max(maxy,q.y+o.h);}
    int width=maxx-minx,height=maxy-miny;
    vector<Pose> local;
    vector<array<int,4>> domains={{-1000000,-1000000,1000000,1000000}};
    for(int j:group){auto q=state[j];auto& old=entries[j][q.o];int next=turns?old.rotations[turns-1]:q.o;
        if(next<0)return false;
        int x=q.x-minx,y=q.y-miny,w=old.w,h=old.h,W=width,H=height;
        for(int t=0;t<turns;++t){int xx=y,yy=W-x-w;x=xx;y=yy;swap(w,h);swap(W,H);}
        local.push_back({next,x,y});vector<array<int,4>> intersections;
        for(auto a:domains)for(auto b:entries[j][next].cells){
            array<int,4> v={max(a[0],b[0]-x),max(a[1],b[1]-y),min(a[2],b[2]-x),min(a[3],b[3]-y)};
            if(v[0]<=v[2]&&v[1]<=v[3])intersections.push_back(v);
        }
        sort(intersections.begin(),intersections.end());intersections.erase(unique(intersections.begin(),intersections.end()),intersections.end());
        domains=move(intersections);if(domains.empty())return false;
    }
    auto domain=domains[ri(domains.size())];
    int x=ri(2)?clamp(minx,domain[0],domain[2]):domain[0]+ri(domain[2]-domain[0]+1);
    int y=ri(2)?clamp(miny,domain[1],domain[3]):domain[1]+ri(domain[3]-domain[1]+1);
    for(int k=0;k<int(group.size());++k){auto q=local[k];q.x+=x;q.y+=y;state[group[k]]=q;}
    return true;
}
int main(int argc,char** argv){
    double seconds=argc>1?stod(argv[1]):60;
    if(argc>2)rng.seed(stoul(argv[2]));
    int n;cin>>n;entries.resize(n);state.resize(n);clusters.resize(n);
    for(int i=0;i<n;++i){int k;cin>>k;entries[i].resize(k);
        for(auto& o:entries[i]){int nr,nc;cin>>nr>>nc>>o.w>>o.h;for(auto& rotation:o.rotations)cin>>rotation;o.rects.resize(nr);o.cells.resize(nc);
            for(auto& r:o.rects)cin>>r.s>>r.l>>r.t>>r.r>>r.b;
            for(auto& r:o.cells)cin>>r[0]>>r[1]>>r[2]>>r[3];
        }
        cin>>state[i].o>>state[i].x>>state[i].y;
        if(state[i].o<0||!project(i,state[i]))state[i]=random_pose(i);
    }
    int np;cin>>np;points.resize(np);
    for(auto& p:points){int k;cin>>p.e>>k;p.offsets.resize(k);for(auto& v:p.offsets)cin>>v[0]>>v[1]>>v[2];}
    int nk;cin>>nk;pairs.resize(nk);for(auto& p:pairs)cin>>p.a>>p.b>>p.limit;
    int nh;cin>>nh;if(nh<0||nh>n*n)return 2;hard_pairs.resize(nh);
    for(auto& p:hard_pairs){cin>>p[0]>>p[1];if(p[0]<0||p[1]<0||p[0]>=n||p[1]>=n||p[0]==p[1])return 2;}
    if(!cin){cerr<<"Invalid input\n";return 2;}
    for(int i=0;i<n;++i){clusters[i]={i};bool changed=true;
        while(changed){changed=false;for(auto p:pairs){int a=points[p.a].e,b=points[p.b].e;if(a<0||b<0)continue;
            bool aa=find(clusters[i].begin(),clusters[i].end(),a)!=clusters[i].end();
            bool bb=find(clusters[i].begin(),clusters[i].end(),b)!=clusters[i].end();
            if(aa!=bb){clusters[i].push_back(aa?b:a);changed=true;}
        }}
    }
    if(!hard_clear()){cerr<<"Input violates hard cluster non-overlap\n";return 4;}
    best=state;double current=energy(),score=current;long long iterations=0,cache_audits=0;
    vector<vector<double>> costs(n,vector<double>(n));vector<double> blame;
    auto rebuild=[&](){current=0;blame.assign(n,.01);
        for(int a=0;a<n;++a)for(int b=0;b<a;++b){double v=paircost(a,b);costs[a][b]=v;current+=v;blame[a]+=v;blame[b]+=v;}
    };
    rebuild();const double initial_score=current;
    if(functional()!=0){cerr<<"Input must already satisfy every functional pair\n";return 3;}
    const auto start=chrono::steady_clock::now();
    while(score>0&&chrono::duration<double>(chrono::steady_clock::now()-start).count()<seconds){
        if(iterations%1500000==0&&iterations){state=best;rebuild();}
        int i=ri(n);if(ri(4)!=0){double sum=0;for(double v:blame)sum+=v;
            double pick=unit()*sum;for(int j=0;j<n;++j)if((pick-=blame[j])<=0){i=j;break;}}
        auto before=state;int type=ri(100);auto q=state[i];
        if(type<35){int scale=ri(3)==0?3000:500;q.x+=ri(2*scale+1)-scale;q.y+=ri(2*scale+1)-scale;project(i,q);state[i]=q;}
        else if(type<50)state[i]=random_pose(i);
        else if(type<65){q.o=ri(entries[i].size());if(project(i,q))state[i]=q;}
        else if(type<85){int j=ri(n);if(i!=j){auto a=entries[i][q.o].rects;auto b=entries[j][state[j].o].rects;
            auto r=a[ri(a.size())],s=b[ri(b.size())];switch(ri(4)){
                case 0:q.x=state[j].x+s.r-r.l;break;case 1:q.x=state[j].x+s.l-r.r;break;
                case 2:q.y=state[j].y+s.b-r.t;break;case 3:q.y=state[j].y+s.t-r.b;break;}
            project(i,q);state[i]=q;}}
        else if(type<95){relocate_cluster(i);}
        else {int j=ri(n);if(i!=j){auto a=state[i],b=state[j];
            a.x=state[j].x;a.y=state[j].y;b.x=state[i].x;b.y=state[i].y;
            if(project(i,a)&&project(j,b)){state[i]=a;state[j]=b;}}}
        if(type<85){auto v=state[i];if(project_functional(i,v))state[i]=v;else state=before;}
        if(functional()!=0||!hard_clear()){state=before;++iterations;continue;}
        vector<int> changed;vector<bool> touched(n,false);
        for(int j=0;j<n;++j)if(state[j].o!=before[j].o||state[j].x!=before[j].x||state[j].y!=before[j].y){changed.push_back(j);touched[j]=true;}
        vector<tuple<int,int,double>> updates;double delta=0;
        for(int j:changed)for(int k=0;k<n;++k){if(j==k||(touched[k]&&k>j))continue;
            int a=max(j,k),b=min(j,k);double v=paircost(a,b);delta+=v-costs[a][b];updates.emplace_back(a,b,v);
        }
        double next=current+delta;double phase=double(iterations%1500000)/1500000;
        double hot=(iterations/1500000)%3==0?0.5:0.15;
        double temperature=hot*pow(.0001/hot,phase);
        if(next<=current||unit()<exp((current-next)/temperature)){
            current=next;for(auto [a,b,v]:updates){double diff=v-costs[a][b];costs[a][b]=v;blame[a]+=diff;blame[b]+=diff;}
        }
        else state=before;
        if(current<score){score=current;best=state;}
        ++iterations;
        if(iterations%50000==0){
            vector<double> expected;double actual=energy(&expected);
            if(abs(actual-current)>1e-7)throw runtime_error("Energy cache mismatch");
            for(int j=0;j<n;++j)if(abs(expected[j]-blame[j])>1e-7)throw runtime_error("Blame cache mismatch");
            if(!hard_clear())throw runtime_error("Hard cluster cache audit failed");
            ++cache_audits;
        }
    }
    cerr<<"all_required_entries="<<n<<" hard_pairs="<<hard_pairs.size()<<" cache_audits="<<cache_audits<<" initial_score="<<initial_score<<" terminal_state_score="<<energy()<<'\n';
    state=best;if(!hard_clear())throw runtime_error("Best state violates hard cluster");score=energy();cout.precision(17);cout<<score<<' '<<iterations<<'\n';
    for(auto v:best)cout<<v.o<<' '<<v.x<<' '<<v.y<<'\n';
}
