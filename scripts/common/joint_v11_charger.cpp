// Bounded two-entry repair. U1 alternatives are first proposed with the service
// connector temporarily excluded from their cost; each proposal then receives
// a finite critical-edge optimization of the connector. Final scoring always
// includes every required entry. This is not an exhaustive two-entry optimum.
#define REHBER_POLISH_TEST
#include "polish_v11_charger.cpp"
struct Proposal {double score;Pose pose;};
int main(int argc,char** argv){
    if(argc!=4)return 2;int a=stoi(argv[1]),partner=stoi(argv[2]);double seconds=stod(argv[3]);int n;cin>>n;
    entries.resize(n);state.resize(n);clusters.resize(n);
    for(int i=0;i<n;++i){int k;cin>>k;entries[i].resize(k);
        for(auto& o:entries[i]){int nr,nc;cin>>nr>>nc>>o.w>>o.h;for(auto& r:o.rotations)cin>>r;o.rects.resize(nr);o.cells.resize(nc);
            for(auto& r:o.rects)cin>>r.s>>r.l>>r.t>>r.r>>r.b;for(auto& c:o.cells)cin>>c[0]>>c[1]>>c[2]>>c[3];}
        cin>>state[i].o>>state[i].x>>state[i].y;
    }
    int np;cin>>np;points.resize(np);for(auto& p:points){int k;cin>>p.e>>k;p.offsets.resize(k);for(auto& v:p.offsets)cin>>v[0]>>v[1]>>v[2];}
    int nk;cin>>nk;pairs.resize(nk);for(auto& p:pairs)cin>>p.a>>p.b>>p.limit;
    int nh=-1;cin>>nh;if(nh<0)return 2;hard_pairs.resize(nh);for(auto& p:hard_pairs)cin>>p[0]>>p[1];
    if(!cin||a<0||a>=n||partner<0||partner>=n||a==partner||functional()!=0||!hard_clear())return 2;
    for(int selected:{a,partner}){
        for(auto p:pairs)if(points[p.a].e==selected||points[p.b].e==selected)return 3;
        for(auto p:hard_pairs)if(p[0]==selected||p[1]==selected)return 3;
    }
    const auto start=chrono::steady_clock::now();auto elapsed=[&](){return chrono::duration<double>(chrono::steady_clock::now()-start).count();};
    auto initial=state;double before=energy(),bestscore=before;auto beststate=state;vector<Proposal> proposals;long long evaluated=0;int tried=0;bool all_single=true;
    for(int o=0;o<int(entries[a].size())&&elapsed()<seconds/2;++o){
        Proposal proposal={1e100,{o,0,0}};
        for(auto cell:entries[a][o].cells){auto xs=critical_axis(a,o,cell,false),ys=critical_axis(a,o,cell,true);
            for(int x:xs)for(int y:ys){state[a]={o,x,y};double cost=0;
                for(int j=0;j<n;++j)if(j!=a&&j!=partner)cost+=paircost(a,j);++evaluated;
                if(cost<proposal.score-1e-12)proposal={cost,state[a]};
            }
        }
        if(proposal.score<1e99)proposals.push_back(proposal);
    }
    state=initial;
    sort(proposals.begin(),proposals.end(),[](const auto& x,const auto& y){return x.score<y.score;});
    for(auto proposal:proposals){
        if(tried>=24||elapsed()>=seconds)break;
        state=initial;state[a]=proposal.pose;auto result=critical_sweep(partner,max(.01,seconds-elapsed()));evaluated+=result.evaluated;++tried;all_single&=result.exhausted;
        double score=energy();if(score<bestscore-1e-10&&functional()==0&&hard_clear()){bestscore=score;beststate=state;}
    }
    state=beststate;if(energy()>before+1e-8||functional()!=0||!hard_clear())return 4;
    for(int i=0;i<n;++i)if(i!=a&&i!=partner&&(state[i].o!=initial[i].o||state[i].x!=initial[i].x||state[i].y!=initial[i].y))return 4;
    cerr.precision(17);cerr<<"entries="<<a<<','<<partner<<" proposals="<<proposals.size()<<" tried="<<tried<<" partner_sweeps_exhausted="<<all_single<<" evaluated="<<evaluated<<" global_before="<<before<<" global_after="<<energy()<<" elapsed_seconds="<<elapsed()<<" pair_optimality_proven=0\n";
    cout.precision(17);cout<<energy()<<' '<<evaluated<<'\n';for(auto v:state)cout<<v.o<<' '<<v.x<<' '<<v.y<<'\n';return 0;
}
