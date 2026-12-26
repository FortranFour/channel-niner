"""Drives the card in headless Chromium. Run from the repository root.

pip install playwright && playwright install chromium && python dev/check.py
"""
import functools
import http.server
import json
import threading

from playwright.sync_api import sync_playwright

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(
    type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory="."))
threading.Thread(target=server.serve_forever, daemon=True).start()
STYLE = {"version": 8, "sources": {"home": {"type": "geojson", "data": {"type": "Point", "coordinates": [-73.7781, 40.6413]}}},
         "layers": [{"id": "b", "type": "background", "paint": {"background-color": "#eee"}},
                    {"id": "h", "type": "circle", "source": "home", "paint": {"circle-radius": 14, "circle-color": "#f0f"}}]}
failed = []


def check(name, got, want=True):
    good = want(got) if callable(want) else got == want
    print("ok  " if good else "FAIL", name, "" if good else got)
    if not good:
        failed.append(name)


with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 396, "height": 1100}, device_scale_factor=2)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/tiles.openfreemap.org/styles/*", lambda r: r.fulfill(
        body=json.dumps(STYLE), content_type="application/json", headers={"access-control-allow-origin": "*"}))
    page.goto(f"http://127.0.0.1:{server.server_port}/dev/harness.html")
    page.wait_for_function("!!customElements.get('channel-niner-card')")
    text = lambda s: page.evaluate("s=>[...c.shadowRoot.querySelectorAll(s)].map(e=>e.textContent)", s)
    off = """async(id)=>{const e=c._markers.get(id).getElement().firstElementChild.getBoundingClientRect(),w=c._where(c._aircraft.find(a=>a.id===id),0),
      q=c._map.latLngToContainerPoint([w.lat,w.lon]),b=c._mapEl.getBoundingClientRect();return Math.hypot(e.x+e.width/2-b.x-q.x,e.y+e.height/2-b.y-q.y)}"""

    page.evaluate("make()")
    page.wait_for_timeout(2500)
    check("vector map drawn", page.evaluate("!!c._tiles?._glMap && !c._pictures"))
    check("aircraft drawn", len(text(".craft")), 7)
    check("list is as long as asked", len(text(".row")), 5)
    check("the rest are counted", text(".rest")[0][:2], "+2")
    check("summary shown", text(".head b"), ["Low-altitude flight nearby"])
    check("miles", text(".end .sub")[0], lambda s: " mi " in s)
    check("kinds", sorted(page.evaluate("c._aircraft.map(a=>a.kind)")),
          sorted(["heavy", "prop", "copter", "airliner", "osprey", "bizjet", "twin"]))
    check("on course", page.evaluate(off, "a00001"), lambda d: d < 1.2)
    page.evaluate("()=>{const t=performance.now();while(performance.now()-t<1800);}")
    page.wait_for_timeout(100)
    check("on course after the page was busy", page.evaluate(off, "a00001"), lambda d: d < 1.2)

    page.evaluate("c._pick('a00001')")
    page.wait_for_timeout(400)
    details = " | ".join(text(".more > div"))
    check("route of the leg flown", details, lambda s: "Los Angeles (LAX) → New York (JFK)" in s and "Landing now" in s)
    page.evaluate("push({metric:true})")
    page.wait_for_timeout(200)
    check("kilometers", text(".end .sub")[0], lambda s: " km " in s)
    check("km/h in the details", " ".join(text(".more > div")), lambda s: "km/h" in s)

    before = page.evaluate("c._map.getZoom()")
    page.evaluate("push({range:30,near:12})")
    page.wait_for_timeout(300)
    check("map follows the range set", page.evaluate("c._map.getZoom()"), lambda z: z < before - 1)

    page.evaluate("page.style.paddingTop='4000px'")
    page.wait_for_timeout(400)
    check("stops listening off screen", page.evaluate("subs.size"), 0)
    page.evaluate("page.style.paddingTop='12px'")
    page.wait_for_timeout(400)
    check("listens again on screen", page.evaluate("subs.size"), 1)
    page.evaluate("subs.forEach(cb=>cb({ok:false,aircraft:[],stamp:null,center:[40.6413,-73.7781],range:10,near:5,metric:false}))")
    check("says so when positions stop", page.evaluate("!c._notice.hidden"))
    check("keeps the last positions a while", len(text(".row")), 5)
    page.evaluate("push()")
    check("and recovers", page.evaluate("c._notice.hidden"))

    page.evaluate("c.setConfig({rows:3,title:'Overhead',summary:false,labels:false})")
    page.wait_for_timeout(1500)
    check("settings change in place", [len(text(".row")), text(".title"), page.evaluate("c._head.hidden"), len(text(".name"))],
          [4 if page.evaluate("c._picked && !c._aircraft.slice(0,3).some(a=>a.id===c._picked)") else 3, ["Overhead"], True, page.evaluate("c._picked?1:0")])
    check("one subscription after that", page.evaluate("subs.size"), 1)
    flat = """()=>{const names=[],walk=(l)=>l.forEach(f=>f.schema?walk(f.schema):names.push(f.name));const F=customElements.get('channel-niner-card').getConfigForm();
      walk(F.schema);return {names,unlabeled:names.filter(n=>!F.computeLabel({name:n}))}}"""
    check("editor covers every setting", page.evaluate(flat), {"names": ["title", "summary", "rows", "height", "labels", "legend",
          "predict", "tile_url", "photos", "title_size", "title_weight", "corner_radius"], "unlabeled": []})
    page.evaluate("()=>{window.kept=c._map;c.setConfig({rows:3,title:'Up there',title_size:30,title_weight:'700',corner_radius:20,legend:false,summary:true,labels:false})}")
    check("appearance changes without a new map", page.evaluate("""()=>{const t=c.shadowRoot.querySelector('.title'),s=getComputedStyle(t);
      return [c._map===kept,t.textContent,s.fontSize,s.fontWeight,c._card.style.borderRadius,c._key.hidden,c._head.hidden]}"""),
          [True, "Up there", "30px", "700", "20px", True, False])
    page.evaluate("c.setConfig({rows:3,labels:false})")
    check("and goes back", page.evaluate("[c._title.hidden,c._title.style.fontSize,c._card.style.borderRadius,c._key.hidden]"), [True, "", "", False])
    page.evaluate("c.remove()")
    page.wait_for_timeout(100)
    check("lets go when removed", page.evaluate("subs.size"), 0)

    page.evaluate("()=>{window.refuse=true;make()}")
    page.wait_for_timeout(1200)
    check("explains when not set up", text(".notice"), lambda t: "Devices & services" in t[0])
    page.evaluate("()=>{window.refuse=false;make({},true)}")
    page.wait_for_timeout(1500)
    check("dark", page.evaluate("c._dark && !!c._tiles"))
    check("no errors", errors, [])
server.shutdown()
raise SystemExit(f"{len(failed)} failed" if failed else 0)
