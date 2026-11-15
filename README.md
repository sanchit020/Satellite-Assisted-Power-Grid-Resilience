# Artificial Swarm Intelligence Microgrid Resilient Simulator

A high-performance, physically constrained resilient microgrid simulation platform modeling the metropolitan electrical grid of Bangalore (`12.97°N, 77.59°E`), integrated with an orbital constellation of wireless power-beaming satellites. Powered by a compiled C++ Edmonds–Karp maximum-flow engine with a pure-Python fallback and an interactive Streamlit SCADA dashboard.

---

## System Architecture & Highlights

### 1. Terrestrial Power Grid Topology
- **11 Regional Substations (`S1`–`S11`)**: Regional transmission hubs arranged across Bangalore's urban perimeter and core (Peenya, Yelahanka, Hebbal, KR Puram, Whitefield, Bellandur, Electronic City, Bannerghatta, Kanakapura, Mysore Road, and Central Majestic Interconnect), each with individual transformer throughput limits (260–350 MW).
- **6 Multi-Connected Generators (`G1`–`G6`)**: Dispatchable thermal, combined-cycle gas turbine (CCGT), and gas turbine generation facilities connected directly into substations with strict available capacity enforcement ($0 \le P_{\text{dispatched}} \le C_{\text{avail}} \le C_{\text{max}}$).
- **26 Bidirectional Transmission Corridors**: Physical high-voltage transmission lines operating under shared bidirectional capacity constraints ($|P_{u \to v} - P_{v \to u}| \le C_{uv}$).
- **80 Multi-Fed Consumers**:
  - **10 Critical Infrastructure Facilities**: Hospitals, Namma Metro traction substations, BWSSB water treatment/pumping stations, and railway signaling centers.
  - **70 Standard Enclaves**: Residential, commercial, and industrial clusters.
  - Every consumer is multi-fed across 2–3 substation/generator buses with automatic backup feeder rerouting during N-1 and N-2 contingency events.

### 2. Space-to-Ground Satellite Constellation
- **10-Satellite Constellation**: Satellites operating in 24-hour orbits with 50 MWh onboard energy storage and solar recharging (12 MW @ 90% efficiency).
- **Orbital Mechanics & Visibility**: Dynamic line-of-sight (LOS) calculation relative to Bangalore's geographic coordinates, elevation angle tracking, and ground distance telemetry.
- **Pulsed Power Transfer**: High-power laser/microwave power beaming (up to 25 MW @ 82% efficiency) dynamically pulsed to substations experiencing downstream capacity deficits.
- **1-Hour In-Transit Propagation Delay**: Energy dispatched at $T$ arrives at $T + 60\text{ min}$. In-flight energy is strictly isolated from grid supply until verified arrival at an operational hub.
- **Dynamic Network Gain Targeting**: Satellites evaluate network flow gains across candidate substations before beaming, preventing injection into congested or saturated transformers.

### 3. Mathematical Optimization & Physical Energy Conservation
- **Compiled C++ Edmonds–Karp Solver**: High-throughput max-flow implementation exposed via `ctypes` with an identical bitwise pure-Python reference solver.
- **Lexicographic Priority Optimization**: Multi-pass flow solver strictly maximizing critical facility service (100% priority) before allocating remaining capacity to standard loads.
- **First-Law Thermodynamic Conservation**:
  $$P_{\text{dispatched}} + P_{\text{satellite\_received}} = P_{\text{consumer\_delivered}} + P_{\text{transformer\_loss}} + P_{\text{line\_loss}} + P_{\text{curtailed}}$$
  Transformer losses ($1.75\%$) and transmission line resistance losses ($1.50\%$) are derived directly from actual network flows and converged via an iterative loss-compensation loop.

### 4. 3-Part Economic OPEX Model (INR - ₹)
Adheres to Indian power sector regulatory standards:
- **Category A (Generation OPEX)**: Dispatched fuel and operational expenditure across generators based on interval MWh produced.
- **Category B (Satellite OPEX)**: Constellation daily standing O&M share plus delivered transfer fee (₹1,200/MWh).
- **Category C (Grid OPEX & Technical Losses)**: Grid standing infrastructure O&M plus loss dissipation costs evaluated at ₹3,500/MWh.

---

## Interactive SCADA Dashboard

The dashboard provides real-time monitoring and contingency injection:
- **Vector SCADA Tactical Map**: Interactive network diagram with animated high-flow corridors, line loading percentage badges, red dashed severed corridor indicators, and radiating blackout alerts.
- **3D Bangalore Globe**: Geospatial view rendering Bangalore's coordinates, substation positions, continuous satellite orbital tracks, and ground footprint cones.
- **Chronological Simulation Controls**: Simulation clock stepping (+1 Hour, +4 Hours, +6 Hours) with continuous generator natural variation and orbital progression.
- **Contingency Testing**: Independent controls for generation scaling, load scaling, line capacity scaling, corridor cuts, and facility outages.
- **Telemetry & CSV Exports**: Instantaneous telemetry tables and full CSV export logs separating instantaneous power (MW) from historical cumulative energy (MWh).

---

## Project Structure

```text
├── app.py                     Streamlit web dashboard and scenario controls
├── assets/
│   └── network_map.png        Base SCADA network diagram
├── CMakeLists.txt             CMake build configuration for C++ library
├── build_cpp.bat              Windows build script for C++ Edmonds-Karp DLL (MSVC/GCC)
├── cpp/
│   ├── edmonds_karp.cpp       Compiled C++ Edmonds-Karp max-flow implementation
│   └── edmonds_karp.dll       Precompiled Windows x64 shared library
├── README.md                  Project documentation
├── requirements.txt           Python dependencies
├── run_windows.bat            One-click Windows environment setup and launcher
├── spacegrid/
│   ├── __init__.py
│   ├── edmonds_karp.py        ctypes bridge with pure-Python fallback solver
│   ├── model.py               Physical grid model, orbital mechanics, and flow routing
│   └── visuals.py             Vector SVG SCADA visualization and 3D Globe renderer
└── test_spacegrid.py          39 verification and adversarial regression tests
```

---

## Quick Start

### Windows (Automated Launcher)

Run the included batch script:
```cmd
run_windows.bat
```
The script creates `.venv`, installs dependencies, compiles `cpp/edmonds_karp.dll` (if a C++ compiler is available), and launches the Streamlit application at `http://localhost:8501`.

### Manual Setup (Cross-Platform)

1. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux / macOS:
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Compile C++ shared library (Optional, Python fallback included)**:
   - **Windows**:
     ```cmd
     build_cpp.bat
     ```
   - **Linux / macOS**:
     ```bash
     g++ -O2 -shared -fPIC -o cpp/libedmonds_karp.so cpp/edmonds_karp.cpp
     ```

4. **Launch the dashboard**:
   ```bash
   streamlit run app.py
   ```

---

## Verification & Test Suite

The simulator includes a test suite covering 39 regression and adversarial test cases:
- Generator headroom dispatch and strict nameplate capacity boundaries.
- Shortage detection, orbital visibility, and 1-hour in-transit propagation delays.
- Destination failure handling during transit and rejection of unroutable deliveries.
- First-law thermodynamic energy balance across base, scaled, severed, and outage topologies.
- Lexicographic priority verification ensuring critical facility delivery is never compromised.
- 500-instance randomized graph flow consistency between the C++ engine and Python reference solver.
- Complete 24-hour simulation stability, idempotent accounting, and multi-case sequential isolation.

To run the verification suite:
```bash
python test_spacegrid.py
```
