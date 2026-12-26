#!/usr/bin/env python3
"""Sanity oracle for scripts/mechanical/wear_comfort_check.py.

Checks the wrist model against independent geometry and that the comfort metrics
rank obviously better shapes as better (flat vs. wrist-shaped underside, rigid dome
vs. spring-limited sensor island, heavy/high vs. light/low body). Also checks that the PoC forearm cradle
model uses the constants of mechanical/v85-poc-ses/poc_ergo_cradle.scad and that the committed
wear-comfort.json is internally consistent (exact numbers: wear_comfort_check.py --check).

  .tools/placement-python/bin/python -W error tests/placement/wear_comfort_oracle.py
"""
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'scripts' / 'mechanical'))
import wear_comfort_check as w  # noqa: E402


def ellipse_perimeter_numeric(a, b, n=200000):
    t = np.linspace(0, 2 * math.pi, n + 1)
    x, y = a * np.cos(t), b * np.sin(t)
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def pod(R_under, half=23.0, L=34.0, t=9.4, dome=0.0, mass=16.0, cog_z=4.0):
    xs = np.arange(-30, 30.001, w.GRID)
    ys = np.arange(-1, L + 1.001, w.GRID)
    gx, gy = np.meshgrid(xs, ys)
    inside = (np.abs(gx) <= half) & (gy >= 0) & (gy <= L)
    if R_under is None:
        zb = np.zeros_like(gx)
        pins = [(-half - 1.0, 2.2), (half + 1.0, 2.2)]
    else:
        zb = np.sqrt(np.maximum(R_under ** 2 - gx ** 2, 0)) - R_under
        ph = math.asin(half / R_under) - math.radians(3)
        rp = R_under + 2.25
        pins = [(-rp * math.sin(ph), rp * math.cos(ph) - R_under), (rp * math.sin(ph), rp * math.cos(ph) - R_under)]
    if dome:
        r = np.hypot(gx, gy - L / 2)
        zb = zb - np.clip((8.75 - r) / 4.0, 0, 1) * dome
    return {
        'key': 't', 'name': 't', 'xs': xs, 'ys': ys,
        'bottom': np.where(inside, zb, np.nan), 'top': np.where(inside, zb + t, np.nan),
        'pins': pins, 'strap_w': 22, 'skin_half_x': half, 'mass_g': mass, 'mass_note': '', 'cog': (0.0, L / 2, cog_z),
        'strap_center_y': L / 2,
    }


