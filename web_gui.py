"""
SOC Lateral Movement & Attack Scope Analyzer — browser dashboard.

Local:  python web_gui.py  (opens http://127.0.0.1:8000)
Colab:  the original notebook contains run_in_colab() in its browser GUI cell.
Render: binds to 0.0.0.0 and the PORT environment variable automatically.

This is a simulation using the project's BFS/UCS algorithms; it does not inspect
real network traffic or execute/contain real attacks.
"""

import os
import threading
import webbrowser
from network import (NetworkError, build_default_network, load_network,
                     device_type, is_critical)
from search import bfs_reachable, run, compare

import json
import math
import os
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


STATE = {"net": build_default_network()}
SERVER = {"httpd": None}


# ---------------------------------------------------------------------- #
# data sent to the page
# ---------------------------------------------------------------------- #
def network_json(net):
    devs = net.devices()
    if devs and all(d in net.positions for d in devs):
        pos = {d: list(net.positions[d]) for d in devs}
    else:
        n = max(len(devs), 1)
        pos = {d: [400 + 300 * math.cos(2 * math.pi * i / n - math.pi / 2),
                   280 + 230 * math.sin(2 * math.pi * i / n - math.pi / 2)]
               for i, d in enumerate(devs)}
    return {
        "name": os.path.basename(str(net.name)),
        "devices": [{"id": d, "type": device_type(d), "prefix": d.split("-")[0],
                     "critical": is_critical(d), "x": pos[d][0], "y": pos[d][1]}
                    for d in devs],
        "edges": [{"a": a, "b": b, "cost": c} for a, b, c in net.edges()],
    }


def result_json(r):
    return {"algorithm": r.algorithm, "found": r.found, "path": r.path,
            "path_text": r.path_text(), "hops": r.hops, "cost": r.cost,
            "states": r.states_checked, "repeated": r.repeated_skipped,
            "runtime": round(r.runtime_ms, 4), "order": r.expansion_order}


def handle_api(action, data):
    net = STATE["net"]
    if action == "network":
        return network_json(net)
    if action == "reset":
        STATE["net"] = build_default_network()
        return network_json(STATE["net"])
    if action == "load":
        text = data.get("text", "")
        tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
        try:
            tmp.write(text)
            tmp.close()
            new_net = load_network(tmp.name)
        finally:
            os.unlink(tmp.name)
        new_net.name = data.get("name", "uploaded network")
        STATE["net"] = new_net
        return network_json(new_net)

    start = net.validate_device(data.get("start"), "start device")
    if action == "scope":
        reach = bfs_reachable(net, start)
        return {"start": start, "reachable": sorted(reach),
                "hops": reach,
                "critical": sorted(d for d in reach if is_critical(d)),
                "unreachable": sorted(d for d in net.devices()
                                      if d not in reach and d != start)}

    goal = net.validate_device(data.get("goal"), "target device")
    if start == goal:
        raise NetworkError("Start and target are the same device.")
    if action == "find":
        return {"results": [result_json(run(net, data.get("alg", "UCS"), start, goal))]}
    if action == "compare":
        return {"results": [result_json(r) for r in compare(net, start, goal, repeat=50)]}
    raise NetworkError("Unknown action: " + str(action))


# ---------------------------------------------------------------------- #
# HTTP server
# ---------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):          # keep the notebook / console quiet
        pass

    def _send(self, code, body, ctype):
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.endswith("/api/network"):
            self._send(200, json.dumps(network_json(STATE["net"])), "application/json")
        else:
            self._send(200, PAGE, "text/html; charset=utf-8")

    def do_POST(self):
        action = self.path.split("?")[0].rstrip("/").split("/")[-1]
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            out = handle_api(action, data)
            self._send(200, json.dumps(out), "application/json")
        except (NetworkError, ValueError) as e:
            self._send(400, json.dumps({"error": str(e)}), "application/json")


def start_server(port=8000, host="0.0.0.0", allow_fallback=True):
    """Start the HTTP server in a background thread.

    Local use can try the next ports if 8000 is busy. Hosting platforms must
    bind to the exact PORT they provide, so they use allow_fallback=False.
    """
    if SERVER["httpd"] is not None:
        return SERVER["httpd"].server_address[1]
    ports = range(port, port + 20) if allow_fallback else (port,)
    last_error = None
    for p in ports:
        try:
            httpd = ThreadingHTTPServer((host, p), Handler)
            break
        except OSError as exc:
            last_error = exc
    else:
        raise OSError("Could not bind HTTP server on port " + str(port)) from last_error
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    SERVER["httpd"] = httpd
    return httpd.server_address[1]


