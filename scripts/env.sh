#!/usr/bin/env bash
# Source from any directory; local tools are optional, system tools also work.
REHBER_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export LD_LIBRARY_PATH="$REHBER_ROOT/.tools/kicad/usr/lib/x86_64-linux-gnu:$REHBER_ROOT/.tools/kicad/usr/lib/kicad${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$REHBER_ROOT/.tools/kicad/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
export KICAD9_FOOTPRINT_DIR="$REHBER_ROOT/.tools/kicad/usr/share/kicad/footprints"
export KICAD9_SYMBOL_DIR="$REHBER_ROOT/.tools/kicad/usr/share/kicad/symbols"
export XDG_CACHE_HOME="$REHBER_ROOT/.tools/cache"
export XDG_CONFIG_HOME="$REHBER_ROOT/.tools/config"
export XDG_DATA_HOME="$REHBER_ROOT/.tools/share"
export JAVA_HOME="$REHBER_ROOT/.tools/java/usr/lib/jvm/java-21-openjdk-amd64"
export ANDROID_HOME="$REHBER_ROOT/.tools/android-sdk"
export GRADLE_USER_HOME="$REHBER_ROOT/.tools/gradle-home"
export PATH="$REHBER_ROOT/.tools:$REHBER_ROOT/.tools/kicad/usr/bin:$JAVA_HOME/bin:$REHBER_ROOT/.tools/gradle-8.9/bin:$PATH"
