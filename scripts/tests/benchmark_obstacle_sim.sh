#!/usr/bin/env bash
# Engel uyarısı (ObstacleRanger.h) benzetim ölçümü: derler, çalıştırır,
# release/reports/obstacle-sim-benchmark.json dosyasını yazar. Ayrıntı: firmware/sensors/README.md.
# Her küme önceki tasarımla (tests/media/obstacle_ranger_prev.h) aynı denemelerde de koşar.
#   scripts/tests/benchmark_obstacle_sim.sh            # son tohum (90210417), raporlanan sayılar (~2 dk)
#   scripts/tests/benchmark_obstacle_sim.sh --dev      # geliştirme tohumu (ayar yalnız bunda yapılır)
#   scripts/tests/benchmark_obstacle_sim.sh --seed 7340561 --json /tmp/eski.json   # eski son tohum (görülmüş, yalnız karşılaştırma)
#   scripts/tests/benchmark_obstacle_sim.sh --asan     # ASan/UBSan ile kısa duman testi, JSON yazmaz
set -euo pipefail
cd "$(dirname "$0")/../.."
work="$(mktemp -d /tmp/rehber-obstacle-sim.XXXXXX)"
trap 'rm -rf "$work"' EXIT
src=tests/media/obstacle_sim_benchmark.cpp
if [[ "${1:-}" == "--asan" ]]; then
  g++ -std=c++17 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$src" -o "$work/obstacle_sim"
  ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 \
    "$work/obstacle_sim" --dev --trials 48 --side 16 --hours 0.5 --no-json
  exit 0
fi
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I. "$src" -o "$work/obstacle_sim"
mkdir -p release/reports
"$work/obstacle_sim" "$@"
