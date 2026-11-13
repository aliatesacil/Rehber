#!/usr/bin/env bash
# Optional local tool runtime. Normal installations can call openscad directly.
MECH_RUNTIME=/tmp/rehber-mechanical/runtime
if [[ -x "$MECH_RUNTIME/usr/bin/openscad" ]]; then
 export PATH="$MECH_RUNTIME/usr/bin:$PATH"
 export LD_LIBRARY_PATH="$MECH_RUNTIME/usr/lib:$MECH_RUNTIME/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
