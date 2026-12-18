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


# Layout follows the institutional groups in the reference map.
NODES = {}
def node(key, x, y, title, group, width):
    NODES[key] = (x, y, width, 60, title, group)

for key,y,title in [
    ("ust_sec",180,"U.S. Treasury securities"),
    ("agency_sec",300,"Agency debt and MBS"),
    ("credit",420,"Primary credit facility"),
    ("repo_assets",540,"Repurchase agreements"),
    ("fx_assets",660,"Central bank dollar swaps"),
    ("foreign_assets",780,"Foreign reserves"),
    ("other_assets",900,"Other assets")]:
    node(key,30,y,title,"Fed assets",140)
for key,y,title in [
    ("reserves",150,"Reserve balances"),
    ("notes",310,"Federal Reserve notes"),
    ("rrp",470,"Reverse repurchase agreements"),
    ("foreign_repo",630,"Foreign repo pool"),
    ("tga",790,"Treasury General Account"),
    ("other_dep",950,"Other deposits")]:
    node(key,180,y,title,"Fed liabilities",140)

for key,x,y,title,group,w in [
    ("usbank",380,160,"U.S. banks","Intermediaries",200),
    ("usbranch",690,160,"U.S. branches of foreign banks","Intermediaries",240),
    ("dealer",540,250,"Dealers","Intermediaries",200),
    ("retail",560,390,"Retail investors","Investors",180),
    ("govmmf",420,480,"Government money market funds","Investors",200),
    ("primemmf",670,480,"Prime money market funds","Investors",200),
    ("lender",420,570,"Securities lenders","Investors",200),
    ("corp",670,570,"Corporates","Investors",200),
    ("usofficial",420,660,"FCBs, SWFs, supras","Investors",200),
    ("hedge",670,660,"Hedge funds and money managers","Investors",200),
    ("otherinv",420,760,"Other money managers","Investors",200),
    ("dfmu",670,760,"Financial market utilities","Investors",200),
    ("fhlb",370,980,"Federal Home Loan Banks","Government",180),
    ("gse",560,980,"Fannie, Freddie and other GSEs","Government",180),
    ("treasury",760,980,"U.S. Treasury","Government",180),
    ("fcb",1000,140,"Foreign central banks, sovereign wealth funds and supranationals","Offshore",240),
    ("insurer",1000,430,"Foreign insurers and money managers","Offshore",240),
    ("fbank",1000,550,"Foreign banks and branches","Offshore intermediary",240),
    ("fcorp",1000,690,"Foreign corporates","Offshore",240),
    ("offmmf",1000,810,"Offshore money market funds","Offshore",240),
    ("finv",1000,940,"Other offshore investors","Offshore",240),
]:
    node(key,x,y,title,group,w)

# Official institutions share a group in the reference diagram.
NODES["fcb"] = (1000, 130, 240, 220, NODES["fcb"][4], "Offshore")

