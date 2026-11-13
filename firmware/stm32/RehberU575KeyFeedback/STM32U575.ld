ENTRY(Reset_Handler)
/* Intended for TZEN = 0, no bootloader. Option bytes were not read or changed.
 * Conservative first SRAM1 bank allocation; complete DMA/camera map unresolved.
 */
MEMORY { FLASH (rx) : ORIGIN  =  0x08000000, LENGTH  =  1904K
         RAM (rwx) : ORIGIN  =  0x20000000, LENGTH  =  192K
         CAMERA (rw) : ORIGIN = 0x20040000, LENGTH = 512K }
_capture_identity_start = 0x081DC000;
_capture_identity_end = 0x081FC000;
_route_flash_start = 0x081FC000;
_route_flash_end = 0x08200000;
_estack = ORIGIN(RAM)+LENGTH(RAM);
SECTIONS {
 .isr_vector : { .  =  ALIGN(512);KEEP(*(.isr_vector)) } > FLASH
 .text : { KEEP(*(.text.Rehber_LoadRouteRam)) KEEP(*(.text.Rehber_SaveRoute)) KEEP(*(.text.Rehber_CaptureIdentity*)) KEEP(*(.text.Rehber_SerialCapture*)) KEEP(*(.text.Rehber_Bridge*)) KEEP(*(.text.Rehber_Serial*)) KEEP(*(.text.Rehber_Camera*)) KEEP(*(.text.Rehber_Lid*)) KEEP(*(.text.Rehber_Read*)) KEEP(*(.text.Rehber_Motion*)) KEEP(*(.text.Rehber_HealthRails*)) KEEP(*(.text.Rehber_LogicPower*)) *(.text*) *(.rodata*) KEEP(*(.init)) KEEP(*(.fini)) .  =  ALIGN(4);_etext = .; } > FLASH
 .ARM.extab : { *(.ARM.extab*) } > FLASH
 .ARM.exidx : { __exidx_start = .;*(.ARM.exidx*) __exidx_end = .; } > FLASH
 .preinit_array : { PROVIDE_HIDDEN(__preinit_array_start = .);KEEP(*(.preinit_array*)) PROVIDE_HIDDEN(__preinit_array_end = .); } > FLASH
 .init_array : { PROVIDE_HIDDEN(__init_array_start = .);KEEP(*(SORT(.init_array.*))) KEEP(*(.init_array)) PROVIDE_HIDDEN(__init_array_end = .); } > FLASH
 .fini_array : { PROVIDE_HIDDEN(__fini_array_start = .);KEEP(*(SORT(.fini_array.*))) KEEP(*(.fini_array)) PROVIDE_HIDDEN(__fini_array_end = .); } > FLASH
 _sidata = LOADADDR(.data);
 .data : { .  =  ALIGN(4);_sdata = .;*(.data*) .  =  ALIGN(4);_edata = .; } > RAM AT> FLASH
 .camera_nodes(NOLOAD) : { . = ALIGN(32);_camera_nodes_start = .;KEEP(*(.camera_nodes)) _camera_nodes_end = .; } > RAM
 .camera_dma(NOLOAD) : { . = ALIGN(32);_camera_buffer_start = .;KEEP(*(.camera_dma)) _camera_buffer_end = .; } > CAMERA
 .bss(NOLOAD) : { .  =  ALIGN(4);_sbss = .;*(.bss*) *(COMMON) .  =  ALIGN(4);_ebss = .; } > RAM
 .heap_stack(NOLOAD) : { .  =  ALIGN(8);_end = .;PROVIDE(end = .);_heap_start = .;. += 1024;_heap_limit = .;. += 3072; } > RAM
 ASSERT(_camera_buffer_start==0x20040000 && _camera_buffer_end==0x200C0000,"Camera512KiB region mismatch")
 ASSERT(_camera_nodes_end==_camera_nodes_start,"Serial target must not allocate DCMI nodes")
 ASSERT(LOADADDR(.data)+SIZEOF(.data)<=_capture_identity_start,"Firmware overlaps capture identity storage")
 ASSERT(_ebss+4096<=_estack,"RAM/stack overflow")
 ASSERT(_capture_identity_end==_route_flash_start && _capture_identity_start%8192==0,"Identity/route boundary mismatch")
 ASSERT(_heap_limit<=_estack-3072,"Heap overlaps minimum stack reserve")
}
