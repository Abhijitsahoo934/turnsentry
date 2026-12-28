"""Standalone report with escaped log content and no remote resources."""
from collections import defaultdict
from html import escape


def describe(issue):
    return {
        "attempt_limit": "Run attempt limit exceeded",
        "reference_limit": "Attempt limit exceeded for this reference",
        "missing_prerequisite": "Missing earlier success • " + issue.get("required", ""),
        "blocked_after": "Action blocked after " + issue.get("previous", ""),
        "duplicate_success": "Duplicate success for this reference",
    }[issue["code"]]


def render(log, issues):
    findings = defaultdict(list)
    for issue in issues:
        findings[issue["row"]].append(describe(issue))
    rows = []
    for i, event in enumerate(log, 1):
        errors = findings.get(i, [])
        dialogue = "".join(f'<p><b>{role.title()}</b> {escape(event[role])}</p>'
                           for role in ("user", "agent") if role in event)
        flags = "".join(f'<strong>{escape(error)}</strong>' for error in errors)
        rows.append(f"""<article class="{'flag' if errors else 'clean'}">
        <header><code>#{i:02} · {escape(event['ref'])}</code>
        <h2>{escape(event['action'])}</h2>
        <small>Tool {'succeeded' if event['ok'] else 'failed'}</small></header>
        {dialogue}{flags}</article>""")
    return PAGE.replace("SUMMARY", f"{len(log)} actions · {len(findings)} flagged rows · "
                        f"{len(issues)} violations").replace("ROWS", "".join(rows))


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Action replay | TurnSentry</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f4;color:#163439;font:16px/1.5 system-ui}
main{max-width:820px;margin:auto;padding:36px 16px}aside{font:600 13px monospace;letter-spacing:2px;color:#147363}
h1{font-size:clamp(28px,6vw,42px);letter-spacing:-1.4px;margin:12px 0 4px}nav,header{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
nav{position:sticky;top:0;background:#f3f5f4;padding:14px 0}button,select{font:inherit;border:1px solid #bccbc9;color:inherit;background:white;padding:7px 11px;border-radius:8px}
button{cursor:pointer}button:disabled{opacity:.45}output{font-size:14px}article{background:white;border:1px solid #dae3df;border-left:4px solid #239785;padding:16px 20px;border-radius:10px;margin-bottom:12px;overflow-wrap:anywhere}
.flag{border-left-color:#d86638}h2{font-size:18px;margin:0}code,small,b{color:#526c70}small{margin-left:auto}p{margin:8px 0 0}b{display:inline-block;min-width:64px;font-size:14px}
strong{display:block;color:#9b3516;background:#fff0e8;padding:8px 12px;margin-top:10px;border-radius:6px;font-size:14px}
</style><main><aside>TURNSENTRY / 0.7.0</aside><h1>Action replay</h1>SUMMARY
<nav><select aria-label="View" id="mode"><option>All actions</option><option>Violations only</option><option>Step through</option></select>
<button id="prev">Previous</button><button id="next">Next</button><output aria-live="polite"></output></nav>
ROWS</main><script>
const rows=Array.from(document.querySelectorAll('article')),mode=document.querySelector('#mode'),
prev=document.querySelector('#prev'),next=document.querySelector('#next');
let pos=0;
function show(){
 const step=mode.selectedIndex===2;
 rows.forEach((r,i)=>r.hidden=step?i!==pos:mode.selectedIndex===1&&r.classList.contains('clean'));
 prev.disabled=!step||pos===0;next.disabled=!step||pos===rows.length-1;
 document.querySelector('output').textContent=step?(pos+1)+' / '+rows.length:rows.filter(r=>!r.hidden).length+' shown';
}
mode.onchange=()=>{pos=0;show()};prev.onclick=()=>{pos--;show()};next.onclick=()=>{pos++;show()};show();
</script></html>"""
