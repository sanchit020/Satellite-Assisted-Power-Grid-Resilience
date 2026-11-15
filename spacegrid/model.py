from __future__ import annotations
import math
import random
from typing import Dict, List, Set, Tuple, Any, Optional
from .edmonds_karp import EdmondsKarp

BANGALORE_CENTER = {"lat": 12.9716, "lon": 77.5946}
EARTH_RADIUS_KM = 6371.0
EARTH_ROTATION_DEG_PER_MIN = 360.0 / 1440.0

PLANNING_ASSUMPTIONS = {
    "currency": "INR",
    "currency_symbol": "₹",
    "simulation_step_minutes": 5,
    "delta_t_hours": 5.0 / 60.0,
    "satellite_orbital_period_hours": 24.0,
    "satellite_los_orbit_fraction": 0.55,
    "transformer_loss_pct": 1.75,
    "transmission_line_loss_pct": 1.50,
    "loss_cost_inr_per_mwh": 3500.0,
    "satellite_daily_om_inr": 45000.0,
    "satellite_delivered_inr_per_mwh": 1200.0,
    "grid_daily_om_inr": 65000.0,
    "satellite_capex_cr_inr": 4500.0,
    "grid_capex_cr_inr": 2800.0,
}

SUBS = {
    "S1": (212, 181),
    "S2": (372, 116),
    "S3": (652, 116),
    "S4": (812, 181),
    "S5": (882, 351),
    "S6": (802, 521),
    "S7": (642, 586),
    "S8": (382, 586),
    "S9": (222, 521),
    "S10": (142, 351),
    "S11": (512, 341),
}

SUBSTATION_TRANSFORMER_CAPACITIES = {
    "S1": 280.0,
    "S2": 290.0,
    "S3": 300.0,
    "S4": 285.0,
    "S5": 310.0,
    "S6": 300.0,
    "S7": 280.0,
    "S8": 270.0,
    "S9": 270.0,
    "S10": 260.0,
    "S11": 350.0,
}

BANGALORE_SUBS = {
    "S1": {"lat": 13.0305, "lon": 77.5212, "name": "Peenya Hub", "sector": "North-West Industrial Corridor"},
    "S2": {"lat": 13.1000, "lon": 77.5850, "name": "Yelahanka Hub", "sector": "North Aviation Corridor"},
    "S3": {"lat": 13.0418, "lon": 77.6180, "name": "Hebbal / Manyata", "sector": "North Express Tech Corridor"},
    "S4": {"lat": 13.0080, "lon": 77.6950, "name": "KR Puram Hub", "sector": "North-East Transit Corridor"},
    "S5": {"lat": 12.9719, "lon": 77.7499, "name": "Whitefield Valley", "sector": "Eastern Software Valley"},
    "S6": {"lat": 12.9260, "lon": 77.6762, "name": "Bellandur Hub", "sector": "South-East Tech Corridor"},
    "S7": {"lat": 12.8452, "lon": 77.6602, "name": "Electronic City", "sector": "Southern Smart Grid"},
    "S8": {"lat": 12.8680, "lon": 77.5850, "name": "Bannerghatta Hub", "sector": "South Healthcare Corridor"},
    "S9": {"lat": 12.8900, "lon": 77.5350, "name": "Kanakapura Hub", "sector": "South-West Metro Corridor"},
    "S10": {"lat": 12.9450, "lon": 77.4920, "name": "Mysore Road Hub", "sector": "West Transit Hub"},
    "S11": {"lat": 12.9760, "lon": 77.5720, "name": "Central Majestic", "sector": "Central Metropolitan Core"},
}

LINES = [
    ("S11", "S1", 95.0),
    ("S11", "S2", 100.0),
    ("S11", "S3", 105.0),
    ("S11", "S4", 100.0),
    ("S11", "S5", 105.0),
    ("S11", "S6", 100.0),
    ("S11", "S7", 95.0),
    ("S11", "S8", 90.0),
    ("S11", "S9", 90.0),
    ("S11", "S10", 95.0),
    ("S1", "S2", 85.0),
    ("S2", "S3", 85.0),
    ("S3", "S4", 85.0),
    ("S4", "S5", 90.0),
    ("S5", "S6", 90.0),
    ("S6", "S7", 85.0),
    ("S7", "S8", 80.0),
    ("S8", "S9", 80.0),
    ("S9", "S10", 85.0),
    ("S10", "S1", 85.0),
    ("S1", "S3", 75.0),
    ("S3", "S5", 75.0),
    ("S4", "S6", 75.0),
    ("S6", "S8", 75.0),
    ("S8", "S10", 75.0),
    ("S10", "S2", 75.0),
]

LINE_NAMES = [f"{a}-{b}" for a, b, _ in LINES]

GENERATORS = [
    {
        "id": "G1",
        "name": "Bidadi / Mysore Road Gas Turbine",
        "buses": ["S10"],
        "base": 170.0,
        "min_cap": 40.0,
        "max_cap": 200.0,
        "ramp_limit_mw": 15.0,
        "cost_inr_per_mwh": 3850.0,
        "pos": (80, 260),
    },
    {
        "id": "G2",
        "name": "Peenya Regional Thermal Plant",
        "buses": ["S1"],
        "base": 180.0,
        "min_cap": 50.0,
        "max_cap": 210.0,
        "ramp_limit_mw": 12.0,
        "cost_inr_per_mwh": 3250.0,
        "pos": (270, 70),
    },
    {
        "id": "G3",
        "name": "Yelahanka Combined Cycle Core",
        "buses": ["S2"],
        "base": 175.0,
        "min_cap": 45.0,
        "max_cap": 205.0,
        "ramp_limit_mw": 15.0,
        "cost_inr_per_mwh": 4100.0,
        "pos": (740, 70),
    },
    {
        "id": "G4",
        "name": "Whitefield Tech Power Unit",
        "buses": ["S5"],
        "base": 165.0,
        "min_cap": 40.0,
        "max_cap": 195.0,
        "ramp_limit_mw": 15.0,
        "cost_inr_per_mwh": 4400.0,
        "pos": (960, 260),
    },
    {
        "id": "G5",
        "name": "Electronic City Generation Hub",
        "buses": ["S7"],
        "base": 175.0,
        "min_cap": 45.0,
        "max_cap": 205.0,
        "ramp_limit_mw": 14.0,
        "cost_inr_per_mwh": 3600.0,
        "pos": (740, 640),
    },
    {
        "id": "G6",
        "name": "Harohalli / Bannerghatta Co-Gen",
        "buses": ["S8"],
        "base": 165.0,
        "min_cap": 40.0,
        "max_cap": 195.0,
        "ramp_limit_mw": 14.0,
        "cost_inr_per_mwh": 3950.0,
        "pos": (160, 600),
    },
]

CRITICAL_FACILITIES_RAW = [
    ("CRIT-01", "Manipal Hospital Emergency & Trauma Core", 310, 240, 17.5, ["S1", "S11", "S2"]),
    ("CRIT-02", "Victoria Hospital Central Trauma Core", 253, 279, 18.0, ["S1", "S10", "S11"]),
    ("CRIT-03", "Mysore Road Transit & Traction Terminal", 141, 414, 16.5, ["S10", "S9", "S1"]),
    ("CRIT-04", "Aster CMI Hospital Emergency Wing", 693, 122, 17.0, ["S3", "S2", "S4"]),
    ("CRIT-05", "Bowring and Lady Curzon Central Hospital", 430, 280, 16.5, ["S11", "S2", "S3"]),
    ("CRIT-06", "Sakra World Hospital Critical Care Center", 620, 329, 17.0, ["S11", "S4", "S6"]),
    ("CRIT-07", "Narayana Multispecialty Whitefield Core", 887, 312, 17.5, ["S5", "S4", "S6"]),
    ("CRIT-08", "Bellandur Outer Ring Road Metro Hub", 810, 440, 16.0, ["S6", "S5", "S7"]),
    ("CRIT-09", "Mazumdar Shaw Cancer Institute Hub", 620, 520, 17.0, ["S7", "S6", "S8"]),
    ("CRIT-10", "NIMHANS Neuro-Trauma Super-Specialty", 380, 520, 18.0, ["S8", "S9", "S11"]),
]

