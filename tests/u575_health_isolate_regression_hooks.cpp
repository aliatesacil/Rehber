// Hardware hooks mocked only for inherited application regressions.
extern "C" bool Rehber_VitalsLedOff(){return true;}
extern "C" bool Rehber_VitalsIsolate(){return true;}
extern "C" void Rehber_VitalsInvalidate(){}
