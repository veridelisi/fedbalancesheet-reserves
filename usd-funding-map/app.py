"""Qualitative, interactive map of U.S. dollar funding relationships."""
from html import escape
from math import hypot

import streamlit as st

st.set_page_config(page_title="USD Funding Map", page_icon="🗺️", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------------------- Top navigation ----------------------------
cols = st.columns(12)
with cols[0]:
    st.page_link("streamlit_app.py", label="🏠 Home")
with cols[1]:
    st.page_link("pages/01_Reserves.py", label="🌍 Reserves")
with cols[2]:
    st.page_link("pages/01_FDIC.py", label="🏦 FDIC")
with cols[3]:
    st.page_link("pages/01_Repo.py", label="🔄 Repo")
with cols[4]:
    st.page_link("pages/01_Repo2.py", label="♻️ Repo 2")
with cols[5]:
    st.page_link("pages/01_TGA.py", label="🏛️ TGA")
with cols[6]:
    st.page_link("pages/01_PublicBalance.py", label="📊 P.Balance")
with cols[7]:
    st.page_link("pages/01_Interest.py", label="📈 Rates")
with cols[8]:
    st.page_link("pages/01_Desk.py", label="🛰️ Desk")
with cols[9]:
    st.page_link("pages/01_Yield.py", label="🌍 Yield")
with cols[10]:
    st.page_link("pages/01_Eurodollar.py", label="💡 Eurodollar")
with cols[11]:
    st.page_link("pages/01_USD_Funding_Map.py", label="🗺️ Map")

st.markdown("""<style>
[data-testid="stSidebarNav"] {display:none;}
section[data-testid="stSidebar"][aria-expanded="true"] {display:none;}
</style>""", unsafe_allow_html=True)

# Positions are in SVG coordinates. Each node has a title and optional subtitle.
NODES = {
    "assets": (48, 135, 202, 62, "Securities & loans", "Fed assets"),
    "reserves": (48, 245, 202, 62, "Reserve balances", "Fed liabilities"),
    "rrp": (48, 355, 202, 62, "ON RRP facility", "Fed liabilities"),
    "foreign": (48, 465, 202, 62, "Foreign repo pool", "Fed liabilities"),
    "tga": (48, 575, 202, 62, "Treasury account", "TGA · Fed liabilities"),
    "banks": (405, 135, 160, 62, "U.S. banks", "Depository institutions"),
    "dealers": (650, 135, 160, 62, "Dealers", "Securities markets"),
    "mmf": (405, 275, 160, 62, "Money funds", "Cash investors"),
    "gse": (650, 275, 160, 62, "GSEs / FHLBs", "Housing finance"),
    "treasury": (650, 415, 160, 62, "U.S. Treasury", "Fiscal authority"),
    "corp": (405, 555, 160, 62, "Corporates", "Issuers"),
    "investors": (650, 555, 160, 62, "Other investors", "Onshore investors"),
    "official": (900, 135, 170, 62, "Foreign official", "Central banks / agencies"),
    "fbanks": (900, 305, 170, 62, "Foreign banks", "Offshore banking"),
    "finvestors": (900, 475, 170, 62, "Offshore investors", "Dollar cash holders"),
}

# Each route follows cash unless its description explicitly specifies securities,
# account placement or a two-way exchange. These are conceptual links.
TRANSACTIONS = {
    "Reserve account deposits": {
        "color": "#b83e44", "nodes": ("banks", "reserves"),
        "routes": [[(405,166),(350,166),(350,276),(250,276)]],
        "description": "Depository institutions hold reserve balances in accounts at the Federal Reserve."
    },
    "Overnight reverse repo": {
        "color": "#087f9c", "nodes": ("mmf", "rrp"),
        "routes": [[(405,306),(325,306),(325,386),(250,386)]],
        "description": "Eligible money funds and other counterparties place cash with the Fed through overnight reverse repo."
    },
    "Foreign repo pool": {
        "color": "#8051a2", "nodes": ("official", "foreign"),
        "routes": [[(900,166),(875,166),(875,675),(290,675),(290,496),(250,496)]],
        "description": "Foreign official and international accounts can invest cash in the Fed's overnight reverse repo pool."
    },
    "Treasury cash account": {
        "color": "#b46a18", "nodes": ("treasury", "tga"),
        "routes": [[(700,477),(700,520),(300,520),(300,606),(250,606)]],
        "description": "The Treasury maintains its operating cash account at the Fed. Receipts, payments and debt operations affect this balance."
    },
    "Fed securities purchases": {
        "color": "#a13e8d", "nodes": ("dealers", "assets"),
        "routes": [[(730,135),(730,105),(270,105),(270,166),(250,166)]],
        "description": "The arrow shows the securities leg from market counterparties to the Fed. The cash leg runs in the opposite direction."
    },
    "Central bank credit": {
        "color": "#3369a5", "nodes": ("assets", "banks"),
        "routes": [[(250,182),(280,182),(280,119),(390,119),(390,155),(405,155)]],
        "description": "The Fed can provide collateralized credit to eligible depository institutions through the discount window."
    },
    "Fed funds lending": {
        "color": "#398a45", "nodes": ("gse", "banks"),
        "routes": [[(650,300),(610,300),(610,180),(565,180)]],
        "description": "Eligible lenders, including Federal Home Loan Banks, lend overnight funds to banks in the federal funds market."
    },
    "U.S. dollar repo": {
        "color": "#17475d", "nodes": ("mmf", "dealers"),
        "routes": [[(565,320),(590,320),(590,217),(630,217),(630,186),(650,186)]],
        "description": "Cash investors provide secured funding to dealers through repo. The securities collateral travels in the opposite direction."
    },
    "Commercial paper": {
        "color": "#b77523", "nodes": ("mmf", "corp"),
        "routes": [[(485,337),(485,555)]],
        "description": "Money market funds may provide short-term funding to corporate issuers by purchasing commercial paper."
    },
    "Bank deposits": {
        "color": "#397db0", "nodes": ("investors", "banks"),
        "routes": [[(810,586),(825,586),(825,225),(385,225),(385,150),(405,150)]],
        "description": "Onshore investors can place dollar deposits with banks, including overnight and time deposits."
    },
    "Eurodollar lending": {
        "color": "#b84d75", "nodes": ("finvestors", "fbanks"),
        "routes": [[(985,475),(985,367)]],
        "description": "Dollar deposits and other unsecured dollar funding can be placed with banks outside the United States."
    },
    "Foreign exchange swaps": {
        "color": "#545fa6", "nodes": ("fbanks", "banks"), "both": True,
        "routes": [[(900,336),(855,336),(855,240),(580,240),(580,190),(565,190)]],
        "description": "An FX swap exchanges currencies now and reverses the exchange at an agreed future date. The arrows indicate a two-way exchange."
    },
    "Treasury securities": {
        "color": "#8a6940", "nodes": ("treasury", "investors"),
        "routes": [[(760,477),(760,555)]],
        "description": "The arrow shows Treasury securities delivered to investors. Payment moves in the opposite direction."
    },
}

def arrowhead(a, b, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    if not length:
        return ""
    ux, uy = dx / length, dy / length
    base_x, base_y = b[0] - 10 * ux, b[1] - 10 * uy
    points = f"{b[0]},{b[1]} {base_x-4.5*uy:.1f},{base_y+4.5*ux:.1f} {base_x+4.5*uy:.1f},{base_y-4.5*ux:.1f}"
    return f'<polygon points="{points}" fill="{color}"/>'

def draw_map(selected):
    active = TRANSACTIONS if selected == "All relationships" else {selected: TRANSACTIONS[selected]}
    active_nodes = {node for item in active.values() for node in item["nodes"]}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="715" viewBox="0 0 1120 715" role="img" aria-label="Dollar funding relationship map" style="font-family:Arial,sans-serif">']
    panels = [
        (12, 270, "FEDERAL RESERVE", "Balance sheet"),
        (310, 530, "ONSHORE ENTITIES", "U.S. dollar funding market"),
        (890, 218, "OFFSHORE ENTITIES", "International market"),
    ]
    for x, w, title, sub in panels:
        svg.append(f'<rect x="{x}" y="16" width="{w}" height="677" rx="5" fill="#f3f5f4" stroke="#d2d9d6"/>')
        svg.append(f'<rect x="{x}" y="16" width="{w}" height="38" rx="4" fill="#344b52"/>')
        svg.append(f'<text x="{x+w/2}" y="40" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">{title}</text>')
        svg.append(f'<text x="{x+w/2}" y="77" text-anchor="middle" font-size="13" fill="#526665">{sub}</text>')
    for name, item in active.items():
        color = item["color"]
        for route in item["routes"]:
            points = " ".join(f"{x},{y}" for x,y in route)
            svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>')
            svg.append(arrowhead(route[-2], route[-1], color))
            if item.get("both"):
                svg.append(arrowhead(route[1], route[0], color))
    for key, (x,y,w,h,title,sub) in NODES.items():
        lit = key in active_nodes
        fill = "#ffffff" if lit else "#f7f8f7"
        stroke = "#718783" if lit else "#d2d9d6"
        ink = "#203632" if lit else "#697773"
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+25}" text-anchor="middle" font-size="15" font-weight="700" fill="{ink}">{escape(title)}</text>')
        svg.append(f'<text x="{x+w/2}" y="{y+45}" text-anchor="middle" font-size="11.5" fill="#526665">{escape(sub)}</text>')
    svg.append('</svg>')
    return "".join(svg)

st.markdown("""
<style>
[data-testid="stMainBlockContainer"] {max-width: 1500px; padding-top:2rem;}
.map-intro {border-bottom:1px solid #9caaa6;padding-bottom:14px;margin-bottom:18px;}
.map-intro h1 {font-family:Georgia,serif;font-weight:500;font-size:clamp(2rem,4vw,3.3rem);line-height:1.12;margin:5px 0 12px;}
.map-kicker {font-size:.73rem;letter-spacing:.15em;text-transform:uppercase;color:#54867a;font-weight:700;}
.map-intro p {max-width:900px;line-height:1.55;margin:0;}
.map-detail {border-left:3px solid #54867a;padding:10px 14px;margin:8px 0 16px;background:rgba(84,134,122,.09);border-radius:3px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="map-intro">
  <div class="map-kicker">Veridelisi · Money markets</div>
  <h1>Mapping U.S. Dollar Funding</h1>
  <p>Explore the relationships between the Federal Reserve, onshore institutions and offshore dollar markets. Select a transaction type to isolate its connections.</p>
</div>
""", unsafe_allow_html=True)

selected = st.selectbox("Transaction type", ["All relationships", *TRANSACTIONS])
if selected == "All relationships":
    detail = "All conceptual connections are shown. Select a transaction type above to isolate its route."
else:
    detail = TRANSACTIONS[selected]["description"]
st.markdown(f'<div class="map-detail"><strong>{escape(selected)}</strong><br>{escape(detail)}</div>', unsafe_allow_html=True)
st.image(draw_map(selected), use_column_width=True)
st.caption("Arrows show conceptual relationships. Direction follows cash where applicable. Securities deliveries, account placements and two-way exchanges are explained in the selected transaction.")
with st.expander("Transaction legend"):
    for name, item in TRANSACTIONS.items():
        st.markdown(f'<div style="font-size:.85rem;line-height:1.7"><span style="color:{item["color"]};font-weight:800">●</span> {escape(name)}</div>', unsafe_allow_html=True)
with st.expander("Reading the map"):
    st.write("The map groups institutions by their role in dollar funding markets. It illustrates selected channels and does not measure transaction volumes or establish that a particular transfer occurred.")
    st.write("GSE means government-sponsored enterprise. FHLB means Federal Home Loan Bank. ON RRP means overnight reverse repurchase agreement. TGA means Treasury General Account.")
    st.markdown("Design reference · [New York Fed, Mapping U.S. Dollar Funding Flows](https://www.newyorkfed.org/research/blog/2019_LSE_Markets_Interactive_afonso). This is an independent schematic.")