STANDARD_CONSUMER_COORDS = [
    (634, 237), (440, 239), (800, 415), (274, 503), (662, 169),
    (860, 229), (338, 345), (866, 427), (542, 571), (354, 593),
    (422, 607), (810, 89), (68, 451), (574, 457), (276, 597),
    (732, 305), (874, 307), (90, 379), (828, 483), (52, 141),
    (638, 147), (146, 197), (920, 275), (952, 501), (866, 527),
    (848, 579), (124, 595), (302, 91), (554, 115), (596, 135),
    (224, 393), (710, 393), (534, 541), (208, 139), (342, 161),
    (672, 597), (838, 623), (196, 625), (996, 267), (394, 313),
    (252, 371), (612, 449), (808, 209), (146, 241), (312, 287),
    (318, 543), (168, 167), (36, 343), (30, 473), (652, 557),
    (664, 625), (520, 89), (574, 207), (60, 257), (646, 317),
    (180, 495), (156, 557), (812, 563), (448, 77), (780, 125),
    (912, 191), (160, 365), (414, 411), (986, 437), (608, 83),
    (986, 137), (574, 265), (250, 133), (378, 215), (234, 275),
]

_STD_NAMES = [
    "Prestige Falcon City Phase 1", "Brigade Gateway Premium Enclave", "Sobha Dream Acres Core",
    "Godrej Woodsman Tech Enclave", "Puravankara Windermere Society", "Salarpuria Sattva Greenage",
    "Mantri Espana Luxury Enclave", "Assetz Marq Tech Park Residences", "Rohan Jharoka Aerospace Colony",
    "Bren Starlight Smart Enclave", "DSR Waterscape Enclave", "Adarsh Palm Retreat South",
    "Total Environment Windmills", "Mahaveer Ranches Green Enclave", "Concorde Cuppertino Phase 2",
    "Shubhashree Residential Colony", "Divyasree Republic of Whitefield", "Shriram Greenfield Tech Corridor",
    "Nagarjuna Green Ridge Enclave", "HM Symphony Central Apartments", "Goyal Orchid Whitefield Enclave",
    "Chartered Beverly Hills Society", "Vaswani Brentwood Tech Enclave", "Ajmera Infinity Electronic City",
    "SJR Parkway Homes Phase 1", "Radiance Blossom Tech Park Wing", "Arvind Bel-Air New Town",
    "Sumadhura Silver Ripples East", "Provident Sunworth Smart Township", "Tata Promont Luxury Core",
    "Brigade Metropolis Whitefield", "Prestige Shantiniketan Residences", "Sobha City North Campus",
    "Salarpuria Magnificia Towers", "Godrej Air Energy Smart Sector", "Purva Highlands South Enclave",
    "Mantri Alpyne Housing Society", "Assetz 63 Degree East Phase 2", "Rohan Ikebana Green Colony",
    "Bren Edge Waters High Tech Hub", "DSR Lotus Towers West", "Adarsh Premia Residences",
    "Total Environment Pursuit of Rad", "Mahaveer Cedar Silicon Haven", "Concorde Amber Tech Sector",
    "Divyasree Elan Smart Homes", "Shriram Chirping Woods South", "Nagarjuna Pearl Apartments",
    "HM Grandeur Metropolitan Colony", "Goyal Orchid Woods Manyata Link", "Chartered Veda Urban Colony",
    "Vaswani Astoria Green Corridor", "Ajmera Nucleus Electronic Core", "SJR Palazza Cyber City Wing",
    "Radiance Platinum Tech Sector", "Arvind Oasis Nagasandra Hub", "Sumadhura Eden Garden East",
    "Provident Park Square Judicial", "Tata Aquila Metro Residences", "Brigade Cornerstone Tech Sector",
    "Prestige Lakeside Habitat East", "Sobha Silicon Oasis Electronics", "Salarpuria Cadenza Kudlu Gate",
    "Godrej Eternity South Corridor", "Purva Westend Bannerghatta", "Mantri Serenity Smart City",
    "Assetz Sun and Sanctum Tech", "Rohan Avriti Whitefield Central", "Bren Imperia Haralur Road",
    "DSR Green Fields Whitefield",
]

CONSUMERS = []
for cid, name, x, y, base, conns in CRITICAL_FACILITIES_RAW:
    CONSUMERS.append({
        "id": cid,
        "name": name,
        "x": x,
        "y": y,
        "base": base,
        "critical": True,
        "connections": conns,
        "primary_bus": conns[0],
        "backup_bus": conns[1],
        "feeder_capacity": 25.0,
    })

for i, ((cx, cy), cname) in enumerate(zip(STANDARD_CONSUMER_COORDS, _STD_NAMES)):
    cid = f"C{i+1:02d}"
    sorted_subs = sorted(SUBS.keys(), key=lambda s: math.hypot(cx - SUBS[s][0], cy - SUBS[s][1]))
    conns = sorted_subs[:3]
    CONSUMERS.append({
        "id": cid,
        "name": cname,
        "x": cx,
        "y": cy,
        "base": round(8.0 + (i % 5) * 1.5, 1),
        "critical": False,
        "connections": conns,
        "primary_bus": conns[0],
        "backup_bus": conns[1],
        "feeder_capacity": 25.0,
    })

def get_location_pos(loc_id: str) -> Tuple[int, int]:
    if loc_id in SUBS:
        return SUBS[loc_id]
    for g in GENERATORS:
        if g["id"] == loc_id:
            return g["pos"]
    return (512, 341)

def get_location_name(loc_id: str) -> str:
    if loc_id in SUBS:
        return f"Substation {loc_id} ({BANGALORE_SUBS[loc_id]['name']})"
    for g in GENERATORS:
        if g["id"] == loc_id:
            return f"Generator {loc_id} ({g['name']})"
    return loc_id

SATS_CONFIG = [
    ("SAT-01", "Helios-01 Apex", 22.0, 0.0, "#38bdf8"),
    ("SAT-02", "Astra-02 Aurora", 34.0, 144.0, "#06b6d4"),
    ("SAT-03", "Sol-03 Heliosphere", 48.0, 288.0, "#10b981"),
    ("SAT-04", "Vanguard-04 Zenith", 62.0, 432.0, "#f59e0b"),
    ("SAT-05", "Nova-05 Polar Dawn", 78.0, 576.0, "#ec4899"),
    ("SAT-06", "Hyperion-06 Meridian", 88.0, 720.0, "#8b5cf6"),
    ("SAT-07", "Titan-07 Retrograde", 102.0, 864.0, "#6366f1"),
    ("SAT-08", "Cronus-08 Orbital", 118.0, 1008.0, "#14b8a6"),
    ("SAT-09", "Phaethon-09 Aegis", 134.0, 1152.0, "#eab308"),
    ("SAT-10", "Selene-10 Eclipse", 152.0, 1296.0, "#f43f5e"),
]

SATELLITES = []
for sat_id, name, inc, t_pass, color in SATS_CONFIG:
    inc_rad = math.radians(inc)
    phi_t_rad = math.radians(BANGALORE_CENTER["lat"])
    sin_u_star = max(-1.0, min(1.0, math.sin(phi_t_rad) / math.sin(inc_rad)))
    u_star_rad = math.asin(sin_u_star)
    dl_deg = math.degrees(math.atan2(math.sin(u_star_rad) * math.cos(inc_rad), math.cos(u_star_rad)))
    raan = (BANGALORE_CENTER["lon"] - dl_deg + EARTH_ROTATION_DEG_PER_MIN * t_pass) % 360.0

    SATELLITES.append({
        "id": sat_id,
        "name": name,
        "bus": None,
        "limit": 25.0,
        "max_energy_mwh": 50.0,
        "solar_charging_rate_mw": 12.0,
        "solar_charging_efficiency": 0.90,
        "transmission_efficiency": 0.82,
        "color": color,
        "inclination": inc,
        "raan": raan,
        "altitude_km": 35786.0,
        "period_min": 1440.0,
        "u_pass_rad": u_star_rad,
        "t_pass_min": t_pass,
    })

