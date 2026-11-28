#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scoped DC tolerance budget; assumptions are not silicon/startup guarantees."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/resistor-array-candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sources={
 'array':dict(url='https://industrial.panasonic.com/cdbs/www-data/pdf/AOC0000/AOC0000C14.pdf',local='/tmp/rehber-exb.pdf',pages=[2,4],revision='design1Mar2020,safetyMay2024'),
 'lands':dict(url='https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf',local='/tmp/rehber-exb-land.pdf',pages=[2],revision='24Dec2025'),
 'TCA9539':dict(url='https://www.ti.com/lit/ds/symlink/tca9539.pdf',local='/tmp/rehber-tca.pdf',pages=[5,6],revision='SCPS202C'),
 'TXU0104':dict(url='https://www.ti.com/lit/ds/symlink/txu0104.pdf',local='/tmp/rehber-txu.pdf',pages=[8,9],revision='SCES937B'),
 'TPS7A20':dict(url='https://www.ti.com/lit/ds/symlink/tps7a20.pdf',local='/tmp/rehber-ldo.pdf',pages=[7,8],revision='SBVS338H'),
 'TXU0102':dict(url='https://www.ti.com/lit/ds/symlink/txu0102.pdf',pages=[7,8],revision='SCES941A',access='web text'),
 'TXU0202':dict(url='https://www.ti.com/lit/ds/symlink/txu0202.pdf',pages=[7,8],revision='SCES942A',access='web text')}
for s in sources.values():
 if 'local' in s:
  s['download_sha256']=sha(Path(s.pop('local')));s['access']='downloaded PDF'
for source,name in [('exb-land','land-pattern-page2'),('exb-circuit','circuit-ratings-page2'),('exb-package','package-page4')]:
 shutil.copyfile('/tmp/rehber-'+source+'.png',O/'sources'/(name+'.png'))
# Multiply independent engineering allocations, do not add away cross terms.
# +/-2% temperature allocation covers200ppm/K*100K,5% extra reserve is a project
# allowance, NOT a manufacturer guarantee of cumulative lifetime/environment drift.
rmin=100000*.95*.98*.95;rmax=100000*1.05*1.02*1.05
vmin,vmax=3.,3.6
# (old ref,net,direction,current_uA,decision voltage,budget provenance)
cases=[
 ('R102','CAM_ANALOG_EN','low',1.25,.3,'TCA9539 port1uA + assumed symmetric TPS7A20 EN0.25uA; internal pulldown not credited'),
 ('R103','CAM_CORE_EN','low',1.25,.3,'same as R102'),
 ('R104','CAM_PWDN_CMD','high',3.5,2.1,'TCA port1uA + TXU data power-off2.5uA (conservative125C value); threshold TCA0.7*3.0 and TXU VT+1.92@3V'),
 ('R105','CAM_RESET_N_CMD','low',3.5,.89,'TCA port1uA + TXU data power-off2.5uA; TXU VT-0.89@3V'),
 ('R101','CAM_IO_EN','low',1.65,.3,'TCA port1uA +4TXU OE source0.1uA each + assumed symmetric LDO0.25uA; internal pulldowns not credited'),
 ('R108','MODEM_IO_EN','low',1.2,.35,'TCA port1uA +2TXU OE source0.1uA each; VT-0.35@1.65V'),
 ('R112','GNSS_IO_EN','low',1.1,.89,'TCA port1uA +TXU OE source0.1uA; VT-0.89@3V'),
 ('R604','MODEM_STATUS_3V3','low',3.5,.9,'TCA port1uA +TXU tri-state/power-off2.5uA; TCA0.3*3.0V')]
rows={r['ref']:r for r in json.loads((R/'hardware/v10/research/bias-consolidation/design.json').read_text())}
results=[]
for ref,net,direction,current,threshold,provenance in cases:
 assert rows[ref]['pins']['1']==net and rows[ref]['pins']['2']==('MCU_3V3' if direction=='high' else 'GND')
 offset=current*1e-6*rmax;voltage=vmin-offset if direction=='high' else offset
 margin=voltage-threshold if direction=='high' else threshold-voltage
 results.append(dict(old_ref=ref,net=net,default=direction,leak_budget_uA=current,bound_V=voltage,
                     threshold_V=threshold,margin_V=margin,passes_assumed_DC_budget=margin>0,provenance=provenance))
assert all(r['passes_assumed_DC_budget'] for r in results)
worst_I=vmax/rmin;worst_P=vmax**2/rmin
power85=.031*(125-85)/(125-70);package85=.1*(125-85)/(125-70)
assert worst_P<power85 and worst_P*4<package85
result=dict(scope='Conditional steady-state DC substitution screen; not production, startup, waveform or lifetime qualification',
 part='EXB18V104JX',isolated_pairs=[[1,8],[2,7],[3,6],[4,5]],
 nominal_ohms=100000,tolerance_percent=5,TCR_ppm_K=200,extra_drift_allocation_percent=5,
 resistance_budget_ohms=[rmin,rmax],logic_rail_budget_V=[vmin,vmax],system_temperature_screen_C=[-40,85],
 cases=results,max_element_current_uA=worst_I*1e6,max_element_power_mW=worst_P*1000,
 element_power_rating_at85C_mW=power85*1000,package_power_rating_at85C_mW=package85*1000,
 two_package_typical_mass_mg=2,old8package_typical_mass_mg=1.2,estimated_mass_change_mg=.8,
 max_body_height_mm=.45,solder_allocation_mm=.15,estimated_mounted_height_mm=.60,
 fit_height_qualified=False,full_electrical_qualification=False,physical_test=False,
 assumptions=[
 'Rail bounds3.0..3.6V and leakage-envelope interpolation between published test points are project assumptions, not guaranteed continuous supply/temperature curves.',
 'TCA9539 port leakage is specified atGND/VCC; application to the computed nearby node voltage is an engineering approximation.',
 'TPS7A20 EN250nA is tested atVEN=VIN=6V; using it as a signed low-state budget is an assumption. Verify off-state sourcing with supplier or hardware.',
 'TXU OE leakage table covers both rails1.1..5.5V; one-rail-off OE leakage and rail ramps are NOT qualified by this calculation. No startup guarantee.',
 'Lowest valid operating rail table thresholds used where possible; intermediate rail behavior and brownout remain open.',
 'Five-percent additional drift is an engineering allowance; individual datasheet stress tests are not a cumulative lifetime guarantee.',
 'Eight nominal resistances and connectivity stay unchanged. This substitution provides no nominal battery-life benefit.',
 '85C is an electrical screening corner, not a permitted skin/contact temperature.',
 '0.60mm mounted height is an assumed envelope, not a complete case/board/part tolerance audit.'
 ],sources=sources,source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),O/'design.json',O/'manifest.json']})
(O/'electrical-screen.json').write_text(json.dumps(result,indent=2)+'\n')
print('8 assumed DC budgets pass;R='+str((rmin,rmax))+' ohm. Power-off OE / LDO sourcing / physical qualification remain open.')
