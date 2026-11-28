#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read manufacturer CSV reference curves; never turn them into guarantees."""
from pathlib import Path
import csv,hashlib,json,math
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-neighbor-release';S=O/'sources'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def load(name,mpn,kind,units):
    f=S/name;rows=list(csv.reader(f.read_text(encoding='utf-8-sig').splitlines()))
    assert ['TDK Corporation'] in rows and [mpn] in rows and [kind] in rows and list(units) in rows
    points=[]
    for row in rows:
        if len(row)!=2:continue
        try:points.append(tuple(map(float,row)))
        except ValueError:pass
    assert points and all(math.isfinite(x) and math.isfinite(y) for x,y in points)
    assert all(a[0]<z[0] for a,z in zip(points,points[1:]));return f,points
def interpolate(points,x,log_x=False):
    for a,z in zip(points,points[1:]):
        if a[0]<=x<=z[0]:
            ax,zx,xx=(math.log(a[0]),math.log(z[0]),math.log(x)) if log_x else (a[0],z[0],x)
            return dict(query_x=x,bracket=[a,z],estimate_y=a[1]+(z[1]-a[1])*(xx-ax)/(zx-ax),
                        method='linear_y_vs_log_x' if log_x else 'piecewise_linear',guaranteed=False)
    raise AssertionError('Outside reference data range')
bf,bias=load('tdk-c0603x5r1c104k030bc-bias.csv','C0603X5R1C104K030BC','DC Bias Characteristic',('DC/V','Capacitance(Nom.)/F'))
cf,core=load('tdk-c1005x5r1c225k050bc-bias.csv','C1005X5R1C225K050BC','DC Bias Characteristic',('DC/V','Capacitance(Nom.)/F'))
ef,esr=load('tdk-c1005x5r1c225k050bc-esr.csv','C1005X5R1C225K050BC','ESR',('Frequency/Hz','ESR/Ω'))
assert dict(bias)[3.15]==4.93171e-8 and dict(core)[1.25]==1.78283e-6
small=interpolate(bias,3.3);active=interpolate(core,1.2);resistance=interpolate(esr,3e6,True)
assert resistance['estimate_y']<.02
# A conservative sensitivity screen, NOT a manufacturer or ST combined
# tolerance guarantee. The exact 1.25V reference sample avoids interpolation.
budget=2.2e-6*.8;after_initial_tolerance=dict(core)[1.25]*.90
assert after_initial_tolerance<budget
sources=[Path(__file__),bf,cf,ef,O/'vdd11-build-check.json',B/'stm32u575-io-domain/sources/st-ds13737-rev10-mirror.txt']
record=dict(status='PRIMARY_CSV_REFERENCE_CURVES_SCREENED_NO_BLANKET_CAP_REPLACEMENT',observed_date='2026-10-10',
    retrieval='TDK public product-page graph Download data as CSV controls via in-app browser; original bytes preserved',
    product_URLs=['https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC',
                  'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1C225K050BC'],
    ST_URL='https://www.st.com/resource/en/datasheet/stm32u575oi.pdf',ST_revision='DS13737 Rev10',ST_printed_voltage_page=38,
    ST_printed_core_cap_page=153,nominal_VCORE_for160MHz=1.2,VCORE_is_dynamic_not_fixed1p1=True,
    small100nF_0201_at3p15V_reference_F=dict(bias)[3.15],small100nF_at3p3V_estimate=small,
    core2p2uF_0402_at1p25V_reference_F=dict(core)[1.25],core_at1p2V_estimate=active,core_ESR_at3MHz_reference_estimate=resistance,
    core_ESR_reference_screen_pass=True,reference_curve_is_not_guaranteed_max_ESR=True,
    conservative_capacitance_screen=dict(effective_budget_F=budget,initial_nominal_tolerance_factor=.90,
        reference_at1p25V_after_factor_F=after_initial_tolerance,passes=False,
        scope='Our conservative effective-capacitance sensitivity budget, not a quoted ST combined bias/tolerance bound. TDK reference sample scaled by nominal tolerance is not a product guarantee. Temperature, aging, lot variation and VCORE tolerance unqualified.'),
    nominal_part_ratings=dict(core_MPN='C1005X5R1C225K050BC',nominal_F=2.2e-6,tolerance_percent=10,rated_V=16,max_body_mm=[1.05,.55,.55]),
    MPN_substitution_applied=False,manufacturing_qualified=False,physical_test=False,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sources})
(O/'capacitor-data-check.json').write_text(json.dumps(record,indent=2)+'\n')
print('Primary CSV:',len(bias),len(core),len(esr),'samples;100nF at3.15V=49.3171nF;core ESR3MHz estimate',resistance['estimate_y']*1000,'mohm; combined cap budget not proven.')
