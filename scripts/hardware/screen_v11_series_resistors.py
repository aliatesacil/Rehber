#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Evaluate a concrete camera series-R candidate without authorizing substitution."""
import csv,hashlib,json,math,re
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/camera-series';out.mkdir(parents=True,exist_ok=True)
lib=out/'RehberSeries.pretty';lib.mkdir(exist_ok=True)
fp=(root/'hardware/v10/research/compact-passives/RehberCompact.pretty/Panasonic_ERJ1RH_0201.kicad_mod').read_text().replace('Panasonic_ERJ1RH_0201','Panasonic_ERJ1GN_0201_REVIEW').replace('ERJ1RH 0201 review','ERJ1GN 0201 candidate; pulse qualification absent').replace('ERJ1RHDxxxxC','ERJ1GNF22R0C')
(lib/'Panasonic_ERJ1GN_0201_REVIEW.kicad_mod').write_text(fp)
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb';board=p.LoadBoard(str(active));fps={f.GetReference():f for f in board.GetFootprints()}
new=p.FootprintLoad(str(lib),'Panasonic_ERJ1GN_0201_REVIEW')
def area(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bb=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 return p.ToMM(max(b.GetRight() for b in bb)-min(b.GetLeft() for b in bb))*p.ToMM(max(b.GetBottom() for b in bb)-min(b.GetTop() for b in bb))
design={a['ref']:a for a in json.loads((root/'hardware/v10/electrical/design.json').read_text())}
rows=[]
for index in range(12):
 ref=f'R{702+index}';part=design[ref];assert part['value']=='22R'
 if index<8:u=f'U{704+index//4}';pin=str(10-index%4)
 elif index<11:u='U706';pin=str(10-(index-8))
 else:u='U707';pin='10'
 assert design[u]['pins'][pin]==part['pins']['1']
 rows.append(dict(ref=ref,driver_ref=u,driver_output_pin=pin,source_net=part['pins']['1'],load_net=part['pins']['2'],nominal_ohm=22,old_courtyard_area_mm2=area(fps[ref]),candidate_courtyard_area_mm2=area(new),candidate_mpn='ERJ1GNF22R0C',adopted=False))
nominal=22;ambient=85;tolerance=.01;tcr=200e-6;temperature_span=105
rmin=nominal*(1-tolerance)*(1-tcr*temperature_span);rmax=nominal*(1+tolerance)*(1+tcr*temperature_span)
rating=.05*(125-ambient)/(125-70);budget=rating*.5
scenarios=[]
for supply in [1.95,3.6]:
 for capacitance_pf in [10,25,50]:
  for frequency_mhz in [10,20,50,100]:
   cap=capacitance_pf*1e-12;freq=frequency_mhz*1e6;alpha=math.exp(-1/(2*freq*rmin*cap))
   bound=cap*supply*supply*freq
   exact=bound*(1-alpha)/(1+alpha)
   peak=supply*supply/(rmin*(1+alpha)**2)
   scenarios.append(dict(supply_V=supply,load_pF=capacitance_pf,cycles_MHz=frequency_mhz,full_charge_average_upper_mW=bound*1000,ideal_squarewave_average_mW=exact*1000,ideal_squarewave_peak_mW=peak*1000,average_budget_pass=bound<=budget,pulse_pass=None,approved=False))
clock_source=root/'firmware/esp32/RehberV10/CameraPower.h';clock_text=clock_source.read_text();clock=int(re.search(r'clockHz=(\d+)',clock_text).group(1))
report=dict(scope='Normal capacitive-load average-power envelope only; no substitution or physical/timing qualification',mpn='ERJ1GNF22R0C',source_url='https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ1GNF22R0C',spec=dict(ohm=22,tolerance_percent=1,TCR_ppm_K=200,power_W_at70C=.05,upper_category_C=125,limiting_element_voltage_V=25,body_nominal_mm=[.6,.3]),screen_assumptions=dict(ambient_C=ambient,resistance_temperature_span_K=temperature_span,average_rating_fraction=.5,ideal_driver=True,load_is_lumped_capacitive=True,no_overshoot_or_contention=True,load_and_frequency_measured=False),R_min_ohm=rmin,R_max_ohm=rmax,derated_rating_mW=rating*1000,chosen_average_budget_mW=budget*1000,average_limit_MHz_at25pF_3p6V=budget/(25e-12*3.6**2)/1e6,firmware_XCLK_Hz=clock,firmware_XCLK_source_sha256=hashlib.sha256(clock_source.read_bytes()).hexdigest(),PCLK_bound_proven=False,formula='Pavg <= Cload*Vswing^2*f_cycles; two full charge/discharge transitions per cycle. Ideal settled squarewave: bound*tanh(1/(4*f*R*C)). Peak is a separate requirement.',pulse_decision='Manufacturer technical guide table omits ERJ1GN/0201 pulse coefficient K and VPmax; larger-package coefficients must not be reused. Average-power pass does not authorize pulse use.',manufacturer_pulse_table_pdf_page=16,manufacturer_pulse_table_printed_page=15,series_refs=rows,scenarios=scenarios,hypothetical_courtyard_saving_mm2=sum(a['old_courtyard_area_mm2']-a['candidate_courtyard_area_mm2'] for a in rows),area_credit_applied_mm2=0,candidate_adopted=False,active_board_sha256=hashlib.sha256(active.read_bytes()).hexdigest(),review_board_modified=False,physical_test=False,full_fit_proven=False)
report['sources']=json.loads((out/'sources.json').read_text())['documents']
(out/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
for name,values in [('series-connections',rows),('power-envelope',scenarios)]:
 with (out/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=list(values[0]));w.writeheader();w.writerows(values)
print('12 camera series resistors mapped;24 scenarios. Average budget',round(budget*1000,3),'mW; hypothetical courtyard saving',round(report['hypothetical_courtyard_saving_mm2'],4),'mm2. No substitution/area credit.')
