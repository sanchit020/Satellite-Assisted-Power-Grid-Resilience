import streamlit as st
import pandas as pd
import time
from spacegrid.model import (
    SpaceGrid,
    SUBS,
    BANGALORE_SUBS,
    BANGALORE_CENTER,
    LINES,
    LINE_NAMES,
    GENERATORS,
    CONSUMERS,
    SATELLITES,
    SUBSTATION_TRANSFORMER_CAPACITIES,
    PLANNING_ASSUMPTIONS,
    SUBSTATION_OUTAGE_OPTIONS,
    GENERATOR_OUTAGE_OPTIONS,
)
from spacegrid.visuals import network_figure, globe_figure, generate_optimization_svg

st.set_page_config(
    page_title="SpaceGrid | Bangalore Power Resilience Simulator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* Main Background and Typography */
.stApp {
    background-color: #07111c;
    color: #e5edf5;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
.block-container {
    padding-top: 1.1rem;
    padding-bottom: 2rem;
    max-width: 1560px;
}

/* Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: #0a111a !important;
    border-right: 1px solid #162436 !important;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1rem;
    padding-left: 1.1rem;
    padding-right: 1.1rem;
}
.sidebar-title {
    font-size: 1.32rem;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 1.1rem;
    letter-spacing: -0.01em;
}

/* Custom Metric Cards - ZERO Truncation */
.metric-row {
    display: flex;
    gap: 12px;
    margin-bottom: 1.1rem;
    flex-wrap: wrap;
}
.metric-card {
    flex: 1 1 200px;
    background: #0d1a27;
    border: 1px solid #1e334a;
    border-radius: 10px;
    padding: 12px 16px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
}
.metric-label {
    font-size: 0.74rem;
    font-weight: 700;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 4px;
    white-space: normal;
}
.metric-val {
    font-family: "Consolas", monospace;
    font-size: 1.45rem;
    font-weight: 700;
    color: #f8fafc;
    line-height: 1.2;
    white-space: nowrap;
}
.metric-badge {
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    margin-top: 5px;
}
.badge-good {
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
    border: 1px solid #059669;
}
.badge-warn {
    background: rgba(239, 68, 68, 0.18);
    color: #f87171;
    border: 1px solid #dc2626;
}
.badge-sat {
    background: rgba(245, 158, 11, 0.2);
    color: #fbbf24;
    border: 1px solid #d97706;
}
.badge-neutral {
    background: rgba(148, 163, 184, 0.14);
    color: #cbd5e1;
    border: 1px solid #475569;
}
.badge-inr {
    background: rgba(56, 189, 248, 0.16);
    color: #38bdf8;
    border: 1px solid #0284c7;
}

/* Streamlit Element Overrides */
div[data-testid="stExpander"] {
    background: #0d1927 !important;
    border: 1px solid #1a2f47 !important;
    border-radius: 8px !important;
    margin-bottom: 0.75rem;
}
.stSlider label {
    font-size: 0.88rem !important;
    color: #cbd5e1 !important;
    font-weight: 600 !important;
}
.stMultiSelect label, .stSelectbox label {
    font-size: 0.88rem !important;
    color: #cbd5e1 !important;
    font-weight: 600 !important;
}

/* Tabs Styling */
button[data-baseweb="tab"] {
    font-size: 0.92rem !important;
    font-weight: 600 !important;
    color: #94a3b8 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #38bdf8 !important;
    border-bottom-color: #38bdf8 !important;
}

/* Execute Simulation Button Styling (Vivid Red / Coral matching design) */
div[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(135deg, #ff4b4b 0%, #dc2626 100%) !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    font-size: 0.96rem !important;
    border: none !important;
    border-radius: 8px !important;
    box-shadow: 0 4px 14px rgba(239, 68, 68, 0.45) !important;
    padding: 10px 18px !important;
    letter-spacing: 0.02em !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stFormSubmitButton"] button:hover {
    background: linear-gradient(135deg, #f87171 0%, #ef4444 100%) !important;
    box-shadow: 0 6px 20px rgba(239, 68, 68, 0.65) !important;
    transform: translateY(-1px) !important;
}
</style>
""", unsafe_allow_html=True)

if "grid" not in st.session_state:
    st.session_state.grid = SpaceGrid()
if "view" not in st.session_state:
    st.session_state.view = "Network map"
if "gen_scale" not in st.session_state:
    st.session_state.gen_scale = 1.00
if "demand_scale" not in st.session_state:
    st.session_state.demand_scale = 1.00
if "line_scale" not in st.session_state:
    st.session_state.line_scale = 1.00
if "sat_max_transfer" not in st.session_state:
    st.session_state.sat_max_transfer = True
if "severed_lines" not in st.session_state:
    st.session_state.severed_lines = []
if "offline_entities" not in st.session_state:
    st.session_state.offline_entities = []
if "consumer_overrides" not in st.session_state:
    st.session_state.consumer_overrides = {}

with st.sidebar:
    st.markdown('<div class="sidebar-title">Grid Controls & Scenario</div>', unsafe_allow_html=True)

    with st.form(key="simulation_settings_form"):
        with st.expander("Generator Capacity Controls (6 Plants)", expanded=True):
            form_gen_scale = st.slider(
                "Generator Output Multiplier",
                min_value=0.00,
                max_value=2.00,
                value=float(st.session_state.gen_scale),
                step=0.05,
                format="%.2f",
                help="Multiplier (0.0 - 2.0) scaling capacity across all 6 Primary Generation Facilities (G1 to G6)",
            )
            total_gen_mw = sum(g['base'] for g in GENERATORS) * form_gen_scale
            st.caption(f"Configured Fleet Capacity: {total_gen_mw:.1f} MW (Dual-Fed to Multiple Substations)")

        with st.expander("Consumer Demand Controls (80 Enclaves)", expanded=True):
            form_demand_scale = st.slider(
                "Consumer Demand Scale",
                min_value=0.00,
                max_value=2.00,
                value=float(st.session_state.demand_scale),
                step=0.05,
                format="%.2f",
                help="Global demand multiplier (0.0 - 2.0) applied to 10 Critical Facilities + 70 Standard Consumers",
            )
            total_dem_mw = sum(c['base'] for c in CONSUMERS) * form_demand_scale
            st.caption(f"Configured City Load: {total_dem_mw:.1f} MW (Dual-Feeder Redundancy Active)")

        with st.expander("Transmission Corridors & Line Limits (26 Lines)", expanded=True):
            form_line_scale = st.slider(
                "Transmission Line Rating Multiplier",
                min_value=0.20,
                max_value=2.00,
                value=float(st.session_state.line_scale),
                step=0.05,
                format="%.2f",
                help="Physical rating scale for 26 corridors (70.0 - 105.0 MW base). Scale down to test bottleneck constraints and line overloading.",
            )
            st.caption("Realistic Physical Limits: 220kV Spokes: 90-105 MW | Rings: 80-90 MW | Diagonals: 70-75 MW")

            form_severed_lines = st.multiselect(
                "Select Corridors to Sever",
                options=LINE_NAMES,
                default=st.session_state.severed_lines,
                help="Select one or more transmission corridors to disconnect from the mesh network",
            )

        with st.expander("Entire Facility & Plant Outages", expanded=True):
            all_outage_options = SUBSTATION_OUTAGE_OPTIONS + GENERATOR_OUTAGE_OPTIONS
            form_offline_entities = st.multiselect(
                "Select Generator or Substation to Fail",
                options=all_outage_options,
                default=st.session_state.offline_entities,
                help="Select one or more physical Substations (S1-S11) or Generation Plants (G1-G6) to fail",
            )

        with st.expander("Satellite Beaming & Substation Transfer", expanded=True):
            form_sat_max_transfer = st.checkbox(
                "Satellite Max Stored Energy Transfer",
                value=bool(st.session_state.sat_max_transfer),
                help="When in line of sight, satellites transfer their maximum stored energy to the receiving substation. The receiving substation has NO limit on how much it can absorb/receive (unconstrained injection).",
            )
            st.caption("10 Satellites in 3 Inclination Groups (51.6°, 45.0°, 28.5°) orbiting and solar charging.")

        with st.expander("Indian Rupee (₹) Planning Assumptions", expanded=False):
            st.caption("Configurable economic parameters (Centralized Assumptions):")
            st.markdown(f"""
            - **Transformer Loss:** {PLANNING_ASSUMPTIONS['transformer_loss_pct']:.2f}%
            - **Line Resistance Loss:** {PLANNING_ASSUMPTIONS['transmission_line_loss_pct']:.2f}%
            - **Loss Replacement Cost:** ₹{PLANNING_ASSUMPTIONS['loss_cost_inr_per_mwh']:.0f}/MWh
            - **Satellite Standing O&M:** ₹{PLANNING_ASSUMPTIONS['satellite_daily_om_inr']:.0f}/day
            - **Satellite Transfer Fee:** ₹{PLANNING_ASSUMPTIONS['satellite_delivered_inr_per_mwh']:.0f}/MWh
            - **Grid Standing O&M:** ₹{PLANNING_ASSUMPTIONS['grid_daily_om_inr']:.0f}/day
            - **Constellation CAPEX:** ₹{PLANNING_ASSUMPTIONS['satellite_capex_cr_inr']:.0f} Cr
            - **Grid Infrastructure CAPEX:** ₹{PLANNING_ASSUMPTIONS['grid_capex_cr_inr']:.0f} Cr
            """)

        st.write("")
        submit_sim = st.form_submit_button(
            "Execute Simulation & Dynamic Reroute",
            type="primary",
            use_container_width=True,
        )
        if submit_sim:
            st.session_state.grid.start_new_run()
            st.session_state.gen_scale = form_gen_scale
            st.session_state.demand_scale = form_demand_scale
            st.session_state.line_scale = form_line_scale
            st.session_state.severed_lines = form_severed_lines
            st.session_state.offline_entities = form_offline_entities
            st.session_state.sat_max_transfer = form_sat_max_transfer
            st.rerun()

    has_outages = bool(st.session_state.severed_lines or st.session_state.offline_entities)
    if not has_outages:
        st.markdown("""
        <div style="background:#072a1e; border:1px solid #059669; border-radius:6px; padding:10px 12px; color:#34d399; font-size:12px; font-weight:500; margin-top:8px;">
            ✓ All transmission lines and physical facilities operational.
        </div>
        """, unsafe_allow_html=True)
    else:
        n_lines = len(st.session_state.severed_lines)
        n_entities = len(st.session_state.offline_entities)
        st.markdown(f"""
        <div style="background:#3b1313; border:1px solid #ef4444; border-radius:6px; padding:10px 12px; color:#fca5a5; font-size:12px; font-weight:500; margin-top:8px;">
            ⚠ <b>Active Outages:</b> {n_lines} corridor(s) severed, {n_entities} facility(s) failed.<br>
            C++ Edmonds-Karp solver dynamic reroute active.
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    st.markdown("<div style='font-size:13px; font-weight:600; color:#cbd5e1; margin-bottom:4px;'>🛰 Chronological Simulation Time Controls</div>", unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background:#0d1a27; border:1px solid #1e3a5f; border-radius:8px; padding:12px 14px; margin-bottom:10px; text-align:center;">
        <div style="font-size:11px; color:#94a3b8; font-weight:600; text-transform:uppercase; letter-spacing:0.5px;">Current Simulation Time</div>
        <div style="font-size:22px; color:#38bdf8; font-weight:bold; font-family:monospace; margin-top:2px;">{st.session_state.grid.formatted_time}</div>
    </div>
    """, unsafe_allow_html=True)

    c_btn1, c_btn2, c_btn3 = st.columns(3)
    with c_btn1:
        if st.button("+1 Hour", use_container_width=True, help="Advance simulation time by 1 Hour"):
            st.session_state.grid.advance_hours(
                1,
                gen_scale=st.session_state.gen_scale,
                demand_scale=st.session_state.demand_scale,
                line_scale=st.session_state.line_scale,
                sat_max_transfer=st.session_state.sat_max_transfer,
                severed_lines=st.session_state.severed_lines,
                offline_generators=[e for e in st.session_state.offline_entities if e.startswith("G")],
                offline_substations=[e for e in st.session_state.offline_entities if e.startswith("Substation")],
                consumer_overrides=st.session_state.consumer_overrides,
            )
            st.rerun()
    with c_btn2:
        if st.button("+4 Hours", use_container_width=True, help="Advance simulation time by 4 Hours"):
            st.session_state.grid.advance_hours(
                4,
                gen_scale=st.session_state.gen_scale,
                demand_scale=st.session_state.demand_scale,
                line_scale=st.session_state.line_scale,
                sat_max_transfer=st.session_state.sat_max_transfer,
                severed_lines=st.session_state.severed_lines,
                offline_generators=[e for e in st.session_state.offline_entities if e.startswith("G")],
                offline_substations=[e for e in st.session_state.offline_entities if e.startswith("Substation")],
                consumer_overrides=st.session_state.consumer_overrides,
            )
            st.rerun()
    with c_btn3:
        if st.button("+6 Hours", use_container_width=True, help="Advance simulation time by 6 Hours"):
            st.session_state.grid.advance_hours(
                6,
                gen_scale=st.session_state.gen_scale,
                demand_scale=st.session_state.demand_scale,
                line_scale=st.session_state.line_scale,
                sat_max_transfer=st.session_state.sat_max_transfer,
                severed_lines=st.session_state.severed_lines,
                offline_generators=[e for e in st.session_state.offline_entities if e.startswith("G")],
                offline_substations=[e for e in st.session_state.offline_entities if e.startswith("Substation")],
                consumer_overrides=st.session_state.consumer_overrides,
            )
            st.rerun()

    if st.button("Reset Simulation", use_container_width=True, help="Restore Day 01 · 00:00, satellite positions, energy reserves, and grid state"):
        st.session_state.severed_lines = []
        st.session_state.offline_entities = []
        st.session_state.gen_scale = 1.00
        st.session_state.demand_scale = 1.00
        st.session_state.line_scale = 1.00
        st.session_state.sat_max_transfer = True
        st.session_state.consumer_overrides = {}
        st.session_state.grid.reset_state()
        st.rerun()

offline_subs_selected = [e for e in st.session_state.offline_entities if e.startswith("Substation")]
offline_gens_selected = [e for e in st.session_state.offline_entities if e.startswith("G")]

result = st.session_state.grid.simulate(
    gen_scale=st.session_state.gen_scale,
    demand_scale=st.session_state.demand_scale,
    line_scale=st.session_state.line_scale,
    sat_max_transfer=st.session_state.sat_max_transfer,
    consumer_overrides=st.session_state.consumer_overrides,
    severed_lines=st.session_state.severed_lines,
    offline_generators=offline_gens_selected,
    offline_substations=offline_subs_selected,
)

econ = result.get("economics", {})

col_t1, col_t2 = st.columns([3, 1.2])
with col_t1:
    st.title("SPACEGRID")
    st.caption("Bangalore Regional Grid (12.97°N, 77.59°E) · 6 Generators · 11 Substations · 10 Critical Facilities · 70 Consumers · 10 Satellites · C++ Edmonds-Karp Engine")
with col_t2:
    st.markdown(f"""
    <div style="text-align:right; padding-top:8px; font-family:monospace; color:#94a3b8; font-size:12.5px;">
        Simulation Time: <b style="color:#38bdf8; font-size:14px;">{st.session_state.grid.formatted_time}</b><br>
        Engine: <b style="color:#4ade80;">{result['engine']} (Compiled C++ DLL)</b>
    </div>
    """, unsafe_allow_html=True)

pct_served = ((result['flow'] / result['demand']) * 100.0) if result['demand'] > 0 else 100.0
unserved_val = result['unserved']
sat_val = result['satellite_available']
sat_rx_val = result['satellite_received']
crit_pct = result.get('critical_served_pct', 100.0)
std_pct = result.get('standard_served_pct', 100.0)
total_opex = econ.get('total_opex_inr', 0.0)
avg_cost_mwh = econ.get('avg_cost_per_mwh_inr', 0.0)
backup_saved_count = sum(1 for cid, s in result.get("consumer_feed_sources", {}).items() if s.get("type") in ["BACKUP_REROUTE", "GENERATOR_REROUTE"])

st.markdown(f"""
<div class="metric-row">
    <div class="metric-card">
        <div class="metric-label">POWER DELIVERED</div>
        <div class="metric-val">{result['flow']:.1f} MW</div>
        <div class="metric-badge badge-good">↑ {pct_served:.1f}% OF DEMAND SERVED</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">CRITICAL CARE SERVICE</div>
        <div class="metric-val" style="color: {'#34d399' if crit_pct >= 99.9 else '#f87171'};">{crit_pct:.1f}%</div>
        <div class="metric-badge {'badge-good' if crit_pct >= 99.9 else 'badge-warn'}">10 HOSPITALS & TRANSIT</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">STANDARD CONSUMERS</div>
        <div class="metric-val" style="color: {'#34d399' if std_pct >= 99.9 else '#fbbf24'};">{std_pct:.1f}%</div>
        <div class="metric-badge {'badge-good' if std_pct >= 99.9 else 'badge-warn'}">70 RESIDENTIAL ENCLAVES</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">UNSERVED DEFICIT</div>
        <div class="metric-val" style="color: {'#f87171' if unserved_val > 0.1 else '#34d399'};">{unserved_val:.1f} MW</div>
        <div class="metric-badge {'badge-warn' if unserved_val > 0.1 else 'badge-good'}">
            {'⚠ LOAD CURTAILMENT ACTIVE' if unserved_val > 0.1 else '✓ ZERO LOAD SHEDDING'}
        </div>
    </div>
    <div class="metric-card">
        <div class="metric-label">TOTAL OPERATING COST</div>
        <div class="metric-val" style="color: #38bdf8;">₹{total_opex:,.0f}</div>
        <div class="metric-badge badge-inr">ACTIVE OPEX RATE</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">AVG COST PER DELIVERED MWh</div>
        <div class="metric-val" style="color: #38bdf8;">₹{avg_cost_mwh:,.0f}</div>
        <div class="metric-badge badge-inr">₹/MWh DELIVERED</div>
    </div>
</div>
""", unsafe_allow_html=True)

if backup_saved_count > 0:
    st.markdown(f"""
    <div style="background: rgba(0, 242, 254, 0.12); border: 1px solid #00f2fe; border-radius: 8px; padding: 10px 16px; margin-bottom: 12px; color: #38bdf8; font-size: 13.5px; font-weight: 500;">
        ⚡ <b>DYNAMIC REROUTE ACTIVE:</b> <b>{backup_saved_count} consumers</b> whose primary feeder tripped have been automatically re-routed and powered via backup feeders from secondary substations & generators!
    </div>
    """, unsafe_allow_html=True)

v1, v2 = st.columns([1, 1])
with v1:
    if st.button("Network map", use_container_width=True, type="primary" if st.session_state.view == "Network map" else "secondary"):
        st.session_state.view = "Network map"
        st.rerun()
with v2:
    if st.button("Globe", use_container_width=True, type="primary" if st.session_state.view == "Globe" else "secondary"):
        st.session_state.view = "Globe"
        st.rerun()

if st.session_state.view == "Network map":
    st.markdown("""
    <div style="display:flex; justify-content:center; align-items:center; flex-wrap:wrap; gap:20px; padding:10px 18px; background:#0c1724; border:1px solid #1f344d; border-radius:8px; margin-bottom:10px; font-family:Consolas, monospace; font-size:12.5px;">
        <span><span style="color:#f59e0b; font-size:14px;">●</span> <b>Generators (6)</b></span>
        <span><span style="color:#05c9ed; font-size:14px;">●</span> <b>Substations (11)</b></span>
        <span><span style="color:#10b981; font-size:14px;">◆</span> <b>Critical Consumers (10)</b></span>
        <span><span style="color:#06b6d4; font-size:14px;">●</span> <b>Standard Consumers (70)</b></span>
        <span><span style="color:#00f2fe; font-size:14px; font-weight:bold;">━</span> <b>Dynamic Backup Feeder</b></span>
        <span><span style="color:#ef4444; font-size:14px; font-weight:bold;">╌</span> <b>Severed Corridors</b></span>
    </div>
    """, unsafe_allow_html=True)
    st.plotly_chart(network_figure(result), use_container_width=True, config={"displayModeBar": False})
else:
    st.markdown("""
    <div style="display:flex; justify-content:center; align-items:center; flex-wrap:wrap; gap:16px; padding:9px 16px; background:#0c1724; border:1px solid #1f344d; border-radius:8px; margin-bottom:10px; font-family:Consolas, monospace; font-size:11.5px;">
        <span><span style="color:#38bdf8;">●</span> <b>SAT-01 (22°)</b></span>
        <span><span style="color:#06b6d4;">●</span> <b>SAT-02 (34°)</b></span>
        <span><span style="color:#10b981;">●</span> <b>SAT-03 (48°)</b></span>
        <span><span style="color:#f59e0b;">●</span> <b>SAT-04 (62°)</b></span>
        <span><span style="color:#ec4899;">●</span> <b>SAT-05 (78°)</b></span>
        <span><span style="color:#8b5cf6;">●</span> <b>SAT-06 (88°)</b></span>
        <span><span style="color:#6366f1;">●</span> <b>SAT-07 (102°)</b></span>
        <span><span style="color:#14b8a6;">●</span> <b>SAT-08 (118°)</b></span>
        <span><span style="color:#eab308;">●</span> <b>SAT-09 (134°)</b></span>
        <span><span style="color:#f43f5e;">●</span> <b>SAT-10 (152°)</b></span>
        <span><span style="color:#f59e0b; font-weight:bold;">⚡</span> <b>Active Laser Power Beam (25 MW)</b></span>
    </div>
    """, unsafe_allow_html=True)
    st.plotly_chart(globe_figure(result, st.session_state.grid.minute), use_container_width=True, config={"displayModeBar": False})

st.divider()
st.subheader("Optimization Results & Export (SVG & CSV Formats)")

exp_col1, exp_col2, exp_col3 = st.columns([1, 1, 1])

with exp_col1:
    svg_data = generate_optimization_svg(result)
    st.download_button(
        label="📥 Download Grid Map (SVG Vector Format)",
        data=svg_data,
        file_name=f"bangalore_powergrid_optimization_Hour{st.session_state.grid.minute // 60:02d}.svg",
        mime="image/svg+xml",
        use_container_width=True,
    )
    st.caption("Standalone vector SVG of the 11-substation and 6-generator Bangalore grid with active rerouting.")

with exp_col2:
    line_export_rows = []
    cap_map = result.get("line_capacities", {})
    for a, b, cap in LINES:
        name = f"{a}-{b}"
        is_sev = name in result["severed_lines"] or f"{b}-{a}" in result["severed_lines"]
        fl = result["line_flows"].get(name, 0.0)
        ld = result["line_loading"].get(name, 0.0)
        eff_cap = cap_map.get(name, float(cap))
        loss_mw = fl * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0)
        line_export_rows.append({
            "Line": name,
            "From_Sub": a,
            "To_Sub": b,
            "Rated_Capacity_MW": round(eff_cap, 1),
            "Flow_MW": round(fl, 1),
            "Loading_Pct": f"{ld:.1f}%",
            "Line_Loss_MW": round(loss_mw, 2),
            "Status": "SEVERED" if is_sev else ("HEAVY_REROUTE" if ld >= 50 else "OPERATIONAL"),
        })
    df_lines = pd.DataFrame(line_export_rows)
    st.download_button(
        label="📥 Download Transmission Reroutes (CSV)",
        data=df_lines.to_csv(index=False),
        file_name=f"transmission_line_reroutes_Hour{st.session_state.grid.minute // 60:02d}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption("CSV export of transmission line loadings, rerouted power flows, and severed status.")

with exp_col3:
    cons_export_rows = []
    for c in CONSUMERS:
        cid = c["id"]
        dem = result["consumer_demands"].get(cid, c["base"])
        srv = result["served"].get(cid, 0.0)
        f_info = result["consumer_feed_sources"].get(cid, {})
        feed_type = f_info.get("type", "PRIMARY")
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])
        cons_export_rows.append({
            "Consumer_ID": cid,
            "Name": c["name"],
            "Class": "CRITICAL" if c["critical"] else "STANDARD",
            "Connected_Locations": " | ".join(conns),
            "Primary_Source": conns[0],
            "Backup_Sources": " | ".join(conns[1:]),
            "Feeder_Capacity_MW": c["feeder_capacity"],
            "Demand_MW": round(dem, 1),
            "Served_MW": round(srv, 1),
            "Deficit_MW": round(max(0.0, dem - srv), 1),
            "Feed_Type": feed_type,
            "Active_Source": f_info.get("bus", conns[0]),
        })
    df_cons = pd.DataFrame(cons_export_rows)
    st.download_button(
        label="📥 Download Consumer Feed Telemetry (CSV)",
        data=df_cons.to_csv(index=False),
        file_name=f"consumer_feeder_telemetry_Hour{st.session_state.grid.minute // 60:02d}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption("CSV export of all 80 consumer feeder assignments, served loads, and active routing.")

st.divider()
tab1, tab2, tab3, tab4 = st.tabs([
    "80 Consumers & Feeder Telemetry (10 Critical + 70 Standard)",
    "Substations (11) & Generation Fleet (6)",
    "Orbital Constellation (10 Satellites · Battery Storage)",
    "Economics & Indian Rupee (₹) Financials",
])

with tab1:
    st.subheader("80 Bangalore Consumers (10 Critical Care Facilities + 70 Standard Societies)")
    st.caption("Each consumer is multi-connected to 2-3 locations (generators and substations) with 25 MW radial feeders. When a primary source trips, power dynamically reroutes via alternate backup locations.")
    cons_table_rows = []
    for c in CONSUMERS:
        cid = c["id"]
        dem = result["consumer_demands"].get(cid, c["base"])
        srv = result["served"].get(cid, 0.0)
        unsrv = max(0.0, dem - srv)
        f_info = result["consumer_feed_sources"].get(cid, {})
        feed_type = f_info.get("type", "NONE")
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])

        if dem > 0.1 and srv < 0.1:
            stat = "🔴 BLACKOUT (0% SERVED)"
        elif unsrv > 0.1:
            stat = f"🟡 CURTAILED ({(srv/dem*100):.1f}% SERVED)"
        elif feed_type in ["BACKUP_REROUTE", "GENERATOR_REROUTE"]:
            source_lbl = f"Plant {f_info.get('bus')}" if feed_type == "GENERATOR_REROUTE" else f"Sub {f_info.get('bus')}"
            stat = f"⚡ REROUTED via {source_lbl} (100% SERVED)"
        else:
            stat = f"🟢 100% OPERATIONAL (Primary: {conns[0]})"

        cons_table_rows.append({
            "ID": cid,
            "Society / Facility Name": c["name"],
            "Connected Locations (2-3)": ", ".join(conns),
            "Class": "CRITICAL FACILITY" if c["critical"] else "Standard Society",
            "Demand MW": round(dem, 1),
            "Served MW": round(srv, 1),
            "Unserved MW": round(unsrv, 1),
            "Active Source": f_info.get("bus", conns[0]),
            "Active Feed Status": stat,
        })
    st.dataframe(pd.DataFrame(cons_table_rows), hide_index=True, use_container_width=True, height=440)

with tab2:
    col_sub, col_gen = st.columns([1, 1])
    with col_sub:
        st.subheader("Substation Hubs (11 Bangalore Sectors)")
        st.caption("Distribution and transformation hubs. Capacities enforced strictly by transformer rating limits.")
        sub_rows = []
        for s_id in SUBS:
            b_info = BANGALORE_SUBS[s_id]
            is_off = s_id in result["offline_substations"]
            t_cap = SUBSTATION_TRANSFORMER_CAPACITIES.get(s_id, 280.0)
            tp = result["substation_throughput"].get(s_id, 0.0)
            ld = result["substation_loading"].get(s_id, 0.0)
            loss_mw = tp * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0)
            sub_rows.append({
                "Substation": s_id,
                "Bangalore Area": b_info["name"],
                "Transformer Cap MW": t_cap,
                "Throughput MW": round(tp, 1),
                "Loading %": f"{ld:.1f}%",
                "Loss MW": round(loss_mw, 2),
                "Status": "OUTAGE" if is_off else "OPERATIONAL",
            })
        st.dataframe(pd.DataFrame(sub_rows), hide_index=True, use_container_width=True)

    with col_gen:
        st.subheader("Primary Generation Fleet (6 Multi-Fed Plants)")
        st.caption("Operating limits, ramp restrictions (±15 MW), and ₹/MWh operating cost assumptions.")
        gen_rows = []
        dt_hr = PLANNING_ASSUMPTIONS["delta_t_hours"]
        for g in GENERATORS:
            gid = g["id"]
            is_down = gid in result["offline_generators"]
            cap = result["generator_capacities"].get(gid, 0.0)
            used = result["generator_used"].get(gid, 0.0)
            rate = g["cost_inr_per_mwh"]
            cost_5min = used * dt_hr * rate
            g_stat = result.get("generator_status", {}).get(
                gid,
                "OFFLINE" if is_down else ("DISPATCHED" if used > 0.01 else "IDLE")
            )
            gen_rows.append({
                "Generator": gid,
                "Plant Name": g["name"],
                "Max Capacity MW": g["max_cap"],
                "Available Cap MW": round(cap, 1),
                "Dispatched MW": round(used, 1),
                "Operating Range": f"{g['min_cap']:.0f}-{g['max_cap']:.0f} MW",
                "Cost ₹/MWh": f"₹{rate:,.0f}",
                "Hourly OPEX (₹)": f"₹{used * rate:,.0f}",
                "Status": g_stat,
            })
        st.dataframe(pd.DataFrame(gen_rows), hide_index=True, use_container_width=True)
        tot_gen_dispatched = sum(result["generator_used"].values())
        st.caption(f"⚡ Total Fleet Generation Output: **{tot_gen_dispatched:.1f} MW** (Matches Edmonds-Karp Network Inflow)")

with tab3:
    st.subheader("10-Satellite Constellation & Bangalore Orbital Overflight Passes")
    st.caption("Condition: Finite 50 MWh battery storage, 24-hour orbital period, in-orbit solar recharge (12 MW @ 90% efficiency), wireless beaming (up to 25 MW @ 82% efficiency) dynamically pulsed to any operational substation needing power with a 1-hour in-transit delivery time.")

    sat_table_rows = []
    for sat in result["satellites"]:
        if sat.get("target_bus"):
            b_name = BANGALORE_SUBS.get(sat['target_bus'], {}).get('name', '')
            target_display = f"{sat['target_bus']} ({b_name})"
        elif result.get("unserved", 0.0) > 0.05:
            if not sat.get("can_transmit"):
                target_display = "Standby (No Line-of-Sight)"
            elif sat.get("energy_mwh", 0.0) < 1.0:
                target_display = "Standby (Insufficient Battery)"
            else:
                target_display = "Standby (Pending Scheduled Transfer)"
        else:
            target_display = "Standby (No Shortage)"

        sat_table_rows.append({
            "Satellite": sat["sat_id"],
            "Constellation Node": sat["name"],
            "Target Substation": target_display,
            "Battery Storage": f"{sat['energy_mwh']:.1f} / {sat['max_energy_mwh']:.1f} MWh ({sat['pct_charge']:.1f}%)",
            "Solar Recharge": f"{sat['solar_charging_rate_mw']:.1f} MW",
            "Distance to BLR": f"{sat['ground_dist_km']:.0f} km",
            "Elevation Angle": f"{sat['elevation_deg']:.1f}°",
            "Line-of-Sight": "YES (VISIBLE)" if sat["can_transmit"] else "NO (BELOW HORIZON)",
            "Active Laser Transfer": f"{sat['beam_mw']:.1f} MW",
            "In-Transit Energy": f"{sat.get('in_transit_mwh', 0.0):.2f} MWh",
            "Delivered at Hub": f"{sat['received_mw']:.1f} MW",
            "Cumulative Received": f"{sat.get('cumulative_received_mwh', 0.0):.3f} MWh",
            "Authoritative State": sat["status"],
            "Telemetry Details": sat.get("status_details", sat["status"]),
        })
    st.dataframe(pd.DataFrame(sat_table_rows), hide_index=True, use_container_width=True)
    df_sats = pd.DataFrame(sat_table_rows)
    st.download_button(
        label="📥 Download Satellite Constellation Telemetry (CSV)",
        data=df_sats.to_csv(index=False),
        file_name=f"satellite_constellation_telemetry_Hour{st.session_state.grid.minute // 60:02d}.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.write("")
    st.subheader("Satellite Delivery Records & Transmission Log (Authoritative Physical Status)")
    st.caption("Power pulsed from orbit requires exactly 1 simulated hour in transit. Energy is deducted immediately from the satellite battery at dispatch. While en route, status is IN TRANSIT and power received at the hub is strictly 0.0 MW until successful arrival at an operational substation.")
    all_deliveries = result.get("delivery_records", [])
    if all_deliveries:
        deliv_rows = []
        for d in all_deliveries:
            sub_name = BANGALORE_SUBS.get(d['target_sub'], {}).get('name', d['target_sub'])
            start_hr = d['start_minute'] // 60
            deliv_hr = d['delivery_minute'] // 60
            is_active = d.get("is_active", False)
            phase = d.get("delivery_phase", "DELIVERING (ACTIVE)" if is_active else ("IN TRANSIT" if d["status"] == "IN TRANSIT" else ("FAILED / REJECTED" if d["status"] == "FAILED / REJECTED" else "COMPLETED")))
            active_mw = d.get("active_power_mw", d["delivered_mw"] if is_active else 0.0)
            cum_mwh = d.get("energy_delivered_mwh", d["delivered_mw"] if not is_active else 0.0)
            deliv_rows.append({
                "Delivery ID": d["id"],
                "Satellite": f"{d['sat_name']} ({d['sat_id']})",
                "Destination Substation": f"{d['target_sub']} - {sub_name}",
                "Beamed Power (MW)": f"{d['tx_mw']:.1f} MW",
                "Delivered Power (MW)": f"{d['delivered_mw']:.1f} MW",
                "Active Delivered Power (MW)": f"{active_mw:.1f} MW",
                "Energy Transmitted": f"{d['energy_mwh']:.2f} MWh",
                "Energy Delivered (MWh)": f"{cum_mwh:.2f} MWh",
                "Dispatched Time": f"Day {(start_hr // 24) + 1:02d} · {start_hr % 24:02d}:00",
                "Arrival Time": f"Day {(deliv_hr // 24) + 1:02d} · {deliv_hr % 24:02d}:00",
                "Delivery Phase": phase,
                "Authoritative Delivery State": d["status"],
            })
        st.dataframe(pd.DataFrame(deliv_rows), hide_index=True, use_container_width=True)
        df_deliv = pd.DataFrame(deliv_rows)
        st.download_button(
            label="📥 Download Satellite Delivery Records (CSV)",
            data=df_deliv.to_csv(index=False),
            file_name=f"satellite_delivery_records_Hour{st.session_state.grid.minute // 60:02d}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info("No satellite transmissions dispatched yet. Satellites are in orbital recharge or standby.")

with tab4:
    st.subheader("Comprehensive Grid Economics & Indian Rupee (₹) Financial Telemetry")
    st.caption("3-Part Operating Expenditure (OPEX) model adhering strictly to Indian power sector planning norms.")

    ec1, ec2, ec3 = st.columns(3)
    with ec1:
        st.markdown(f"""
        <div style="background:#0d1a27; border:1px solid #1e334a; border-radius:8px; padding:16px;">
            <div style="color:#94a3b8; font-size:12px; font-weight:700;">CATEGORY A: GENERATOR OPEX</div>
            <div style="color:#f8fafc; font-size:22px; font-weight:bold; font-family:Consolas;">₹{econ.get('generator_opex_inr', 0):,.2f}</div>
            <div style="color:#cbd5e1; font-size:12px; margin-top:8px;">
                Direct fuel & dispatch expenditure across 6 generation facilities based on actual MWh injected in interval.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with ec2:
        st.markdown(f"""
        <div style="background:#0d1a27; border:1px solid #1e334a; border-radius:8px; padding:16px;">
            <div style="color:#94a3b8; font-size:12px; font-weight:700;">CATEGORY B: SATELLITE OPEX</div>
            <div style="color:#f8fafc; font-size:22px; font-weight:bold; font-family:Consolas;">₹{econ.get('satellite_opex_inr', 0):,.2f}</div>
            <div style="color:#cbd5e1; font-size:12px; margin-top:8px;">
                Constellation standing O&M share + Transfer tariff of ₹{PLANNING_ASSUMPTIONS['satellite_delivered_inr_per_mwh']:.0f}/delivered MWh.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with ec3:
        st.markdown(f"""
        <div style="background:#0d1a27; border:1px solid #1e334a; border-radius:8px; padding:16px;">
            <div style="color:#94a3b8; font-size:12px; font-weight:700;">CATEGORY C: GRID OPEX & LOSSES</div>
            <div style="color:#f8fafc; font-size:22px; font-weight:bold; font-family:Consolas;">₹{econ.get('grid_opex_inr', 0):,.2f}</div>
            <div style="color:#cbd5e1; font-size:12px; margin-top:8px;">
                Grid standing O&M share + Transformer losses ({econ.get('transformer_loss_mwh', 0):.2f} MWh) & Line losses ({econ.get('line_loss_mwh', 0):.2f} MWh) @ ₹{PLANNING_ASSUMPTIONS['loss_cost_inr_per_mwh']:.0f}/MWh.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    reconcil = result.get("energy_conservation", {})
    st.markdown(f"""
    <div style="background:#071a2a; border:1px solid #10b981; border-radius:8px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div style="color:#34d399; font-size:13.5px; font-weight:700;">⚡ FIRST-LAW ENERGY CONSERVATION & PHYSICAL SUPPLY RECONCILIATION</div>
            <div style="background:rgba(16,185,129,0.2); border:1px solid #10b981; color:#34d399; font-size:11.5px; font-weight:700; padding:2px 8px; border-radius:4px;">
                EXACT CONSERVATION (DISCREPANCY: {reconcil.get('balance_discrepancy_mw', 0.0):.4f} MW / {reconcil.get('balance_discrepancy_mwh', 0.0):.4f} MWh)
            </div>
        </div>
        <div style="font-size:12px; color:#94a3b8; margin-top:4px;">
            Physical Balance: <b>Actual Energy Injected = Consumer Energy Delivered + Network Losses + Curtailed / Unused Energy</b>
        </div>
        <table style="width:100%; color:#e2e8f0; font-size:13px; margin-top:10px; border-collapse:collapse;">
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Primary Generator Dispatched Inflow:</td>
                <td style="text-align:right; font-family:Consolas;"><b>{reconcil.get('generator_supply_mw', 0.0):.1f} MW</b> ({reconcil.get('generator_supply_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Satellite Power Received (Delivered at Substations):</td>
                <td style="text-align:right; font-family:Consolas; color:#38bdf8;"><b>{reconcil.get('satellite_received_mw', 0.0):.1f} MW</b> ({reconcil.get('satellite_received_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a; background:rgba(56,189,248,0.06);">
                <td style="padding:5px 0;"><b>Total Actual Power Injected into Network:</b></td>
                <td style="text-align:right; font-family:Consolas; color:#38bdf8;"><b>{reconcil.get('actual_injected_mw', 0.0):.1f} MW</b> ({reconcil.get('actual_injected_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Consumer Delivered Supply (Flow to Terminal Loads):</td>
                <td style="text-align:right; font-family:Consolas; color:#34d399;"><b>{reconcil.get('consumer_delivered_mw', 0.0):.1f} MW</b> ({reconcil.get('consumer_delivered_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Grid Technical Losses (Transformer {reconcil.get('transformer_loss_mw', 0.0):.2f} MW + Line {reconcil.get('line_loss_mw', 0.0):.2f} MW):</td>
                <td style="text-align:right; font-family:Consolas; color:#cbd5e1;"><b>{reconcil.get('total_losses_mw', 0.0):.2f} MW</b> ({reconcil.get('total_losses_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Curtailed / Unused Injected Power:</td>
                <td style="text-align:right; font-family:Consolas; color:#cbd5e1;"><b>{reconcil.get('curtailed_power_mw', 0.0):.2f} MW</b> ({reconcil.get('curtailed_energy_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr style="border-bottom:1px solid #1e334a;">
                <td style="padding:5px 0;">Standing Unused Generation Capacity (Available Headroom):</td>
                <td style="text-align:right; font-family:Consolas; color:#94a3b8;"><b>{reconcil.get('unused_generation_capacity_mw', 0.0):.1f} MW</b> ({reconcil.get('unused_generation_capacity_mwh', 0.0):.3f} MWh)</td>
            </tr>
            <tr>
                <td style="padding:5px 0;">Unserved Consumer Deficit (Shortfall):</td>
                <td style="text-align:right; font-family:Consolas; color:{'#f87171' if reconcil.get('unserved_demand_mw', 0.0) > 0.1 else '#34d399'};"><b>{reconcil.get('unserved_demand_mw', 0.0):.1f} MW</b></td>
            </tr>
        </table>
    </div>
    """, unsafe_allow_html=True)

    f_col1, f_col2 = st.columns([1.2, 1])
    with f_col1:
        st.markdown(f"""
        <div style="background:#071c2d; border:1px solid #0284c7; border-radius:8px; padding:18px;">
            <div style="color:#38bdf8; font-size:13px; font-weight:700;">OVERALL SIMULATION FINANCIAL SUMMARY</div>
            <table style="width:100%; color:#e2e8f0; font-size:13.5px; margin-top:10px; border-collapse:collapse;">
                <tr style="border-bottom:1px solid #1e3a5f;"><td style="padding:6px 0;">Total Power Delivered:</td><td style="text-align:right; font-family:Consolas;"><b>{result['flow']:.1f} MW</b></td></tr>
                <tr style="border-bottom:1px solid #1e3a5f;"><td style="padding:6px 0;">Total Energy Delivered:</td><td style="text-align:right; font-family:Consolas;"><b>{econ.get('total_delivered_mwh', 0):.3f} MWh</b></td></tr>
                <tr style="border-bottom:1px solid #1e3a5f;"><td style="padding:6px 0;">Total Operating Cost:</td><td style="text-align:right; font-family:Consolas; color:#38bdf8;"><b>₹{econ.get('total_opex_inr', 0):,.2f}</b></td></tr>
                <tr style="border-bottom:1px solid #1e3a5f;"><td style="padding:6px 0;">Average Cost per Delivered MWh:</td><td style="text-align:right; font-family:Consolas; color:#34d399;"><b>₹{econ.get('avg_cost_per_mwh_inr', 0):,.2f} / MWh</b></td></tr>
                <tr style="border-bottom:1px solid #1e3a5f;"><td style="padding:6px 0;">Cumulative Delivered (Run):</td><td style="text-align:right; font-family:Consolas;"><b>{econ.get('cumulative_delivered_mwh', 0):.3f} MWh</b></td></tr>
                <tr><td style="padding:6px 0;">Cumulative Operating Cost (Run):</td><td style="text-align:right; font-family:Consolas; color:#38bdf8;"><b>₹{econ.get('cumulative_opex_inr', 0):,.2f}</b></td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

    with f_col2:
        st.markdown(f"""
        <div style="background:#0d1a27; border:1px solid #1e334a; border-radius:8px; padding:18px;">
            <div style="color:#94a3b8; font-size:13px; font-weight:700;">CAPITAL EXPENDITURE (CAPEX) BENCHMARKS</div>
            <div style="font-size:12.5px; color:#cbd5e1; margin-top:8px;">
                CAPEX is tracked independently from interval operating costs:
            </div>
            <table style="width:100%; color:#e2e8f0; font-size:13px; margin-top:10px; border-collapse:collapse;">
                <tr style="border-bottom:1px solid #1e334a;"><td style="padding:6px 0;">Satellite Constellation CAPEX:</td><td style="text-align:right; font-family:Consolas; color:#fbbf24;"><b>₹4,500 Crore</b></td></tr>
                <tr style="border-bottom:1px solid #1e334a;"><td style="padding:6px 0;">10 Orbiting Microwave/Laser Nodes:</td><td style="text-align:right; font-family:Consolas;">₹450 Cr / node</td></tr>
                <tr style="border-bottom:1px solid #1e334a;"><td style="padding:6px 0;">Terrestrial Grid Infrastructure:</td><td style="text-align:right; font-family:Consolas; color:#38bdf8;"><b>₹2,800 Crore</b></td></tr>
                <tr><td style="padding:6px 0;">11 Substation Hubs + 26 Corridors:</td><td style="text-align:right; font-family:Consolas;">Full SCADA & Protection</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)
