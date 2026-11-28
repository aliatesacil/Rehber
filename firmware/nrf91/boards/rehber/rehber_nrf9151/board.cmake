# nRF9151 application image uses the Nordic nRF9120-family TF-M platform.
set(TFM_PUBLIC_KEY_FORMAT "full")
if(CONFIG_TFM_FLASH_MERGED_BINARY)
  set_property(TARGET runners_yaml_props_target PROPERTY hex_file tfm_merged.hex)
endif()
board_runner_args(jlink "--device=nRF9151_xxCA" "--speed=1000")
include(${ZEPHYR_BASE}/boards/common/nrfutil.board.cmake)
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
