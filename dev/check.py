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
    check("editor", page.evaluate("customElements.get('channel-niner-card').getConfigForm().schema.length"), lambda n: n >= 4)
    page.evaluate("c.remove()")
    page.wait_for_timeout(100)
    check("lets go when removed", page.evaluate("subs.size"), 0)

    page.evaluate("()=>{window.refuse=true;make()}")
    page.wait_for_timeout(1200)
    check("explains when not set up", text(".notice"), lambda t: "Devices & services" in t[0])
    page.evaluate("()=>{window.refuse=false;make({},true)}")
    page.wait_for_timeout(1500)
    check("dark", page.evaluate("c._dark && !!c._tiles"))
    page.evaluate("()=>{window.t0=Date.now();make({title:'Ships'},false,'channel-niner-ships-card')}")
    page.wait_for_timeout(2500)
    check("ships drawn", len(text(".craft")), 9)
    check("a passing ship is not quiet", page.evaluate("c._head.className"), "head")
    check("ships at rest come last", page.evaluate("c._aircraft.at(-1).still && !c._aircraft[0].still"))
    check("ship list", text(".row .main")[:2], ["Wind Sample", "5.0 knots"])
    check("ships are carried forward from when they were heard", page.evaluate("""()=>{const s=c._aircraft.find(a=>a.id==='1'),w=c._where(s,0);
      return Math.hypot((w.lat-s.lat)*69,(w.lon-s.lon)*52.4)/(14.2*1.15078/3600)}"""), lambda s: 55 < s < 70)
    check("and for three minutes, no longer, where the map does not tell", page.evaluate("""()=>[100,179,900].map(age=>{const s={...c._read({...sea().ships[0],heard:Date.now()/1000-age},c._home),since:0,error:[0,0]};
      s.fixed=Date.now()-s.seen*1000;const w=c._where(s,0);return Math.round(Math.hypot((w.lat-s.lat)*69,(w.lon-s.lon)*52.4)/(14.2*1.15078/3600)/10)*10})"""), lambda s: abs(s[0] - 100) < 15 and abs(s[1] - 180) < 15 and abs(s[2] - 180) < 15)
    check("ship on course", page.evaluate(off, "1"), lambda d: d < 1.2)
    page.wait_for_timeout(3000)
    check("and stays so", page.evaluate(off, "6"), lambda d: d < 1.2)
    page.evaluate("c._pick('1')")
    page.wait_for_timeout(300)
    check("ship details", " | ".join(text(".more > *")), lambda s: "Bound for New York" in s and "Flag: Bahamas" in s and "Heard 1 min ago" in s)
    page.evaluate("()=>{window.photo={image:'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7',link:'https://commons.wikimedia.org/x',title:'Example Star at sea',photographer:'A. <b>N</b>',license:'CC0',year:'2020'};c._photos.clear();c._pick('1');c._pick('1')}")
    page.wait_for_timeout(300)
    check("ship photo and its credit", page.evaluate("[c.shadowRoot.querySelector('.photo img')?.alt,c.shadowRoot.querySelector('.photo div')?.textContent]"),
          ["Example Star at sea", "Photo: A. <b>N</b> · 2020 · CC0 · Wikimedia Commons"])
    page.evaluate("()=>{window.photo.note='Sister ship <i>X</i>, not this ship';c._photos.clear();c._pick('1');c._pick('1')}")
    page.wait_for_timeout(300)
    check("a stand-in says so", page.evaluate("[...c.shadowRoot.querySelectorAll('.photo div')].map(d=>d.textContent)[0]"), "Sister ship <i>X</i>, not this ship")
    page.evaluate("()=>{log.length=0;c._pick('5')}")
    page.wait_for_timeout(100)
    check("small boats are not looked up", page.evaluate("log.filter(x=>x.includes('photo')).length"), 0)
    check("credits are links or plain text", page.evaluate("[...c.shadowRoot.querySelectorAll('.credit a')].map(a=>a.textContent).join()+'|'+c.shadowRoot.querySelectorAll('.credit b').length"), "Open Waters AIS,AISHub|0")
    check("ships at rest asked for", page.evaluate("asked.resting"), "large")
    page.evaluate("c.setConfig({resting:'none'})")
    page.wait_for_timeout(800)
    check("and as set", page.evaluate("[asked.resting,subs.size]"), ["none", 1])
    page.evaluate("pushSea({ships:[]})")
    page.wait_for_timeout(100)
    check("an empty sea", text(".empty"), ["No ships under way within 12 mi. 9 at rest, not shown."])
    page.evaluate("pushSea({ships:[],silent:true,calm:true,headline:'No ship reports',details:'Nothing has been heard from this area for 15 hours, so ships may be passing unseen.'})")
    page.wait_for_timeout(100)
    check("nobody listening", [text(".empty"), page.evaluate("c._head.textContent")], [["No ship reports from this area."], "No ship reportsNothing has been heard from this area for 15 hours, so ships may be passing unseen."])
    page.evaluate("()=>{c.setConfig({summary:false})}")
    page.wait_for_timeout(800)
    page.evaluate("pushSea({ships:[],silent:true,calm:true,headline:'No ship reports',details:'Nothing for <b>15</b> hours.'})")
    page.wait_for_timeout(100)
    check("and without a summary", text(".empty"), ["No ship reports from this area. Nothing for <b>15</b> hours."])
    check("ship editor", page.evaluate("""()=>{const F=customElements.get('channel-niner-ships-card').getConfigForm(),n=F.schema.flatMap(f=>f.schema??[f]).map(f=>f.name);
      return [n.join(),n.every(x=>F.computeLabel({name:x}))]}"""), ["title,rows,resting,height,summary,labels,photos,predict,tile_url", True])
    page.evaluate("()=>{window.refuse='ships_off';make({},false,'channel-niner-ships-card')}")
    page.wait_for_timeout(1200)
    check("explains when ships are off", text(".notice"), lambda t: "Also look for ships" in t[0])
    page.evaluate("()=>{window.refuse=false;make({center:[40.7,-73.9],center_name:'The Pier'})}")
    page.wait_for_timeout(1500)
    check("another middle", page.evaluate("[c._home,c._button.title,c._head.hidden]"), [[40.7, -73.9], "Recenter on The Pier", True])
    check("aircraft measured from there", page.evaluate("(()=>{const a=c._aircraft[0];return Math.abs(a.miles-Math.hypot((a.lat-40.7)*69.1,(a.lon+73.9)*52.4))})()"), lambda d: d < 0.1)
    page.evaluate("make({center:[40.7,-73.9]},false,'channel-niner-ships-card')")
    page.wait_for_timeout(1500)
    check("ships too, without the distance sent", page.evaluate("""()=>{pushSea({ships:sea().ships.map(({miles,bearing,...s})=>s)});const a=c._aircraft[0];
      return Math.abs(a.miles-Math.hypot((a.lat-40.7)*69.1,(a.lon+73.9)*52.4))}"""), lambda d: d < 0.1)
    check("shown in the list", " ".join(text(".end .sub")), lambda s: " mi " in s and "NaN" not in s)
    for wrong in ("'x'", "[1]", "[91,0]", "['1',2]"):
        page.evaluate(f"make({{center:{wrong}}})")
        check("not a middle: " + wrong, page.evaluate("c._middle"), None)
    check("both in the card picker", page.evaluate("customCards.map(x=>x.type)"), ["channel-niner-card", "channel-niner-ships-card"])
    # A shore 0.95 miles east of the middle, with more water behind the town.
    ring = lambda west, east: [[[west, 40.2], [east, 40.2], [east, 41.1], [west, 41.1], [west, 40.2]]]
    shore = {**STYLE, "sources": {**STYLE["sources"], "sea": {"type": "geojson", "data": {"type": "MultiPolygon", "coordinates": [ring(-74.4, -73.76), ring(-73.735, -73.4)]}}},
             "layers": [STYLE["layers"][0], {"id": "water", "type": "fill", "source": "sea", "paint": {"fill-color": "#9cf"}}]}
    coast = page.context.browser.new_page(viewport={"width": 396, "height": 1100}, device_scale_factor=2)
    coast.on("pageerror", lambda e: errors.append(str(e)))
    coast.route("**/tiles.openfreemap.org/styles/*", lambda r: r.fulfill(
        body=json.dumps(shore), content_type="application/json", headers={"access-control-allow-origin": "*"}))
    coast.goto(f"http://127.0.0.1:{server.server_port}/dev/harness.html")
    coast.wait_for_function("!!customElements.get('channel-niner-ships-card')")
    coast.evaluate("""()=>{const ago=(s)=>Date.now()/1000-s;
      window.fleet=()=>[S('dock','Docking','other',0.7,0,5.1,90,0,{heard:ago(300)}),S('open','Open Water','pleasure',-3,0,10,270,12,{heard:ago(400)}),
        S('berth','Leaving','passenger',1,2,6,270,20,{heard:ago(240)}),S('river','Uncharted','tug',1.8,-3,6,0,20,{heard:ago(240)}),S('away','Far Off','cargo',60,0,10,90,200,{heard:ago(400)})];
      extra={ships:fleet()};make({},false,'channel-niner-ships-card')}""")
    coast.wait_for_timeout(3000)
    east = "(id)=>{const s=c._aircraft.find(a=>a.id===id),w=c._where(s,0);return [(w.lon+73.7781)*52.4,Math.hypot((w.lat-s.lat)*69,(w.lon-s.lon)*52.4)/(s.speed*1.15078/3600)]}"
    check("coast: a ship coming in stops at the shore", coast.evaluate(east, "dock")[0], lambda x: 0.88 < x < 0.96)
    check("coast: and is drawn there", coast.evaluate(off, "dock"), lambda d: d < 1.2)
    check("coast: open water, on for longer", coast.evaluate(east, "open")[1], lambda t: abs(t - 403) < 15)
    check("coast: away from a berth the map has on land", coast.evaluate(east, "berth")[1], lambda t: abs(t - 243) < 15)
    check("coast: not up a street", coast.evaluate(east, "river")[1], 0)
    check("coast: out of sight, three minutes", coast.evaluate(east, "away")[1], lambda t: abs(t - 180) < 3)
    for zoom in (9, 13.5):
        coast.evaluate("z=>c._map.setView([40.6413,-73.77],z,{animate:false})", zoom)
        coast.wait_for_timeout(12000)
        check(f"coast: the same at zoom {zoom}", coast.evaluate(east, "dock")[0], lambda x: 0.85 < x < 0.97)
        check(f"coast: drawn there at zoom {zoom}", coast.evaluate(off, "dock"), lambda d: d < 1.2)
    check("coast: no guess while the map is being drawn", coast.evaluate("""()=>{c._map.setView([40.6413,-73.9],10,{animate:false});
      const open=c._aircraft.find(a=>a.id==='open'),now=c._reach(open);return [now??null,c._tiles.getMaplibreMap().loaded()]}"""), [None, False])
    coast.wait_for_timeout(1500)
    check("coast: and then right", coast.evaluate("c._aircraft.map(a=>[a.id,Math.round(c._reach(a)??-1)]).filter(([i])=>['open','river','berth'].includes(i)).sort().join()"), "berth,480,open,480,river,0")
    coast.evaluate("c._map.setView([40.6413,-73.77],13.5,{animate:false})")
    coast.wait_for_timeout(1500)
    coast.evaluate("()=>{const f=fleet();Object.assign(f[0],{lon:f[0].lon+0.0035,speed:0,heard:Date.now()/1000});pushSea({ships:f})}")
    coast.wait_for_timeout(11000)
    check("coast: a new report takes over", coast.evaluate(east, "dock")[0], lambda x: 0.86 < x < 0.9)
    coast.evaluate("c._recenter()")
    coast.wait_for_timeout(1500)
    print("      longest look at the map:", coast.evaluate("()=>{const t=performance.now();for(let i=0;i<20;i++)for(const s of c._aircraft)c._reach(s);return ((performance.now()-t)/20).toFixed(1)+' ms for '+c._aircraft.length}"))
    coast.evaluate("""()=>{extra={aircraft:[P('a1','UAL1','N1','B738','A3',0.8,0,900,90,140,{seen_pos:20,baro_rate:-700})]};make()}""")
    coast.wait_for_timeout(2500)
    check("coast: aircraft fly over land", coast.evaluate(east, "a1")[0], lambda x: x > 1.5)
    check("no errors", errors, [])
server.shutdown()
raise SystemExit(f"{len(failed)} failed" if failed else 0)
