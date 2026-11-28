import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal static battery FPC path. Not a copper layout or qualified assembly."""
import math

def geometry():
    radius=3.0;thickness=.15;high=8.375;low=3.975;start=27.15
    alpha=math.acos(1-(high-low)/(2*radius))
    points=[(22.2,high,0.0),(start,high,0.0)]
    for i in range(1,61):
        a=alpha*i/60
        points.append((start+radius*math.sin(a),high-radius*(1-math.cos(a)),a))
    midx,midz,_=points[-1]
    for i in range(1,61):
        a=alpha*(1-i/60)
        points.append((midx+radius*(math.sin(alpha)-math.sin(a)),midz+radius*(math.cos(alpha)-math.cos(a)),a))
    bend_end=points[-1][0]
    points.append((38.85,low,0.0))
    top=[(x+thickness/2*math.sin(a),z+thickness/2*math.cos(a)) for x,z,a in points]
    bottom=[(x-thickness/2*math.sin(a),z-thickness/2*math.cos(a)) for x,z,a in points]
    poly=top+list(reversed(bottom))
    length=(start-22.2)+2*radius*alpha+(38.85-bend_end)
    data=dict(status='NOMINAL STATIC ROUTE CANDIDATE; no approved pack/FPC/retention',
              width_mm=5,thickness_mm=thickness,centerline_radius_mm=radius,
              minimum_inside_radius_mm=radius-thickness/2,
              minimum_inside_radius_over_thickness=(radius-thickness/2)/thickness,
              y_range_mm=[21.25,26.25],high_center_z_mm=high,low_center_z_mm=low,
              bend_x_range_mm=[start,bend_end],bend_angle_each_deg=math.degrees(alpha),
              centerline_length_mm=length,polygon_xz_mm=poly,
              battery_exit_required_mm=[22.2,23.75,high],battery_exit_selected=False,
              nominal_SUP_top_mm=4.8,
              nominal_lid_underside_mm=8.85,nominal_lid_gap_mm=8.85-high-thickness/2,
              nominal_FPC_to_SUP_gap_mm=3.2, # conservative lower bound checked against geometry

              carrier_and_adhesive_height_reserved_mm=.25,
              nominal_SUP_gap_after_carrier_reservation_mm=2.95,
              minimum_straight_distance_to_connector_allocation_mm=36.0-bend_end,
              substrate_stack_qualified=False,copper_routing_complete=False,
              carrier_and_retention_designed=False,thermal_qualified=False,assembly_qualified=False,
              source='https://www.allflexinc.com/wp-content/uploads/2025/05/322822-PC-AllFlex-Circuit_Heater-Design-Guide-0408b.pdf',
              source_scope='Manufacturer general bend guidance is about10x thickness; layer stack, copper type and actual assembly must still be approved. R3mm is our assumption, not a product guarantee.',
              assumptions=['0.15mm constant thickness; bend only at assembly, not cyclic wrist motion',
                           'Protected battery needs top-edge flex exit at specified height; no such pack selected',
                           'C210 and R202 under the corridor provisionally limited to1mm assembled height above PCB',
                           'Connector mating plane inferred from0.7mm catalog mated height; actual FPC plane not confirmed',
                           'No solder joints, vias, stiffener transitions or trace neck-down in either bend'])
    coords=','.join('[%.6f,%.6f]'%(x,z) for x,z in poly)
    scad='// ASSUMED FPC PATH ONLY; no copper, coverlay or retention design\nmodule battery_flex_path(){translate([0,26.25,0])rotate([90,0,0])linear_extrude(height=5)polygon(points=['+coords+']);}\n'
    support_poly=bottom+[(x,z-.25) for x,z in reversed(bottom)]
    support_coords=','.join('[%.6f,%.6f]'%(x,z) for x,z in support_poly)
    scad+='// RESERVED SUPPORT SPACE ONLY; not a designed carrier\nmodule battery_flex_support_allowance(){translate([0,26.25,0])rotate([90,0,0])linear_extrude(height=5)polygon(points=['+support_coords+']);}\n'
    return data,scad
