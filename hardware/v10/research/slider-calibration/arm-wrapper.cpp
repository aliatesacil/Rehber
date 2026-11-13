#include "SliderCalibration.h"
using namespace rehber::sensor;
extern "C" bool rehber_slider_configure(CalibratedSlider& d,const SliderCalibration& c,uint32_t mechanism){return d.configure(c,mechanism);}
extern "C" bool rehber_slider_estimate(CalibratedSlider& d,const TmagRawPair& p,uint32_t now,SliderEstimate& out){return d.estimate(p,now,out);}
