// Discrete occupancy oracle for actual search projection; independent of its
// rectangle-subtraction algorithm. Touching borders occupy no common cells.
#define main anneal_application_main
#include "../../scripts/common/anneal_v11_hard_clusters.cpp"
#undef main
#include <set>
#include <cassert>
using Pixel=tuple<int,int,int>;
set<Pixel> occupied(int entry,const Pose& pose) {
    set<Pixel> cells;
    for(auto r:entries[entry][pose.o].rects)
        for(int x=pose.x+r.l;x<pose.x+r.r;++x)
            for(int y=pose.y+r.t;y<pose.y+r.b;++y)cells.emplace(r.s,x,y);
    return cells;
}
bool oracle(const Pose& q,bool with_pin) {
    bool domain=false;
    for(auto c:entries[0][0].cells)if(c[0]<=q.x&&q.x<=c[2]&&c[1]<=q.y&&q.y<=c[3])domain=true;
    if(!domain)return false;
    auto a=occupied(0,q);
    for(int j:{1,2})for(auto px:occupied(j,state[j]))if(a.count(px))return false;
    return !with_pin||(abs(q.x+1-3)+abs(q.y+1-3)<=8);
}
int main() {
    mt19937 test_rng(41985);long long checks=0;
    for(int trial=0;trial<40;++trial){
        entries.assign(3,{});state.assign(3,{0,0,0});hard_pairs={{0,1},{0,2}};points.clear();pairs.clear();
        for(int i=0;i<3;++i){Option o;o.w=4;o.h=4;o.rotations={-1,-1,-1};o.cells={{-8,-8,-1,8},{0,-5,8,5}};
            o.rects={{0,0,0,2+int(test_rng()%3),2+int(test_rng()%3)},
                     {1,-1,1,1,3}};entries[i].push_back(o);
            if(i)state[i]={0,int(test_rng()%13)-6,int(test_rng()%13)-6};
        }
        if(trial%2)entries[2][0].rects[0].s=1;
        auto cells=hard_origins(0,{0,0,0});
        for(int x=-10;x<=10;++x)for(int y=-10;y<=10;++y){
            bool found=false;for(auto c:cells)if(c[0]<=x&&x<=c[2]&&c[1]<=y&&y<=c[3])found=true;
            assert(found==oracle({0,x,y},false));++checks;
        }
        Point moving;moving.e=0;moving.offsets={{1,1,0}};
        Point fixed;fixed.e=-1;fixed.offsets={{3,3,0}};
        points={moving,fixed};pairs={{0,1,8}};
        bool exists=false;
        for(int x=-8;x<=8;++x)for(int y=-8;y<=8;++y)exists|=oracle({0,x,y},true);
        for(int x=-10;x<=10;++x)for(int y=-10;y<=10;++y){
            Pose q={0,x,y};bool ok=project_functional(0,q);assert(ok==exists);
            if(ok)assert(oracle(q,true));++checks;
        }
    }
    cout<<checks<<" discrete origin/projection checks PASS\n";
}
