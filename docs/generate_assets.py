"""Generate original README illustrations and synthetic charts; no app deps changed."""
from __future__ import annotations

import math
from pathlib import Path
import random

OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, BLUE, CYAN, VIOLET = "#0B1220", "#2563EB", "#06B6D4", "#8B5CF6"
GREEN, AMBER, RED, SLATE = "#10B981", "#F59E0B", "#EF4444", "#94A3B8"
INK, MUTED, WHITE = "#172033", "#5B667A", "#F8FAFC"


def start(w: int, h: int, title: str, desc: str, dark: bool = False) -> str:
    bg = NAVY if dark else "#F5F8FC"
    fg = WHITE if dark else INK
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
<title>{title}</title><desc>{desc}</desc>
<defs><linearGradient id="wash"><stop stop-color="{BLUE}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient><filter id="shadow" x="-.3" y="-.3" width="1.6" height="1.7"><feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#0B1220" flood-opacity=".14"/></filter><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>
<rect width="100%" height="100%" rx="28" fill="{bg}"/><style>text{{font-family:Inter,Segoe UI,Arial,sans-serif;fill:{fg}}}.muted{{fill:{SLATE if dark else MUTED}}}.small{{font-size:15px}}.title{{font-size:34px;font-weight:750;letter-spacing:-.5px}}</style>'''


def box(x: int, y: int, w: int, h: int, title: str, sub: str, color: str) -> str:
    return f'''<g filter="url(#shadow)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="white" stroke="{color}" stroke-width="2"/></g><circle cx="{x+22}" cy="{y+24}" r="7" fill="{color}"/><text x="{x+38}" y="{y+31}" style="font-size:18px;font-weight:700">{title}</text><text x="{x+20}" y="{y+59}" style="font-size:14px;fill:{MUTED}">{sub}</text>'''


def arrow(x1: int, y1: int, x2: int, y2: int, color: str = CYAN, dash: str = "") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="M{x1} {y1}L{x2} {y2}" fill="none" stroke="{color}" stroke-width="3"{d} marker-end="url(#arrow)"/>'


def save(name: str, body: str) -> None:
    (OUT / name).write_text(body + "</svg>", encoding="utf-8")


