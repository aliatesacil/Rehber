// Full252 candidate: all197 entries always present. Hard fixed/edge domains,
// typed same/cross-face proximity and all electrical gaps; collisions remain
// heuristic until the complete independent audit accepts zero.
// Experimental cost: 1000 per collision plus overlap area; acceptance rules unchanged.
// Integer geometry heuristic with incremental pair-cache updates for all required entries. A zero score must still pass independent Python
// verification; nonzero output is an invalid hint, never a placed PCB.
#include <fstream>
#include <string>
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
struct Option { vector<Rect> rects; vector<array<int,4>> cells; int w,h; array<int,3> rotations,diag; };
struct Pose { int o,x,y; };
struct Point { int e; vector<array<int,3>> offsets; };
struct Pair { int a,b,limit,face; };
struct Gap { int a,b,limit; };
vector<Gap> gaps;
vector<array<int,2>> hard_pairs;
vector<vector<Option>> entries; vector<Point> points; vector<Pair> pairs;
vector<Pose> state,best; vector<vector<int>> clusters;
int flexible_max_members=40;
long long flex_attempts=0,flex_successes=0,flex_accepted=0;
long long shift_attempts=0,shift_successes=0,shift_accepted=0;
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
        if(dx>0&&dy>0)c+=1000.0+double(dx)*dy/1e6+min(dx,dy)/20000.0;
    }
    return c;
}
double functional() {
    double c=0;
    for(auto p:pairs){auto a=point(points[p.a]),b=point(points[p.b]);
        int excess=max(0,abs(a[0]-b[0])+abs(a[1]-b[1])-p.limit);
        c+=excess/1000.0+double(excess)*excess/1e6;
        if(p.face&&a[2]!=b[2])c+=100;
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
// Exact integer projection onto origin rectangles and native pad-edge diagonals.
bool clip_uv(int i,Pose& pose,int ulo,int uhi,int vlo,int vhi) {
    auto& o=entries[i][pose.o];uhi=min(uhi,o.diag[1]);vhi=min(vhi,o.diag[0]);vlo=max(vlo,-o.diag[2]);
    if(ulo>uhi||vlo>vhi)return false;
    long long distance=1LL<<60;Pose chosen=pose;
    for(auto r:o.cells){
        int left=max({r[0],ulo-r[3],vlo+r[1],int(ceil((ulo+vlo)/2.0))});
        int right=min({r[2],uhi-r[1],vhi+r[3],int(floor((uhi+vhi)/2.0))});
        if(left>right)continue;
        int x=clamp(pose.x,left,right),low=max({r[1],ulo-x,x-vhi}),high=min({r[3],uhi-x,x-vlo});
        if(low>high)continue;
        int y=clamp(pose.y,low,high);long long d=llabs(x-pose.x)+llabs(y-pose.y);
        if(d<distance){distance=d;chosen={pose.o,x,y};}
    }
    if(distance==(1LL<<60))return false;pose=chosen;return true;
}
bool project(int i,Pose& pose) {return clip_uv(i,pose,-1000000,1000000,-1000000,1000000);}
bool legal_pose(int i,const Pose& q){
    auto& o=entries[i][q.o];if(q.x-q.y>o.diag[0]||q.x+q.y>o.diag[1]||q.y-q.x>o.diag[2])return false;
    for(auto r:o.cells)if(r[0]<=q.x&&q.x<=r[2]&&r[1]<=q.y&&q.y<=r[3])return true;
    return false;
}
bool gap_clear(){
    for(auto g:gaps){auto a=state[g.a],b=state[g.b];const auto& ao=entries[g.a][a.o];const auto& bo=entries[g.b][b.o];
        int gap=max({b.x-a.x-ao.w,a.x-b.x-bo.w,b.y-a.y-ao.h,a.y-b.y-bo.h});if(gap<g.limit)return false;
    }return true;
}
bool hard_clear(){for(auto p:hard_pairs)if(paircost(p[0],p[1])>0)return false;return true;}
bool project_functional(int i,Pose& pose) {
    // L1 distance diamonds become intervals in u=x+y and v=x-y. Intersect
    // them exactly with each fixed-feasible origin cell, retaining integer
    // coordinates and parity. Other members of a moved cluster are checked
    // after the entire cluster moves, instead of being projected sequentially.
    int ulo=-1000000,uhi=1000000,vlo=-1000000,vhi=1000000;
    for(auto rule:pairs){auto pa=points[rule.a],pb=points[rule.b];
        bool aa=pa.e==i,bb=pb.e==i;if(!aa&&!bb)continue;
        if(aa&&bb){auto a=pa.offsets[pose.o],b=pb.offsets[pose.o];
            if((rule.face&&a[2]!=b[2])||abs(a[0]-b[0])+abs(a[1]-b[1])>rule.limit)return false;
            continue;
        }
        auto p=aa?pa:pb;auto other=point(aa?pb:pa);auto v=p.offsets[pose.o];
        if(rule.face&&other[2]!=v[2])return false;
        int x=other[0]-v[0],y=other[1]-v[1];
        ulo=max(ulo,x+y-rule.limit);uhi=min(uhi,x+y+rule.limit);
        vlo=max(vlo,x-y-rule.limit);vhi=min(vhi,x-y+rule.limit);
    }
    return clip_uv(i,pose,ulo,uhi,vlo,vhi);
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
bool translate_cluster(int i) {
    ++shift_attempts;
    int scale=ri(3)==0?1500:300;
    int dx=ri(2*scale+1)-scale,dy=ri(2*scale+1)-scale;
    auto previous=state;
    for(int j:clusters[i]){state[j].x+=dx;state[j].y+=dy;
        if(!legal_pose(j,state[j])){state=previous;return false;}}
    if(functional()!=0||!gap_clear()||!hard_clear()){state=previous;return false;}
    ++shift_successes;return true;
}
bool relocate_flexible(int i) {
    const auto& group=clusters[i];
    ++flex_attempts;
    if(group.size()<2||group.size()>size_t(flexible_max_members))return false;
    auto previous=state;Pose target=state[i];
    if(ri(4)==0)target=random_pose(i);
    else {int scale=ri(2)?1500:300;target.x+=ri(2*scale+1)-scale;target.y+=ri(2*scale+1)-scale;
        if(ri(5)==0)target.o=ri(entries[i].size());}
    if(!project(i,target))return false;
    int dx=target.x-state[i].x,dy=target.y-state[i].y;
    for(int j:group){auto q=state[j];q.x+=dx;q.y+=dy;if(project(j,q))state[j]=q;}
    state[i]=target;
    // Keep the central part fixed while its tightly coupled parts adapt
    // individually to existing native options and exact pin diamonds.
    for(int pass=0;pass<3;++pass){
        for(int j:group){if(j==i)continue;auto original=state[j];Pose chosen=original;double best_cost=1e100;bool found=false;
            for(int o=0;o<int(entries[j].size());++o){Pose q={o,original.x,original.y};
                if(!project_functional(j,q))continue;state[j]=q;
                double c=0;for(int k=0;k<int(state.size());++k)if(k!=j)c+=paircost(j,k);
                if(c<best_cost){best_cost=c;chosen=q;found=true;}
            }
            state[j]=chosen;if(!found){state=previous;return false;}
        }
    }
    if(functional()!=0||!gap_clear()||!hard_clear()){state=previous;return false;}
    for(int j:group)if(!legal_pose(j,state[j])){state=previous;return false;}
    ++flex_successes;return true;
}

int main(int argc,char** argv){
    double seconds=argc>1?stod(argv[1]):60;
    if(argc>2)rng.seed(stoul(argv[2]));
    double heat_scale=argc>3?stod(argv[3]):1.0;
    flexible_max_members=argc>4?stoi(argv[4]):40;
    int n;cin>>n;entries.resize(n);state.resize(n);clusters.resize(n);
    for(int i=0;i<n;++i){int k;cin>>k;entries[i].resize(k);
        for(auto& o:entries[i]){int nr,nc;cin>>nr>>nc>>o.w>>o.h;for(auto& rotation:o.rotations)cin>>rotation;for(auto& d:o.diag)cin>>d;o.rects.resize(nr);o.cells.resize(nc);
            for(auto& r:o.rects)cin>>r.s>>r.l>>r.t>>r.r>>r.b;
            for(auto& r:o.cells)cin>>r[0]>>r[1]>>r[2]>>r[3];
        }
        cin>>state[i].o>>state[i].x>>state[i].y;
        if(state[i].o<0||!project(i,state[i]))state[i]=random_pose(i);
    }
    int np;cin>>np;points.resize(np);
    for(auto& p:points){int k;cin>>p.e>>k;p.offsets.resize(k);for(auto& v:p.offsets)cin>>v[0]>>v[1]>>v[2];}
    int nk;cin>>nk;pairs.resize(nk);for(auto& p:pairs)cin>>p.a>>p.b>>p.limit>>p.face;
    int ng;cin>>ng;gaps.resize(ng);for(auto& g:gaps)cin>>g.a>>g.b>>g.limit;
    int nh;cin>>nh;hard_pairs.resize(nh);for(auto& h:hard_pairs)cin>>h[0]>>h[1];
    if(!cin){cerr<<"Invalid input\n";return 2;}
    for(int i=0;i<n;++i){clusters[i]={i};bool changed=true;
        while(changed){changed=false;for(auto p:pairs){int a=points[p.a].e,b=points[p.b].e;if(a<0||b<0)continue;
            bool aa=find(clusters[i].begin(),clusters[i].end(),a)!=clusters[i].end();
            bool bb=find(clusters[i].begin(),clusters[i].end(),b)!=clusters[i].end();
            if(aa!=bb){clusters[i].push_back(aa?b:a);changed=true;}
        }}
    }
    best=state;double current=energy(),score=current;long long iterations=0,cache_audits=0,checkpoints=0;
    vector<vector<double>> costs(n,vector<double>(n));vector<double> blame;
    auto rebuild=[&](){current=0;blame.assign(n,.01);
        for(int a=0;a<n;++a)for(int b=0;b<a;++b){double v=paircost(a,b);costs[a][b]=v;current+=v;blame[a]+=v;blame[b]+=v;}
    };
    rebuild();const double initial_score=current;
    if(functional()!=0||!gap_clear()||!hard_clear()){cerr<<"Input must satisfy every typed functional pair and gap\n";return 3;}
    for(int i=0;i<n;++i)if(!legal_pose(i,state[i])){cerr<<"Invalid native edge/origin\n";return 4;}
    const auto start=chrono::steady_clock::now();
    while(score>0&&chrono::duration<double>(chrono::steady_clock::now()-start).count()<seconds){
        if(iterations%1500000==0&&iterations){state=best;rebuild();}
        int i=ri(n);if(ri(4)!=0){double sum=0;for(double v:blame)sum+=v;
            double pick=unit()*sum;for(int j=0;j<n;++j)if((pick-=blame[j])<=0){i=j;break;}}
        auto before=state;bool flexible_proposal=false,shift_proposal=false;int type=ri(100);auto q=state[i];
        if(type<35){int scale=ri(3)==0?3000:500;q.x+=ri(2*scale+1)-scale;q.y+=ri(2*scale+1)-scale;project(i,q);state[i]=q;}
        else if(type<50)state[i]=random_pose(i);
        else if(type<65){q.o=ri(entries[i].size());if(project(i,q))state[i]=q;}
        else if(type<85){int j=ri(n);if(i!=j){auto a=entries[i][q.o].rects;auto b=entries[j][state[j].o].rects;
            auto r=a[ri(a.size())],s=b[ri(b.size())];switch(ri(4)){
                case 0:q.x=state[j].x+s.r-r.l;break;case 1:q.x=state[j].x+s.l-r.r;break;
                case 2:q.y=state[j].y+s.b-r.t;break;case 3:q.y=state[j].y+s.t-r.b;break;}
            project(i,q);state[i]=q;}}
        else if(type<90)shift_proposal=translate_cluster(i);
        else if(type<95){if(ri(2))flexible_proposal=relocate_flexible(i);else relocate_cluster(i);}
        else {int j=ri(n);if(i!=j){auto a=state[i],b=state[j];
            a.x=state[j].x;a.y=state[j].y;b.x=state[i].x;b.y=state[i].y;
            if(project(i,a)&&project(j,b)){state[i]=a;state[j]=b;}}}
        if(type<85){auto v=state[i];if(project_functional(i,v))state[i]=v;else state=before;}
        bool legal=true;for(int j=0;j<n;++j)if(!legal_pose(j,state[j])){legal=false;break;}
        if(!legal||functional()!=0||!gap_clear()||!hard_clear()){state=before;++iterations;continue;}
        vector<int> changed;vector<bool> touched(n,false);
        for(int j=0;j<n;++j)if(state[j].o!=before[j].o||state[j].x!=before[j].x||state[j].y!=before[j].y){changed.push_back(j);touched[j]=true;}
        vector<tuple<int,int,double>> updates;double delta=0;
        for(int j:changed)for(int k=0;k<n;++k){if(j==k||(touched[k]&&k>j))continue;
            int a=max(j,k),b=min(j,k);double v=paircost(a,b);delta+=v-costs[a][b];updates.emplace_back(a,b,v);
        }
        double next=current+delta;double phase=double(iterations%1500000)/1500000;
        double hot=heat_scale*((iterations/1500000)%3==0?0.5:0.15);
        double temperature=hot*pow(.0001/hot,phase);
        if(next<=current||unit()<exp((current-next)/temperature)){
            if(flexible_proposal)++flex_accepted;if(shift_proposal)++shift_accepted;current=next;for(auto [a,b,v]:updates){double diff=v-costs[a][b];costs[a][b]=v;blame[a]+=diff;blame[b]+=diff;}
        }
        else state=before;
        if(current<score){score=current;best=state;if(argc>5){++checkpoints;ofstream out(string(argv[5])+"-"+to_string(checkpoints)+".txt");if(!out)throw runtime_error("Checkpoint open failed");out.precision(17);out<<energy()<<' '<<iterations<<'\n';for(auto v:best)out<<v.o<<' '<<v.x<<' '<<v.y<<'\n';cerr<<"checkpoint="<<checkpoints<<" score="<<energy()<<" iterations="<<iterations<<'\n';}}
        ++iterations;
        if(iterations%50000==0){
            vector<double> expected;double actual=energy(&expected);
            if(abs(actual-current)>1e-5)throw runtime_error("Energy cache mismatch");
            for(int j=0;j<n;++j)if(abs(expected[j]-blame[j])>1e-5)throw runtime_error("Blame cache mismatch");
            ++cache_audits;
        }
    }
    cerr<<"checkpoints="<<checkpoints<<" all_required_entries="<<n<<" cache_audits="<<cache_audits<<" heat_scale="<<heat_scale<<" flexible_max_members="<<flexible_max_members<<" flex_attempts="<<flex_attempts<<" flex_successes="<<flex_successes<<" flex_accepted="<<flex_accepted<<" shift_attempts="<<shift_attempts<<" shift_successes="<<shift_successes<<" shift_accepted="<<shift_accepted<<" initial_score="<<initial_score<<" terminal_state_score="<<energy()<<'\n';
    state=best;score=energy();cout.precision(17);cout<<score<<' '<<iterations<<'\n';
    for(auto v:best)cout<<v.o<<' '<<v.x<<' '<<v.y<<'\n';
}
