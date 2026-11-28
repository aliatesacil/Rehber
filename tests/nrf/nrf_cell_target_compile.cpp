#include "NrfOcrTransfer.h"
// Compile-only ABI probe. This is not a flashable application or a driver test.
// Keep all public paths reachable for the real ESP32-S3 compiler.
extern "C" void nrf_cell_compile_probe(rehber_v11::NrfSerialIo& io,
    rehber_v10::OcrAudioStorage& storage,const rehber_v11::NrfOcrEndpoint& endpoint,
    const char* id,const uint8_t* image,size_t length,uint64_t session,uint64_t utc){
 rehber_v11::NrfCellClient client(io);
 rehber_v11::NrfOcrTransfer transfer(client,storage);
 transfer.begin(endpoint,session,utc,id,image,length,io.nowMs());
 transfer.poll(io.nowMs());transfer.cancel();transfer.poll(io.nowMs());
 (void)transfer.audio();(void)transfer.audioBytes();(void)transfer.borrowsInputs();
 transfer.resetAfterPowerOff();
}
