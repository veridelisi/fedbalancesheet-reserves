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


# Institutions and balance-sheet items are schematic, without amounts.
NODES = {}
def node(key, x, y, title, group, width=180):
    NODES[key] = (x if group == "Federal Reserve" else x + 140, y, width, 60, title, group)

# The Fed balance sheet is split into assets and liabilities.
for key, y, title in [
    ("ust_sec",150,"Treasury securities"), ("agency_sec",290,"Agency debt / MBS"),
    ("credit",430,"Primary credit"), ("repo_assets",570,"Repurchase agreements"),
    ("fx_assets",710,"Central bank swaps"), ("foreign_assets",850,"Foreign reserves"),
    ("other_assets",990,"Other assets")]:
    node(key,40,y,title,"Federal Reserve",160)
for key, y, title in [
    ("reserves",150,"Reserve balances"), ("notes",310,"Federal Reserve notes"),
    ("rrp",470,"Reverse repurchase agreements"), ("foreign_repo",630,"Foreign repo pool"),
    ("tga",790,"Treasury account"), ("other_dep",950,"Other deposits")]:
    node(key,240,y,title,"Federal Reserve",160)

for key,x,y,title,group in [
    ("usbank",350,130,"U.S. banks","Banks and dealers"),
    ("usbranch",570,130,"U.S. foreign-bank branches","Banks and dealers"),
    ("dealer",790,130,"Securities dealers","Banks and dealers"),
    ("retail",350,320,"Retail investors","Onshore investors"),
    ("govmmf",570,320,"Government MMFs","Onshore investors"),
    ("primemmf",790,320,"Prime MMFs","Onshore investors"),
    ("lender",350,470,"Securities lenders","Onshore investors"),
    ("corp",570,470,"U.S. corporates","Onshore investors"),
    ("hedge",790,470,"Hedge funds / managers","Onshore investors"),
    ("usofficial",350,620,"Official investors","Onshore investors"),
    ("otherinv",570,620,"Other money managers","Onshore investors"),
    ("dfmu",790,620,"Financial market utilities","Onshore investors"),
    ("fhlb",350,920,"Federal Home Loan Banks","U.S. government entities"),
    ("gse",570,920,"Fannie / Freddie / GSEs","U.S. government entities"),
    ("treasury",790,920,"U.S. Treasury","U.S. government entities"),
    ("fcb",1070,130,"Foreign central banks","Offshore entities"),
    ("swf",1290,130,"Sovereign wealth funds","Offshore entities"),
    ("supra",1070,280,"Supranationals","Offshore entities"),
    ("insurer",1290,280,"Insurers / managers","Offshore entities"),
    ("fbank",1070,490,"Foreign banks / branches","Offshore entities"),
    ("fcorp",1290,490,"Foreign corporates","Offshore entities"),
    ("offmmf",1070,700,"Offshore MMFs","Offshore entities"),
    ("finv",1290,700,"Other offshore investors","Offshore entities"),
]:
    node(key,x,y,title,group)