def stop_server():
    if SERVER["httpd"] is not None:
        httpd = SERVER["httpd"]
        SERVER["httpd"] = None
        httpd.shutdown()
        httpd.server_close()


def run_in_colab(port=8000):
    """Start the server inside Colab and show a link that opens it in a new tab."""
    p = start_server(port)
    try:
        from google.colab import output
        output.serve_kernel_port_as_window(p, path="/")
        print("Click the link above to open the GUI in a new browser tab.")
        try:
            url = output.eval_js("google.colab.kernel.proxyPort(" + str(p) + ")")
            print("Or open this address in a new tab: " + url)
        except Exception:
            pass
    except ImportError:
        print("Not on Colab - open http://localhost:" + str(p) + " in your browser.")
    return p


# ---------------------------------------------------------------------- #
# the web page (HTML + CSS + JavaScript)
# ---------------------------------------------------------------------- #
PAGE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SOC Lateral Movement Analyzer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f4f3ef; --surface:#ffffff; --surface-2:#f8f7f4; --line:#e4e1d9; --line-2:#d3cfc4;
  --ink:#16181d; --ink-2:#5b5f68; --ink-3:#8d919a;
  --ucs:#0e7c6b; --ucs-soft:#d9f0eb; --bfs:#d9822b; --bfs-soft:#fbead6;
  --start:#e5484d; --target:#3e63dd; --scope:#f5c242; --scope-soft:#fdf3d4; --visit:#8e4ec6;
  --edge:#c9c5ba; --map:#fbfaf7; --dot:#e2ded4; --shadow:0 1px 2px rgba(20,20,20,.04),0 8px 24px rgba(20,20,20,.06);
  --fh:"Space Grotesk",system-ui,sans-serif; --fb:"Inter",system-ui,sans-serif; --fm:"JetBrains Mono",ui-monospace,monospace;
}
[data-theme=dark]{
  --bg:#0e1013; --surface:#16191e; --surface-2:#1b1f25; --line:#262b33; --line-2:#333944;
  --ink:#eceef1; --ink-2:#a3a9b3; --ink-3:#6c737e;
  --ucs:#2bc4a8; --ucs-soft:#12332d; --bfs:#f0a04b; --bfs-soft:#3a2a16;
  --start:#ff6369; --target:#7b9bff; --scope:#f5c242; --scope-soft:#3a3118; --visit:#b685ff;
  --edge:#39404b; --map:#121519; --dot:#20252c; --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 24px rgba(0,0,0,.35);
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 var(--fb);transition:background .25s,color .25s}
button,select,input{font:inherit;color:inherit}

/* ---------- top bar ---------- */
.top{display:flex;align-items:center;gap:16px;padding:18px 28px}
.brand{display:flex;align-items:center;gap:12px}
.mark{width:38px;height:38px;border-radius:11px;background:var(--ink);display:grid;place-items:center}
.mark svg{width:20px;height:20px}
.brand h1{font:700 18px/1.1 var(--fh);margin:0;letter-spacing:-.01em}
.brand p{margin:2px 0 0;color:var(--ink-3);font-size:12.5px}
.chips{margin-left:auto;display:flex;gap:8px;align-items:center}
.chip{display:flex;align-items:center;gap:7px;padding:6px 11px;border:1px solid var(--line);background:var(--surface);border-radius:999px;font-size:12.5px;color:var(--ink-2)}
.chip b{font:700 13px var(--fm);color:var(--ink)}
.chip.crit b{color:var(--start)}
.icon-btn{width:36px;height:36px;border-radius:10px;border:1px solid var(--line);background:var(--surface);cursor:pointer;display:grid;place-items:center}
.icon-btn:hover{border-color:var(--line-2)}

