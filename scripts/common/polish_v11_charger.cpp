// Finite critical-edge search for one unconstrained entry, all neighbors fixed.
// For fixed y, each overlap width is piecewise affine in x. Between all four
// edge alignments, area is affine and min(width,height) is concave. Pair counts
// are constant except beneficial drops at touching edges. Thus a minimum lies
// at an alignment/domain edge; the same argument then applies in y. This is
// only a single-entry optimum for the current reservation cost, not PCB fit.
#define main inherited_anneal_main
#include "anneal_v11_hard_clusters.cpp"
#undef main
struct SweepResult {long long evaluated=0;bool exhausted=true;double cost;Pose pose;};
vector<int> critical_axis(int i,int option,const array<int,4>& cell,bool vertical) {
    int lo=cell[vertical?1:0],hi=cell[vertical?3:2];vector<int> values={lo,hi};
    for(auto a:entries[i][option].rects)for(int j=0;j<int(entries.size());++j){
        if(j==i)continue;auto q=state[j];
        for(auto b:entries[j][q.o].rects){if(a.s!=b.s)continue;
            for(int ae:{vertical?a.t:a.l,vertical?a.b:a.r})
                for(int be:{vertical?b.t:b.l,vertical?b.b:b.r}){
                    int v=(vertical?q.y:q.x)+be-ae;if(v>=lo&&v<=hi)values.push_back(v);
                }
        }
    }
    sort(values.begin(),values.end());values.erase(unique(values.begin(),values.end()),values.end());return values;
}
double contribution(int i) {double score=0;for(int j=0;j<int(state.size());++j)if(i!=j)score+=paircost(i,j);return score;}
SweepResult critical_sweep(int i,double max_seconds) {
    const auto start=chrono::steady_clock::now();SweepResult result;result.pose=state[i];result.cost=contribution(i);
    const Pose original=state[i];
    for(int o=0;o<int(entries[i].size());++o)for(auto cell:entries[i][o].cells){
        auto xs=critical_axis(i,o,cell,false),ys=critical_axis(i,o,cell,true);
        for(int x:xs)for(int y:ys){
            if(result.evaluated%2048==0&&chrono::duration<double>(chrono::steady_clock::now()-start).count()>max_seconds){
                result.exhausted=false;state[i]=result.pose;return result;
            }
            state[i]={o,x,y};double cost=contribution(i);++result.evaluated;
            if(cost<result.cost-1e-12){result.cost=cost;result.pose=state[i];}
        }
    }
    state[i]=result.pose;return result;
}
#ifndef REHBER_POLISH_TEST
int main(int argc,char** argv){
    if(argc!=3)return 2;int selected=stoi(argv[1]);double seconds=stod(argv[2]);int n;cin>>n;
    entries.resize(n);state.resize(n);clusters.resize(n);
    for(int i=0;i<n;++i){int k;cin>>k;entries[i].resize(k);
        for(auto& o:entries[i]){int nr,nc;cin>>nr>>nc>>o.w>>o.h;for(auto& r:o.rotations)cin>>r;o.rects.resize(nr);o.cells.resize(nc);
            for(auto& r:o.rects)cin>>r.s>>r.l>>r.t>>r.r>>r.b;for(auto& c:o.cells)cin>>c[0]>>c[1]>>c[2]>>c[3];}
        cin>>state[i].o>>state[i].x>>state[i].y;
    }
    int np;cin>>np;points.resize(np);for(auto& p:points){int k;cin>>p.e>>k;p.offsets.resize(k);for(auto& v:p.offsets)cin>>v[0]>>v[1]>>v[2];}
    int nk;cin>>nk;pairs.resize(nk);for(auto& p:pairs)cin>>p.a>>p.b>>p.limit;
    int nh=-1;cin>>nh;if(nh<0)return 2;hard_pairs.resize(nh);for(auto& p:hard_pairs)cin>>p[0]>>p[1];
    if(!cin||selected<0||selected>=n||functional()!=0||!hard_clear())return 2;
    // Projection diamonds/hard external couplings need additional critical
    // lines; reject such entries rather than making a false exactness claim.
    for(auto p:pairs)if(points[p.a].e==selected||points[p.b].e==selected)return 3;
    for(auto p:hard_pairs)if(p[0]==selected||p[1]==selected)return 3;
    const double before=energy(),local_before=contribution(selected);auto result=critical_sweep(selected,seconds);const double after=energy();
    if(functional()!=0||!hard_clear()||after>before+1e-8)return 4;
    cerr.precision(17);cerr<<"entry_index="<<selected<<" exhausted="<<result.exhausted<<" evaluated="<<result.evaluated<<" local_before="<<local_before<<" local_after="<<result.cost<<" global_before="<<before<<" global_after="<<after<<'\n';
    cout.precision(17);cout<<after<<' '<<result.evaluated<<'\n';for(auto v:state)cout<<v.o<<' '<<v.x<<' '<<v.y<<'\n';return 0;
}
#endif