def main():
    n = 0
    # 1. Ramanujan wrist ellipse reproduces the requested circumference.
    for c in (142.3, 154.0, 176.0, 191.0):
        for ratio in (0.62, 0.70, 0.78):
            a, b = w.wrist_from_circumference(c, ratio)
            assert abs(b / a - ratio) < 1e-9
            assert abs(ellipse_perimeter_numeric(a, b) - c) < 0.05, (c, ratio)
            n += 1
    # 2. A flat 46 mm base on a round wrist floats at the edges and loads a narrow strip;
    #    a wrist-radius underside spreads the load.
    c = w.ASSUMPTIONS['wrist_circumference_mm']['F_P50']
    flat = w.evaluate(pod(None), c, 0.70, 1.5)
    curved = w.evaluate(pod(44.0), c, 0.70, 1.5)
    assert flat['gap_edge_max_mm'] > 5.0 and curved['gap_edge_max_mm'] < 3.0
    assert curved['contact_fraction'] > 1.5 * flat['contact_fraction']
    assert curved['p_peak_kPa'] < flat['p_peak_kPa']
    assert curved['height_edge_above_skin_mm'] < flat['height_edge_above_skin_mm'] - 3.0
    n += 4
    # 3. A rigid 0.6 mm sensor dome is a pressure point; a spring-limited island is not.
    domed = w.evaluate(pod(44.0, dome=0.6), c, 0.70, 1.5)
    island = pod(44.0)
    island['floating_ppg'] = {'center': (0.0, 17.0), 'radius': 4.5, 'proud_mm': 0.7, 'cap_kPa': 1.9}
    isl = w.evaluate(island, c, 0.70, 1.5)
    assert domed['p_peak_kPa'] > isl['p_peak_kPa'] + 2.0
    assert isl['ppg_island_in_contact'] is True
    n += 2
    # 4. Pressing force grows with strap tension; pressure grows with it.
    tight = w.evaluate(pod(44.0), c, 0.70, 3.0)
    assert tight['press_force_N'] > curved['press_force_N'] * 1.9 and tight['p_mean_kPa'] > curved['p_mean_kPa']
    n += 1
    # 5. Heavier and higher bodies rock more easily.
    heavy = w.evaluate(pod(44.0, mass=60.0, cog_z=12.0), c, 0.70, 1.5)
    assert heavy['rock_safety_factor'] < curved['rock_safety_factor'] / 5
    n += 1
    # 6. Finger rule: a longer body must sit further up the forearm.
    long_ = w.evaluate(pod(44.0, L=47.0), c, 0.70, 1.5)
    short = w.evaluate(pod(44.0, L=34.0), c, 0.70, 1.5)
    assert long_['proximal_edge_from_crease_by_finger_rule_mm'] > short['proximal_edge_from_crease_by_finger_rule_mm'] + 12
    assert long_['distal_clearance_at_standard_mm'] < short['distal_clearance_at_standard_mm']
    n += 2
    # 7. Child wrists: an underside curved for a small wrist beats the adult curve, and adding the
    #    child sizes to the selectable set can only help (best-of over a superset).
    child = w.evaluate(pod(29.5), 125.0, 0.74, 1.5)
    adult_on_child = w.evaluate(pod(44.0), 125.0, 0.74, 1.5)
    assert child['p_peak_kPa'] < adult_on_child['p_peak_kPa'] / 2
    assert child['gap_p95_mm'] < adult_on_child['gap_p95_mm']
    ds = []
    for size, radius in (('3XS', 27.0), ('XXS', 29.5), ('XS', 33.0), ('S', 38.0)):
        d = pod(radius)
        d['size'] = size
        ds.append(d)
    adult_only = w.size_matched(ds, w.CHILD_GRID, ('XS', 'S'))
    with_child = w.size_matched(ds, w.CHILD_GRID, w.SIZE_ORDER)
    assert with_child['count'] == adult_only['count'] == len(w.CHILD_GRID) * len(w.SHAPE_GRID)
    assert with_child['within_peak_limit'] > adult_only['within_peak_limit']
    assert with_child['worst_peak_kPa'] < adult_only['worst_peak_kPa']
    for ra, rc in zip(adult_only['rows'], with_child['rows']):
        assert rc['p_peak_kPa'] <= ra['p_peak_kPa'] + 1e-9
    assert set(with_child['sizes']) >= {'3XS', 'XXS'} and with_child['sizes'][0] == '3XS'
    n += 6
    # 8. Overhang: the 46 mm underside is wider than a 115 mm wrist and narrower than a 191 mm one.
    small = next(r for r in with_child['rows'] if r['wrist_mm'] == 115.0 and r['depth_to_breadth'] == 0.70)
    a115, _ = w.wrist_from_circumference(115.0, 0.70)
    assert abs(small['wrist_half_width_mm'] - round(a115, 1)) < 1e-9
    assert abs(small['body_overhang_mm'] - round(23.0 - a115, 1)) < 1e-9 and small['body_overhang_mm'] > 0
    big = w.size_matched(ds, [191.0], ('XS', 'S'))['rows'][0]
    assert big['body_overhang_mm'] < 0
    n += 3
    # 9. Thin tissue over bone (stiffer bed) raises the peak; a looser strap lowers it again.
    stiff = dict(w.ASSUMPTIONS, tissue_winkler_kPa_per_mm=w.FRAGILE_TISSUE_KPA_PER_MM)
    soft_peak = w.evaluate(pod(44.0), c, 0.74, 1.5)['p_peak_kPa']
    stiff_peak = w.evaluate(pod(44.0), c, 0.74, 1.5, stiff)['p_peak_kPa']
    loose_peak = w.evaluate(pod(44.0), c, 0.74, w.LOOSE_TENSION_N, stiff)['p_peak_kPa']
    assert stiff_peak > soft_peak and loose_peak < stiff_peak
    n += 2
    # 10. Fast Newton normal_height and exact analytical strap_tangent_dir match independent geometry.
    a50, b50 = w.wrist_from_circumference(c, 0.70)
    t_dense = np.linspace(0, 2 * math.pi, 40000, endpoint=False)
    ex_d, ez_d = a50 * np.cos(t_dense), -b50 + b50 * np.sin(t_dense)
    test_x = np.array([-25.0, -15.0, 0.0, 12.5, 24.0, 30.0])
    test_z = np.array([2.0, 6.0, 9.5, 8.2, 4.0, -10.0])
    h_fast = w.normal_height(test_x, test_z, a50, b50)
    h_ref = np.array([float(np.min(np.hypot(px - ex_d, pz - ez_d))) for px, pz in zip(test_x, test_z)])
    assert float(np.max(np.abs(h_fast - h_ref))) < 1e-3
    for side, px, pz in ((1, 23.0, -3.5), (-1, -23.0, -3.5)):
        d_vec = w.strap_tangent_dir(px, pz, a50, b50, side)
        assert d_vec is not None and abs(math.hypot(*d_vec) - 1.0) < 1e-12
        # Verify tangency: ray (px, pz) + s * d_vec touches ellipse with zero discriminant
        A = (d_vec[0] / a50) ** 2 + (d_vec[1] / b50) ** 2
        B = 2.0 * (px * d_vec[0] / (a50 ** 2) + (pz + b50) * d_vec[1] / (b50 ** 2))
        C = (px / a50) ** 2 + ((pz + b50) / b50) ** 2 - 1.0
        assert abs(B * B - 4.0 * A * C) < 1e-8
    n += 3
    # 11. Wrist extension kinematics: shorter body gives more free extension; finger-rule clears
    #     typing (20 deg), white-cane grip (25 deg), and chair push-up (60 deg).
    p_short = pod(44.0, L=35.0)
    p_long = pod(44.0, L=47.0)
    ext_short_std = w.free_extension_angle_deg(p_short, p_short['strap_center_y'] + 20.0, a50, b50)
    ext_long_std = w.free_extension_angle_deg(p_long, p_long['strap_center_y'] + 20.0, a50, b50)
    ext_short_finger = w.free_extension_angle_deg(p_short, 35.0 + 15.0, a50, b50)
    assert ext_long_std == 0.0 and ext_short_std > 0.0
    assert ext_short_finger >= 60.0 and ext_short_finger > ext_short_std
    wk = w.wrist_kinematics_analysis([p_short])
    assert wk['volar_typing_comfort']['hard_buckle_thickness_mm'] == 0.0
    n += 3
    # 12. Child forearm-shift (+25 mm, +12% circumference) eliminates small-wrist overhang and
    #     breakaway safety spec holds strong static/dynamic safety factors.
    cw_synth = w.child_wrists(ds)
    fa = cw_synth['forearm_shift_25mm']
    wrist_max_overhang = max(r['body_overhang_mm'] for r in cw_synth['rows'])
    assert fa['within_limit_and_no_overhang'] > cw_synth['within_limit_and_no_overhang']
    assert fa['max_overhang_mm'] < wrist_max_overhang - 1.5
    ba = cw_synth['breakaway_safety_spec']
    assert 15.0 <= ba['target_release_force_N'][0] < ba['target_release_force_N'][1] <= 25.0
    assert ba['static_retention_sf'] >= 8.0 and ba['dynamic_retention_sf'] >= 20.0
    n += 4
    # 13. Thermal imperceptibility & effusivity cold-shock ordering.
    th = w.thermal_and_microclimate()
    in_idle = th['steady_state_scenarios']['indoor_23C']['idle_ble_ppg_35mW']
    in_read = th['steady_state_scenarios']['indoor_23C']['daily_reading_1_per_min_180mW']
    su_raw = th['steady_state_scenarios']['summer_30C']['heavy_lte_camera_unthrottled_650mW']
    su_cg = th['steady_state_scenarios']['summer_30C']['heavy_lte_with_comfort_guard_340mW']
    assert in_idle['delta_T_skin_C'] < 0.5 and in_read['imperceptible_under_2C_rise'] is True
    assert su_raw['t_skin_steady_C'] >= 40.0 and su_cg['below_comfort_guard_warm_40C'] is True
    assert su_cg['below_iec_62368_43C'] is True
    eff = th['contact_effusivity_20C_band_on_33_5C_skin']
    assert (eff['aluminum_6061']['initial_contact_T_C'] < eff['stainless_316L']['initial_contact_T_C']
            < eff['polycarbonate_matte_v84']['initial_contact_T_C']
            < eff['lsr_40A_ppg_membrane']['initial_contact_T_C']
            < eff['woven_nylon_sport_loop']['initial_contact_T_C'])
    n += 4
    # 14. Haptic acceleration scales inversely with mass; anti-glare & one-hand dock bounds hold.
    p_light = pod(44.0, mass=16.8)
    p_light['key'] = 'light'
    p_heavy = pod(44.0, mass=120.0)
    p_heavy['key'] = 'heavy'
    hod = w.haptic_optical_and_dock([p_light, p_heavy])
    assert (hod['haptic_and_acoustic']['by_design']['light']['estimated_peak_body_accel_g']
            > 5.0 * hod['haptic_and_acoustic']['by_design']['heavy']['estimated_peak_body_accel_g'])
    opt = hod['low_light_optical_baffle']
    assert opt['opaque_septum_wall_inner_mm'] >= 1.0 and opt['peak_luminance_reduction_vs_bare_die_x'] >= 5.0
    dk = hod['blind_donning_and_dock']
    assert dk['dock_one_hand_pull_target_N'][1] <= dk['dock_arthritis_pull_limit_N']
    assert dk['dock_one_hand_pull_target_N'][0] > dk['dock_pogo_total_force_N']
    n += 4
    # 15. LSR compliant skin pad lowers peak pressure on adult and fragile skin in series-spring model.
    ds_all = []
    for sz, rad in (('3XS', 27.0), ('XXS', 29.5), ('XS', 33.0), ('S', 38.0), ('M', 44.0), ('L', 47.0), ('XL', 54.0)):
        d_s = w.synthetic_pod(rad)
        d_s['size'] = sz
        ds_all.append(d_s)
    lsr = w.lsr_skin_interface(ds_all)
    assert lsr['adult_45_wrists']['with_lsr_worst_peak_kPa'] < lsr['adult_45_wrists']['base_worst_peak_kPa']
    assert lsr['fragile_skin_1_5N']['with_lsr_within_limit'] >= lsr['fragile_skin_1_5N']['base_within_limit']
    assert lsr['fragile_skin_1_5N']['with_lsr_worst_peak_kPa'] < lsr['fragile_skin_1_5N']['base_worst_peak_kPa']
    n += 3
    # 16. Narrow child chassis eliminates overhang on 115-140 mm wrists and fits all 30 at 1.0 N with strong rock SF.
    nc = w.narrow_child_chassis_study()
    assert nc['at_1_5N']['max_overhang_mm'] <= 0.0
    assert nc['at_1_0N']['max_edge_height_mm'] <= 9.0
    assert nc['at_1_0N']['within_limit_and_no_overhang'] == nc['at_1_0N']['count']
    assert nc['at_1_0N']['within_limit_and_no_overhang'] > nc['at_1_5N']['within_limit_and_no_overhang']
    assert nc['at_1_0N']['min_rock_sf'] >= 10.0 and nc['at_1_0N']['all_islands_in_contact'] is True
    n += 5
    # 17. PoC ergonomic forearm cradle lowers peak pressure and raises contact fraction & rock SF on forearm.
    xs_b, ys_b, bot_b, top_b = w.box_design(70.0, 63.0, 33.0, 5.8, 26.5, 5.0)
    bare_poc = {
        'key': 'v82_poc', 'name': 'bare', 'xs': xs_b, 'ys': ys_b, 'bottom': bot_b, 'top': top_b,
        'pins': [(-37.55, 1.25), (37.55, 1.25)], 'strap_w': 22.0, 'skin_half_x': 35.0,
        'mass_g': 120.0, 'mass_note': 'test', 'cog': (0.0, 31.5, 14.0), 'strap_center_y': 31.5,
    }
    pc = w.poc_ergo_cradle_study([bare_poc])
    f195 = pc['by_forearm']['forearm_195mm']
    assert f195['with_cradle']['p_peak_kPa'] < f195['bare_poc']['p_peak_kPa']
    assert f195['with_cradle']['contact_fraction'] > f195['bare_poc']['contact_fraction']
    assert f195['with_cradle']['rock_safety_factor'] > f195['bare_poc']['rock_safety_factor']
    assert f195['with_cradle']['gap_p95_mm'] < 0.25 * f195['bare_poc']['gap_p95_mm']
    n += 4
    # 18. The cradle model follows poc_ergo_cradle.scad: constants read from the SCAD text, 64.5 mm bottom
    #     arch (OUT_Y - 4), ~0.40 mm deep elliptical channels as a recess (not removed area), rounded hull ends.
    scad = (R / 'mechanical' / 'v85-poc-ses' / 'poc_ergo_cradle.scad').read_text(encoding='utf-8')

    def scad_num(name):
        return float(re.search(rf'^{name}\s*=\s*([\d.]+);', scad, re.M).group(1))

    cs = w.CRADLE_SCAD
    for key, name in (('case_x', 'CASE_X'), ('case_y', 'CASE_Y'), ('case_r', 'CASE_R'), ('clr', 'clr'),
                      ('wall', 'WALL'), ('lip_h', 'LIP_H'), ('base_min_t', 'BASE_MIN_T'), ('arc_hx', 'ARC_HX')):
        assert cs[key] == scad_num(name), (key, cs[key], scad_num(name))
    assert w.CRADLE_R_ARM == scad_num('r_arm')
    assert 'rr2d(2 * ARC_HX, OUT_Y - 4.0, OUT_R)' in scad and cs['arc_len_inset'] == 4.0
    assert 'translate([0, 0, SEAT_Z - 1.2])' in scad and 'translate([0, 0, -SAG_ARC - 0.5])' in scad
    assert 'scale([1.4, 0.55, 1])' in scad and tuple(cs['channel_semi_axes_mm']) == (1.4, 0.55)
    assert 'translate([0, 0, r_arm - 0.15])' in scad and cs['channel_axis_inset_mm'] == 0.15
    assert 'for (ang = [-20, 0, 20])' in scad and tuple(cs['channel_angles_deg']) == (-20.0, 0.0, 20.0)
    assert 'rr2d(24.0, 28.0, 4.0)' in scad and tuple(cs['window_mm']) == (24.0, 28.0, 4.0)
    assert 'slot_w = 23.0' in scad and 'slot_t = 2.6' in scad and 'rotate([0, s * 28, 0])' in scad
    assert 'assert(r_arm >= 36 && r_arm <= 56' in scad and tuple(cs['r_arm_range_mm']) == (36.0, 56.0)
    geo = w.cradle_geometry()
    assert abs(geo['arch_len'] - 64.5) < 1e-9 and abs(geo['out_y'] - 68.5) < 1e-9
    assert abs(geo['channel_depth'] - 0.40) < 1e-9 and 2.6 < geo['channel_width_at_skin'] < 2.8
    assert abs(geo['chamfer_deg_from_horizontal'] - 48.97) < 0.01
    cd, _ = w.poc_ergo_cradle_design()
    zc = np.sqrt(np.maximum(46.0 ** 2 - cd['xs'] ** 2, 0)) - 46.0
    j = int(np.argmin(np.abs(cd['ys'] - (34.25 + 25.0))))      # outside the window
    i0 = int(np.argmin(np.abs(cd['xs'])))
    i5 = int(np.argmin(np.abs(cd['xs'] - 5.0)))                 # between channels
    assert abs(cd['bottom'][j, i0] - zc[i0] - 0.40) < 0.01      # channel is a shallow recess, still bottom
    assert abs(cd['bottom'][j, i5] - zc[i5]) < 1e-9
    skin = np.isfinite(cd['bottom'])
    cols = np.where(skin.any(axis=0))[0]
    assert 28.0 <= cd['xs'][cols[-1]] <= 28.5 and -28.5 <= cd['xs'][cols[0]] <= -28.0
    ext = w.skin_extents(cd['xs'], cd['ys'], skin, (-26.0, 0.0, 26.0), (0.0,), 34.25)
    assert 63.0 <= ext['length_y_at_x']['26'] <= 65.0 and 67.5 <= ext['length_y_at_x']['0'] <= 68.5
    n += 8
    # 19. The committed wear-comfort.json is internally consistent (LSR pad, narrow chassis, cradle flags).
    rep = json.loads((R / 'mechanical' / 'v84-hissedilmez' / 'wear-comfort.json').read_text(encoding='utf-8'))
    ls = rep['lsr_skin_interface']
    for k in ('adult_45_wrists', 'fragile_skin_1_5N', 'child_30_wrists'):
        assert ls[k]['with_lsr_worst_peak_kPa'] < ls[k]['base_worst_peak_kPa'], k
        assert ls[k]['base_within_limit'] <= ls[k]['with_lsr_within_limit'] <= ls[k]['count'], k
    tf = ls['thermal_first_contact']
    eff_rep = rep['thermal_and_microclimate']['contact_effusivity_20C_band_on_33_5C_skin']
    assert eff_rep[tf['pad_proxy_record']]['effusivity_Ws05_m2K'] == tf['pad_proxy_effusivity_Ws05_m2K']
    assert eff_rep[tf['compared_record']]['effusivity_Ws05_m2K'] == tf['pc_effusivity_Ws05_m2K']
    assert abs(tf['contact_T_difference_C']
               - (tf['pad_proxy_initial_contact_T_C'] - tf['pc_initial_contact_T_C'])) <= 0.011
    assert 0.0 < tf['contact_T_difference_C'] < 0.2
    nc_rep = rep['narrow_child_chassis']
    assert nc_rep['at_1_0N']['within_limit_and_no_overhang'] == nc_rep['at_1_0N']['count']
    for k in ('at_1_5N', 'at_1_0N'):
        e = nc_rep[k]
        assert e['within_limit_and_no_overhang'] <= e['within_peak_limit'] <= e['count'] == len(w.CHILD_GRID) * len(w.SHAPE_GRID)
    pc_rep = rep['poc_ergo_cradle']
    assert pc_rep['model_geometry']['arch_length_mm'] == 64.5 and pc_rep['model_geometry']['channel_depth_mm'] == 0.4
    assert abs(pc_rep['mass_g'] - (w.POC_MASS_G + w.CRADLE_PRINTED_MASS_G)) < 1e-9
    for fk, r in pc_rep['by_forearm'].items():
        assert r['rock_sf_below_1'] == (r['with_cradle']['rock_safety_factor'] < 1.0), fk
        b, c_ = r['bare_poc']['p_peak_kPa'], r['with_cradle']['p_peak_kPa']
        assert r['peak_pressure_reduction_pct'] == round(100.0 * (1.0 - c_ / b), 1), fk
    assert pc_rep['rock_sf_below_1'] == any(r['rock_sf_below_1'] for r in pc_rep['by_forearm'].values())
    n += 7
    print(f'wear_comfort_oracle: {n} checks OK')


if __name__ == '__main__':
    main()
