#!/usr/bin/env bash
# Sergi günü tek komut: denetler, bilgisayarı uyanık tutar, köprüyü sergi kipinde açar, tarayıcıda jüri ekranını gösterir.
#   bash scripts/hardware/sergi.sh             her zamanki
#   bash scripts/hardware/sergi.sh --vlm=      yedek kip: görsel model olmadan (docs/guides/SERGI_GUNU.md, "Bozulursa")
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.tools/placement-python/bin/python
[[ -x $PY ]] || PY=python3
if ! "$PY" scripts/hardware/sergi_denetim.py "$@"; then
 if [[ -t 0 ]]; then
  read -r -p "Düzeltip yeniden vermek için Ctrl+C. Yine de açmak için Enter: " _
 else
  exit 1
 fi
fi
AWAKE=()
KEEP=(systemd-inhibit --what=sleep:idle:handle-lid-switch --who=REHBER --why=Sergi)
if "${KEEP[@]}" true >/dev/null 2>&1; then
 AWAKE=("${KEEP[@]}")
else
 echo "BAK    Uyku          engellenemedi: uykuyu ve kapak kapanınca uyumayı ayarlardan kapatın"
fi
exec "${AWAKE[@]}" "$PY" scripts/hardware/rehber_masa.py --sergi --ac "$@"