# Links represent examples of channels, not exhaustive counterparty lists.
# Each pair follows the cash leg unless the description says otherwise.
TRANSACTIONS = {
    "Reserve account deposits": ("#b54c50", [("usbank","reserves"),("usbranch","reserves")],
        "Eligible depository institutions hold balances at the Fed."),
    "U.S. dollar repo": ("#087f9c", [
        ("govmmf","dealer"),("primemmf","dealer"),("lender","dealer"),
        ("usbank","dealer"),("usbranch","dealer"),("dealer","hedge"),
        ("repo_assets","dealer"),("repo_assets","usbank"),("repo_assets","usbranch"),
        ("govmmf","rrp"),("dealer","rrp")],
        "Arrows follow cash at the opening of a repo. Money funds and other lenders can fund dealers, which can finance hedge funds. Banks and dealers may borrow or lend. Fed repo operations lend cash to eligible counterparties and appear on the asset side. In ON RRP, eligible cash investors lend to the Fed and the obligation appears on the liability side. Collateral moves in the opposite direction."),
    "Fed funds lending": ("#36814e", [("fhlb","usbank"),("fhlb","usbranch")],
        "Federal Home Loan Banks and other eligible lenders can lend overnight to banks."),
    "Overnight reverse repo": ("#178ca6", [("govmmf","rrp"),("dealer","rrp")],
        "Eligible counterparties place cash at the Fed against securities through the ON RRP facility."),
    "Foreign repo pool": ("#8552a1", [("fcb","foreign_repo"),("supra","foreign_repo")],
        "Eligible foreign official institutions can invest cash through the Fed's foreign repo pool."),
    "Treasury cash account": ("#b57528", [("treasury","tga")],
        "The Treasury holds its operating cash account at the Federal Reserve."),
    "Fed securities purchases": ("#a3458a", [("dealer","ust_sec"),("dealer","agency_sec")],
        "Arrows show securities delivered to the Fed. Payment moves in the opposite direction."),
    "Discount window": ("#376da4", [("credit","usbank"),("credit","usbranch")],
        "The Fed provides collateralized credit to eligible depository institutions."),
    "Central bank dollar swaps": ("#545fa6", [("fx_assets","fcb")],
        "Central bank liquidity swaps exchange currencies with an agreement to reverse the exchange."),
    "Commercial paper": ("#b57528", [("primemmf","corp"),("offmmf","fbank"),("primemmf","fbank")],
        "Investors can fund issuers by purchasing short-term commercial paper."),
    "U.S. dollar deposits": ("#397db0", [("retail","usbank"),("otherinv","usbank"),("fcb","usbank")],
        "Depositors place dollar funds with U.S. banks. The map illustrates selected channels."),
    "Eurodollar deposits": ("#b84d75", [("offmmf","fbank"),("fcorp","fbank"),("finv","fbank")],
        "Dollar deposits at banks outside the United States are often called Eurodollar deposits."),
    "Foreign exchange swaps": ("#545fa6", [("usbank","fbank"),("usbranch","fbank")],
        "An FX swap exchanges currencies and reverses the exchange later. Double arrows indicate an exchange."),
    "Securities lending": ("#46865b", [("dealer","lender"),("hedge","lender")],
        "Arrows show cash collateral paid to securities lenders. Securities move in the opposite direction."),
    "FHLB advances": ("#467d74", [("fhlb","usbank"),("fhlb","usbranch")],
        "Federal Home Loan Banks provide collateralized advances to eligible members."),
    "Treasury securities": ("#8a6940", [("treasury","govmmf"),("treasury","fcb")],
        "Arrows show delivery of Treasury securities. Payment flows in the opposite direction."),
    "Agency MBS": ("#99649b", [("gse","dealer"),("dealer","otherinv")],
        "Arrows show selected deliveries of agency mortgage-backed securities."),
    "Other Fed deposits": ("#b54c50", [("fhlb","other_dep"),("dfmu","other_dep")],
        "Certain institutions, including FHLBs, hold deposits classified among other Fed liabilities."),
}

from functools import lru_cache
from heapq import heappush, heappop

# Orthogonal routing keeps connection lines outside institution boxes.
PANELS = [
    (20, 420, "FEDERAL RESERVE", "Balance sheet"),
    (470, 690, "ONSHORE ENTITIES", "U.S. dollar funding market"),
    (1170, 470, "OFFSHORE ENTITIES", "International dollar markets"),
]
HEADINGS = [(485, 252, 650, 30, "ONSHORE INVESTORS"),
            (485, 850, 650, 30, "U.S. GOVERNMENT ENTITIES"),
            (485, 100, 650, 25, "BANKS AND DEALERS")]

