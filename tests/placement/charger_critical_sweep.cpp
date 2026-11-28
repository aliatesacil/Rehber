// Exhaustive integer-grid oracle validates the finite edge-candidate search.
#define REHBER_POLISH_TEST
#include "../../scripts/common/polish_v11_charger.cpp"
#include <cassert>
int main(){
    mt19937 rng0(10471985);long long oracle_points=0;
    for(int trial=0;trial<120;++trial){
        entries.assign(4,{});state.assign(4,{0,0,0});points.clear();pairs.clear();hard_pairs.clear();
        for(int i=0;i<4;++i){
            for(int k=0;k<(i==0?3:1);++k){Option o;o.w=6;o.h=6;o.rotations={-1,-1,-1};o.cells={{-7,-6,-1,6},{0,-4,7,5}};
                o.rects={{k%2,0,0,1+int(rng0()%4),1+int(rng0()%4)},{1-k%2,3,1,5,4}};entries[i].push_back(o);}
            state[i]={0,int(rng0()%9)-4,int(rng0()%9)-4};
        }
        // Initial state belongs to an actual fixed-feasible origin cell.
        state[0]={0,-1,0};const Pose initial=state[0];double oracle=1e9;
        for(int o=0;o<3;++o)for(auto c:entries[0][o].cells)for(int x=c[0];x<=c[2];++x)for(int y=c[1];y<=c[3];++y){
            state[0]={o,x,y};oracle=min(oracle,contribution(0));++oracle_points;
        }
        state[0]=initial;auto result=critical_sweep(0,10);assert(result.exhausted);assert(abs(result.cost-oracle)<1e-9);
    }
    cout<<"120 exhaustive integer-grid comparisons PASS; "<<oracle_points<<" oracle poses\n";
}
