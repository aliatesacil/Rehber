import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Analytic 1.5 m corner-drop screen for the PC body (not a substitute for IEC 60068-2-31).

Rigid floor, R5 corner, rigid-perfectly-plastic indentation at mean pressure 3*yield;
compares the resulting pulse with the JEDEC JESD22-B111 board-level 1500 g / 0.5 ms drop."""
from pathlib import Path
import json,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v57-decisions'
mass=json.loads((O/'mass-budget.json').read_text())
m=mass['body_mass_g']*(1+mass['body_contingency'])/1000;h=1.5;g=9.81;v=math.sqrt(2*g*h);E=m*g*h
Rc=5e-3;sy=62e6;p=3*sy                      # PC yield ~62 MPa (typical moulding grade)
d=math.sqrt(E/(p*math.pi*Rc));F=p*2*math.pi*Rc*d;a=F/m;t=2*d/v   # W=p*pi*R*d^2, A=2*pi*R*d
jedec_dv=2/math.pi*1500*g*5e-4
parts={'battery (6 g est)':.006,'servo (1.5 g)':.0015,'camera module (2 g est)':.002}
report={'status':'V57_ANALYTIC_DROP_SCREEN','drop_m':h,'body_mass_kg':round(m,4),'impact_velocity_m_s':round(v,2),'energy_J':round(E,3),
 'corner_radius_mm':5,'PC_yield_MPa':62,'corner_dent_depth_mm':round(d*1e3,3),'peak_force_N':round(F),'peak_deceleration_g':round(a/g),
 'pulse_ms':round(t*1e3,3),'delta_v_m_s':round(v,2),'JEDEC_B111_delta_v_m_s':round(jedec_dv,2),
 'support_loads_N':{k:round(mm*a,1)for k,mm in parts.items()},
 'conclusions':['corner takes a ~0.4 mm permanent dent (cosmetic), shell stress is contact-local',
  'velocity change exceeds the JEDEC 1500 g board drop by ~15 %: BGA/SiP corner bond and battery foam frame are required, not optional',
  'flat-face drops and strap-attached drops are not modelled'],
 'physical_test':False}
(O/'drop-screen.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=1))