/* ---------- layout ---------- */
.wrap{display:grid;grid-template-columns:300px 1fr;gap:18px;padding:0 28px 28px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow)}
.side{display:flex;flex-direction:column;gap:14px}
.sec{padding:16px}
.eyebrow{font:600 11px var(--fb);letter-spacing:.09em;text-transform:uppercase;color:var(--ink-3);margin:0 0 10px}
.field{position:relative}
.field select{width:100%;appearance:none;padding:11px 34px 11px 32px;border-radius:10px;border:1px solid var(--line);background:var(--surface-2);font-weight:600;cursor:pointer}
.field select:focus{outline:2px solid var(--target);outline-offset:1px}
.field .dot{position:absolute;left:12px;top:50%;width:10px;height:10px;border-radius:50%;transform:translateY(-50%)}
.field::after{content:"";position:absolute;right:14px;top:50%;width:7px;height:7px;border-right:2px solid var(--ink-3);border-bottom:2px solid var(--ink-3);transform:translateY(-70%) rotate(45deg);pointer-events:none}
.field small{display:block;color:var(--ink-3);font-size:11.5px;margin:0 0 5px 2px}
.swap{display:flex;justify-content:center;margin:6px 0}
.swap button{border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:3px 10px;cursor:pointer;color:var(--ink-2);font-size:12px}
.swap button:hover{color:var(--ink)}
.seg{display:grid;grid-template-columns:1fr 1fr;background:var(--surface-2);border:1px solid var(--line);border-radius:11px;padding:3px;gap:3px}
.seg button{border:0;background:transparent;border-radius:8px;padding:8px 6px;cursor:pointer;text-align:left}
.seg button b{display:block;font:700 13px var(--fh)}
.seg button span{font-size:11.5px;color:var(--ink-3)}
.seg button{border:1.5px solid transparent}
.seg button.on{background:var(--surface);box-shadow:0 1px 3px rgba(0,0,0,.08)}
.seg button.on[data-alg=UCS]{border-color:var(--ucs);background:var(--ucs-soft)}
.seg button.on[data-alg=BFS]{border-color:var(--bfs);background:var(--bfs-soft)}
.seg button:not(.on):hover{background:var(--surface)}
.seg button.on[data-alg=UCS] b{color:var(--ucs)} .seg button.on[data-alg=BFS] b{color:var(--bfs)}
.run{width:100%;margin-top:12px;border:0;border-radius:11px;padding:12px;background:var(--ink);color:var(--bg);font:700 14px var(--fh);cursor:pointer;display:flex;justify-content:center;gap:8px;align-items:center}
.run:hover{opacity:.9}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}
.ghost{border:1px solid var(--line);background:var(--surface);border-radius:10px;padding:9px 8px;cursor:pointer;font-weight:600;font-size:13px;display:flex;align-items:center;gap:7px;justify-content:center}
.ghost:hover{border-color:var(--line-2);background:var(--surface-2)}
.ghost i{width:8px;height:8px;border-radius:2px;display:inline-block}
.drop{display:block;border:1.5px dashed var(--line-2);border-radius:12px;padding:14px;text-align:center;cursor:pointer;color:var(--ink-2);font-size:12.5px;background:var(--surface-2)}
.drop:hover,.drop.over{border-color:var(--target);color:var(--ink)}
.drop b{color:var(--ink)} .drop input{display:none}
.link{background:none;border:0;color:var(--ink-2);font-size:12.5px;cursor:pointer;margin-top:8px;padding:0;text-decoration:underline;text-underline-offset:3px}

/* ---------- map ---------- */
.main{display:flex;flex-direction:column;gap:18px;min-width:0}
.mapcard{position:relative;overflow:hidden}
.maphead{display:flex;align-items:center;justify-content:space-between;padding:14px 18px;border-bottom:1px solid var(--line)}
.maphead h2{font:600 15px var(--fh);margin:0}
.status{font-size:12.5px;color:var(--ink-2);display:flex;align-items:center;gap:8px}
.status::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--ucs)}
.status.err{color:var(--start)} .status.err::before{background:var(--start)}
.map{background-color:var(--map);background-image:radial-gradient(var(--dot) 1.2px,transparent 1.2px);background-size:22px 22px}
svg{width:100%;height:auto;display:block}
.legend{position:absolute;left:16px;bottom:14px;display:flex;flex-wrap:wrap;gap:12px;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:7px 12px;font-size:11.5px;color:var(--ink-2)}
.legend span{display:flex;align-items:center;gap:6px}
.legend i{width:16px;height:3px;border-radius:2px;display:inline-block}
.legend i.sq{width:10px;height:10px;border-radius:3px}
.node{cursor:pointer} .node:hover .shape{stroke-width:3}
@keyframes pulse{0%{r:26;opacity:.55}100%{r:42;opacity:0}}
.pulse{animation:pulse 1.8s ease-out infinite}
.flow{stroke-dasharray:10 8;animation:dash 1.2s linear infinite}
@keyframes dash{to{stroke-dashoffset:-36}}

