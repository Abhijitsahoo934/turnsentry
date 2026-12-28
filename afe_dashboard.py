"""Render batch summaries without loading third-party assets or raw transcripts."""
from html import escape
from decimal import Decimal


def usd(value):
    if value is None:
        return "Unknown"
    return "$" + format(Decimal(value), "f")


def names(values):
    def display(item):
        if isinstance(item, str):
            return escape(item.replace("_", " "))
        text = f"Row {item['row']} · {item['action']} · {item['code'].replace('_', ' ')}"
        if "required" in item:
            text += " (requires " + item["required"] + ")"
        if "previous" in item:
            text += " (after " + item["previous"] + ")"
        return escape(text)
    return ", ".join(display(item) for item in values) or "None"


def dashboard(run):
    cases = run["cases"]
    count = sum(row["match"] for row in cases)
    changes = {item["id"]: item["change"] for item in run["changes"]}
    peak = max([Decimal(row["usd"] or 0) for row in cases] + [Decimal("1e-12")])
    rows = []
    for row in cases:
        key = escape(row["id"])
        status = "match" if row["match"] else "mismatch"
        change = changes.get(row["id"], "")
        tokens = ("Usage unknown" if row["input_tokens"] is None else
                  f'{row["input_tokens"]:,} in · {row["output_tokens"]:,} out')
        width = Decimal(row["usd"] or "0") / peak * 100
        rows.append(f"""<details class="{status} {change}" {'open' if not row['match'] else ''}>
        <summary><b>{key}</b><span class="state">{status.title()}</span>
        <span class="bar"><i style="width:{width:.2f}%"></i></span>
        <span class="price">{usd(row['usd'])}</span></summary>
        <section><div>Expected<strong>{names(row['expected'])}</strong></div>
        <div>Observed<strong>{names(row['actual'])}</strong></div>
        <div>Tokens<strong>{tokens}</strong></div>
        <div>Change<strong>{change.title() or ('Unchanged' if run['baseline'] else 'No baseline')}</strong></div>
        </section></details>""")
    base = f"vs. run #{run['baseline']}" if run["baseline"] else "No baseline"
    cost_label = "No budget set" if run["max_usd"] is None else "Budget " + usd(run["max_usd"])
    delta = run["delta_usd"]
    diff = "No cost comparison" if delta is None else f'{Decimal(delta):+.6f} USD'
    state = "Passed" if run["passed"] else "Failed"
    title = f"Run #{run['run_id']}" if "run_id" in run else "Current run"
    return HEAD + f"""
    <header><b><em>TS</em> TurnSentry</b><span>Batch review · 0.7.1</span></header>
    <main><div class="meta">{title} &nbsp; {base}</div>
    <h1>Release checks <span class="{state}">{state}</span></h1>
    <p>{names(run['gates']).capitalize() if run['gates'] else 'All configured checks passed.'}</p>
    <div class="metrics">
    <div>Cases matched<strong>{count} / {len(cases)}</strong>{len(cases)-count} mismatched</div>
    <div>Regressions<strong>{list(changes.values()).count('regressed') if run['baseline'] else '—'}</strong>{base}</div>
    <div>Estimated cost<strong>{usd(run['usd'])}</strong>{cost_label}</div>
    <div>Cost change<strong>{diff if delta is not None else '—'}</strong>{base}</div></div>
    <h2>Test cases</h2>
    <nav><input type="search" aria-label="Find a case" placeholder="Find a case">
    <select aria-label="Filter cases"><option value="">All cases</option>
    <option value="mismatch">Mismatched</option><option value="regressed">Regressed</option>
    <option value="fixed">Fixed</option><option value="match">Matched</option></select>
    <button type="button">Expand all</button><output aria-live="polite">{len(cases)} shown</output></nav>
    <div id="list">{''.join(rows)}</div>
    <p id="empty" hidden>No cases match these filters.</p>
    <footer>Bars show estimated cost relative to the most expensive case. A match means the observed findings met the test expectation. Negative tests can match.</footer>
    </main>""" + SCRIPT


HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline'">
<title>TurnSentry | Batch review</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f7fb;color:#17283a;font:15px/1.5 system-ui}
header{background:#112840;color:white;padding:18px max(5%,calc(50% - 510px));display:flex;justify-content:space-between;align-items:center}
header b{font-size:18px}em{background:#78e4c8;color:#112840;font:700 14px monospace;padding:7px;border-radius:9px;margin-right:5px}
header span{color:#bfcedd;font-size:13px}main{width:90%;max-width:1020px;margin:36px auto}
h1{font-size:clamp(28px,4vw,42px);letter-spacing:-1.2px;margin:4px 0}h2{margin:30px 0 12px}
p,.meta,footer,output{color:#50627a;margin:0}.meta{font:14px monospace}
.Failed,.Passed,.state{font:600 13px system-ui;vertical-align:middle;display:inline-block;letter-spacing:0;padding:6px 11px;border-radius:20px;background:#def6ee;color:#10634e}
.Failed,.mismatch .state{color:#a43120;background:#ffe5db}
.metrics,section{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.metrics{margin-top:24px}.metrics div,details{background:white;border:1px solid #dce2ea;border-radius:14px}
.metrics div,section{padding:18px;font-size:13px;color:#57667d;overflow-wrap:anywhere}
strong{display:block;color:#17283a;font-size:15px}.metrics strong{font-size:clamp(17px,2.2vw,25px);margin:8px 0;font-variant-numeric:tabular-nums}
nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:14px}button,input,select{background:white;border:1px solid #c2cede;border-radius:9px;padding:10px;color:inherit;font:inherit;max-width:100%}
button,summary,select{cursor:pointer}button{background:#173653;color:white}output{margin-left:auto}
details{margin-bottom:9px;overflow:hidden}summary{display:grid;grid-template-columns:20px 1.3fr 112px 1fr minmax(85px,auto);align-items:center;gap:12px;padding:16px;overflow-wrap:anywhere;list-style:none}
summary::-webkit-details-marker{display:none}summary:before{content:'+';font:20px monospace;color:#617994}
details[open] summary:before{content:'−'}section{background:#f9fbfe;border-top:1px solid #e3eaf1}
.state{justify-self:start}.bar,i{display:block;background:#edf1f7;border-radius:8px;height:8px}i{background:#198978}.mismatch i{background:#d76243}
.price{text-align:right;font:14px monospace}footer{font-size:13px;padding:16px 0}
@media(max-width:760px){.metrics,section{grid-template-columns:repeat(2,minmax(0,1fr))}.metrics div,section{padding:12px}summary{grid-template-columns:14px minmax(0,1fr) auto;gap:7px;padding:12px}.bar{grid-column:2}input{width:100%}header span{font-size:11px}output{font-size:12px}}
</style></head><body>"""

SCRIPT = """<script>
const all=Array.from(document.querySelectorAll('details'));
const get=s=>document.querySelector(s),search=get('input'),filter=get('select'),toggle=get('button');
function update(){
 const query=search.value.trim().toLowerCase();
 const visible=all.filter(row=>{
  row.hidden=!(row.querySelector('b').textContent.toLowerCase().includes(query)&&
    (!filter.value||row.classList.contains(filter.value)));
  return !row.hidden;
 });
 get('output').textContent=visible.length+' shown';
 get('#empty').hidden=visible.length>0;
 toggle.disabled=!visible.length;
 toggle.textContent=visible.length&&visible.every(r=>r.open)?'Collapse all':'Expand all';
}
search.oninput=filter.onchange=update;
all.forEach(r=>r.ontoggle=update);
toggle.onclick=()=>{const expand=toggle.textContent==='Expand all';all.forEach(r=>{if(!r.hidden)r.open=expand});update()};
update();
</script></body></html>"""