def ports(key):
    x,y,w,h,_,_ = NODES[key]
    return [((x-20,y+h//2),(x,y+h//2)),
            ((x+w+20,y+h//2),(x+w,y+h//2)),
            ((x+w//2,y-20),(x+w//2,y)),
            ((x+w//2,y+h+20),(x+w//2,y+h))]

def blocked(x,y):
    if not (20 <= x <= 1640 and 100 <= y <= 1120):
        return True
    if 100 <= y <= 135 and (30 <= x <= 210 or 230 <= x <= 410):
        return True
    for nx,ny,w,h,_,_ in NODES.values():
        if nx-10 <= x <= nx+w+10 and ny-10 <= y <= ny+h+10:
            return True
    return any(nx-5 <= x <= nx+w+5 and ny-5 <= y <= ny+h+5
               for nx,ny,w,h,_ in HEADINGS)

@lru_cache(maxsize=256)
def route_between(source, target):
    starts, ends = ports(source), ports(target)
    goals = {outer: inner for outer, inner in ends if not blocked(*outer)}
    heap, best, parent = [], {}, {}
    def heuristic(x,y):
        return min(abs(x-gx)+abs(y-gy) for gx,gy in goals)
    for outer, inner in starts:
        if blocked(*outer):
            continue
        state = (*outer, 0)
        best[state] = 0
        parent[state] = inner
        heappush(heap, (heuristic(*outer), 0, state))
    while heap:
        _, cost, state = heappop(heap)
        if cost != best[state]:
            continue
        x,y,d = state
        if (x,y) in goals:
            path = [goals[(x,y)]]
            while len(state) == 3:
                path.append(state[:2])
                state = parent[state]
            path.append(state)
            path.reverse()
            # Remove intermediate points on straight segments.
            simple = []
            for point in path:
                while len(simple) >= 2 and (
                    simple[-2][0] == simple[-1][0] == point[0] or
                    simple[-2][1] == simple[-1][1] == point[1]):
                    simple.pop()
                simple.append(point)
            return tuple(simple)
        for dx,dy,nd in ((10,0,1),(-10,0,1),(0,10,2),(0,-10,2)):
            xx,yy = x+dx,y+dy
            if blocked(xx,yy):
                continue
            nc = cost+10+(20 if d and d != nd else 0)
            nxt = (xx,yy,nd)
            if nc < best.get(nxt, float("inf")):
                best[nxt], parent[nxt] = nc, state
                heappush(heap,(nc+heuristic(xx,yy),nc,nxt))
    return ()

@lru_cache(maxsize=24)
def draw_map(selected):
    active = TRANSACTIONS if selected == "All relationships" else {selected: TRANSACTIONS[selected]}
    active_nodes = {n for _, pairs, _ in active.values() for pair in pairs for n in pair}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1660" height="1150" viewBox="0 0 1660 1150" style="font-family:Arial,sans-serif">',
           '<rect width="1660" height="1150" fill="#fff"/>', '<defs>']
    for i,(name,(color,_,_)) in enumerate(active.items()):
        svg.append(f'<marker id="a{i}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto-start-reverse" markerUnits="strokeWidth"><path d="M0 0 L7 3.5 L0 7 Z" fill="{color}"/></marker>')
    svg.append('</defs>')
    for x,w,title,sub in PANELS:
        svg.append(f'<rect x="{x}" y="15" width="{w}" height="1120" rx="7" fill="#f1f4f3" stroke="#d3dcda"/>')
        svg.append(f'<rect x="{x}" y="15" width="{w}" height="47" rx="6" fill="#344b52"/>')
        svg.append(f'<text x="{x+w/2}" y="45" text-anchor="middle" font-size="19" font-weight="700" fill="white">{title}</text>')
        svg.append(f'<text x="{x+w/2}" y="86" text-anchor="middle" font-size="15" fill="#526665">{sub}</text>')
    for x, label in ((30, "ASSETS"), (230, "LIABILITIES")):
        svg.append(f'<rect x="{x}" y="100" width="180" height="1015" rx="5" fill="#e8eeec" stroke="#d3dcda"/>')
        svg.append(f'<text x="{x+90}" y="125" text-anchor="middle" font-size="15" font-weight="700" fill="#526665">{label}</text>')
    for x,y,w,h,title in HEADINGS:
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#e1e8e6"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+20}" text-anchor="middle" font-size="14" font-weight="700" fill="#526665">{title}</text>')
    overview = selected == "All relationships"
    for i,(name,(color,pairs,_)) in enumerate(active.items()):
        for source,target in pairs:
            route = route_between(source,target)
            if not route:
                continue
            points = " ".join(f"{x},{y}" for x,y in route)
            two_way = (name in ("Foreign exchange swaps", "Central bank dollar swaps")
                       or (name == "U.S. dollar repo" and target == "dealer"
                           and source in ("usbank", "usbranch")))
            start = f' marker-start="url(#a{i})"' if two_way else ""
            opacity = ".52" if overview else "1"
            svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.1" stroke-linejoin="round" opacity="{opacity}" marker-end="url(#a{i})"{start}/>')
    for key,(x,y,w,h,title,group) in NODES.items():
        lit = key in active_nodes
        fill = "#ffffff" if lit else "#f6f8f7"
        stroke = "#607e77" if lit else "#ccd6d2"
        ink = "#203632" if lit else "#62716c"
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        # Long institution names wrap to two lines.
        words, lines, line = title.split(), [], ""
        for word in words:
            if line and len(line)+len(word)+1 > 22:
                lines.append(line)
                line = word
            else:
                line = (line+" "+word).strip()
        if line:
            lines.append(line)
        for j,t in enumerate(lines):
            ty = y+30 + (j-(len(lines)-1)/2)*19 + 5
            svg.append(f'<text x="{x+w/2}" y="{ty}" text-anchor="middle" font-size="16" font-weight="600" fill="{ink}">{escape(t)}</text>')
    svg.append('</svg>')
    return "".join(svg)

st.markdown("""
<style>
[data-testid="stMainBlockContainer"] {max-width: none; padding-top: 2rem;}
.map-intro {border-bottom:1px solid #9caaa6;padding-bottom:14px;margin-bottom:18px;}
.map-intro h1 {font-family:Georgia,serif;font-weight:500;font-size:clamp(2rem,4vw,3.3rem);line-height:1.12;margin:5px 0 12px;}
.map-kicker {font-size:.73rem;letter-spacing:.15em;text-transform:uppercase;color:#54867a;font-weight:700;}
.map-intro p {max-width:900px;line-height:1.55;margin:0;}
.map-detail {border-left:3px solid #54867a;padding:10px 14px;margin:8px 0 16px;background:rgba(84,134,122,.09);border-radius:3px;}
</style>
<div class="map-intro">
<div class="map-kicker">Veridelisi · Money markets</div>
<h1>Mapping U.S. Dollar Funding</h1>
<p>Explore the Federal Reserve, onshore institutions and offshore dollar markets. Choose a transaction to highlight its connections.</p>
</div>
""", unsafe_allow_html=True)

selected = st.selectbox("Transaction type", ["All relationships", *TRANSACTIONS])
if selected == "All relationships":
    detail = "Overview of selected funding channels. Choose a transaction to focus on its routes."
else:
    detail = TRANSACTIONS[selected][2]
st.markdown(f'<div class="map-detail"><strong>{escape(selected)}</strong><br>{escape(detail)}</div>', unsafe_allow_html=True)
with st.spinner("Rendering relationship map…"):
    st.image(draw_map(selected), use_column_width=True)
st.caption("Illustrative relationships without amounts. Arrows follow cash unless the transaction description specifies securities or an exchange.")
with st.expander("Transaction legend"):
    for name,(color,_,_) in TRANSACTIONS.items():
        st.markdown(f'<div style="font-size:.85rem;line-height:1.7"><span style="color:{color};font-weight:800">●</span> {escape(name)}</div>', unsafe_allow_html=True)
with st.expander("Reading the map"):
    st.write("MMF means money market fund. GSE means government-sponsored enterprise. FHLB means Federal Home Loan Bank. MBS means mortgage-backed securities. TGA means Treasury General Account.")
    st.write("The map illustrates selected channels and eligible counterparties. It does not establish that a transfer occurred. The same institution may participate in several markets.")
    st.markdown("[NY Fed repo and reverse repo operations](https://www.newyorkfed.org/markets/domestic-market-operations/monetary-policy-implementation/repo-reverse-repo-agreements)")
    st.markdown("Design reference · [New York Fed, Mapping U.S. Dollar Funding Flows](https://www.newyorkfed.org/research/blog/2019_LSE_Markets_Interactive_afonso). This is an independent schematic.")