def make_svg() -> None:
    s = start(1440, 520, "PipeSentinel — Detect. Diagnose. Resolve.", "Original hero artwork with connected pipeline nodes, health signals and evidence rings.", True)
    s += '<circle cx="1130" cy="265" r="180" fill="none" stroke="#2563EB" stroke-opacity=".35" stroke-width="2"/><circle cx="1130" cy="265" r="135" fill="none" stroke="#06B6D4" stroke-opacity=".5" stroke-width="2"/><circle cx="1130" cy="265" r="85" fill="none" stroke="#8B5CF6" stroke-opacity=".6" stroke-width="2"/>'
    s += '<path d="M910 270 C970 210 1020 330 1075 265 S1190 205 1240 265 S1310 320 1370 220" fill="none" stroke="#06B6D4" stroke-width="5" stroke-linecap="round"/><path d="M910 310 C970 270 1010 355 1060 300 S1150 235 1200 290" fill="none" stroke="#10B981" stroke-width="3"/>'
    for x, y, c in [(930,253,CYAN),(1022,298,GREEN),(1100,250,VIOLET),(1204,240,AMBER),(1320,260,BLUE)]: s += f'<circle cx="{x}" cy="{y}" r="11" fill="{c}" stroke="#F8FAFC" stroke-width="4"/>'
    s += '<rect x="72" y="70" width="8" height="360" rx="4" fill="url(#wash)"/><text x="112" y="153" style="font-size:58px;font-weight:800;letter-spacing:-1.5px">PipeSentinel</text><text x="116" y="211" style="font-size:26px;font-weight:650;fill:#67E8F9">Detect. Diagnose. Resolve.</text><text x="116" y="270" style="font-size:19px;fill:#CBD5E1">Intelligent Data Pipeline Reliability</text><text x="116" y="299" style="font-size:19px;fill:#CBD5E1">&amp; Observability Platform</text><text x="116" y="360" style="font-size:15px;fill:#CBD5E1">signals  ·  evidence  ·  human review</text>'
    save("pipesentinel-hero.svg", s)

    s = start(1200,680,"PipeSentinel product ecosystem","External schedulers run pipelines while PipeSentinel connects observations, teams and future notifications.")
    s += '<circle cx="600" cy="345" r="198" fill="#EAF1FF" stroke="#C7D8FF" stroke-width="2"/><circle cx="600" cy="345" r="132" fill="white" stroke="#DBE5F2" stroke-dasharray="5 8" stroke-width="2"/>'
    for x,y,c in [(225,145,CYAN),(972,145,BLUE),(1010,500,VIOLET),(600,590,GREEN),(195,500,AMBER)]: s += f'<path d="M600 345 Q{(600+x)//2} {(345+y)//2-15} {x} {y}" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="7 7"/>'
    s += box(460,290,280,110,"PipeSentinel","Observe · investigate · coordinate",BLUE)
    for args in [(95,95,260,100,"Data producers","ETL jobs · models · services",CYAN),(845,95,260,100,"Orchestrators","Airflow · cloud ETL · schedulers",BLUE),(865,455,270,100,"Data and ML teams","Inspect findings and evidence",VIOLET),(465,540,270,95,"Business teams","Understand impact and status",GREEN),(65,455,260,100,"Notifications","Future scoped delivery",AMBER)]: s += box(*args)
    s += '<text x="600" y="455" text-anchor="middle" class="small muted">Existing systems keep running their pipelines</text>'
    save("product-ecosystem.svg",s)

    s = start(1500,900,"PipeSentinel system architecture","Modular monolith target; current database and API foundation distinguished from planned components.")
    s += '<text x="55" y="62" class="title">One modular monolith, clear ownership</text><text x="58" y="92" class="small muted">Blue = Phase 02 foundation · dashed violet = planned capability</text>'
    for args in [(55,135,250,92,"External pipelines","Schedulers and producers",CYAN),(370,135,230,92,"Optional SDK","Future convenience client",SLATE),(665,135,260,92,"React operator UI","Planned v0.6",VIOLET),(1015,135,390,92,"Notification providers","Email / Slack / webhooks planned",AMBER)]: s += box(*args)
    s += '<rect x="45" y="285" width="1410" height="405" rx="26" fill="#E9F0FF" stroke="#2563EB" stroke-width="3"/><text x="75" y="323" style="font-size:19px;font-weight:750;fill:#1D4ED8">APPLICATION BOUNDARY · one modular monolith release unit</text>'
    for args in [(85,365,250,105,"FastAPI","Lifecycle + readiness",BLUE),(390,365,265,105,"Identity / integration","Auth planned",VIOLET),(710,365,290,105,"Registry / ingestion","Observation API planned",CYAN),(1050,365,340,105,"Checks / incidents","Evidence modules planned",GREEN),(250,525,300,105,"Worker process","Same codebase; planned",AMBER),(690,525,300,105,"Evidence-first diagnosis","Optional AI; future",VIOLET),(1080,525,300,105,"Platform telemetry","Metrics planned",SLATE)]: s += box(*args)
    for a in [(305,180,85,380,CYAN),(485,180,210,380,SLATE),(780,180,1220,380,VIOLET),(1200,180,1210,525,AMBER),(335,420,390,420,BLUE),(655,420,710,420,CYAN),(1000,420,1050,420,GREEN)]: s += arrow(*a, dash="6 6" if a[4] in (SLATE,VIOLET) else "")
    s += '<rect x="45" y="745" width="1410" height="125" rx="24" fill="#E8F8F4" stroke="#10B981" stroke-width="2"/><text x="75" y="785" style="font-size:20px;font-weight:750">PostgreSQL · current Phase 02 foundation</text>'
    s += box(85,805,365,55,"Nine-table ORM","Ownership, identity, credentials, registry",GREEN)+box(555,805,300,55,"Alembic","Initial foundation revision",BLUE)+box(970,805,400,55,"Queue and evidence","Future; not implemented",VIOLET)
    save("system-architecture.svg",s)

    s = start(1400,600,"Pipeline lifecycle","Planned lifecycle from registration to human-reviewed resolution.")
    s += '<text x="55" y="70" class="title">From an event to a reviewed resolution</text><text x="58" y="102" class="small muted">Intended lifecycle · most stages are planned, not implemented</text>'
    items=[("01","Register","Asset + schedule",BLUE),("02","Observe","Versioned event",CYAN),("03","Validate","Contract + provenance",BLUE),("04","Profile","Quality signals",GREEN),("05","Detect","Checks + baselines",VIOLET),("06","Find","Explainable result",AMBER),("07","Correlate","Related evidence",RED),("08","Investigate","Hypotheses + citations",VIOLET),("09","Recommend","Bounded action",BLUE),("10","Notify","Scoped delivery",CYAN),("11","Review","Human resolution",GREEN)]
    for i,(n,t,sub,c) in enumerate(items):
        row=i//6; col=i%6; col=5-col if row else col; x=45+col*225; y=160+row*205
        s += f'<rect x="{x}" y="{y}" width="190" height="118" rx="18" fill="white" stroke="{c}" stroke-width="2"/><circle cx="{x+26}" cy="{y+27}" r="17" fill="{c}"/><text x="{x+26}" y="{y+32}" text-anchor="middle" style="font-size:12px;font-weight:700;fill:white">{n}</text><text x="{x+52}" y="{y+34}" style="font-size:17px;font-weight:700">{t}</text><text x="{x+16}" y="{y+77}" style="font-size:13px;fill:{MUTED}">{sub}</text>'
        if i < 5: s += arrow(x+190,y+59,x+215,y+59,c)
        elif i == 5: s += arrow(x+95,y+118,x+95,y+170,c)
        elif 5 < i < 10: s += arrow(x-25,y+59,x-5,y+59,c)
    s += '<rect x="450" y="527" width="500" height="44" rx="22" fill="#FFF4DF"/><text x="700" y="555" text-anchor="middle" style="font-size:15px;font-weight:650;fill:#8A4B00">AI may assist later; evidence and human review remain central</text>'
    save("pipeline-lifecycle.svg",s)

    s = start(1300,700,"Illustrative e-commerce scenario","Synthetic scenario of an incomplete batch and future evidence-led response.")
    s += '<text x="55" y="65" class="title">Illustrative scenario · the 06:00 batch is incomplete</text><text x="58" y="95" class="small muted">Synthetic example only · not a customer incident or measured result</text>'
    for args in [(50,145,245,100,"Orders","new purchases",CYAN),(345,145,245,100,"Payments","settlement rows",BLUE),(640,145,245,100,"Inventory","stock updates",GREEN),(935,145,245,100,"Customer data","profiles",VIOLET)]: s += box(*args)
    s += '<rect x="120" y="330" width="630" height="175" rx="22" fill="#EAF1FF" stroke="#2563EB" stroke-width="2"/><text x="150" y="370" style="font-size:20px;font-weight:750">External batch ETL</text><text x="150" y="405" class="small muted">joins and transforms source tables</text><path d="M165 445h500" stroke="#94A3B8" stroke-width="3" stroke-dasharray="8 8"/><circle cx="520" cy="445" r="11" fill="#EF4444"/><text x="550" y="451" style="font-size:14px;font-weight:650;fill:#B91C1C">late inventory partition</text>'
    s += box(870,345,360,140,"Analytics warehouse","partial output; dashboard stale",AMBER)
    for x in [170,465,760,1055]: s += arrow(x+120,245,420 if x<800 else 870,330,CYAN)
    s += '<rect x="150" y="565" width="1000" height="80" rx="18" fill="#10213C"/><text x="180" y="598" style="font-size:16px;font-weight:700;fill:#F8FAFC">Planned PipeSentinel response</text><text x="180" y="624" style="font-size:14px;fill:#CBD5E1">freshness signal → run evidence → operator review → scoped notification</text>'
    save("ecommerce-use-case.svg",s)

    s = start(1300,760,"Evidence-first root cause investigation","Conceptual board: deterministic evidence precedes ranked hypotheses and human review.")
    s += '<text x="52" y="65" class="title">Evidence first. Hypotheses second.</text><text x="55" y="98" class="small muted">Conceptual future workflow · optional, bounded, read-only AI</text>'
    for args in [(55,160,260,100,"Incident","Freshness degraded",RED),(55,310,260,100,"Run history","Two late partitions",AMBER),(55,460,260,100,"Quality profile","Null rate increased",CYAN),(55,610,260,95,"Schema diff","No breaking change",GREEN),(405,300,290,170,"Evidence correlation","asset + time + run links",BLUE),(805,155,400,115,"Hypothesis A · likely","Late input · medium confidence",AMBER),(805,325,400,115,"Hypothesis B · possible","Retry delay · low confidence",VIOLET),(805,495,400,115,"Recommendation","Review upstream schedule",CYAN),(805,650,400,70,"Human review","Approve, reject, request evidence",GREEN)]: s += box(*args)
    for y in [210,360,510,657]: s += arrow(315,y,405,380,CYAN)
    for y in [215,382,552]: s += arrow(695,385,805,y,BLUE)
    save("root-cause-analysis.svg",s)

    s = start(1350,800,"Conceptual database architecture","Current nine-table foundation separated from conceptual future reliability entities.")
    s += '<text x="50" y="60" class="title">Ownership foundation and future evidence records</text><rect x="35" y="100" width="550" height="640" rx="22" fill="#EAF1FF" stroke="#2563EB" stroke-width="2"/><text x="65" y="140" style="font-size:19px;font-weight:750;fill:#1D4ED8">CURRENT · Phase 02 (9 tables)</text><rect x="620" y="100" width="695" height="640" rx="22" fill="#F4EDFF" stroke="#8B5CF6" stroke-dasharray="9 7" stroke-width="2"/><text x="650" y="140" style="font-size:19px;font-weight:750;fill:#6D28D9">CONCEPTUAL FUTURE · not implemented</text>'
    for args in [(75,190,210,100,"Organization","ownership root",BLUE),(340,190,210,100,"User / Identity","global identity",VIOLET),(75,330,210,100,"Workspace","organization scope",CYAN),(340,330,210,100,"Memberships","future access rules",AMBER),(75,490,210,100,"Pipeline registry","owned asset",GREEN),(340,490,210,100,"Producer credential","scoped key model",RED),(665,190,260,100,"Observation","versioned provenance",CYAN),(1000,190,260,100,"Run / attempt","execution history",BLUE),(665,350,260,100,"Finding","check result",AMBER),(1000,350,260,100,"Incident","related findings",RED),(665,520,260,100,"Evidence reference","reproducible source",VIOLET),(1000,520,260,100,"Work item","durable processing",GREEN)]: s += box(*args)
    for x1,y1,x2,y2 in [(180,290,180,330),(180,430,180,490),(795,290,795,350),(1130,290,1130,350),(795,450,795,520),(1130,450,1130,520)]: s += f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#64748B" stroke-width="2" fill="none"/>'
    s += '<text x="675" y="690" class="small muted">Concepts only: future names, columns and constraints require design.</text>'
    save("database-architecture.svg",s)

    s = start(1250,760,"Tenant-aware security architecture","Planned boundaries; current ownership tables do not implement auth, RBAC, tenant isolation or RLS.")
    s += '<text x="50" y="60" class="title">Trust is established in layers</text><text x="54" y="96" class="small muted">Planned model · Phase 02 ownership tables are not authorization</text>'
    for x,y,w,h,c,t,sub in [(70,145,1110,530,BLUE,"Organization boundary","Tenant-owned data and administration"),(150,215,950,390,CYAN,"Workspace scope","Assets, producer grants and responsibilities"),(235,285,780,245,VIOLET,"Verified principal + policy","User/session or producer key → authorization decision"),(330,355,590,125,GREEN,"Tenant-scoped service transaction","Context required for API, worker and evidence")]: s += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-width="2"/><text x="{x+24}" y="{y+35}" style="font-size:18px;font-weight:700;fill:{c}">{t}</text><text x="{x+24}" y="{y+60}" style="font-size:14px;fill:{MUTED}">{sub}</text>'
    s += box(390,520,470,90,"Database constraints + future RLS","Defense in depth; RLS not implemented",AMBER)+'<text x="625" y="665" text-anchor="middle" style="font-size:15px;font-weight:700;fill:#B91C1C">Never trust a caller-supplied tenant header as authorization</text>'
    save("security-architecture.svg",s)

    s = start(1100,780,"Planned MLOps lifecycle","Future model lifecycle; no models or MLflow integration currently exist.")
    s += '<text x="50" y="60" class="title">A measured model lifecycle</text><text x="54" y="94" class="small muted">Planned workflow · model promotion and retraining remain gated</text>'
    cx,cy,r=550,420,240; labels=[("Collect",CYAN),("Preprocess",BLUE),("Engineer features",VIOLET),("Train",AMBER),("Evaluate",RED),("Register",BLUE),("Infer",GREEN),("Monitor",CYAN),("Feedback",VIOLET),("Review retraining",AMBER)]
    for i,(t,c) in enumerate(labels):
        a=-math.pi/2+2*math.pi*i/len(labels); x=cx+r*math.cos(a); y=cy+r*math.sin(a)
        s += f'<rect x="{x-75:.1f}" y="{y-29:.1f}" width="150" height="58" rx="17" fill="white" stroke="{c}" stroke-width="2"/><text x="{x:.1f}" y="{y+6:.1f}" text-anchor="middle" style="font-size:15px;font-weight:650">{t}</text>'
    s += '<circle cx="550" cy="420" r="100" fill="#0B1220"/><text x="550" y="412" text-anchor="middle" style="font-size:18px;font-weight:750;fill:white">Evidence +</text><text x="550" y="440" text-anchor="middle" style="font-size:18px;font-weight:750;fill:#67E8F9">evaluation</text>'
    save("mlops-lifecycle.svg",s)

    s = start(1380,760,"Deployment architecture","Conceptual local and future deployment modes; no cloud provider or Kubernetes choice finalized.")
    s += '<text x="48" y="58" class="title">Deploy within an explicit trust boundary</text><text x="52" y="94" class="small muted">Conceptual target · local foundation is not production deployment</text>'
    for x,c,title,sub in [(45,BLUE,"Local development","Loopback API · scoped PostgreSQL · developer tests"),(500,GREEN,"Self-hosted · future","TLS ingress · API + worker · backups · secrets"),(955,VIOLET,"Managed service · possible","Tenant-safe ingress · isolated workloads · operator controls")]:
        s += f'<rect x="{x}" y="135" width="380" height="530" rx="24" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-width="2"/><text x="{x+25}" y="180" style="font-size:20px;font-weight:750;fill:{c}">{title}</text>'
        for j,t in enumerate(sub.split(" · ")): s += box(x+35,220+j*120,310,85,t,"planned boundary",c)
    s += '<text x="690" y="715" text-anchor="middle" class="small muted">Cloud provider, infrastructure-as-code system and Kubernetes are not finalized.</text>'
    save("deployment-architecture.svg",s)

    s = start(1300,600,"Planned CI/CD workflow","All delivery stages proposed; no CI/CD workflow currently configured.")
    s += '<text x="50" y="65" class="title">Proposed delivery gates</text><text x="54" y="98" class="small muted">Planned only · no CI/CD workflow is configured</text>'
    for i,(t,sub,c) in enumerate([("Source","review",BLUE),("Quality","lint + types",CYAN),("Tests","unit + DB",GREEN),("Security","deps + secrets",RED),("Build","artifact",VIOLET),("Migrate","controlled",AMBER),("Deploy","scoped",BLUE),("Verify","health + recovery",GREEN)]):
        x=45+i*155; s += f'<rect x="{x}" y="220" width="130" height="150" rx="18" fill="white" stroke="{c}" stroke-width="2"/><circle cx="{x+65}" cy="255" r="17" fill="{c}"/><text x="{x+65}" y="261" text-anchor="middle" style="font-size:14px;font-weight:700;fill:white">{i+1}</text><text x="{x+65}" y="305" text-anchor="middle" style="font-size:16px;font-weight:700">{t}</text><text x="{x+65}" y="340" text-anchor="middle" style="font-size:12px;fill:{MUTED}">{sub}</text>'
        if i<7: s += arrow(x+130,295,x+152,295,c)
    s += '<rect x="210" y="445" width="880" height="68" rx="18" fill="#FFF4DF"/><text x="650" y="487" text-anchor="middle" style="font-size:17px;font-weight:700;fill:#8A4B00">Migrations and deployment need controlled scope, authorization and evidence</text>'
    save("cicd-workflow.svg",s)

    s = start(1450,620,"PipeSentinel documented roadmap","Milestone sequence follows documented release roadmap; no dates or completion percentages.")
    s += '<text x="50" y="62" class="title">Roadmap · gates before claims</text><text x="54" y="96" class="small muted">Documented release sequence · no dates or completion percentages</text><path d="M100 280H1350" stroke="#CBD5E1" stroke-width="8" stroke-linecap="round"/>'
    for i,(v,t,c) in enumerate([("v0.1","Pipeline monitoring",BLUE),("v0.2","Data reliability",CYAN),("v0.3–0.4","Evaluated ML",VIOLET),("v0.5–0.6","Evidence AI + UI",AMBER),("v0.7–0.8","Identity + integrations",GREEN),("v0.9–1.0","Hardening + release",RED),("v2.0","Proposed extensions",SLATE)]):
        x=115+i*195; s += f'<circle cx="{x}" cy="280" r="20" fill="{c}" stroke="white" stroke-width="5"/><text x="{x}" y="224" text-anchor="middle" style="font-size:18px;font-weight:750;fill:{c}">{v}</text><text x="{x}" y="338" text-anchor="middle" style="font-size:14px;font-weight:600">{t}</text>'
    s += '<rect x="300" y="495" width="850" height="60" rx="18" fill="#EAF1FF"/><text x="725" y="533" text-anchor="middle" style="font-size:16px;font-weight:700;fill:#1D4ED8">Phase 02 locally verified · owner review pending</text>'
    save("product-roadmap.svg",s)


