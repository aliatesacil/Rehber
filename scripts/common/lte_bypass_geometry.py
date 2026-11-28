import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Review-only backside capacitor cluster. XY proximity is not loop qualification."""
import pcbnew as p

POSITIONS = {
    'C601': (24.2, 11.25, 180),
    'C602': (24.2, 12.50, 180),
    'C603': (24.2, 13.75, 180),
    'C15': (26.6, 10.80, 90),
    'C16': (26.6, 14.10, 90),
    'C17': (28.25, 12.45, 90),
}

def place(board):
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    for ref, (x, y, angle) in POSITIONS.items():
        f = fps[ref]
        assert {q.GetNumber(): q.GetNetname() for q in f.Pads()} == {'1': 'LTE_3V8', '2': 'GND'}
        if f.GetLayer() != p.B_Cu:
            f.Flip(f.GetPosition(), False)
        f.SetOrientation(p.EDA_ANGLE(angle, p.DEGREES_T))
        f.SetPosition(p.VECTOR2I(p.FromMM(100+x), p.FromMM(100+y)))
