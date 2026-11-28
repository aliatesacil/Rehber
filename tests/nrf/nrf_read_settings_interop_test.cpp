#include "../../firmware/esp32/RehberV11Read/NrfCellularSettings.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v11;
int main(){std::string line;unsigned n=0;NrfCellularSettings s;
 while(std::getline(std::cin,line)){assert(line.size()%2==0);std::vector<uint8_t>b;for(size_t i=0;i<line.size();i+=2)b.push_back(uint8_t(std::stoul(line.substr(i,2),nullptr,16)));
 assert(NrfCellularSettings::decode(b.data(),b.size(),s));assert(s.ready()==(b.size()!=16));++n;}
 assert(n==13);std::cout<<n<<" Java RCF1 records accepted by Nordic settings parser; clear remains unconfigured\n";
}
