from __future__ import annotations
import math
from typing import Dict, Any, List
import plotly.graph_objects as go
from .model import (
    SUBS, BANGALORE_SUBS, BANGALORE_CENTER, LINES, GENERATORS,
    CONSUMERS, SUBSTATION_TRANSFORMER_CAPACITIES, PLANNING_ASSUMPTIONS,
    EARTH_RADIUS_KM, EARTH_ROTATION_DEG_PER_MIN,
    get_location_pos, get_location_name,
)

CANVAS_W = 1024
CANVAS_H = 682

def network_figure(result: Dict[str, Any]) -> go.Figure:
    fig = go.Figure()

    offline_subs = set(result.get("offline_substations", []))
    offline_gens = set(result.get("offline_generators", []))
    severed_lines = set(result.get("severed_lines", []))
    line_flows = result.get("line_flows", {})
    sub_throughput = result.get("substation_throughput", {})
    sub_loading = result.get("substation_loading", {})
    served_map = result.get("served", {})
    demands_map = result.get("consumer_demands", {})
    gen_used_map = result.get("generator_used", {})
    gen_caps_map = result.get("generator_capacities", {})
    consumer_feeds = result.get("consumer_feed_sources", {})

    cx, cy = SUBS["S8"]
    plot_cx, plot_cy = cx, CANVAS_H - cy

    for r in [90, 180, 280, 390, 500]:
        xs = [plot_cx + r * math.cos(math.radians(a)) for a in range(0, 365, 4)]
        ys = [plot_cy + r * math.sin(math.radians(a)) for a in range(0, 365, 4)]
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(color="rgba(14, 42, 71, 0.45)", width=1.0, dash="dot"),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[40, CANVAS_W - 40],
            y=[plot_cy, plot_cy],
            mode="lines",
            line=dict(color="rgba(14, 42, 71, 0.35)", width=1.0, dash="dash"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[plot_cx, plot_cx],
            y=[30, CANVAS_H - 30],
            mode="lines",
            line=dict(color="rgba(14, 42, 71, 0.35)", width=1.0, dash="dash"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    for angle in [45, 135, 225, 315]:
        dx = 450 * math.cos(math.radians(angle))
        dy = 450 * math.sin(math.radians(angle))
        fig.add_trace(
            go.Scatter(
                x=[plot_cx, plot_cx + dx],
                y=[plot_cy, plot_cy + dy],
                mode="lines",
                line=dict(color="rgba(14, 42, 71, 0.22)", width=1.0, dash="dot"),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    watermarks = [
        ("SECTOR 1 · NORTH-WEST PEENYA INDUSTRIAL CORE", 212, 110),
        ("SECTOR 2 · NORTH YELAHANKA AIRPORT CORRIDOR", 372, 50),
        ("SECTOR 3 · NORTH-CENTRAL HEBBAL TECH HUB", 652, 50),
        ("SECTOR 4 · NORTH-EAST KR PURAM TRANSIT CORRIDOR", 812, 110),
        ("SECTOR 5 · EAST WHITEFIELD SOFTWARE VALLEY", 900, 280),
        ("SECTOR 6 · SOUTH-EAST BELLANDUR TECH CORRIDOR", 820, 570),
        ("SECTOR 7 · SOUTHERN ELECTRONIC CITY SMART GRID", 642, 650),
        ("SECTOR 8 · SOUTH BANNERGHATTA HEALTHCARE HUB", 382, 650),
        ("SECTOR 9 · SOUTH-WEST KANAKAPURA METRO HUB", 200, 570),
        ("SECTOR 10 · WEST MYSORE ROAD RR NAGAR CORE", 100, 280),
        ("BANGALORE METROPOLITAN CENTRAL S11 CORE", 512, 305),
    ]
    for w_text, wx, wy in watermarks:
        fig.add_trace(
            go.Scatter(
                x=[wx],
                y=[CANVAS_H - wy],
                mode="text",
                text=[f"[{w_text}]"],
                textposition="middle center",
                textfont=dict(color="rgba(30, 58, 95, 0.55)", size=9, family="Consolas, monospace"),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    for c in CONSUMERS:
        cid = c["id"]
        cx, cy = c["x"], c["y"]
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])
        feed_info = consumer_feeds.get(cid, None)
        feed_type = feed_info.get("type") if feed_info else None
        active_bus = feed_info.get("bus") if feed_info else None

        srv = served_map.get(cid, 0.0)
        dem = demands_map.get(cid, c["base"])
        is_blackout = dem > 0.1 and srv < 0.1
        primary_loc = conns[0]
        prim_x, prim_y = get_location_pos(primary_loc)

        for loc in conns:
            if loc == active_bus and srv > 0.01 and not is_blackout:
                continue
            lx, ly = get_location_pos(loc)
            loc_name = get_location_name(loc)

            if loc == primary_loc and is_blackout:
                fig.add_trace(
                    go.Scatter(
                        x=[lx, cx],
                        y=[CANVAS_H - ly, CANVAS_H - cy],
                        mode="lines",
                        line=dict(color="#ef4444", width=2.0, dash="dash"),
                        opacity=0.9,
                        hoverinfo="text",
                        text=f"<b>🔴 SEVERED FEEDER: {loc_name} ➔ {c['name']} [{cid}]</b><br>Outage Interrupted · 0% Power Delivered",
                        showlegend=False,
                    )
                )
            elif loc == primary_loc and feed_type in ("BACKUP_REROUTE", "GENERATOR_REROUTE"):
                fig.add_trace(
                    go.Scatter(
                        x=[lx, cx],
                        y=[CANVAS_H - ly, CANVAS_H - cy],
                        mode="lines",
                        line=dict(color="#ef4444", width=1.3, dash="dot"),
                        opacity=0.6,
                        hoverinfo="text",
                        text=f"<b>🔴 TRIPPED PRIMARY FEEDER: {loc_name} ➔ {c['name']} [{cid}]</b><br>Primary Route Offline ➔ Rerouted via {get_location_name(active_bus)}",
                        showlegend=False,
                    )
                )
            else:
                is_gen = loc.startswith("G")
                fig.add_trace(
                    go.Scatter(
                        x=[lx, cx],
                        y=[CANVAS_H - ly, CANVAS_H - cy],
                        mode="lines",
                        line=dict(
                            color="#f59e0b" if is_gen else "#0ea5e9",
                            width=1.3,
                            dash="dash",
                        ),
                        opacity=0.72 if is_gen else 0.65,
                        hoverinfo="text",
                        text=(
                            f"<b>⚡ Standby Feeder: {loc_name} ➔ {c['name']} [{cid}]</b><br>"
                            f"Type: {'Direct Generator Feeder' if is_gen else 'Substation Distribution Feeder'}<br>"
                            f"Mode: Multi-Connection Hot Standby (Edmonds-Karp Dynamic Reroute Link)<br>"
                            f"Feeder Capacity: {c['feeder_capacity']:.1f} MW<br>"
                            f"Status: ENERGIZED & READY FOR DISPATCH"
                        ),
                        showlegend=False,
                    )
                )

        if active_bus and srv > 0.01 and not is_blackout:
            ax, ay = get_location_pos(active_bus)
            active_label = get_location_name(active_bus)
            if feed_type in ("BACKUP_REROUTE", "GENERATOR_REROUTE"):
                fig.add_trace(
                    go.Scatter(
                        x=[ax, cx],
                        y=[CANVAS_H - ay, CANVAS_H - cy],
                        mode="lines",
                        line=dict(color="rgba(0, 242, 254, 0.45)", width=6.0),
                        hoverinfo="skip",
                        showlegend=False,
                    )
                )
                fig.add_trace(
                    go.Scatter(
                        x=[ax, cx],
                        y=[CANVAS_H - ay, CANVAS_H - cy],
                        mode="lines",
                        line=dict(color="#00f2fe", width=2.8),
                        opacity=0.95,
                        hoverinfo="text",
                        text=(
                            f"<b>⚡ DYNAMIC REROUTE ACTIVE: {active_label} ➔ {c['name']} [{cid}]</b><br>"
                            f"Primary Source {primary_loc} Tripped ➔ Power Rerouted via {active_label}<br>"
                            f"Power Delivered: {feed_info['mw']:.1f} MW (100% Demand Met)<br>"
                            f"Connected Locations (2-3): {', '.join(conns)}"
                        ),
                        showlegend=False,
                    )
                )
            else:
                color = "#10b981" if c["critical"] else "#00f2fe"
                width = 2.0 if c["critical"] else 1.5
                opacity = 0.90 if c["critical"] else 0.85
                fig.add_trace(
                    go.Scatter(
                        x=[ax, cx],
                        y=[CANVAS_H - ay, CANVAS_H - cy],
                        mode="lines",
                        line=dict(color=color, width=width),
                        opacity=opacity,
                        hoverinfo="text",
                        text=(
                            f"<b>⚡ Active Feeder: {active_label} ➔ {c['name']} [{cid}]</b><br>"
                            f"Power Delivered: {feed_info['mw']:.1f} MW / {dem:.1f} MW (100% Demand Met)<br>"
                            f"All Connected Receiving Modes (2-3): {', '.join(conns)}"
                        ),
                        showlegend=False,
                    )
                )

    for g in GENERATORS:
        gx, gy = g["pos"]
        gid = g["id"]
        is_down = gid in offline_gens
        cap = gen_caps_map.get(gid, 0.0)
        used = gen_used_map.get(gid, 0.0)

        for bus_name in g["buses"]:
            sub_x, sub_y = SUBS[bus_name]
            bus_down = bus_name in offline_subs
            is_corridor_fault = is_down or bus_down

            fig.add_trace(
                go.Scatter(
                    x=[sub_x, gx],
                    y=[CANVAS_H - sub_y, CANVAS_H - gy],
                    mode="lines",
                    line=dict(
                        color="#ef4444" if is_corridor_fault else "#f59e0b",
                        width=2.4 if not is_corridor_fault else 1.8,
                        dash="solid" if not is_corridor_fault else "dash",
                    ),
                    opacity=0.85 if not is_corridor_fault else 0.5,
                    hoverinfo="text",
                    text=(
                        f"<b>Generation Feed Corridor: {gid} ➔ {bus_name}</b><br>"
                        f"Plant: {g['name']}<br>"
                        f"Target Substation: {bus_name} ({BANGALORE_SUBS[bus_name]['name']})<br>"
                        f"Dispatched Output: {used:.1f} MW / {cap:.1f} MW<br>"
                        f"Operating Cost: ₹{g['cost_inr_per_mwh']:.0f}/MWh<br>"
                        f"Corridor Status: {'OFFLINE / FAULT' if is_corridor_fault else 'ENERGIZED & DISPATCHED'}"
                    ),
                    showlegend=False,
                )
            )

    line_caps_map = result.get("line_capacities", {})
    for a, b, cap in LINES:
        x1, y1 = SUBS[a]
        x2, y2 = SUBS[b]
        is_severed = (
            (f"{a}-{b}" in severed_lines)
            or (f"{b}-{a}" in severed_lines)
            or (a in offline_subs)
            or (b in offline_subs)
        )
        flow = line_flows.get(f"{a}-{b}", 0.0)
        eff_cap = line_caps_map.get(f"{a}-{b}", float(cap))
        loading_pct = (flow / eff_cap * 100.0) if eff_cap > 0 else 0.0
        mid_x = (x1 + x2) / 2.0
        mid_y = (y1 + y2) / 2.0

        if is_severed:
            fig.add_trace(
                go.Scatter(
                    x=[x1, x2],
                    y=[CANVAS_H - y1, CANVAS_H - y2],
                    mode="lines",
                    line=dict(color="#ef4444", width=3.5, dash="dash"),
                    opacity=0.9,
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=[mid_x],
                    y=[CANVAS_H - mid_y],
                    mode="markers+text",
                    marker=dict(symbol="square", size=24, color="#7f1d1d", line=dict(color="#ef4444", width=2)),
                    text=[f"<b>{a}-{b}<br>[SEVERED]</b>"],
                    textposition="middle center",
                    textfont=dict(color="#fee2e2", size=9, family="Consolas, monospace"),
                    hoverinfo="text",
                    hovertext=(
                        f"<b>CRITICAL TRANSMISSION OUTAGE</b><br>"
                        f"Corridor: {a} ↔ {b} SEVERED!<br>"
                        f"Rated Capacity: {eff_cap:.1f} MW<br>"
                        f"Flow Interrupted: 0.0 MW<br>"
                        f"C++ Edmonds-Karp Rerouting: ACTIVE"
                    ),
                    showlegend=False,
                )
            )
        else:
            is_heavy = loading_pct >= 60.0
            glow_color = "rgba(0, 242, 254, 0.28)" if is_heavy else "rgba(2, 132, 199, 0.2)"
            line_color = "#00f2fe" if is_heavy else ("#0284c7" if flow > 1.0 else "#163859")
            line_width = 4.2 if is_heavy else (3.0 if flow > 1.0 else 2.0)

            fig.add_trace(
                go.Scatter(
                    x=[x1, x2],
                    y=[CANVAS_H - y1, CANVAS_H - y2],
                    mode="lines",
                    line=dict(color=glow_color, width=line_width + 4.0),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            loss_mw = flow * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0)
            fig.add_trace(
                go.Scatter(
                    x=[x1, x2],
                    y=[CANVAS_H - y1, CANVAS_H - y2],
                    mode="lines",
                    line=dict(color=line_color, width=line_width),
                    opacity=0.95 if flow > 1.0 else 0.5,
                    hoverinfo="text",
                    text=(
                        f"<b>Transmission Corridor: {a} ↔ {b}</b><br>"
                        f"Path: {BANGALORE_SUBS[a]['name']} ↔ {BANGALORE_SUBS[b]['name']}<br>"
                        f"Active Power Flow: {flow:.1f} MW / {eff_cap:.1f} MW<br>"
                        f"Thermal Loading: {loading_pct:.1f}%<br>"
                        f"Transmission Loss: {loss_mw:.2f} MW (1.50%)<br>"
                        f"Status: {'HEAVY TRANSMISSION REROUTE' if is_heavy else 'STABLE OPERATION'}"
                    ),
                    showlegend=False,
                )
            )

    for c in CONSUMERS:
        if c["critical"]:
            continue
        cx, cy = c["x"], c["y"]
        cid = c["id"]
        srv = served_map.get(cid, 0.0)
        dem = demands_map.get(cid, c["base"])
        unsrv = max(0.0, dem - srv)
        is_curtailed = unsrv > 0.1
        is_blackout = dem > 0.1 and srv < 0.1
        feed_info = consumer_feeds.get(cid, None)
        feed_type = feed_info.get("type") if feed_info else None
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])

        if is_blackout:
            c_color = "#ef4444"
            status_text = "🔴 BLACKOUT (0% SERVED)"
            node_size = 9
            border_color = "#ffffff"
        elif is_curtailed:
            c_color = "#f59e0b"
            status_text = f"🟡 CURTAILED ({(srv/dem*100):.1f}% SERVED)"
            node_size = 8
            border_color = "#ffffff"
        elif feed_type in ("BACKUP_REROUTE", "GENERATOR_REROUTE"):
            c_color = "#00f2fe"
            source_lbl = get_location_name(feed_info.get('bus'))
            status_text = f"⚡ REROUTED via {source_lbl} (100% SERVED)"
            node_size = 11
            border_color = "#ffffff"
        else:
            c_color = "#06b6d4"
            status_text = f"🟢 100% OPERATIONAL (Primary: {conns[0]})"
            node_size = 8
            border_color = "#083344"

        fig.add_trace(
            go.Scatter(
                x=[cx],
                y=[CANVAS_H - cy],
                mode="markers",
                marker=dict(
                    symbol="circle",
                    size=node_size,
                    color=c_color,
                    line=dict(color=border_color, width=1.2),
                ),
                hoverinfo="text",
                text=(
                    f"<b>{c['name']} [{cid}]</b><br>"
                    f"Type: Standard Residential / Commercial Society<br>"
                    f"Connected Locations (2-3): {', '.join(conns)}<br>"
                    f"Demand: {dem:.1f} MW | Delivered: {srv:.1f} MW<br>"
                    f"Feeder Rating: {c['feeder_capacity']:.1f} MW<br>"
                    f"Feed Route: {status_text}"
                ),
                showlegend=False,
            )
        )

    for c in CONSUMERS:
        if not c["critical"]:
            continue
        cx, cy = c["x"], c["y"]
        cid = c["id"]
        srv = served_map.get(cid, 0.0)
        dem = demands_map.get(cid, c["base"])
        unsrv = max(0.0, dem - srv)
        is_curtailed = unsrv > 0.1
        is_blackout = dem > 0.1 and srv < 0.1
        feed_info = consumer_feeds.get(cid, None)
        feed_type = feed_info.get("type") if feed_info else None
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])

        if is_blackout:
            crit_color = "#ef4444"
            status_text = "🔴 BLACKOUT (CRITICAL FACILITY UNPOWERED!)"
        elif is_curtailed:
            crit_color = "#f59e0b"
            status_text = f"🟡 CURTAILED ({(srv/dem*100):.1f}% SERVED)"
        elif feed_type in ("BACKUP_REROUTE", "GENERATOR_REROUTE"):
            crit_color = "#00f2fe"
            source_lbl = get_location_name(feed_info.get('bus'))
            status_text = f"⚡ REROUTED via {source_lbl} (100% SERVED)"
        else:
            crit_color = "#10b981"
            status_text = f"🟢 100% OPERATIONAL (Primary: {conns[0]})"

        fig.add_trace(
            go.Scatter(
                x=[cx],
                y=[CANVAS_H - cy],
                mode="markers",
                marker=dict(
                    symbol="diamond",
                    size=22,
                    color="rgba(16, 185, 129, 0.28)",
                    line=dict(color=crit_color, width=1.5),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[cx],
                y=[CANVAS_H - cy],
                mode="markers",
                marker=dict(
                    symbol="diamond",
                    size=15,
                    color=crit_color,
                    line=dict(color="#ffffff", width=2.0),
                ),
                hoverinfo="text",
                text=(
                    f"<b>🏥 CRITICAL FACILITY: {c['name']} [{cid}]</b><br>"
                    f"Category: Emergency Hospital / Trauma Care / Transit Core<br>"
                    f"Priority: Highest Dispatch (Stage 1 Guaranteed Priority)<br>"
                    f"Connected Locations (3): {', '.join(conns)}<br>"
                    f"Demand: {dem:.1f} MW | Delivered: {srv:.1f} MW<br>"
                    f"Feeder Capacity: {c['feeder_capacity']:.1f} MW<br>"
                    f"Operating Route: {status_text}"
                ),
                showlegend=False,
            )
        )

    for g in GENERATORS:
        gx, gy = g["pos"]
        gid = g["id"]
        is_down = gid in offline_gens
        cap = gen_caps_map.get(gid, 0.0)
        used = gen_used_map.get(gid, 0.0)
        rate = g["cost_inr_per_mwh"]
        dt_hr = PLANNING_ASSUMPTIONS["delta_t_hours"]
        cost_5min = used * dt_hr * rate

        fig.add_trace(
            go.Scatter(
                x=[gx],
                y=[CANVAS_H - gy],
                mode="markers",
                marker=dict(
                    size=38,
                    color="rgba(239, 68, 68, 0.25)" if is_down else "rgba(245, 158, 11, 0.22)",
                    line=dict(color="#ef4444" if is_down else "#f59e0b", width=1.5),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[gx],
                y=[CANVAS_H - gy],
                mode="markers",
                marker=dict(
                    size=26,
                    color="#451a03" if not is_down else "#450a0a",
                    line=dict(color="#ef4444" if is_down else "#f59e0b", width=2.2),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[gx],
                y=[CANVAS_H - gy],
                mode="markers+text",
                text=[f"<b>{gid}</b>"],
                textposition="middle center",
                marker=dict(
                    size=18,
                    color="#dc2626" if is_down else "#f59e0b",
                    symbol="x" if is_down else "circle",
                    line=dict(color="#ffffff", width=1.5),
                ),
                textfont=dict(color="#ffffff", size=9, family="Consolas, monospace"),
                hoverinfo="text",
                hovertemplate=(
                    f"<b>GENERATION PLANT: {g['name']} [{gid}]</b><br>"
                    f"Connected Transmission Hubs: {', '.join(g['buses'])}<br>"
                    f"Rated Operating Range: {g['min_cap']:.0f} - {g['max_cap']:.0f} MW<br>"
                    f"Ramp Limit: ±{g['ramp_limit_mw']:.1f} MW/step<br>"
                    f"Available Capacity: {cap:.1f} MW<br>"
                    f"Dispatched Output: {used:.1f} MW<br>"
                    f"Operating Cost: ₹{rate:.0f}/MWh<br>"
                    f"Operating Status: {'OFFLINE / PLANT TRIPPED' if is_down else 'ONLINE & DISPATCHED'}<extra></extra>"
                ),
                showlegend=False,
            )
        )

    for s_id, (x, y) in SUBS.items():
        is_sub_offline = s_id in offline_subs
        b_info = BANGALORE_SUBS.get(s_id, {})
        area_name = b_info.get("name", s_id)
        sector_name = b_info.get("sector", "")
        connected_lines_count = sum(1 for a, b, _ in LINES if a == s_id or b == s_id)
        t_cap = SUBSTATION_TRANSFORMER_CAPACITIES.get(s_id, 280.0)
        tp = sub_throughput.get(s_id, 0.0)
        ld = sub_loading.get(s_id, 0.0)
        loss_mw = tp * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0)

        fig.add_trace(
            go.Scatter(
                x=[x],
                y=[CANVAS_H - y],
                mode="markers",
                marker=dict(
                    size=44,
                    color="rgba(239, 68, 68, 0.22)" if is_sub_offline else "rgba(5, 201, 237, 0.18)",
                    line=dict(color="#ef4444" if is_sub_offline else "#05c9ed", width=1.5),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[x],
                y=[CANVAS_H - y],
                mode="markers",
                marker=dict(
                    size=32,
                    color="#082f49" if not is_sub_offline else "#450a0a",
                    line=dict(color="#ef4444" if is_sub_offline else "#05c9ed", width=2.4),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[x],
                y=[CANVAS_H - y],
                mode="markers+text",
                text=[f"<b>{s_id}</b>"],
                textposition="middle center",
                marker=dict(
                    size=22,
                    color="#dc2626" if is_sub_offline else "#05c9ed",
                    symbol="circle",
                    line=dict(color="#ffffff", width=2.0),
                ),
                textfont=dict(color="#ffffff" if is_sub_offline else "#00131d", size=10, family="Consolas, monospace"),
                hoverinfo="text",
                hovertemplate=(
                    f"<b>SUBSTATION HUB {s_id}: {area_name}</b><br>"
                    f"Sector: {sector_name}<br>"
                    f"Transformer Capacity: {t_cap:.0f} MW<br>"
                    f"Active Throughput: {tp:.1f} MW<br>"
                    f"Transformer Utilization: {ld:.1f}%<br>"
                    f"Transformer Losses: {loss_mw:.2f} MW (1.75%)<br>"
                    f"Connected Transmission Corridors: {connected_lines_count} Lines<br>"
                    f"Primary Consumers: {sum(1 for c in CONSUMERS if c['primary_bus'] == s_id)} Societies<br>"
                    f"Backup Consumers: {sum(1 for c in CONSUMERS if c['backup_bus'] == s_id)} Societies<br>"
                    f"Operational Status: {'DE-ENERGIZED / CRITICAL OUTAGE' if is_sub_offline else 'OPERATIONAL (ONLINE)'}<extra></extra>"
                ),
                showlegend=False,
            )
        )

    fig.update_layout(
        height=630,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#07111c",
        plot_bgcolor="#07111c",
        xaxis=dict(range=[0, CANVAS_W], visible=False, fixedrange=True),
        yaxis=dict(range=[0, CANVAS_H], visible=False, fixedrange=True),
        showlegend=False,
    )
    return fig

def globe_figure(result: Any, sim_minute: int = 0) -> go.Figure:
    fig = go.Figure()

    bg_lat = BANGALORE_CENTER["lat"]
    bg_lon = BANGALORE_CENTER["lon"]

    if isinstance(result, list):
        sat_list = result
        offline_subs = set()
        severed_lines = set()
    else:
        sat_list = result.get("satellites", [])
        offline_subs = set(result.get("offline_substations", []))
        severed_lines = set(result.get("severed_lines", []))

    for sat in sat_list:
        sat_id = sat["sat_id"]
        inc_rad = math.radians(sat["inclination_deg"])
        raan = sat["raan_deg"]
        color = sat.get("color", "#f59e0b")

        orbit_lats = []
        orbit_lons = []
        earth_rot = (EARTH_ROTATION_DEG_PER_MIN * sim_minute) % 360.0
        for step in range(0, 365, 4):
            u_rad = math.radians(step)
            lat_r = math.asin(math.sin(inc_rad) * math.sin(u_rad))
            lon_r = math.atan2(math.cos(inc_rad) * math.sin(u_rad), math.cos(u_rad))
            g_lat = math.degrees(lat_r)
            g_lon = ((raan + math.degrees(lon_r) - earth_rot + 180.0) % 360.0) - 180.0
            orbit_lats.append(g_lat)
            orbit_lons.append(g_lon)

        fig.add_trace(
            go.Scattergeo(
                lon=orbit_lons,
                lat=orbit_lats,
                mode="lines",
                line=dict(width=1.8, color=color, dash="dot"),
                opacity=0.6,
                hoverinfo="text",
                text=f"{sat_id} 24-Hour Geosynchronous Orbit (Inc: {sat['inclination_deg']}°, Period: 24 Hours)",
                showlegend=False,
            )
        )

    for a, b, cap in LINES:
        sub_a = BANGALORE_SUBS[a]
        sub_b = BANGALORE_SUBS[b]
        is_sev = (
            (f"{a}-{b}" in severed_lines)
            or (f"{b}-{a}" in severed_lines)
            or (a in offline_subs)
            or (b in offline_subs)
        )

        fig.add_trace(
            go.Scattergeo(
                lon=[sub_a["lon"], sub_b["lon"]],
                lat=[sub_a["lat"], sub_b["lat"]],
                mode="lines",
                line=dict(width=3.5 if is_sev else 2.5, color="#ef4444" if is_sev else "#06b6d4"),
                opacity=0.9,
                hoverinfo="text",
                text=f"{a} ↔ {b} Bangalore Grid (" + ("SEVERED" if is_sev else f"{cap} MW") + ")",
                showlegend=False,
            )
        )

    sub_lons = [BANGALORE_SUBS[s]["lon"] for s in SUBS]
    sub_lats = [BANGALORE_SUBS[s]["lat"] for s in SUBS]
    sub_colors = ["#ef4444" if s in offline_subs else "#05c9ed" for s in SUBS]
    sub_texts = list(SUBS.keys())

    fig.add_trace(
        go.Scattergeo(
            lon=sub_lons,
            lat=sub_lats,
            mode="markers+text",
            text=sub_texts,
            textposition="top center",
            marker=dict(size=14, color=sub_colors, line=dict(color="#ffffff", width=1.5)),
            textfont=dict(color="#ffffff", size=10, family="Consolas, monospace"),
            hoverinfo="text",
            hovertext=[f"<b>{s}</b>: {BANGALORE_SUBS[s]['name']} ({BANGALORE_SUBS[s]['sector']})" for s in SUBS],
            name="Bangalore Grid Substations",
            showlegend=False,
        )
    )

    for sat in sat_list:
        sat_id = sat["sat_id"]
        sat_lat = sat["lat"]
        sat_lon = sat["lon"]
        is_transmitting = sat.get("transmitting", False)
        can_transmit = sat.get("can_transmit", False)
        beam_mw = sat.get("beam_mw", 0.0)
        target_bus = sat.get("bus", None)
        target_sub = BANGALORE_SUBS.get(target_bus, BANGALORE_SUBS.get("S11", BANGALORE_SUBS["S1"])) if target_bus else None
        target_sub_name = f"{target_bus} ({target_sub['name']})" if (target_bus and target_sub) else "Dynamic Auto-Targeting (On Demand)"
        color = sat.get("color", "#f59e0b")
        energy_mwh = sat.get("energy_mwh", 35.0)
        pct_charge = sat.get("pct_charge", 70.0)
        solar_rate = sat.get("solar_charging_rate_mw", 12.0)
        op_state = sat.get("operating_state", "READY")

        if is_transmitting:
            sat_color = "#f59e0b"
            sat_size = 15
        elif can_transmit:
            sat_color = "#10b981"
            sat_size = 12
        else:
            sat_color = color
            sat_size = 10

        fig.add_trace(
            go.Scattergeo(
                lon=[sat_lon],
                lat=[sat_lat],
                mode="markers+text",
                text=[f"<b>{sat_id}</b>"],
                textposition="top center",
                marker=dict(
                    size=sat_size,
                    symbol="diamond",
                    color=sat_color,
                    line=dict(color="#ffffff", width=1.6),
                ),
                textfont=dict(color=sat_color, size=9, family="Consolas, monospace"),
                hoverinfo="text",
                hovertext=(
                    f"<b>{sat['name']} [{sat_id}]</b><br>"
                    f"Target Substation: {target_sub_name}<br>"
                    f"Battery Storage: {energy_mwh:.1f} / {sat.get('max_energy_mwh', 50.0):.1f} MWh ({pct_charge:.1f}%)<br>"
                    f"Solar Recharge: {solar_rate:.1f} MW in-orbit<br>"
                    f"Distance to Bangalore: {sat['ground_dist_km']:.0f} km<br>"
                    f"Elevation Angle: {sat['elevation_deg']:.1f}°<br>"
                    f"Line-of-Sight Visibility: {'YES (IN VIEW)' if can_transmit else 'NO (OUT OF HORIZON)'}<br>"
                    f"Laser Transfer: {beam_mw:.1f} MW (Efficiency: 82%)<br>"
                    f"Operating State: {sat['status']}"
                ),
                name=sat_id,
                showlegend=False,
            )
        )

        if is_transmitting and target_sub:
            fig.add_trace(
                go.Scattergeo(
                    lon=[sat_lon, target_sub["lon"]],
                    lat=[sat_lat, target_sub["lat"]],
                    mode="lines",
                    line=dict(width=4.0, color="#f59e0b", dash="dashdot"),
                    opacity=0.95,
                    hoverinfo="text",
                    text=f"POWER BEAMING ACTIVE: {sat_id} ➔ {target_bus} ({beam_mw:.1f} MW)",
                    showlegend=False,
                )
            )

    fig.update_geos(
        projection_type="orthographic",
        projection_rotation=dict(lon=bg_lon, lat=bg_lat, roll=0),
        showland=True,
        landcolor="#152738",
        showocean=True,
        oceancolor="#07111c",
        showcoastlines=True,
        coastlinecolor="#38bdf8",
        showcountries=True,
        countrycolor="#334155",
        countrywidth=1.0,
        bgcolor="#07111c",
        showframe=True,
        framecolor="#1e3a5f",
    )

    fig.update_layout(
        height=620,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#07111c",
        font_color="white",
        showlegend=False,
    )
    return fig

def generate_optimization_svg(result: Dict[str, Any]) -> str:
    offline_subs = set(result.get("offline_substations", []))
    severed_lines = set(result.get("severed_lines", []))
    line_flows = result.get("line_flows", {})

    width, height = CANVAS_W, CANVAS_H
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%" style="background:#07111c; font-family:Consolas, monospace;">',
        '<defs>',
        '  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">',
        '    <feGaussianBlur stdDeviation="3" result="blur" />',
        '    <feComposite in="SourceGraphic" in2="blur" operator="over" />',
        '  </filter>',
        '</defs>',
        f'<text x="20" y="35" fill="#f8fafc" font-size="18" font-weight="bold">SPACEGRID · BANGALORE POWER REROUTING DISPATCH (SVG)</text>',
        f'<text x="20" y="55" fill="#38bdf8" font-size="12">Delivered: {result["flow"]:.1f} MW / {result["demand"]:.1f} MW | Deficit: {result["unserved"]:.1f} MW | Sat Power: {result.get("satellite_received_mw", result.get("satellite_received", 0.0)):.1f} MW</text>',
    ]

    for a, b, cap in LINES:
        x1, y1 = SUBS[a]
        x2, y2 = SUBS[b]
        is_sev = (f"{a}-{b}" in severed_lines) or (f"{b}-{a}" in severed_lines) or (a in offline_subs) or (b in offline_subs)
        flow = line_flows.get(f"{a}-{b}", 0.0)

        if is_sev:
            svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#ef4444" stroke-width="3" stroke-dasharray="6,4" />')
            midx, midy = (x1 + x2) / 2, (y1 + y2) / 2
            svg.append(f'<rect x="{midx-30}" y="{midy-10}" width="60" height="20" fill="#7f1d1d" stroke="#ef4444" rx="3" />')
            svg.append(f'<text x="{midx}" y="{midy+4}" fill="#ffffff" font-size="9" text-anchor="middle" font-weight="bold">{a}-{b} [SEV]</text>')
        else:
            if flow >= 50.0:
                svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#00f2fe" stroke-width="4.5" filter="url(#glow)" />')
            elif flow > 1.0:
                svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#0284c7" stroke-width="2.5" />')
            else:
                svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#1e3a5f" stroke-width="1.5" stroke-dasharray="2,2" />')

    consumer_feeds = result.get("consumer_feed_sources", {})
    for c in CONSUMERS:
        cx, cy = c["x"], c["y"]
        cid = c["id"]
        conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])
        f_info = consumer_feeds.get(cid, {})
        active_bus = f_info.get("bus")
        f_type = f_info.get("type")

        for loc in conns:
            lx, ly = get_location_pos(loc)
            is_gen = loc.startswith("G")
            if loc == active_bus:
                if f_type in ("BACKUP_REROUTE", "GENERATOR_REROUTE"):
                    svg.append(f'<line x1="{lx}" y1="{ly}" x2="{cx}" y2="{cy}" stroke="#00f2fe" stroke-width="2.5" filter="url(#glow)" />')
                else:
                    color = "#10b981" if c["critical"] else "#06b6d4"
                    svg.append(f'<line x1="{lx}" y1="{ly}" x2="{cx}" y2="{cy}" stroke="{color}" stroke-width="1.4" opacity="0.85" />')
            else:
                line_color = "#f59e0b" if is_gen else "#0ea5e9"
                svg.append(f'<line x1="{lx}" y1="{ly}" x2="{cx}" y2="{cy}" stroke="{line_color}" stroke-width="1.0" stroke-dasharray="3,3" opacity="0.6" />')

    for c in CONSUMERS:
        cx, cy = c["x"], c["y"]
        if c["critical"]:
            svg.append(f'<polygon points="{cx},{cy-8} {cx+8},{cy} {cx},{cy+8} {cx-8},{cy}" fill="#10b981" stroke="#ffffff" stroke-width="1.5" />')
        else:
            svg.append(f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="#06b6d4" stroke="#ffffff" stroke-width="1.0" />')

    for s_id, (x, y) in SUBS.items():
        is_down = s_id in offline_subs
        color = "#dc2626" if is_down else "#05c9ed"
        svg.append(f'<circle cx="{x}" cy="{y}" r="17" fill="{color}" stroke="#ffffff" stroke-width="2" />')
        svg.append(f'<text x="{x}" y="{y+4}" fill="{("#ffffff" if is_down else "#00131d")}" font-size="11" font-weight="bold" text-anchor="middle">{s_id}</text>')

    for g in GENERATORS:
        gx, gy = g["pos"]
        gid = g["id"]
        is_down = gid in result.get("offline_generators", [])
        color = "#dc2626" if is_down else "#f59e0b"
        svg.append(f'<circle cx="{gx}" cy="{gy}" r="14" fill="{color}" stroke="#ffffff" stroke-width="2" />')
        svg.append(f'<text x="{gx}" y="{gy+4}" fill="#ffffff" font-size="9" font-weight="bold" text-anchor="middle">{gid}</text>')

    svg.append('</svg>')
    return '\n'.join(svg)