TRANSMISSION_LINE_OPTIONS = [f"{a}-{b}" for a, b, _ in LINES]
SUBSTATION_OUTAGE_OPTIONS = [f"Substation {s} · {BANGALORE_SUBS[s]['name']} ({BANGALORE_SUBS[s]['sector']})" for s in SUBS]
GENERATOR_OUTAGE_OPTIONS = [f"{g['id']} · {g['name']} (Connected: {', '.join(g['buses'])})" for g in GENERATORS]

class SpaceGrid:

    def __init__(self):
        self.minute: int = 0
        self.solver = EdmondsKarp()

        self.total_delivered_mwh = 0.0
        self.total_sat_received_mwh = 0.0
        self.total_operating_cost_inr = 0.0

        self.generator_state: Dict[str, float] = {}
        for g in GENERATORS:
            self.generator_state[g["id"]] = g["base"]

        self.satellite_state: Dict[str, Dict[str, Any]] = {}
        for s in SATELLITES:
            self.satellite_state[s["id"]] = {
                "energy_mwh": 35.0,
                "status": "READY",
                "last_beam_mw": 0.0,
                "last_charge_mwh": 0.0,
                "target_bus": None,
                "cumulative_received_mwh": 0.0,
            }

        self.delivery_records: List[Dict[str, Any]] = []
        self.in_transit_deliveries: List[Dict[str, Any]] = self.delivery_records
        self.delivery_history: List[Dict[str, Any]] = []

        self.last_accounted_minute: int = -1
        self.last_dispatch_sig: Any = None

    @property
    def formatted_time(self) -> str:
        total_hours = self.minute // 60
        day = (total_hours // 24) + 1
        hour = total_hours % 24
        return f"Day {day:02d} · {hour:02d}:00"

    def reset_state(self):
        self.minute = 0
        self.total_delivered_mwh = 0.0
        self.total_sat_received_mwh = 0.0
        self.total_operating_cost_inr = 0.0
        self.delivery_records = []
        self.in_transit_deliveries = self.delivery_records
        self.delivery_history = []
        self.last_accounted_minute = -1
        self.last_dispatch_sig = None
        for g in GENERATORS:
            self.generator_state[g["id"]] = g["base"]
        for s in SATELLITES:
            self.satellite_state[s["id"]] = {
                "energy_mwh": 35.0,
                "status": "READY",
                "last_beam_mw": 0.0,
                "last_charge_mwh": 0.0,
                "target_bus": None,
                "cumulative_received_mwh": 0.0,
            }

    def start_new_run(self):
        self.reset_state()

    def advance(self, minutes: int = 5):
        dt_hr = float(minutes) / 60.0
        self.minute += minutes

        for g in GENERATORS:
            gid = g["id"]
            curr = self.generator_state.get(gid, g["base"])
            drift = random.uniform(-3.0, 3.0)
            ramp = g["ramp_limit_mw"]
            delta = max(-ramp, min(ramp, drift))
            new_out = max(g["min_cap"], min(g["max_cap"], curr + delta))
            self.generator_state[gid] = round(new_out, 2)

        for s in SATELLITES:
            sid = s["id"]
            st = self.satellite_state[sid]

            is_transmitting = any(
                p["sat_id"] == sid and p["status"] == "IN TRANSIT"
                for p in self.delivery_records
            )

            if is_transmitting:
                st["status"] = "IN TRANSIT"
                st["last_charge_mwh"] = 0.0
            else:
                charge_power_mw = s["solar_charging_rate_mw"] * s["solar_charging_efficiency"]
                energy_gain = charge_power_mw * dt_hr
                new_energy = min(s["max_energy_mwh"], st["energy_mwh"] + energy_gain)
                st["last_charge_mwh"] = round(new_energy - st["energy_mwh"], 3)
                st["energy_mwh"] = round(new_energy, 3)

                if st["energy_mwh"] < 0.5:
                    st["status"] = "DEPLETED"
                elif st["status"] in ("IN TRANSIT", "CHARGING", "FAILED / REJECTED"):
                    st["status"] = "READY"

                if st.get("interrupted_minute") is not None and self.minute > st.get("interrupted_minute", -1):
                    st["interrupted_minute"] = None

    def advance_hours(
        self,
        hours: int,
        gen_scale: float = 1.0,
        demand_scale: float = 1.0,
        line_scale: float = 1.0,
        severed_lines: list = None,
        offline_generators: list = None,
        offline_substations: list = None,
        consumer_overrides: dict = None,
        sat_max_transfer: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        n_steps = (hours * 60) // 5
        res = None
        for _ in range(n_steps):
            self.advance(minutes=5)
            res = self.simulate(
                gen_scale=gen_scale,
                demand_scale=demand_scale,
                line_scale=line_scale,
                severed_lines=severed_lines,
                offline_generators=offline_generators,
                offline_substations=offline_substations,
                consumer_overrides=consumer_overrides,
                sat_max_transfer=sat_max_transfer,
                **kwargs,
            )
        return res

    def calculate_satellite_telemetry(self, sat: Dict[str, Any], minute: int = None) -> Dict[str, Any]:
        if minute is None:
            minute = self.minute

        t_min = float(minute)
        period = sat["period_min"]
        n_speed = 360.0 / period

        inc_rad = math.radians(sat["inclination"])
        raan = sat["raan"]
        u_pass = sat["u_pass_rad"]
        t_pass = sat["t_pass_min"]

        u_deg = (math.degrees(u_pass) + n_speed * (t_min - t_pass)) % 360.0
        u_rad = math.radians(u_deg)

        sin_phi = math.sin(inc_rad) * math.sin(u_rad)
        sin_phi = max(-1.0, min(1.0, sin_phi))
        lat_deg = math.degrees(math.asin(sin_phi))

        d_lambda_deg = math.degrees(math.atan2(math.sin(u_rad) * math.cos(inc_rad), math.cos(u_rad)))
        earth_rot = (EARTH_ROTATION_DEG_PER_MIN * t_min) % 360.0
        lon_deg = (raan + d_lambda_deg - earth_rot + 180.0) % 360.0 - 180.0

        phi1, lam1 = math.radians(BANGALORE_CENTER["lat"]), math.radians(BANGALORE_CENTER["lon"])
        phi2, lam2 = math.radians(lat_deg), math.radians(lon_deg)
        dphi = phi2 - phi1
        dlam = lam2 - lam1

        a = math.sin(dphi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0)**2
        c_angle = 2.0 * math.atan2(math.sqrt(max(0.0, a)), math.sqrt(max(0.0, 1.0 - a)))
        ground_dist_km = EARTH_RADIUS_KM * c_angle

        r_sat = EARTH_RADIUS_KM + sat["altitude_km"]
        slant_range_km = math.sqrt(
            EARTH_RADIUS_KM**2 + r_sat**2 - 2.0 * EARTH_RADIUS_KM * r_sat * math.cos(c_angle)
        )

        los_fraction = PLANNING_ASSUMPTIONS.get("satellite_los_orbit_fraction", 0.55)
        phase_diff_deg = abs(((u_deg - math.degrees(u_pass) + 180.0) % 360.0) - 180.0)
        can_transmit = phase_diff_deg <= (180.0 * los_fraction)

        if can_transmit:
            elev_scale = 1.0 - (phase_diff_deg / max(1.0, 180.0 * los_fraction))
            elevation_deg = round(15.0 + 70.0 * elev_scale, 1)
        else:
            elevation_deg = round(-5.0 - (phase_diff_deg - 180.0 * los_fraction) * 0.25, 1)

        sid = sat["id"]
        sat_st = self.satellite_state.get(sid, {"energy_mwh": 35.0, "status": "READY"})
        energy_mwh = sat_st["energy_mwh"]
        pct_charge = (energy_mwh / sat["max_energy_mwh"]) * 100.0

        return {
            "sat_id": sat["id"],
            "name": sat["name"],
            "bus": sat_st.get("target_bus", None),
            "limit": sat["limit"],
            "color": sat["color"],
            "lat": lat_deg,
            "lon": lon_deg,
            "ground_dist_km": ground_dist_km,
            "slant_range_km": slant_range_km,
            "elevation_deg": elevation_deg,
            "can_transmit": can_transmit,
            "inclination_deg": sat["inclination"],
            "period_min": period,
            "raan_deg": raan,
            "energy_mwh": energy_mwh,
            "max_energy_mwh": sat["max_energy_mwh"],
            "pct_charge": pct_charge,
            "solar_charging_rate_mw": sat["solar_charging_rate_mw"],
            "transmission_efficiency": sat["transmission_efficiency"],
            "operating_state": sat_st.get("status", "READY"),
        }

    def simulate(
        self,
        gen_scale: float = 1.0,
        demand_scale: float = 1.0,
        line_scale: float = 1.0,
        consumer_overrides: Dict[str, float] = None,
        generator_overrides: Dict[str, float] = None,
        severed_lines: list = None,
        offline_generators: list = None,
        offline_substations: list = None,
        sat_max_transfer: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        dt_hr = PLANNING_ASSUMPTIONS["delta_t_hours"]
        consumer_overrides = consumer_overrides or {}
        generator_overrides = generator_overrides or {}
        severed_lines = list(severed_lines or [])
        offline_generators = set(offline_generators or [])
        offline_substations = set(offline_substations or [])

        cleaned_offline_subs = set()
        for item in offline_substations:
            item_s = str(item)
            for s_id in SUBS:
                if f"Substation {s_id}" in item_s or item_s == s_id:
                    cleaned_offline_subs.add(s_id)

        cleaned_offline_gens = set()
        for item in offline_generators:
            item_s = str(item)
            for g in GENERATORS:
                if g["id"] in item_s:
                    cleaned_offline_gens.add(g["id"])

        all_severed_lines = set(severed_lines)
        for s_id in cleaned_offline_subs:
            for l_name in LINE_NAMES:
                a, b = l_name.split("-")
                if a == s_id or b == s_id:
                    all_severed_lines.add(l_name)

        active_demands = {}
        for c in CONSUMERS:
            cid = c["id"]
            if cid in consumer_overrides:
                active_demands[cid] = round(max(0.0, consumer_overrides[cid]), 2)
            else:
                active_demands[cid] = round(max(0.0, c["base"] * demand_scale), 2)

        active_gen_capacities = {}
        for g in GENERATORS:
            gid = g["id"]
            if gid in cleaned_offline_gens or all(b in cleaned_offline_subs for b in g["buses"]):
                active_gen_capacities[gid] = 0.0
            elif gid in generator_overrides:
                active_gen_capacities[gid] = max(0.0, min(g["max_cap"], generator_overrides[gid]))
            else:
                gen_op = self.generator_state.get(gid, g["base"])
                val = gen_op * gen_scale
                active_gen_capacities[gid] = max(
                    0.0,
                    min(g["max_cap"], val)
                )

        total_demand = sum(active_demands.values())
        has_faults = bool(all_severed_lines or cleaned_offline_subs or cleaned_offline_gens)

        satellite_injections = {}
        for pkg in self.delivery_records:
            target = pkg["target_sub"]
            sid = pkg["sat_id"]
            st = self.satellite_state.get(sid, {})

            if pkg["status"] == "IN TRANSIT":
                if target in cleaned_offline_subs:
                    pkg["status"] = "FAILED / REJECTED"
                    pkg["failure_minute"] = self.minute
                    st["status"] = "FAILED / REJECTED"
                    st["target_bus"] = None
                    st["last_beam_mw"] = 0.0
                    st["interrupted_minute"] = self.minute
                elif self.minute >= pkg["delivery_minute"]:
                    pkg["status"] = "DELIVERED"
                    pkg["arrival_minute"] = pkg["delivery_minute"]
                    st["status"] = "DELIVERED"
                    st["target_bus"] = target
                    st["last_beam_mw"] = 0.0
                    satellite_injections[target] = satellite_injections.get(target, 0.0) + pkg["delivered_mw"]
            elif pkg["status"] == "DELIVERED":
                if target in cleaned_offline_subs:
                    pkg["status"] = "FAILED / REJECTED"
                    pkg["failure_minute"] = self.minute
                    st["status"] = "FAILED / REJECTED"
                elif (self.minute - pkg["delivery_minute"] < 60):
                    satellite_injections[target] = satellite_injections.get(target, 0.0) + pkg["delivered_mw"]

        res_pass1 = self._solve_flow(
            gen_capacities=active_gen_capacities,
            consumer_demands=active_demands,
            satellite_injections=satellite_injections,
            all_severed_lines=all_severed_lines,
            offline_subs=cleaned_offline_subs,
            offline_gens=cleaned_offline_gens,
            line_scale=line_scale,
            enable_backup_feeders=False,
        )

        deficit = max(0.0, total_demand - res_pass1["flow"])

        needy_consumers = {
            c["id"] for c in CONSUMERS
            if (active_demands[c["id"]] - res_pass1["served"].get(c["id"], 0.0) > 0.01)
            or (c["primary_bus"] in cleaned_offline_subs)
        }

        if needy_consumers or has_faults:
            res_pass2 = self._solve_flow(
                gen_capacities=active_gen_capacities,
                consumer_demands=active_demands,
                satellite_injections=satellite_injections,
                all_severed_lines=all_severed_lines,
                offline_subs=cleaned_offline_subs,
                offline_gens=cleaned_offline_gens,
                line_scale=line_scale,
                enable_backup_feeders=needy_consumers,
            )
            final_res = res_pass2
        else:
            final_res = res_pass1

        reroute_set = needy_consumers if (needy_consumers or has_faults) else False
        for it in range(5):
            t_losses = {
                s: final_res["substation_throughput"].get(s, 0.0) * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0)
                for s in SUBS if s not in cleaned_offline_subs
            }
            l_losses = {
                l: flow * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0)
                for l, flow in final_res.get("line_flows_raw", final_res["line_flows"]).items()
            }
            loss_req = {}
            for s in SUBS:
                if s not in cleaned_offline_subs:
                    line_loss_s = sum(0.5 * l_losses.get(f"{a}-{b}", 0.0) for a, b, _ in LINES if a == s or b == s)
                    loss_req[s] = t_losses.get(s, 0.0) + line_loss_s

            res_iter = self._solve_flow(
                gen_capacities=active_gen_capacities,
                consumer_demands=active_demands,
                satellite_injections=satellite_injections,
                all_severed_lines=all_severed_lines,
                offline_subs=cleaned_offline_subs,
                offline_gens=cleaned_offline_gens,
                line_scale=line_scale,
                enable_backup_feeders=reroute_set,
                loss_demands=loss_req,
            )
            actual_t_loss = sum(res_iter["substation_throughput"].get(s, 0.0) * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0) for s in SUBS if s not in cleaned_offline_subs)
            actual_l_loss = sum(flow * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0) for flow in res_iter.get("line_flows_raw", res_iter["line_flows"]).values())
            delta = abs(res_iter["loss_flow"] - (actual_t_loss + actual_l_loss))
            final_res = res_iter
            if delta < 1e-6:
                break

        transformer_loss_mw = round(sum(
            final_res["substation_throughput"].get(s_id, 0.0) * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0)
            for s_id in SUBS if s_id not in cleaned_offline_subs
        ), 2)
        line_loss_mw = round(sum(
            flow * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0)
            for flow in final_res["line_flows"].values()
        ), 2)
        total_losses_mw = round(transformer_loss_mw + line_loss_mw, 2)

        total_sat_received_mw = round(sum(final_res["satellite_used"].values()), 2)

        served_map = {
            c["id"]: round(min(active_demands[c["id"]], max(0.0, final_res["served"].get(c["id"], 0.0))), 2)
            for c in CONSUMERS
        }
        total_consumer_delivered = round(sum(served_map.values()), 2)
        total_demand_rounded = round(total_demand, 2)
        unserved = max(0.0, round(total_demand_rounded - total_consumer_delivered, 2))

        gen_injected_map = {}
        for g in GENERATORS:
            gid = g["id"]
            f_used = final_res["generator_used"].get(gid, 0.0)
            avail_cap = active_gen_capacities.get(gid, 0.0)
            gen_injected_map[gid] = round(max(0.0, min(avail_cap, g["max_cap"], f_used)), 2)

        total_gen_injected_mw = round(sum(gen_injected_map.values()), 2)
        total_actual_injected_mw = round(total_gen_injected_mw + total_sat_received_mw, 2)

        transformer_loss_mwh = round(transformer_loss_mw * dt_hr, 4)
        line_loss_mwh = round(line_loss_mw * dt_hr, 4)
        total_loss_mwh = round(total_losses_mw * dt_hr, 4)

        crit_dem = sum(active_demands[c["id"]] for c in CONSUMERS if c["critical"])
        std_dem = sum(active_demands[c["id"]] for c in CONSUMERS if not c["critical"])
        crit_served_total = sum(served_map[c["id"]] for c in CONSUMERS if c["critical"])
        std_served_total = sum(served_map[c["id"]] for c in CONSUMERS if not c["critical"])
        crit_pct = (crit_served_total / crit_dem * 100.0) if crit_dem > 0 else 100.0
        std_pct = (std_served_total / std_dem * 100.0) if std_dem > 0 else 100.0

        total_interval_delivered_mwh = round(total_consumer_delivered * dt_hr, 4)
        total_actual_injected_mwh = round(total_actual_injected_mw * dt_hr, 4)
        total_gen_injected_mwh = round(total_gen_injected_mw * dt_hr, 4)
        total_sat_received_mwh = round(total_sat_received_mw * dt_hr, 4)

        total_sat_pending_arrived_mw = round(sum(satellite_injections.values()), 2)
        curtailed_power_mw = max(0.0, round(total_sat_pending_arrived_mw - total_sat_received_mw, 2))
        curtailed_energy_mwh = round(curtailed_power_mw * dt_hr, 4)

        total_gen_avail_mw = sum(active_gen_capacities.values())
        unused_gen_cap_mw = max(0.0, round(total_gen_avail_mw - total_gen_injected_mw, 2))
        unused_gen_cap_mwh = round(unused_gen_cap_mw * dt_hr, 4)

        raw_t_loss = sum(
            final_res["substation_throughput"].get(s_id, 0.0) * (PLANNING_ASSUMPTIONS["transformer_loss_pct"] / 100.0)
            for s_id in SUBS if s_id not in cleaned_offline_subs
        )
        raw_l_loss = sum(
            flow * (PLANNING_ASSUMPTIONS["transmission_line_loss_pct"] / 100.0)
            for flow in final_res.get("line_flows_raw", final_res["line_flows"]).values()
        )
        raw_deliv = sum(final_res["served"].values())
        raw_inj = sum(final_res["generator_used"].values()) + sum(final_res["satellite_used"].values())
        raw_curt = max(0.0, sum(satellite_injections.values()) - total_sat_received_mw)

        balance_discrepancy_mw = abs(round(raw_inj - (raw_deliv + raw_t_loss + raw_l_loss + raw_curt), 6))
        balance_discrepancy_mwh = abs(round(balance_discrepancy_mw * dt_hr, 6))

        dispatch_sig = (
            self.minute,
            tuple(sorted(cleaned_offline_subs)),
            tuple(sorted(cleaned_offline_gens)),
            tuple(sorted(all_severed_lines)),
            round(gen_scale, 2),
            round(demand_scale, 2),
        )
        should_dispatch = (self.last_dispatch_sig != dispatch_sig)

        if should_dispatch and unserved > 0.05:
            pending_arrivals_by_sub = {}
            for p in self.delivery_records:
                if p["status"] == "IN TRANSIT":
                    s_id = p["target_sub"]
                    pending_arrivals_by_sub[s_id] = pending_arrivals_by_sub.get(s_id, 0.0) + p["delivered_mw"]

            sim_sat_injections = dict(satellite_injections)

            for sat in SATELLITES:
                sid = sat["id"]
                has_active_tx = any(p["sat_id"] == sid and p["status"] == "IN TRANSIT" for p in self.delivery_records)
                if has_active_tx:
                    continue

                st = self.satellite_state[sid]
                if st.get("interrupted_minute") == self.minute:
                    continue

                telem = self.calculate_satellite_telemetry(sat)
                can_los = telem["can_transmit"]
                cur_energy = st["energy_mwh"]

                if not can_los or cur_energy < 0.5:
                    continue

                eff = sat["transmission_efficiency"]
                max_tx = min(sat["limit"], cur_energy / 1.0)
                if max_tx < 0.1:
                    continue
                expected_rx = round(max_tx * eff, 2)

                best_sub = None
                best_gain = 0.05
                base_flow = total_consumer_delivered

                for s_id in SUBS:
                    if s_id in cleaned_offline_subs:
                        continue
                    t_cap = SUBSTATION_TRANSFORMER_CAPACITIES.get(s_id, 280.0)
                    cur_tp = final_res["substation_throughput"].get(s_id, 0.0)
                    pending_at_s = pending_arrivals_by_sub.get(s_id, 0.0)
                    t_headroom = max(0.0, t_cap - cur_tp - pending_at_s)
                    if t_headroom < 0.1:
                        continue

                    test_inj = min(expected_rx, t_headroom)
                    trial_injections = dict(sim_sat_injections)
                    trial_injections[s_id] = trial_injections.get(s_id, 0.0) + test_inj

                    trial_res = self._solve_flow(
                        gen_capacities=active_gen_capacities,
                        consumer_demands=active_demands,
                        satellite_injections=trial_injections,
                        all_severed_lines=all_severed_lines,
                        offline_subs=cleaned_offline_subs,
                        offline_gens=cleaned_offline_gens,
                        line_scale=line_scale,
                        enable_backup_feeders=needy_consumers if needy_consumers else False,
                    )
                    gain = trial_res["flow"] - base_flow
                    if gain > best_gain:
                        best_gain = gain
                        best_sub = s_id

                if best_sub is not None:
                    actual_tx = min(sat["limit"], cur_energy / 1.0, (best_gain / eff) + 0.1)
                    actual_tx = min(actual_tx, max_tx)
                    if actual_tx > 0.1:
                        energy_consumed = actual_tx * 1.0
                        st["energy_mwh"] = max(0.0, round(cur_energy - energy_consumed, 3))
                        st["status"] = "IN TRANSIT"
                        st["last_beam_mw"] = actual_tx
                        st["target_bus"] = best_sub
                        delivered_mw = round(actual_tx * eff, 2)

                        delivery_pkg = {
                            "id": f"DELIV-{sid}-{best_sub}-T{self.minute}",
                            "sat_id": sid,
                            "sat_name": sat["name"],
                            "target_sub": best_sub,
                            "start_minute": self.minute,
                            "delivery_minute": self.minute + 60,
                            "tx_mw": round(actual_tx, 1),
                            "energy_mwh": round(energy_consumed, 3),
                            "delivered_mw": delivered_mw,
                            "status": "IN TRANSIT",
                        }
                        self.delivery_records.append(delivery_pkg)
                        pending_arrivals_by_sub[best_sub] = pending_arrivals_by_sub.get(best_sub, 0.0) + delivered_mw
                        sim_sat_injections[best_sub] = sim_sat_injections.get(best_sub, 0.0) + delivered_mw

            self.last_dispatch_sig = dispatch_sig

        satellite_telemetry_list = []
        for sat in SATELLITES:
            telem = self.calculate_satellite_telemetry(sat)
            sid = sat["id"]
            st = self.satellite_state[sid]
            cur_energy = st["energy_mwh"]
            can_los = telem["can_transmit"]

            delivered_pkg = next(
                (p for p in reversed(self.delivery_records)
                 if p["sat_id"] == sid and p["status"] == "DELIVERED"
                 and (self.minute - p["delivery_minute"] < 60)
                 and p["target_sub"] not in cleaned_offline_subs),
                None
            )

            active_pkg = next(
                (p for p in reversed(self.delivery_records)
                 if p["sat_id"] == sid and p["status"] == "IN TRANSIT"),
                None
            )

            failed_pkg = next(
                (p for p in reversed(self.delivery_records)
                 if p["sat_id"] == sid and p["status"] == "FAILED / REJECTED"
                 and (self.minute - p.get("failure_minute", 0) < 60)),
                None
            )

            if delivered_pkg:
                target = delivered_pkg["target_sub"]
                sub_used = final_res["satellite_used"].get(target, 0.0)
                sub_inj = satellite_injections.get(target, 0.0)
                accepted_rx_mw = round(delivered_pkg["delivered_mw"] * min(1.0, sub_used / sub_inj), 2) if (sub_inj > 0.0 and sub_used > 0.0) else 0.0

                authoritative_state = "DELIVERED"
                telem["transmitting"] = False
                telem["beam_mw"] = 0.0
                telem["received_mw"] = accepted_rx_mw
                telem["in_transit_mw"] = 0.0
                telem["in_transit_mwh"] = 0.0
                telem["target_bus"] = target
                st["target_bus"] = target
                st["status"] = "DELIVERED"
                telem["status"] = "DELIVERED"
                if accepted_rx_mw > 0.0:
                    telem["status_details"] = f"DELIVERED ➔ {target} ({accepted_rx_mw:.1f} MW accepted)"
                else:
                    telem["status_details"] = f"CURTAILED ➔ {target} (0.0 MW accepted)"
            elif active_pkg:
                authoritative_state = "IN TRANSIT"
                is_launch_instant = (active_pkg["start_minute"] == self.minute)
                telem["transmitting"] = is_launch_instant
                telem["beam_mw"] = active_pkg["tx_mw"] if is_launch_instant else 0.0
                telem["received_mw"] = 0.0
                telem["in_transit_mw"] = active_pkg["delivered_mw"]
                telem["in_transit_mwh"] = active_pkg["energy_mwh"]
                telem["target_bus"] = active_pkg["target_sub"]
                st["target_bus"] = active_pkg["target_sub"]
                st["status"] = "IN TRANSIT"
                telem["status"] = "IN TRANSIT"
                if is_launch_instant:
                    telem["status_details"] = f"TRANSMITTING ➔ {active_pkg['target_sub']} (Arriving T+{active_pkg['delivery_minute']}m)"
                else:
                    telem["status_details"] = f"IN TRANSIT ➔ {active_pkg['target_sub']} (Arriving T+{active_pkg['delivery_minute']}m)"
            elif failed_pkg:
                authoritative_state = "FAILED / REJECTED"
                telem["transmitting"] = False
                telem["beam_mw"] = 0.0
                telem["received_mw"] = 0.0
                telem["in_transit_mw"] = 0.0
                telem["in_transit_mwh"] = 0.0
                telem["target_bus"] = None
                st["target_bus"] = None
                st["status"] = "FAILED / REJECTED"
                telem["status"] = "FAILED / REJECTED"
                telem["status_details"] = "FAILED / REJECTED (Destination Offline)"
            elif cur_energy < 0.5:
                authoritative_state = "DEPLETED"
                telem["transmitting"] = False
                telem["beam_mw"] = 0.0
                telem["received_mw"] = 0.0
                telem["in_transit_mw"] = 0.0
                telem["in_transit_mwh"] = 0.0
                telem["target_bus"] = None
                st["target_bus"] = None
                st["status"] = "DEPLETED"
                telem["status"] = "DEPLETED"
                telem["status_details"] = "DEPLETED (<0.5 MWh)"
            elif can_los:
                authoritative_state = "READY"
                telem["transmitting"] = False
                telem["beam_mw"] = 0.0
                telem["received_mw"] = 0.0
                telem["in_transit_mw"] = 0.0
                telem["in_transit_mwh"] = 0.0
                telem["target_bus"] = None
                st["target_bus"] = None
                st["status"] = "READY"
                telem["status"] = "READY"
                telem["status_details"] = "READY"
            else:
                authoritative_state = "CHARGING"
                telem["transmitting"] = False
                telem["beam_mw"] = 0.0
                telem["received_mw"] = 0.0
                telem["in_transit_mw"] = 0.0
                telem["in_transit_mwh"] = 0.0
                telem["target_bus"] = None
                st["target_bus"] = None
                st["status"] = "CHARGING"
                telem["status"] = "CHARGING"
                telem["status_details"] = "CHARGING"

            telem["operating_state"] = authoritative_state
            telem["authoritative_state"] = authoritative_state
            telem["energy_mwh"] = cur_energy
            telem["pct_charge"] = (cur_energy / sat["max_energy_mwh"]) * 100.0
            satellite_telemetry_list.append(telem)

        total_sat_beam_mw = sum(s["beam_mw"] for s in satellite_telemetry_list)

        gen_opex_inr = 0.0
        gen_costs_breakdown = {}
        for g in GENERATORS:
            gid = g["id"]
            mw_inj = gen_injected_map.get(gid, 0.0)
            mwh_gen = mw_inj * dt_hr
            rate = g["cost_inr_per_mwh"]
            cost = mwh_gen * rate
            gen_opex_inr += cost
            gen_costs_breakdown[gid] = {
                "dispatched_mw": mw_inj,
                "energy_mwh": round(mwh_gen, 3),
                "rate_inr_per_mwh": rate,
                "cost_inr": round(cost, 2),
            }

        sat_daily_share_inr = PLANNING_ASSUMPTIONS["satellite_daily_om_inr"] * (dt_hr / 24.0)
        sat_energy_fee_inr = total_sat_received_mwh * PLANNING_ASSUMPTIONS["satellite_delivered_inr_per_mwh"]
        sat_opex_inr = sat_daily_share_inr + sat_energy_fee_inr

        grid_daily_share_inr = PLANNING_ASSUMPTIONS["grid_daily_om_inr"] * (dt_hr / 24.0)
        loss_cost_inr = total_loss_mwh * PLANNING_ASSUMPTIONS["loss_cost_inr_per_mwh"]
        grid_opex_inr = grid_daily_share_inr + loss_cost_inr

        total_opex_inr = gen_opex_inr + sat_opex_inr + grid_opex_inr

        avg_cost_per_mwh_inr = (
            (total_opex_inr / total_interval_delivered_mwh)
            if total_interval_delivered_mwh > 0.01
            else 0.0
        )

        gen_status = {}
        for g in GENERATORS:
            gid = g["id"]
            is_offline = (gid in cleaned_offline_gens) or all(b in cleaned_offline_subs for b in g["buses"]) or (active_gen_capacities.get(gid, 0.0) <= 0.0)
            mw_inj = gen_injected_map.get(gid, 0.0)
            if is_offline:
                gen_status[gid] = "OFFLINE"
            elif mw_inj > 0.01:
                gen_status[gid] = "DISPATCHED"
            else:
                gen_status[gid] = "IDLE"

        reconciliation = {
            "generator_supply_mw": round(total_gen_injected_mw, 2),
            "satellite_received_mw": round(total_sat_received_mw, 2),
            "actual_injected_mw": round(total_actual_injected_mw, 2),
            "total_available_supply_mw": round(total_actual_injected_mw, 2),
            "consumer_delivered_mw": round(total_consumer_delivered, 2),
            "transformer_loss_mw": round(transformer_loss_mw, 2),
            "line_loss_mw": round(line_loss_mw, 2),
            "total_losses_mw": round(total_losses_mw, 2),
            "curtailed_power_mw": round(curtailed_power_mw, 2),
            "unused_generation_capacity_mw": round(unused_gen_cap_mw, 2),
            "unserved_demand_mw": round(unserved, 2),
            "total_demand_mw": round(total_demand, 2),
            "balance_discrepancy_mw": round(balance_discrepancy_mw, 6),
            "generator_supply_mwh": round(total_gen_injected_mwh, 3),
            "satellite_received_mwh": round(total_sat_received_mwh, 3),
            "actual_injected_mwh": round(total_actual_injected_mwh, 3),
            "consumer_delivered_mwh": round(total_interval_delivered_mwh, 3),
            "transformer_loss_mwh": round(transformer_loss_mwh, 3),
            "line_loss_mwh": round(line_loss_mwh, 3),
            "total_losses_mwh": round(total_loss_mwh, 3),
            "curtailed_energy_mwh": round(curtailed_energy_mwh, 3),
            "unused_generation_capacity_mwh": round(unused_gen_cap_mwh, 3),
            "balance_discrepancy_mwh": round(balance_discrepancy_mwh, 4),
            "is_conserved": (balance_discrepancy_mw < 0.05 and balance_discrepancy_mwh < 0.05),
        }

        if self.minute != self.last_accounted_minute:
            self.total_delivered_mwh += total_interval_delivered_mwh
            self.total_sat_received_mwh += total_sat_received_mwh
            self.total_operating_cost_inr += total_opex_inr
            for s in satellite_telemetry_list:
                sid = s["sat_id"]
                rx_mw = s.get("received_mw", 0.0)
                if rx_mw > 0.0:
                    self.satellite_state[sid]["cumulative_received_mwh"] = round(
                        self.satellite_state[sid].get("cumulative_received_mwh", 0.0) + (rx_mw * dt_hr), 4
                    )
            self.last_accounted_minute = self.minute

        for s in satellite_telemetry_list:
            sid = s["sat_id"]
            s["cumulative_received_mwh"] = round(self.satellite_state[sid].get("cumulative_received_mwh", 0.0), 3)

        formatted_deliveries = []
        for p in self.delivery_records:
            d_copy = dict(p)
            is_active = (p["status"] == "DELIVERED" and (0 <= self.minute - p["delivery_minute"] < 60) and p["target_sub"] not in cleaned_offline_subs)
            is_completed = (p["status"] == "DELIVERED" and (self.minute - p["delivery_minute"] >= 60))
            active_mw = 0.0
            if is_active:
                target = p["target_sub"]
                sub_used = final_res["satellite_used"].get(target, 0.0)
                sub_inj = satellite_injections.get(target, 0.0)
                if sub_inj > 0.0 and sub_used > 0.0:
                    active_mw = round(p["delivered_mw"] * min(1.0, sub_used / sub_inj), 2)

            mins_deliv = min(60, max(0, self.minute - p["delivery_minute"])) if p["status"] == "DELIVERED" else 0
            energy_deliv_mwh = round(p["delivered_mw"] * (mins_deliv / 60.0), 3)

            d_copy["is_active"] = is_active
            d_copy["is_completed"] = is_completed
            d_copy["active_power_mw"] = active_mw
            d_copy["energy_delivered_mwh"] = energy_deliv_mwh
            d_copy["delivery_phase"] = (
                "IN TRANSIT" if p["status"] == "IN TRANSIT"
                else ("FAILED / REJECTED" if p["status"] == "FAILED / REJECTED"
                else ("DELIVERING (ACTIVE)" if is_active else "COMPLETED"))
            )
            formatted_deliveries.append(d_copy)

        satellite_active_beam_mw = round(sum(s["beam_mw"] for s in satellite_telemetry_list), 2)
        satellite_in_transit_mwh = round(sum(p["energy_mwh"] for p in self.delivery_records if p["status"] == "IN TRANSIT"), 3)
        satellite_received_mw = round(total_sat_received_mw, 2)
        satellite_battery_mwh = round(sum(st["energy_mwh"] for st in self.satellite_state.values()), 3)
        satellite_received_energy_mwh = round(self.total_sat_received_mwh, 3)

        return {
            "flow": total_consumer_delivered,
            "demand": total_demand,
            "unserved": unserved,
            "critical_served_pct": crit_pct,
            "standard_served_pct": std_pct,
            "served": served_map,
            "consumer_demands": active_demands,
            "generator_used": gen_injected_map,
            "generator_flow_to_consumers": final_res["generator_used"],
            "generator_capacities": active_gen_capacities,
            "generator_status": gen_status,
            "energy_conservation": reconciliation,
            "reconciliation": reconciliation,
            "line_flows": final_res["line_flows"],
            "line_loading": final_res["line_loading"],
            "line_capacities": final_res.get("line_capacities", {}),
            "line_scale": line_scale,
            "substation_throughput": final_res["substation_throughput"],
            "substation_loading": final_res["substation_loading"],
            "consumer_feed_sources": final_res.get("consumer_feed_sources", {}),
            "satellite_active_beam_mw": satellite_active_beam_mw,
            "satellite_in_transit_mwh": satellite_in_transit_mwh,
            "satellite_received_mw": satellite_received_mw,
            "satellite_battery_mwh": satellite_battery_mwh,
            "satellite_received_energy_mwh": satellite_received_energy_mwh,
            "satellite_available": satellite_received_mw,
            "satellite_received": satellite_received_mw,
            "satellite_used": final_res.get("satellite_used", {}),
            "satellites": satellite_telemetry_list,
            "in_transit_deliveries": [dict(p) for p in formatted_deliveries if p["status"] == "IN TRANSIT"],
            "delivery_records": formatted_deliveries,
            "delivery_history": [dict(p) for p in formatted_deliveries if p["status"] in ("DELIVERED", "FAILED / REJECTED")],
            "clock_str": self.formatted_time,
            "engine": self.solver.engine,
            "offline_substations": list(cleaned_offline_subs),
            "offline_generators": list(cleaned_offline_gens),
            "severed_lines": list(all_severed_lines),
            "economics": {
                "generator_opex_inr": round(gen_opex_inr, 2),
                "satellite_opex_inr": round(sat_opex_inr, 2),
                "grid_opex_inr": round(grid_opex_inr, 2),
                "total_opex_inr": round(total_opex_inr, 2),
                "avg_cost_per_mwh_inr": round(avg_cost_per_mwh_inr, 2),
                "total_delivered_mwh": round(total_interval_delivered_mwh, 3),
                "cumulative_delivered_mwh": round(self.total_delivered_mwh, 3),
                "cumulative_opex_inr": round(self.total_operating_cost_inr, 2),
                "transformer_loss_mwh": round(transformer_loss_mwh, 3),
                "line_loss_mwh": round(line_loss_mwh, 3),
                "loss_cost_inr": round(loss_cost_inr, 2),
                "gen_costs_breakdown": gen_costs_breakdown,
                "satellite_capex_cr": PLANNING_ASSUMPTIONS["satellite_capex_cr_inr"],
                "grid_capex_cr": PLANNING_ASSUMPTIONS["grid_capex_cr_inr"],
            },
        }

    def _solve_flow(
        self,
        gen_capacities: Dict[str, float],
        consumer_demands: Dict[str, float],
        satellite_injections: Dict[str, float],
        all_severed_lines: Set[str],
        offline_subs: Set[str],
        offline_gens: Set[str],
        enable_backup_feeders: Any = False,
        line_scale: float = 1.0,
        loss_demands: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        nodes = ["source", "sink"]

        gen_idx = {}
        for g in GENERATORS:
            gen_idx[g["id"]] = len(nodes)
            nodes.append(g["id"])

        sub_in_idx = {}
        sub_out_idx = {}
        for s in SUBS:
            sub_in_idx[s] = len(nodes)
            nodes.append(f"{s}_in")
            sub_out_idx[s] = len(nodes)
            nodes.append(f"{s}_out")

        corridor_x_idx = {}
        corridor_y_idx = {}
        for a, b, cap in LINES:
            l_name = f"{a}-{b}"
            corridor_x_idx[l_name] = len(nodes)
            nodes.append(f"{l_name}_x")
            corridor_y_idx[l_name] = len(nodes)
            nodes.append(f"{l_name}_y")

        consumer_in_idx = {}
        consumer_out_idx = {}
        for c in CONSUMERS:
            consumer_in_idx[c["id"]] = len(nodes)
            nodes.append(f"{c['id']}_in")
            consumer_out_idx[c["id"]] = len(nodes)
            nodes.append(f"{c['id']}_out")

        n = len(nodes)
        source = 0
        sink = 1

        base_edges = []
        base_tags = []

        def add_base(u, v, cap, tag):
            base_edges.append((u, v, float(cap)))
            base_tags.append(tag)

        for g in GENERATORS:
            gid = g["id"]
            cap = gen_capacities.get(gid, 0.0) if (gid not in offline_gens) else 0.0
            u_gen = gen_idx[gid]
            add_base(source, u_gen, cap, ("gen_source", gid))

            for b_name in g["buses"]:
                b_cap = cap if (b_name not in offline_subs) else 0.0
                add_base(u_gen, sub_in_idx[b_name], b_cap, ("gen_feed", f"{gid}->{b_name}"))

        for target_bus, beam_mw in satellite_injections.items():
            if target_bus not in offline_subs and beam_mw > 0.0:
                add_base(source, sub_in_idx[target_bus], beam_mw, ("sat_beam", target_bus))

        for s_id in SUBS:
            t_cap = SUBSTATION_TRANSFORMER_CAPACITIES.get(s_id, 280.0)
            eff_cap = 0.0 if (s_id in offline_subs) else t_cap
            add_base(sub_in_idx[s_id], sub_out_idx[s_id], eff_cap, ("sub_transformer", s_id))

        line_capacities = {}
        for a, b, cap in LINES:
            l_name = f"{a}-{b}"
            is_sev = (
                (l_name in all_severed_lines)
                or (f"{b}-{a}" in all_severed_lines)
                or (a in offline_subs)
                or (b in offline_subs)
            )
            eff_cap = 0.0 if is_sev else (float(cap) * line_scale)
            line_capacities[l_name] = eff_cap

            x_node = corridor_x_idx[l_name]
            y_node = corridor_y_idx[l_name]

            add_base(sub_out_idx[a], x_node, eff_cap, ("line_fwd", f"{a}->{b}"))
            add_base(sub_out_idx[b], x_node, eff_cap, ("line_rev", f"{b}->{a}"))
            add_base(x_node, y_node, eff_cap, ("line_corridor", l_name))
            add_base(y_node, sub_in_idx[b], eff_cap, ("line_exit_fwd", f"{l_name}->{b}"))
            add_base(y_node, sub_in_idx[a], eff_cap, ("line_exit_rev", f"{l_name}->{a}"))

        for c in CONSUMERS:
            cid = c["id"]
            u_in = consumer_in_idx[cid]
            u_out = consumer_out_idx[cid]
            feeder_cap = c["feeder_capacity"]
            conns = c.get("connections", [c["primary_bus"], c["backup_bus"]])

            add_base(u_in, u_out, feeder_cap, ("feeder_bottleneck", cid))

            p_loc = conns[0]
            p_eff = feeder_cap if (p_loc in SUBS and p_loc not in offline_subs) else 0.0
            if p_loc in SUBS:
                add_base(sub_out_idx[p_loc], u_in, p_eff, ("feed_prim", f"{p_loc}->{cid}"))

            is_reroute = False
            if isinstance(enable_backup_feeders, (set, list, tuple)):
                is_reroute = cid in enable_backup_feeders
            elif enable_backup_feeders is True:
                is_reroute = True

            if is_reroute:
                for b_loc in conns[1:]:
                    if b_loc in SUBS:
                        b_eff = feeder_cap if (b_loc not in offline_subs) else 0.0
                        add_base(sub_out_idx[b_loc], u_in, b_eff, ("feed_back", f"{b_loc}->{cid}"))

        edges_stage1 = list(base_edges)
        tags_stage1 = list(base_tags)

        crit_cids = {c["id"] for c in CONSUMERS if c["critical"]}
        for cid in crit_cids:
            d = consumer_demands.get(cid, 0.0)
            u_out = consumer_out_idx[cid]
            edges_stage1.append((u_out, sink, float(d)))
            tags_stage1.append(("demand", cid))

        flow_stage1, edge_flows_stage1 = self.solver.solve(n, edges_stage1, source, sink)

        edges_stage2 = []
        tags_stage2 = []
        for (u, v, orig_cap), tag, used_f in zip(base_edges, base_tags, edge_flows_stage1[:len(base_edges)]):
            res_cap = max(0.0, orig_cap - used_f)
            edges_stage2.append((u, v, float(res_cap)))
            tags_stage2.append(tag)

        std_cids = {c["id"] for c in CONSUMERS if not c["critical"]}
        for cid in std_cids:
            d = consumer_demands.get(cid, 0.0)
            u_out = consumer_out_idx[cid]
            edges_stage2.append((u_out, sink, float(d)))
            tags_stage2.append(("demand", cid))

        if loss_demands:
            for s_id, l_mw in loss_demands.items():
                if s_id in SUBS and s_id not in offline_subs and l_mw > 0.0:
                    edges_stage2.append((sub_out_idx[s_id], sink, float(l_mw)))
                    tags_stage2.append(("loss", s_id))

        flow_stage2, edge_flows_stage2 = self.solver.solve(n, edges_stage2, source, sink)

        total_flow = flow_stage1 + flow_stage2
        combined_base_flows = [
            f1 + f2 for f1, f2 in zip(edge_flows_stage1[:len(base_edges)], edge_flows_stage2[:len(base_edges)])
        ]

        served = {c["id"]: 0.0 for c in CONSUMERS}
        loss_served = {s: 0.0 for s in SUBS}

        for tag, f in zip(tags_stage1[len(base_edges):], edge_flows_stage1[len(base_edges):]):
            ttype, tid = tag
            if ttype == "demand":
                served[tid] = f

        for tag, f in zip(tags_stage2[len(base_edges):], edge_flows_stage2[len(base_edges):]):
            ttype, tid = tag
            if ttype == "demand":
                served[tid] = f
            elif ttype == "loss":
                loss_served[tid] = f

        gen_used = {g["id"]: 0.0 for g in GENERATORS}
        sat_used = {s: 0.0 for s in SUBS}
        dir_line_flows = {}
        consumer_feed_sources = {}
        substation_throughput = {s: 0.0 for s in SUBS}

        corridor_transfers = {}
        for tag, amount in zip(base_tags, combined_base_flows):
            ttype, tid = tag
            if ttype == "gen_source":
                gen_used[tid] = amount
            elif ttype == "sat_beam":
                sat_used[tid] = amount
            elif ttype == "sub_transformer":
                substation_throughput[tid] = amount
            elif ttype in ("line_fwd", "line_rev"):
                dir_line_flows[tid] = amount
            elif ttype == "line_corridor":
                corridor_transfers[tid] = amount
            elif ttype in ("feed_prim", "feed_back") and amount > 0.01:
                loc, cid = tid.split("->")
                ftype = "PRIMARY" if ttype == "feed_prim" else "BACKUP_REROUTE"
                if cid not in consumer_feed_sources:
                    consumer_feed_sources[cid] = {"bus": loc, "type": ftype, "mw": round(amount, 2), "feeds": [{"bus": loc, "type": ftype, "mw": round(amount, 2)}]}
                else:
                    existing = consumer_feed_sources[cid]
                    existing["feeds"].append({"bus": loc, "type": ftype, "mw": round(amount, 2)})
                    existing["mw"] = round(existing["mw"] + amount, 2)
                    existing["bus"] = " + ".join(f["bus"] for f in existing["feeds"])
                    has_prim = any(f["type"] == "PRIMARY" for f in existing["feeds"])
                    has_back = any(f["type"] == "BACKUP_REROUTE" for f in existing["feeds"])
                    existing["type"] = "COMPOSITE_REROUTE" if (has_prim and has_back) else ("BACKUP_REROUTE" if has_back else "PRIMARY")

        line_flows = {}
        line_flows_raw = {}
        line_loading = {}
        for a, b, cap in LINES:
            l_name = f"{a}-{b}"
            fwd = dir_line_flows.get(f"{a}->{b}", 0.0)
            rev = dir_line_flows.get(f"{b}->{a}", 0.0)
            transfer = corridor_transfers.get(l_name, fwd + rev)
            line_flows[l_name] = round(transfer, 2)
            line_flows_raw[l_name] = transfer
            cap_val = line_capacities.get(l_name, float(cap))
            line_loading[l_name] = (transfer / cap_val * 100.0) if cap_val > 0 else 0.0

        substation_loading = {}
        for s_id, tp in substation_throughput.items():
            t_cap = SUBSTATION_TRANSFORMER_CAPACITIES.get(s_id, 280.0)
            substation_loading[s_id] = (tp / t_cap * 100.0) if t_cap > 0 else 0.0

        return {
            "flow": sum(served.values()),
            "loss_flow": sum(loss_served.values()),
            "served": served,
            "loss_served": loss_served,
            "generator_used": gen_used,
            "satellite_used": sat_used,
            "line_flows": line_flows,
            "line_flows_raw": line_flows_raw,
            "line_loading": line_loading,
            "line_capacities": line_capacities,
            "substation_throughput": substation_throughput,
            "substation_loading": substation_loading,
            "consumer_feed_sources": consumer_feed_sources,
        }
