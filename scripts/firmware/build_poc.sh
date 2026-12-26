#!/usr/bin/env bash
# RehberPoc'u derler (karta yazmaz) ve sınırlarını denetler: uygulama bölümüne sığıyor mu, klasik ESP32'de IRAM kaldı mı?
#   bash scripts/firmware/build_poc.sh             dördü birden
#   bash scripts/firmware/build_poc.sh ses         mikrofonlu prototip (ESP32-CAM)
#   bash scripts/firmware/build_poc.sh v82         GPS'li prototip (ESP32-CAM)
#   bash scripts/firmware/build_poc.sh modullu     modüllü saat (XIAO ESP32-S3 Sense)
#   bash scripts/firmware/build_poc.sh anakart14   v14 anakartı (ESP32-S3-WROOM-1-N16R8); kart henüz yok
# Ek bayrak: REHBER_EXTRA_FLAGS="-DREHBER_POC_ARM_CONTROL=1" bash scripts/firmware/build_poc.sh modullu
# Çıktı .tools/build/poc-<ad>/ içinde kalır; ikinci derleme daha hızlıdır. Çekirdek kurulu değilse 3 ile çıkar.
set -euo pipefail
cd "$(dirname "$0")/../.."
CLI=.tools/arduino-cli
[[ -x $CLI ]] || CLI="$(command -v arduino-cli || true)"
if [[ -z $CLI ]] || ! "$CLI" core list 2>/dev/null | grep -q '^esp32:esp32'; then
 echo "ESP32 çekirdeği yok: arduino-cli core install esp32:esp32@3.3.11" >&2
 exit 3
fi
SKETCH=firmware/esp32/RehberPoc
build() {
 local name=$1 fqbn=$2 flags=$3 table=$4 out=.tools/build/poc-$1 max
 max=$(( $(awk -F, '/^app0/{gsub(/ /,"",$5); print $5}' "$SKETCH/$table") ))
 mkdir -p "$out"
 # Çekirdek, sketch'in partitions.csv'sini kendiliğinden alır; modüllü saatin tablosu (iki yazılım yuvası) onun yerine geçer.
 if ! "$CLI" compile --fqbn "$fqbn" --warnings all --build-path "$out" \
   --build-property "recipe.hooks.prebuild.3.pattern=/usr/bin/env bash -c \"cp -f \"{build.source.path}\"/$table \"{build.path}\"/partitions.csv\"" \
   --build-property "compiler.cpp.extra_flags=$flags ${REHBER_EXTRA_FLAGS:-}" "$SKETCH" > "$out.log" 2>&1; then
  grep -E "error" "$out.log" | head -20 >&2
  echo "$name: derlenmedi, günlük $out.log" >&2
  return 1
 fi
 local size; size=$(stat -c %s "$out/RehberPoc.ino.bin")
 cmp -s "$out/partitions.csv" "$SKETCH/$table" || { echo "$name: derlemeye başka bir bölüm tablosu girdi" >&2; return 1; }
 if (( size > max )); then echo "$name: $size bayt, bölüm $max bayt: sığmıyor" >&2; return 1; fi
 echo "$name: $size bayt, uygulama bölümünün %$(( size * 100 / max ))'i"
 if [[ $fqbn == *esp32cam* ]]; then
  python3 scripts/firmware/iram_budget.py --elf "$out/RehberPoc.ino.elf" --min-free 512 --label "$name"
 fi
}
one() {
 case $1 in
  ses) build ses esp32:esp32:esp32cam "-DREHBER_POC_VOICE=1" partitions.csv ;;
  v82) build v82 esp32:esp32:esp32cam "-DREHBER_POC_VOICE=0" partitions.csv ;;
  modullu) build modullu esp32:esp32:XIAO_ESP32S3:PSRAM=opi "-DREHBER_BOARD_V13=1" partitions_8mb.csv ;;
  anakart14) build anakart14 esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,USBMode=hwcdc,CDCOnBoot=cdc,PartitionScheme=custom "-DREHBER_BOARD_V14=1" partitions_16mb.csv ;;
  *) echo "bilinmeyen kart: $1 (ses, v82, modullu, anakart14)" >&2; return 2 ;;
 esac
}
for board in "${@:-ses}"; do [[ $board == ses || $board == v82 || $board == modullu || $board == anakart14 ]] || { one "$board"; exit 2; }; done
[[ $# -gt 0 ]] || set -- ses v82 modullu anakart14
for board in "$@"; do one "$board"; done