# Links represent examples of channels, not exhaustive counterparty lists.
# Each pair follows the cash leg unless the description says otherwise.
TRANSACTIONS = {
    "Reserve balances": ("#b54c50", [("usbank","reserves"),("usbranch","reserves")],
        "Solid red arrows show depository institutions' reserve balances at the Fed. Dashed arrows show possible FHLB funding to banks via fed funds or advances. Gray arrows show FHLB and Fannie/Freddie deposits classified as other deposits."),
    "Repo Market": ("#294c5b", [
        ("repo_assets","dealer"),("usbank","dealer"),("usbranch","dealer"),
        ("govmmf","dealer"),("primemmf","dealer"),
        ("lender","dealer"),("fhlb","usbank"),("gse","usbank"),("fcb","usbank")],
        "Overnight and term dollar cash lending between market participants against Treasury securities, agency debt, agency MBS and other collateral. Arrows show selected cash channels. Fed repurchase agreements are asset-side lending to eligible counterparties."),
    "Fed Funds Market": ("#36814e", [("fhlb","usbank"),("fhlb","usbranch")],
        "Federal Home Loan Banks and other eligible lenders can lend overnight to banks."),
    "Fed Repo": ("#376da4", [
        ("repo_assets","dealer"),("repo_assets","usbank"),("repo_assets","usbranch"),
        ("repo_assets","fcb")],
        "The Fed lends cash against eligible securities to primary dealers and approved depository institutions. The Banks and Dealers boundary represents these eligible counterparties. Dashed blue shows FIMA repo to approved foreign official accounts. Dashed green shows a possible indirect dollar channel through foreign parent banks to U.S. branches, not a direct Fed repo transaction."), 
    "Fed Reverse Repo": ("#39a9cf", [
        ("usbank","rrp"),("usbranch","rrp"),("dealer","rrp"),
        ("govmmf","rrp"),("primemmf","rrp"),("fhlb","rrp"),("gse","rrp"),
        ("usofficial","foreign_repo")],
        "Eligible banks, primary dealers, money market funds and GSEs can place cash with the Fed through ON RRP. The foreign repo pool is a separate reverse repo service for eligible foreign official and international account holders. Arrows show cash moving to the Fed."),
    "Foreign repo pool": ("#8552a1", [("fcb","foreign_repo")],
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

# Node boxes are obstacles for the general-purpose orthogonal router.
def ports(key):
    x,y,w,h,_,_ = NODES[key]
    return [((x-20,y+h//2),(x,y+h//2)),
            ((x+w+20,y+h//2),(x+w,y+h//2)),
            ((x+w//2,y-20),(x+w//2,y)),
            ((x+w//2,y+h+20),(x+w//2,y+h))]

def blocked(x,y):
    if not (10 <= x <= 1260 and 100 <= y <= 1100):
        return True
    return any(nx-10 <= x <= nx+w+10 and ny-10 <= y <= ny+h+10
               for nx,ny,w,h,_,_ in NODES.values())

@lru_cache(maxsize=256)
def route_between(source, target):
    goals = {outer: inner for outer,inner in ports(target) if not blocked(*outer)}
    if not goals:
        return ()
    heap, best, parent = [], {}, {}
    def heuristic(x,y):
        return min(abs(x-gx)+abs(y-gy) for gx,gy in goals)
    for outer,inner in ports(source):
        if blocked(*outer):
            continue
        state = (*outer,0)
        best[state], parent[state] = 0, inner
        heappush(heap,(heuristic(*outer),0,state))
    while heap:
        _,cost,state = heappop(heap)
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
            if nc < best.get(nxt,float("inf")):
                best[nxt], parent[nxt] = nc,state
                heappush(heap,(nc+heuristic(xx,yy),nc,nxt))
    return ()

def text_lines(title, limit):
    lines, line = [], ""
    for word in title.split():
        if line and len(line)+len(word)+1 > limit:
            lines.append(line)
            line = word
        else:
            line = (line+" "+word).strip()
    return lines+[line] if line else lines

def label(x,y,lines,size=16,weight=500,color="#344b52"):
    return "".join(f'<text x="{x}" y="{y+(i-(len(lines)-1)/2)*19}" text-anchor="middle" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(t)}</text>'
                   for i,t in enumerate(lines))

def box(x,y,w,h,fill="#f3f5f4",stroke="#c9d1ce"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}"/>'

# The selected repo view follows the grouped channels in the reference.
# Arrows follow cash at the opening of the transaction.
REPO_ROUTES = [
    ([(170,570),(175,570),(175,135),(340,135),(340,280),(540,280)], False),
    ([(580,190),(610,190),(610,250)], True),
    ([(690,190),(670,190),(670,250)], True),
    ([(650,350),(650,330)], False),
    ([(375,970),(375,330)], False),
    ([(1013,190),(950,190)], False),
]

@lru_cache(maxsize=24)
def draw_map(selected):
    active = TRANSACTIONS if selected == "All relationships" else {selected: TRANSACTIONS[selected]}
    active_nodes = {n for _,pairs,_ in active.values() for pair in pairs for n in pair}
    if selected == "Repo Market":
        active_nodes.update(key for key, (*_, group) in NODES.items()
                            if group in ("Intermediaries", "Investors", "Government"))
    if selected == "Fed Funds Market":
        active_nodes.update(("fhlb","gse","usbank","usbranch"))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1140" viewBox="0 0 1280 1140" style="font-family:Arial,sans-serif">',
           '<rect width="1280" height="1140" fill="#fff"/>','<defs>']
    for i,(name,(color,_,_)) in enumerate(active.items()):
        svg.append(f'<marker id="a{i}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto-start-reverse" markerUnits="strokeWidth"><path d="M0 0 L8 4 L0 8 Z" fill="{color}"/></marker>')
    svg.append('<filter id="muted" x="-15%" y="-35%" width="130%" height="170%"><feGaussianBlur stdDeviation="1.6"/></filter>')
    svg.append('<marker id="indirect" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="strokeWidth"><path d="M0 0 L8 4 L0 8 Z" fill="#438675"/></marker>')
    svg.append('<marker id="context" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="strokeWidth"><path d="M0 0 L8 4 L0 8 Z" fill="#87918d"/></marker></defs>')
    for x,w,title,sub in [(10,320,"FEDERAL RESERVE","Balance sheet"),
                           (350,610,"ONSHORE ENTITIES","U.S. dollar funding market"),
                           (980,280,"OFFSHORE ENTITIES","International markets")]:
        svg.append(box(x,15,w,1110))
        svg.append(box(x,15,w,48,"#344b52","#344b52"))
        svg.append(label(x+w/2,46,[title],18,700,"#ffffff"))
        svg.append(label(x+w/2,88,[sub],14,600))
    svg.append(box(25,105,145,1000,"#fff"))
    svg.append(box(175,105,150,1000,"#fff"))
    svg.append(label(97,126,["Assets"],16,700))
    svg.append(label(250,126,["Liabilities"],16,700))
    for y,h,title in [(100,230,"Banks and Dealers"),(350,530,"Onshore Investors"),(920,185,"U.S. Government Entities")]:
        svg.append(box(350 if y != 350 else 390,y,610 if y != 350 else 520,h,"#f7f8f7","#687e78"))
        svg.append(label(655 if y != 350 else 650,y+25,[title],17,700))
    # Group FHLBs and other GSEs separately from the Treasury.
    svg.append('<rect x="362" y="970" width="386" height="80" fill="none" stroke="#687e78" stroke-width="1.5" stroke-dasharray="5 4"/>')
    for i,(name,(color,pairs,_)) in enumerate(active.items()):
        if name == "Reserve balances":
            active_nodes.update(("fhlb","gse","other_dep"))
            routes = []
            reserve_routes = [
                ([(380,190),(365,190),(365,170),(335,170),(335,165),(315,165)], "direct"),
                ([(810,160),(810,140),(345,140),(345,200),(315,200)], "direct"),
                ([(384,980),(375,980),(375,235),(480,235),(480,220)], "indirect"),
                ([(375,235),(810,235),(810,220)], "indirect"),
                ([(370,1010),(350,1010),(350,985),(315,985)], "context"),
                ([(650,1040),(650,1070),(340,1070),(340,1000),(315,1000)], "context"),
            ]
            for route, kind in reserve_routes:
                points = " ".join(f"{x},{y}" for x,y in route)
                stroke = "#87918d" if kind == "context" else color
                marker = "context" if kind == "context" else f"a{i}"
                dash = ' stroke-dasharray="6 5"' if kind == "indirect" else ""
                svg.append(f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="2.5" stroke-linejoin="round"{dash} marker-end="url(#{marker})"/>')
        elif name == "Fed Repo":
            # Solid domestic standing repo channels, with FIMA shown separately.
            routes = [
                ([(170,570),(175,570),(175,135),(340,135),(340,280),(350,280)], False),
            ]
            svg.append('<polyline points="1000,240 970,240 970,190 930,190" fill="none" stroke="#438675" stroke-width="2.5" stroke-dasharray="3 5" stroke-linejoin="round" marker-end="url(#indirect)"/>')
            svg.append(f'<polyline points="340,135 340,95 970,95 970,240 1000,240" fill="none" stroke="{color}" stroke-width="2.5" stroke-dasharray="6 5" stroke-linejoin="round" marker-end="url(#a{i})"/>')
        elif name == "Fed Reverse Repo":
            # Reference groups show eligible counterparties. Cash moves to the Fed.
            svg.append('<rect x="412" y="470" width="466" height="80" fill="none" stroke="#687e78" stroke-width="1.5" stroke-dasharray="5 4"/>')
            routes = [
                ([(365,330),(365,490),(315,490)], False),
                ([(412,510),(315,510)], False),
                ([(375,970),(375,550),(335,550),(335,525),(315,525)], False),
                ([(420,690),(340,690),(340,660),(315,660)], False),
            ]
        elif name == "Repo Market":
            routes = REPO_ROUTES
        else:
            routes = [(route_between(a,b), name in ("Foreign exchange swaps","Central bank dollar swaps")) for a,b in pairs]
        for route,both in routes:
            if len(route) < 2:
                continue
            points = " ".join(f"{x},{y}" for x,y in route)
            start = f' marker-start="url(#a{i})"' if both else ""
            opacity = ".45" if selected == "All relationships" else "1"
            svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" opacity="{opacity}" marker-end="url(#a{i})"{start}/>')
    for key,(x,y,w,h,title,group) in NODES.items():
        lit = key in active_nodes
        muted = selected in ("Fed Funds Market", "Repo Market", "Reserve balances", "Fed Reverse Repo", "Fed Repo") and not lit
        if muted:
            svg.append('<g opacity="0.30" filter="url(#muted)">')
        ink = "#243c37" if lit else "#52645e"
        fill = "#fff" if lit else "#f9faf9"
        stroke = "#607e77" if lit else "#a7b5af"
        cx,cy = x+w/2,y+h/2
        if group.startswith("Fed"):
            if group == "Fed liabilities":
                svg.append(box(x+5,y-5,w-10,h+10,fill,stroke))
        elif group in ("Intermediaries","Government","Offshore intermediary"):
            pts = [(x+14,y),(x+w-14,y),(x+w,y+h/2),(x+w-14,y+h),(x+14,y+h),(x,y+h/2)]
            svg.append(f'<polygon points="{" ".join(f"{a},{b}" for a,b in pts)}" fill="{fill}" stroke="{stroke}"/>')
        else:
            svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{stroke}"/>')
        limit = 17 if group.startswith("Fed") else max(17,int(w/9))
        svg.append(label(cx,cy+5,text_lines(title,limit),15,600,ink))
        if muted:
            svg.append("</g>")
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
if selected == "Fed Repo":
    st.caption("Solid blue · Domestic standing repo, ending at the eligible Banks and Dealers group. Dashed blue · FIMA repo. Dotted green · Possible indirect dollar funding via foreign parent banks to U.S. branches. These are illustrative channels.")
elif selected == "Reserve balances":
    st.caption("Solid red · Depository reserve balances. Dashed red · Possible FHLB funding to banks. Gray · Other deposits at the Fed. These are illustrative channels.")
else:
    st.caption("Illustrative relationships without amounts. Arrows follow cash unless the transaction description specifies securities or an exchange.")
# Explanations are added one market at a time.
DETAILED_EXPLANATIONS = {
    "Fed Funds Market": """
### What is the federal funds market?

The federal funds market is an overnight unsecured dollar funding market. Eligible institutions lend balances at the Fed to other eligible institutions. The effective federal funds rate (EFFR) summarizes reported overnight transactions.

### Who is connected?

- **Federal Home Loan Banks (FHLBs)** are major lenders. They can hold deposits at the Fed and do not earn interest on reserve balances (IORB).
- **U.S. branches of foreign banks** are important borrowers. Eligible branches can earn IORB on balances held at the Fed.
- **Domestic banks** also borrow and lend to manage liquidity. The relative roles vary over time.

### How to read the arrows

The arrows follow cash from lenders to borrowing banks. These unsecured loans redistribute balances across accounts. The schematic highlights selected channels and does not show transaction amounts.

### Further reading

**New York Fed · Markets data**

- [Markets Data Dashboard](https://www.newyorkfed.org/markets/data-hub)
- [Effective Federal Funds Rate (EFFR) — rates and volumes](https://www.newyorkfed.org/markets/reference-rates/effr.html)
- [Reference Rates: methodology and publication information](https://www.newyorkfed.org/markets/reference-rates)

**New York Fed · Liberty Street Economics**

- [Who’s Borrowing and Lending in the Fed Funds Market Today?](https://libertystreeteconomics.newyorkfed.org/2023/10/whos-borrowing-and-lending-in-the-fed-funds-market-today/) — October 10, 2023. Gonzalo Cisternas, Brian Gowen, Jason Miu and Joshua Younger.
- [A New Set of Indicators of Reserve Ampleness](https://libertystreeteconomics.newyorkfed.org/2024/08/a-new-set-of-indicators-of-reserve-ampleness/) — August 2024. Discusses domestic borrowing in the fed funds market.
- [Who Is Borrowing and Lending in the Eurodollar and Selected Deposit Markets?](https://libertystreeteconomics.newyorkfed.org/2024/05/who-is-borrowing-and-lending-in-the-eurodollar-and-selected-deposit-markets/) — May 13, 2024. Related markets and the role of FHLBs.

""",
    "Repo Market": """
### What is the repo market?

A repurchase agreement exchanges securities for cash with an agreement to reverse the exchange at a specified price and date. The cash borrower provides securities as collateral. Transactions may be overnight or term.

### Who is connected?

- **Dealers and banks** borrow and lend cash against securities. Dealers also finance inventories and intermediate between cash investors and leveraged clients.
- **Money market funds, securities lenders and other investors** can provide cash against collateral. Participation varies by market segment and mandate.
- **Hedge funds** can borrow against securities to finance positions. **Foreign official institutions** can also participate in selected channels.
- **The Federal Reserve** can provide cash through repo operations to eligible counterparties. Standing repo and reverse repo facilities have separate eligibility rules and are shown in their own map views.

### How to read the arrows

Arrows illustrate selected funding relationships. Cash and collateral move in opposite directions at inception and reverse at maturity. Access and clearing arrangements differ across bilateral and tri-party markets.

### Further reading

**New York Fed · Liberty Street Economics**

- [The Role of Repos in Monetary Policy Implementation](https://libertystreeteconomics.newyorkfed.org/2026/09/the-role-of-repos-in-monetary-policy-implementation/) — September 30, 2026
- [Follow the Cash! Microstructure of Repo Markets](https://libertystreeteconomics.newyorkfed.org/2026/09/follow-the-cash-microstructure-of-repo-markets/) — September 29, 2026
- [Who’s Borrowing and Lending in Repo Markets?](https://libertystreeteconomics.newyorkfed.org/2026/09/whos-borrowing-and-lending-in-repo-markets/) — September 28, 2026

Gara Afonso, Jun-Davinci Choi, Gonzalo Cisternas and Will Riordan.

**Office of Financial Research (OFR)**

- [Who Participates in Repo?](https://www.financialresearch.gov/briefs/files/OFRBrief-26-03-who-participates-in-repo.pdf)
- [U.S. Repo Markets Data Release](https://www.financialresearch.gov/short-term-funding-monitor/datasets/repo/)
- [Non-centrally Cleared Bilateral Repo Data](https://www.financialresearch.gov/data/collections/non-centrally-cleared-bilateral-repo-data/)

**Federal Reserve Bank of New York**

- [Repo and Reverse Repo Agreements](https://www.newyorkfed.org/markets/domestic-market-operations/monetary-policy-implementation/repo-reverse-repo-agreements)
- [Reference Rates: SOFR, BGCR and TGCR](https://www.newyorkfed.org/markets/reference-rates)


""",
    "Reserve balances": """
### What are reserve balances?

Reserve balances are deposits held by eligible depository institutions at Federal Reserve Banks. They appear as liabilities of the Fed and as assets of the institutions holding them. U.S. banks, U.S. branches of foreign banks and credit unions can hold reserves. The map groups these institutions schematically.

### Who is connected?

- **U.S. banks and U.S. branches of foreign banks** hold reserve balances at the Fed. Eligible institutions earn interest on reserve balances (IORB).
- **Federal Home Loan Banks (FHLBs)** can hold deposits at the Fed and provide funding to banks through federal funds lending and collateralized advances. Their own Fed deposits are classified separately from depository institutions’ reserve balances and do not earn IORB.
- **Fannie Mae and Freddie Mac** may hold deposits classified as other deposits at the Fed. They are shown with FHLBs for that accounting connection. Their inclusion does not imply that they are major federal funds lenders.
- **The Federal Reserve** records reserve balances and other deposits as distinct liabilities. Changes in the Treasury General Account and other non-reserve liabilities can also affect the supply of bank reserves, all else equal.

### How to read the arrows

Solid red links identify banks’ reserve holdings. Dashed red links illustrate possible FHLB funding to banks. When funds move from an FHLB’s own Fed deposit account to a bank’s reserve account, bank reserves can rise as other deposits fall. Transfers between banks redistribute reserves without changing their aggregate level. Gray links show other deposits at the Fed. The diagram is conceptual and does not show actual transactions or amounts.

### Further reading

- [VeriDelisi — Who Holds U.S. Dollar Reserves?](https://veridelisi.substack.com/p/who-holds-us-dollar-reserves)
- [VeriDelisi — Understanding the Fed’s Balance Sheet: A Basic Guide](https://veridelisi.substack.com/p/understanding-the-feds-balance-sheet-assets-fed)
- [VeriDelisi — FHLB: The Secret Star of the U.S. Monetary System?](https://veridelisi.substack.com/p/fhbl-the-secret-star-of-the-us-monetary)
- [VeriDelisi — FDIC Dashboard](https://veridelisi.streamlit.app/~/+/FDIC)

"""
}

def render_reserve_data():
    from veridelisi_reserve_data import load_reserve_snapshot

    st.markdown("### Real-time data")
    st.caption("Latest published reports. These figures are not intraday.")
    try:
        with st.spinner("Loading FDIC and Federal Reserve reports…"):
            data = load_reserve_snapshot()
    except Exception as exc:
        st.warning(f"Reserve data could not be loaded: {exc}")
        return
    cols = st.columns(3)
    total = data["total"]
    cols[0].metric("Insured U.S. Banks", f'{data["domestic"]:.2f}T USD')
    cols[1].metric("Foreign Banks (U.S. Branches)", f'{data["foreign"]:.2f}T USD')
    cols[2].metric("Total (two sources)", f'{total:.2f}T USD')
    if total > 0:
        st.caption(f'Shares: {data["domestic"] / total:.1%} insured U.S. banks · '
                   f'{data["foreign"] / total:.1%} foreign branches and agencies.')
    fdic_date = data["fdic_date"]
    fdic_date = f"{fdic_date[:4]}-{fdic_date[4:6]}-{fdic_date[6:8]}"
    st.caption(f'FDIC report: {fdic_date} · Fed Table 4.30: {data["foreign_date"] or "date unavailable"}. '
               'The total combines the latest available reports and excludes credit unions.')
    st.markdown("[FDIC dashboard](https://veridelisi.streamlit.app/~/+/FDIC) · "
                "[Federal Reserve Table 4.30](https://www.federalreserve.gov/data/assetliab/current.htm)")


with st.expander("More Detailed Explanation"):
    if selected == "Reserve balances":
        intro, rest = DETAILED_EXPLANATIONS[selected].split("### Who is connected?", 1)
        st.markdown(intro)
        render_reserve_data()
        st.markdown("### Who is connected?" + rest)
    elif selected in DETAILED_EXPLANATIONS:
        st.markdown(DETAILED_EXPLANATIONS[selected])
    elif selected == "All relationships":
        st.write("Select a transaction type above to explore its participants and connections.")
    else:
        _, pairs, description = TRANSACTIONS[selected]
        st.markdown("### Participants and relationships")
        st.write(description)
        participants = dict.fromkeys(node for pair in pairs for node in pair)
        st.markdown("**Institutions and balance-sheet items**")
        for node in participants:
            st.markdown(f"- {NODES[node][4]}")
        st.caption("These are selected participants in the schematic.")

st.divider()
st.caption("Engin Yılmaz · 2026 · Ankara")