def fonts():
    try:
        return (ImageFont.truetype("arial.ttf",30), ImageFont.truetype("arial.ttf",18), ImageFont.truetype("arial.ttf",15))
    except OSError:
        f=ImageFont.load_default(); return f,f,f


def charts() -> None:
    # Editable SVG charts are used so this docs-only generator needs no imaging package.
    s = start(1200,760,"Illustrative synthetic data quality checks","Heatmap of synthetic checks across batches; no product measurements.")
    s += '<text x="45" y="65" class="title">Data quality monitoring</text><text x="48" y="98" class="small muted">Illustrative synthetic checks across six batches · no product measurements</text>'
    cols=["B1","B2","B3","B4","B5","B6"]; rows=["Missing values","Duplicates","Invalid types","Schema changes","Outliers","Freshness","Volume","Distribution"]
    for j,c in enumerate(cols): s += f'<text x="350" y="155" style="font-size:16px;font-weight:700">{c}</text>'
    for i,row in enumerate(rows):
        y=180+i*62; s += f'<text x="48" y="{y+27}" style="font-size:17px">{row}</text>'
        for j in range(6):
            v=(i*3+j*5+2)%11; color="#DCFCE7" if v<6 else "#FEF3C7" if v<9 else "#FEE2E2"; label="OK" if v<6 else "WARN" if v<9 else "FLAG"; ink="#166534" if v<6 else "#92400E" if v<9 else "#B91C1C"
            s += f'<rect x="{245+j*145}" y="{y}" width="120" height="42" rx="9" fill="{color}"/><text x="{305+j*145}" y="{y+27}" text-anchor="middle" style="font-size:14px;font-weight:700;fill:{ink}">{label}</text>'
    s += '<text x="48" y="710" class="small muted">Rows illustrate common checks, not measured PipeSentinel results.</text>'; save("data-quality-monitoring.svg",s)

    s = start(1200,700,"Synthetic anomaly detection example","Synthetic batch metric series with illustrative expected range and injected spike/drop.")
    s += '<text x="45" y="65" class="title">Batch metric anomaly detection</text><text x="48" y="98" class="small muted">Synthetic row-count series · injected spike and drop are illustrative</text>'
    l,t,r,b=100,150,1140,600; s += f'<rect x="{l}" y="{t+135}" width="{r-l}" height="180" fill="#E8F7F1"/>'
    for k in range(6):
        y=t+k*(b-t)/5; s += f'<path d="M{l} {y:.1f}H{r}" stroke="#E5EAF1"/><text x="54" y="{y+5:.1f}" class="small muted">{100-k*20}</text>'
    values=[60+5*math.sin(i*.35)+2.1*math.sin(i*1.7) for i in range(64)]; values[42]=94; values[54]=27
    def p(i,v): return (l+i*(r-l)/63,b-(v-20)/80*(b-t))
    s += f'<path d="M{l} {p(0,76)[1]:.1f}H{r}M{l} {p(0,44)[1]:.1f}H{r}" stroke="{GREEN}" stroke-width="2"/>'
    pts=" ".join((f"{x:.1f},{y:.1f}" for i,v in enumerate(values) for x,y in [p(i,v)])); s += f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="4" stroke-linejoin="round"/>'
    for i,label in [(42,"spike"),(54,"drop")]:
        x,y=p(i,values[i]); s += f'<circle cx="{x}" cy="{y}" r="9" fill="{RED}" stroke="white" stroke-width="3"/><text x="{x+12}" y="{y-12}" style="font-size:16px;font-weight:700;fill:#B91C1C">{label}</text>'
    s += '<text x="100" y="655" class="small muted">Green band is an illustrative expected range; no detector performance is claimed.</text>'; save("anomaly-detection.svg",s)

    s = start(1200,700,"Synthetic predictive reliability example","Synthetic history and planned forecast with widening uncertainty and illustrative SLA boundary.")
    s += '<text x="45" y="65" class="title">Predictive reliability · planned capability</text><text x="48" y="98" class="small muted">Synthetic history and illustrative uncertainty · no fitted model</text>'
    l,t,r,b=100,150,1140,600
    for k in range(6):
        y=t+k*(b-t)/5; s += f'<path d="M{l} {y:.1f}H{r}" stroke="#E5EAF1"/>'
    hist=[45+8*math.sin(i*.25)+1.7*math.sin(i*1.2) for i in range(48)]
    def py(v): return b-(v-20)/80*(b-t)
    hp=[(l+i*(r-l)/63,py(v)) for i,v in enumerate(hist)]; s += '<polyline points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in hp)+'" fill="none" stroke="'+BLUE+'" stroke-width="4"/>'
    fut=[]
    for j in range(16):
        x=l+(48+j)*(r-l)/63; c=45+8*math.sin((48+j)*.25); spread=5+j*.85; fut.append((x,py(c+spread),py(c-spread),py(c)))
    poly=[(x,y1) for x,y1,y2,c in fut]+[(x,y2) for x,y1,y2,c in reversed(fut)]; s += '<polygon points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in poly)+'" fill="#EDE9FE"/>'
    s += '<polyline points="'+' '.join(f'{x:.1f},{c:.1f}' for x,y1,y2,c in fut)+'" fill="none" stroke="'+VIOLET+'" stroke-width="4"/>'
    yt=py(62); s += f'<path d="M{l} {yt}H{r}" stroke="{AMBER}" stroke-width="3"/><text x="850" y="{yt-12}" style="font-size:15px;font-weight:650;fill:#92400E">illustrative SLA boundary</text>'
    s += '<path d="M'+f'{hp[-1][0]:.1f} {t}V{b}'+'" stroke="'+SLATE+'" stroke-width="2"/><text x="100" y="655" class="small muted">Historical behavior · forecast interval widens to represent uncertainty</text>'; save("predictive-reliability.svg",s)

    s = start(1280,820,"Planned product dashboard concept","Illustrative dashboard concept, not an implemented application screenshot; all values are synthetic.")
    s += '<rect x="20" y="20" width="1240" height="780" rx="25" fill="#F7F9FC" stroke="#D5DFEA" stroke-width="2"/><path d="M20 45Q20 20 45 20H1235Q1260 20 1260 45V95H20Z" fill="#0B1220"/><text x="60" y="67" style="font-size:28px;font-weight:750;fill:white">PipeSentinel</text><text x="1020" y="62" style="font-size:14px;font-weight:700;fill:#67E8F9">DESIGN CONCEPT</text><text x="55" y="145" class="title">Pipeline health</text><text x="58" y="178" style="font-size:17px;fill:#7C3AED">Planned product interface · illustrative design concept</text>'
    for i,(label,value,c) in enumerate([("Healthy","18",GREEN),("Degraded","4",AMBER),("Failed","2",RED),("SLA risk","3",VIOLET)]):
        x=55+i*300; s += f'<rect x="{x}" y="210" width="270" height="100" rx="16" fill="white" stroke="#DCE4EE"/><circle cx="{x+25}" cy="235" r="7" fill="{c}"/><text x="{x+45}" y="241" style="font-size:16px;fill:{MUTED}">{label}</text><text x="{x+25}" y="290" style="font-size:31px;font-weight:750">{value}</text>'
    s += '<rect x="55" y="340" width="700" height="280" rx="18" fill="white" stroke="#DCE4EE"/><text x="85" y="378" style="font-size:18px;font-weight:700">Execution health · illustrative</text>'
    for k in range(5): s += f'<path d="M95 {420+k*38}H715" stroke="#E8EDF4"/>'
    vals=[(100+i*18,535-48*math.sin(i*.25)-12*math.sin(i*.91)) for i in range(34)]; s += '<polyline points="'+' '.join(f'{x},{y:.1f}' for x,y in vals)+'" fill="none" stroke="'+BLUE+'" stroke-width="4"/>'
    s += '<rect x="785" y="340" width="440" height="280" rx="18" fill="white" stroke="#DCE4EE"/><text x="815" y="378" style="font-size:18px;font-weight:700">Incident investigation · concept</text>'
    for i,(label,c) in enumerate([("Freshness finding",AMBER),("Late upstream run",RED),("Profile evidence",CYAN),("Review recommendation",VIOLET)]):
        y=420+i*46; s += f'<rect x="815" y="{y}" width="380" height="34" rx="9" fill="#F7F9FC"/><circle cx="834" cy="{y+17}" r="6" fill="{c}"/><text x="854" y="{y+23}" style="font-size:14px">{label}</text>'
    s += '<rect x="55" y="650" width="1170" height="105" rx="18" fill="#10213C"/><text x="85" y="686" style="font-size:17px;font-weight:700;fill:white">Illustrative status only</text><text x="85" y="718" style="font-size:15px;fill:#CBD5E1">Not a screenshot of an implemented application. Counts and chart marks are synthetic;</text><text x="85" y="741" style="font-size:15px;fill:#94A3B8">no product measurements are represented.</text>'
    save("dashboard-concept.svg",s)


if __name__ == "__main__":
    make_svg()
    charts()
