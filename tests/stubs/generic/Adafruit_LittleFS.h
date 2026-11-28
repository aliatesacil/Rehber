#pragma once
#include "Arduino.h"
struct MockFS {
 std::map<std::string,std::vector<uint8_t>> files;bool failRename=false;
 bool begin(){return true;}bool remove(const char* p){return files.erase(p);}
 bool rename(const char* a,const char* b){if(failRename||!files.count(a))return false;files[b]=files[a];files.erase(a);return true;}
};
namespace Adafruit_LittleFS_Namespace {
constexpr int FILE_O_READ=0,FILE_O_WRITE=1;
class File {
 MockFS& fs;std::string path;bool opened=false;
 public:explicit File(MockFS& s):fs(s){}
 bool open(const char* p,int mode){path=p;opened=mode==FILE_O_WRITE||fs.files.count(p);if(opened&&mode==FILE_O_WRITE)fs.files[p];return opened;}
 size_t size(){return fs.files[path].size();}
 int read(uint8_t* p,size_t n){if(!opened)return -1;auto& v=fs.files[path];if(n>v.size())n=v.size();memcpy(p,v.data(),n);return int(n);}
 size_t write(const uint8_t* p,size_t n){if(!opened)return 0;auto& v=fs.files[path];v.insert(v.end(),p,p+n);return n;}
 void flush(){}void close(){opened=false;}
};
}