/* ---------- results ---------- */
.results{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px}
.res{padding:16px 18px}
.res .head{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.tag{font:700 12px var(--fm);padding:4px 9px;border-radius:7px}
.tag.UCS{background:var(--ucs-soft);color:var(--ucs)} .tag.BFS{background:var(--bfs-soft);color:var(--bfs)}
.res .head span{color:var(--ink-3);font-size:12.5px}
.best{margin-left:auto;font-size:11.5px;font-weight:600;color:var(--ucs);background:var(--ucs-soft);padding:3px 8px;border-radius:999px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.kpi{background:var(--surface-2);border:1px solid var(--line);border-radius:11px;padding:10px}
.kpi small{display:block;color:var(--ink-3);font-size:11px;margin-bottom:3px}
.kpi b{font:700 20px var(--fm);letter-spacing:-.02em}
.kpi b em{font-style:normal;font-size:11px;color:var(--ink-3);font-weight:500;margin-left:2px}
.path{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:12px}
.path .hop{font:600 12px var(--fm);padding:5px 9px;border-radius:8px;border:1px solid var(--line);background:var(--surface)}
.path .arr{color:var(--ink-3);font-size:12px}
.path .hop.first{border-color:var(--start);color:var(--start)} .path .hop.last{border-color:var(--target);color:var(--target)}
.none{color:var(--start);font-weight:600;margin-top:12px}
.insight{padding:14px 18px;display:flex;gap:12px;align-items:flex-start}
.insight .ic{width:30px;height:30px;border-radius:9px;background:var(--surface-2);border:1px solid var(--line);display:grid;place-items:center;flex:none;font-size:15px}
.insight p{margin:0;color:var(--ink-2)} .insight p b{color:var(--ink)}
.empty{padding:28px;text-align:center;color:var(--ink-3)}
.scopebar{height:8px;border-radius:99px;background:var(--surface-2);border:1px solid var(--line);overflow:hidden;margin:10px 0 4px}
.scopebar div{height:100%;background:var(--scope)}
.pills{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.pill{font:600 12px var(--fm);padding:4px 9px;border-radius:999px;background:var(--surface-2);border:1px solid var(--line)}
.pill.c{border-color:var(--start);color:var(--start)} .pill.off{color:var(--ink-3);text-decoration:line-through}

.toast{position:fixed;right:24px;bottom:24px;background:var(--ink);color:var(--bg);padding:12px 16px;border-radius:12px;box-shadow:var(--shadow);max-width:380px;transform:translateY(20px);opacity:0;transition:.25s;pointer-events:none;font-size:13px}
.toast.show{transform:none;opacity:1}
.toast b{color:var(--start)}
@media (max-width:960px){.wrap{grid-template-columns:1fr}.chips .chip:not(.crit){display:none}}
</style></head><body>

<header class="top">
  <div class="brand">
    <div class="mark"><svg viewBox="0 0 24 24" fill="none"><path d="M12 2l8 3v6c0 5-3.4 9.3-8 11-4.6-1.7-8-6-8-11V5l8-3z" stroke="var(--bg)" stroke-width="2"/><circle cx="12" cy="11" r="2.2" fill="var(--bg)"/></svg></div>
    <div><h1>Lateral Movement Analyzer</h1><p>SOC attack-path simulation · BFS &amp; UCS</p></div>
  </div>
  <div class="chips">
    <div class="chip" id="c-name">Default network</div>
    <div class="chip"><b id="c-dev">0</b> devices</div>
    <div class="chip"><b id="c-edge">0</b> links</div>
    <div class="chip crit"><b id="c-crit">0</b> critical</div>
    <button class="icon-btn" id="theme" title="Light / dark"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
  </div>
</header>

<div class="wrap">
  <aside class="side">
    <div class="card sec">
      <p class="eyebrow">Scenario</p>
      <div class="field"><small>Compromised device</small><span class="dot" style="background:var(--start);top:calc(50% + 9px)"></span><select id="start"></select></div>
      <div class="swap"><button onclick="swapDevices()" title="Swap">&#8645; swap</button></div>
      <div class="field"><small>Target device</small><span class="dot" style="background:var(--target);top:calc(50% + 9px)"></span><select id="goal"></select></div>
    </div>

    <div class="card sec">
      <p class="eyebrow">Algorithm</p>
      <div class="seg">
        <button data-alg="UCS" class="on" onclick="setAlg('UCS')"><b>UCS</b><span>lowest total cost</span></button>
        <button data-alg="BFS" onclick="setAlg('BFS')"><b>BFS</b><span>fewest hops</span></button>
      </div>
      <button class="run" onclick="findPath()">Find attack path <span>&#8594;</span></button>
      <div class="grid2">
        <button class="ghost" onclick="comparePaths()"><i style="background:var(--bfs)"></i><i style="background:var(--ucs);margin-left:-5px"></i>Compare</button>
        <button class="ghost" onclick="attackScope()"><i style="background:var(--scope)"></i>Attack scope</button>
        <button class="ghost" onclick="animateSearch()"><i style="background:var(--visit)"></i>Animate</button>
        <button class="ghost" onclick="clearAll()">Clear</button>
      </div>
    </div>

    <div class="card sec">
      <p class="eyebrow">Network</p>
      <label class="drop" id="drop"><input type="file" id="file" accept=".txt"><b>Drop a network .txt</b><br>or click to choose a file</label>
      <button class="link" onclick="api('reset').then(setNetwork)">Reset to default network</button>
    </div>
  </aside>

  <main class="main">
    <div class="card mapcard">
      <div class="maphead"><h2 id="maptitle">Network map</h2><div class="status" id="status">Ready</div></div>
      <div class="map"><svg id="svg" viewBox="0 0 900 540"></svg></div>
      <div class="legend">
        <span><i style="background:var(--ucs)"></i>UCS path</span>
        <span><i style="background:var(--bfs)"></i>BFS path</span>
        <span><i class="sq" style="background:var(--scope)"></i>Reachable</span>
        <span><i class="sq" style="background:var(--visit)"></i>Checked</span>
        <span>&#9733; critical</span>
        <span style="color:var(--ink-3)">click = start · shift/right-click = target</span>
      </div>
    </div>
    <div id="out"><div class="card empty">Pick a compromised device and a target, then press <b>Find attack path</b>.</div></div>
  </main>
</div>
<div class="toast" id="toast"></div>

<script>
const TYPE_COL={PC:"#64748b",DC:"#8e4ec6",FS:"#d9822b",DB:"#e5484d",WEB:"#3e63dd",MAIL:"#0e9aa7"};
let NET=null,POS={},EDGE_HL={},NODE_FILL={},VISITED=new Set(),TIMER=null,ALG="UCS",FLOW=false;
const base=location.pathname.endsWith("/")?location.pathname:location.pathname+"/";
const $=id=>document.getElementById(id);
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();

async function api(action,data={}){
  const r=await fetch(base+"api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const j=await r.json(); if(!r.ok) throw new Error(j.error||"Request failed"); return j;
}
function status(t,err){$("status").textContent=t;$("status").className="status"+(err?" err":"");}
function toast(msg){const t=$("toast");t.innerHTML="<b>Error</b> &nbsp;"+msg;t.classList.add("show");clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove("show"),4200);}
function out(html){$("out").innerHTML=html;}

function setNetwork(net){
  NET=net;stopAnim();reset();
  const ids=net.devices.map(d=>d.id);
  for(const s of [$("start"),$("goal")]) s.innerHTML=ids.map(i=>`<option>${i}</option>`).join("");
  const pcs=ids.filter(i=>i.startsWith("PC")),dcs=ids.filter(i=>i.startsWith("DC"));
  $("start").value=ids.includes("PC-01")?"PC-01":(pcs[0]||ids[0]);
  $("goal").value=dcs[0]||ids[ids.length-1];
  $("c-name").textContent=net.name;$("c-dev").textContent=ids.length;$("c-edge").textContent=net.edges.length;
  $("c-crit").textContent=net.devices.filter(d=>d.critical).length;
  layout();out('<div class="card empty">Pick a compromised device and a target, then press <b>Find attack path</b>.</div>');
  status("Network loaded");draw();
}
function layout(){
  const xs=NET.devices.map(d=>d.x),ys=NET.devices.map(d=>d.y);
  const a=Math.min(...xs),b=Math.max(...xs),c=Math.min(...ys),d=Math.max(...ys);
  const s=Math.min(760/Math.max(b-a,1),390/Math.max(d-c,1));
  const ox=(900-(b-a)*s)/2,oy=(500-(d-c)*s)/2;
  POS={};NET.devices.forEach(n=>POS[n.id]=[ox+(n.x-a)*s,oy+(n.y-c)*s]);
}
const key=(a,b)=>a<b?a+"|"+b:b+"|"+a;
function reset(){EDGE_HL={};NODE_FILL={};VISITED=new Set();FLOW=false;}

function draw(){
  const small=NET.devices.length>40,R=small?7:22,st=$("start").value,gl=$("goal").value;
  let h=`<defs><filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-opacity=".15"/></filter></defs>`;
  for(const e of NET.edges){
    const [x1,y1]=POS[e.a],[x2,y2]=POS[e.b],role=EDGE_HL[key(e.a,e.b)],c=role?css(role):null;
    if(c) h+=`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-opacity=".18" stroke-width="12" stroke-linecap="round"/>`;
    h+=`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c||css("--edge")}" stroke-width="${c?3.5:1.6}" stroke-linecap="round" ${c&&FLOW?'class="flow"':''}/>`;
    if(!small){const mx=(x1+x2)/2,my=(y1+y2)/2,w=String(e.cost).length*7+14;
      h+=`<rect x="${mx-w/2}" y="${my-10}" width="${w}" height="20" rx="10" fill="${css("--surface")}" stroke="${c||css("--line-2")}"/><text x="${mx}" y="${my+4}" fill="${c||css("--ink-2")}" font-family="JetBrains Mono,monospace" font-size="11" font-weight="700" text-anchor="middle">${e.cost}</text>`;}
  }
  for(const d of NET.devices){
    const [x,y]=POS[d.id],col=TYPE_COL[d.prefix]||"#64748b";
    let fill=NODE_FILL[d.id]||css("--surface"),stroke=col,sw=2,txt=col;
    if(NODE_FILL[d.id]==="off"){fill=css("--surface-2");stroke=css("--line-2");txt=css("--ink-3");}
    else if(NODE_FILL[d.id]==="scope"){fill=css("--scope");stroke=css("--scope");txt="#3b2f00";}
    if(VISITED.has(d.id)&&d.id!==st){fill=css("--visit");stroke=css("--visit");txt="#fff";}
    const isS=d.id===st,isT=d.id===gl;
    h+=`<g class="node" data-id="${d.id}"><title>${d.id} · ${d.type}${d.critical?" · critical":""}</title>`;
    if(isS&&!small) h+=`<circle cx="${x}" cy="${y}" r="26" fill="none" stroke="${css("--start")}" stroke-width="2" class="pulse"/>`;
    if(isT&&!small) h+=`<circle cx="${x}" cy="${y}" r="${R+7}" fill="none" stroke="${css("--target")}" stroke-width="2" stroke-dasharray="4 4"/>`;
    h+=`<rect class="shape" x="${x-R}" y="${y-R}" width="${2*R}" height="${2*R}" rx="${small?3:12}" fill="${fill}" stroke="${isS?css("--start"):isT?css("--target"):stroke}" stroke-width="${isS||isT?3:sw}" filter="url(#sh)"/>`;
    if(!small){
      h+=`<text x="${x}" y="${y+4}" fill="${txt}" font-family="Space Grotesk,sans-serif" font-size="${d.prefix.length>2?10:11.5}" font-weight="700" text-anchor="middle">${d.prefix}</text>`;
      h+=`<text x="${x}" y="${y+R+17}" fill="${css("--ink")}" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="700" text-anchor="middle">${d.id}</text>`;
      if(d.critical) h+=`<circle cx="${x+R}" cy="${y-R}" r="8" fill="${css("--start")}"/><text x="${x+R}" y="${y-R+3.5}" fill="#fff" font-size="10" text-anchor="middle">&#9733;</text>`;
      if(isS) h+=`<text x="${x}" y="${y-R-14}" fill="${css("--start")}" font-size="10" font-weight="700" letter-spacing=".08em" text-anchor="middle">COMPROMISED</text>`;
      else if(isT) h+=`<text x="${x}" y="${y-R-14}" fill="${css("--target")}" font-size="10" font-weight="700" letter-spacing=".08em" text-anchor="middle">TARGET</text>`;
    }
    h+=`</g>`;
  }
  $("svg").innerHTML=h;
  document.querySelectorAll(".node").forEach(g=>{
    g.onclick=ev=>{(ev.shiftKey?$("goal"):$("start")).value=g.dataset.id;draw();status((ev.shiftKey?"Target":"Start")+" → "+g.dataset.id);};
    g.oncontextmenu=ev=>{ev.preventDefault();$("goal").value=g.dataset.id;draw();status("Target → "+g.dataset.id);};
  });
}
function markPath(p,c){for(let i=0;i<p.length-1;i++) EDGE_HL[key(p[i],p[i+1])]=c;}
function stopAnim(){if(TIMER){clearTimeout(TIMER);TIMER=null;}}
function clearAll(){stopAnim();reset();out('<div class="card empty">Highlights cleared.</div>');status("Ready");$("maptitle").textContent="Network map";draw();}
function setAlg(a){ALG=a;document.querySelectorAll(".seg button").forEach(b=>b.classList.toggle("on",b.dataset.alg===a));}
function swapDevices(){const s=$("start").value;$("start").value=$("goal").value;$("goal").value=s;draw();}
function q(){return {start:$("start").value,goal:$("goal").value,alg:ALG};}
async function guarded(fn){try{await fn();}catch(e){status(e.message,true);toast(e.message);}}

function pathChips(p){return '<div class="path">'+p.map((n,i)=>`${i?'<span class="arr">&#8594;</span>':''}<span class="hop ${i===0?'first':i===p.length-1?'last':''}">${n}</span>`).join("")+'</div>';}
function resCard(r,best,sub){
  return `<div class="card res"><div class="head"><span class="tag ${r.algorithm}">${r.algorithm}</span><span>${sub}</span>${best?'<span class="best">cheapest</span>':''}</div>
  <div class="kpis"><div class="kpi"><small>Total cost</small><b>${r.found?r.cost:"–"}</b></div>
  <div class="kpi"><small>Hops</small><b>${r.found?r.hops:"–"}</b></div>
  <div class="kpi"><small>States checked</small><b>${r.states}</b></div>
  <div class="kpi"><small>Runtime</small><b>${r.runtime.toFixed(3)}<em>ms</em></b></div></div>
  ${r.found?pathChips(r.path):'<div class="none">No path found — the target is in a separate network segment.</div>'}</div>`;
}
function insight(icon,html){return `<div class="card insight"><div class="ic">${icon}</div><p>${html}</p></div>`;}
const SUB={UCS:"lowest total cost",BFS:"fewest connections"};

function findPath(){guarded(async()=>{
  const p=q(),r=(await api("find",p)).results[0];
  stopAnim();reset();if(r.found){markPath(r.path,r.algorithm==="UCS"?"--ucs":"--bfs");FLOW=true;}
  $("maptitle").textContent=`${r.algorithm}: ${p.start} → ${p.goal}`;
  out(`<div class="results">${resCard(r,false,SUB[r.algorithm])}</div>`);
  status(r.found?`Path found · cost ${r.cost}`:"No path found");draw();});}

function comparePaths(){guarded(async()=>{
  const p=q(),[b,u]=(await api("compare",p)).results;
  stopAnim();reset();
  if(b.found){markPath(b.path,"--bfs");markPath(u.path,"--ucs");}
  $("maptitle").textContent=`BFS vs UCS: ${p.start} → ${p.goal}`;
  let msg;
  if(!b.found) msg=`Neither algorithm can reach <b>${p.goal}</b> from <b>${p.start}</b>: they are not connected.`;
  else if(b.path.join()===u.path.join()) msg=`Both algorithms choose <b>the same path</b> (cost ${u.cost}). BFS gets there checking fewer states (${b.states} vs ${u.states}).`;
  else msg=`UCS finds a route <b>${b.cost-u.cost} cost units cheaper</b> (${u.cost} vs ${b.cost}) by taking ${u.hops} hops instead of ${b.hops}. The price: it checks <b>${u.states}</b> states vs <b>${b.states}</b> for BFS.`;
  out(insight("&#9878;",msg)+`<div class="results" style="margin-top:18px">${resCard(u,b.found&&u.cost<b.cost,SUB.UCS)}${resCard(b,false,SUB.BFS)}</div>`);
  status("Comparison done");draw();});}

function attackScope(){guarded(async()=>{
  const s=await api("scope",q());
  stopAnim();reset();
  for(const d of NET.devices){if(s.reachable.includes(d.id)) NODE_FILL[d.id]="scope";else if(d.id!==s.start) NODE_FILL[d.id]="off";}
  for(const e of NET.edges){const A=s.reachable.includes(e.a)||e.a===s.start,B=s.reachable.includes(e.b)||e.b===s.start;if(A&&B) EDGE_HL[key(e.a,e.b)]="--scope";}
  const total=NET.devices.length-1,pct=Math.round(100*s.reachable.length/Math.max(total,1));
  $("maptitle").textContent=`Attack scope from ${s.start}`;
  out(`<div class="card res"><div class="head"><span class="tag" style="background:var(--scope-soft);color:#9a6b00">SCOPE</span><span>breadth-first reachability</span></div>
    <div class="kpis"><div class="kpi"><small>Reachable</small><b>${s.reachable.length}<em>/ ${total}</em></b></div>
    <div class="kpi"><small>Exposure</small><b>${pct}<em>%</em></b></div>
    <div class="kpi"><small>Critical at risk</small><b style="color:var(--start)">${s.critical.length}</b></div>
    <div class="kpi"><small>Safe</small><b>${s.unreachable.length}</b></div></div>
    <div class="scopebar"><div style="width:${pct}%"></div></div>
    <div class="pills">${s.reachable.map(d=>`<span class="pill ${s.critical.includes(d)?'c':''}">${d} · ${s.hops[d]} hop${s.hops[d]>1?'s':''}</span>`).join("")}${s.unreachable.map(d=>`<span class="pill off">${d}</span>`).join("")}</div></div>`);
  status(`${s.reachable.length} device(s) reachable`);draw();});}

function animateSearch(){guarded(async()=>{
  const p=q(),r=(await api("find",p)).results[0],order=r.order;let i=0;
  stopAnim();reset();$("maptitle").textContent=`Animating ${r.algorithm}: ${p.start} → ${p.goal}`;
  const step=()=>{
    if(i<order.length){VISITED.add(order[i]);
      out(insight("&#9654;",`<b>${r.algorithm}</b> step ${i+1} of ${order.length}: checking <b>${order[i]}</b><br><span style="font-family:var(--fm);font-size:12.5px">${order.slice(0,i+1).join(" → ")}</span>`));
      status(`Step ${i+1} / ${order.length}`);draw();i++;TIMER=setTimeout(step,750);
    } else {TIMER=null;if(r.found){markPath(r.path,r.algorithm==="UCS"?"--ucs":"--bfs");FLOW=true;}
      out(`<div class="results">${resCard(r,false,"search finished")}</div>`);status(r.found?"Done · path found":"Done · no path");draw();}
  };step();});}

function loadFile(f){if(!f)return;f.text().then(text=>guarded(async()=>{setNetwork(await api("load",{text,name:f.name}));status("Loaded "+f.name);}));}
$("file").onchange=ev=>{loadFile(ev.target.files[0]);ev.target.value="";};
const drop=$("drop");
["dragenter","dragover"].forEach(t=>drop.addEventListener(t,e=>{e.preventDefault();drop.classList.add("over");}));
["dragleave","drop"].forEach(t=>drop.addEventListener(t,e=>{e.preventDefault();drop.classList.remove("over");}));
drop.addEventListener("drop",e=>loadFile(e.dataTransfer.files[0]));
$("start").onchange=$("goal").onchange=()=>draw();
$("theme").onclick=()=>{const h=document.documentElement;h.dataset.theme=h.dataset.theme==="dark"?"light":"dark";
  try{localStorage.setItem("soc-theme",h.dataset.theme);}catch(e){} if(NET) draw();};
try{const t=localStorage.getItem("soc-theme");if(t) document.documentElement.dataset.theme=t;}catch(e){}
fetch(base+"api/network").then(r=>r.json()).then(setNetwork).catch(e=>status("Cannot reach the server: "+e.message,true));
</script></body></html>"""


def main():
    """Run the dashboard locally or on a hosting platform."""
    is_hosted = bool(os.environ.get("PORT"))
    port = int(os.environ.get("PORT", "8000"))
    actual_port = start_server(
        port=port,
        host="0.0.0.0",
        allow_fallback=not is_hosted,
    )
    local_url = "http://127.0.0.1:" + str(actual_port)
    print("SOC Lateral Movement Dashboard is running.")
    print("Open: " + local_url)
    if not is_hosted and os.environ.get("OPEN_BROWSER", "1") != "0":
        threading.Timer(0.8, lambda: webbrowser.open(local_url)).start()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nStopping dashboard...")
        stop_server()


if __name__ == "__main__":
    main()
