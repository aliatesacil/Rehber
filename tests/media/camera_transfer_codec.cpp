#include "../../firmware/protocol/CameraTransfer.h"
#include <iostream>
#include <string>
#include <vector>
#include <iomanip>
#include <sstream>
using namespace rehber::camera;
int main(){std::string line;while(std::getline(std::cin,line)){
 std::vector<uint8_t> bytes;for(size_t i=0;i+1<line.size();i+=2)bytes.push_back(uint8_t(std::stoul(line.substr(i,2),nullptr,16)));
 Packet p;if(!decode(bytes.data(),bytes.size(),p)){std::cout<<"{\"valid\":false}\n";continue;}
 uint8_t encoded[packetBytes];auto n=encode(p,encoded,sizeof(encoded));std::ostringstream wire;
 for(size_t i=0;i<n;++i)wire<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(encoded[i]);
 std::cout<<"{\"valid\":true,\"op\":"<<unsigned(p.op)<<",\"epoch\":"<<p.epoch<<",\"ticket\":"<<p.ticket<<",\"sequence\":"<<p.sequence<<",\"offset\":"<<p.offset<<",\"total\":"<<p.total<<",\"image_crc\":"<<p.imageCrc<<",\"length\":"<<p.length<<",\"encoded\":\""<<wire.str()<<"\"}\n";
}}
