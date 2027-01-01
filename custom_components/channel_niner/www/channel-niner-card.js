// Channel Niner card. https://github.com/FortranFour/channel-niner  MIT license.
//
// Two cards that share one map: the aircraft flying near home, and the ships on
// the water. The integration that comes with this file downloads the positions,
// once for every card and sensor, and more often while a card is on screen.
//
// Between downloads each one is moved along its reported speed, heading and
// turn. The whole path ahead is handed to the browser as one animation, so the
// motion stays even while the rest of the dashboard is busy, and it asks nothing
// of the network. The list and summary keep the reported positions.
//
// The map libraries (Leaflet, MapLibre GL and maplibre-gl-leaflet) are stored
// next to this file. The background is OpenFreeMap's; if it cannot be drawn,
// OpenStreetMap's pictures are used, and if those fail too, the aircraft and the
// list still show.
(() => {
  'use strict';
  const FOLDER = new URL('.', import.meta.url).href;
  const VERSION = new URL(import.meta.url).search; // Fetches the libraries that belong to this version.
  // Seen from above, nose up. size is the width on the map in pixels.
  const blades = (x, y, r, turn) => '<g transform="rotate(' + turn + ' ' + x + ' ' + y + ')"><circle cx="' + x + '" cy="' + y +
    '" r="' + r + '" opacity="0.22"/><path d="M' + (x - r) + ',' + y + 'H' + (x + r) + 'M' + x + ',' + (y - r) + 'V' + (y + r) +
    '" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/></g>';
  const shape = (d) => '<path d="' + d + '"/>';
  const KINDS = {
    prop: { name: 'Propeller', size: 21, art: shape('M8.4,1.8H15.6V3H13.1C13.5,3.8 13.6,4.8 13.6,6V7.4H22.2A0.8,0.8 0 0,1 23,8.2V10.4A0.8,0.8 0 0,1 22.2,11.2H13.5L12.8,18H15.9A0.6,0.6 0 0,1 16.5,18.6V20.4H12.6L12,21.8L11.4,20.4H7.5V18.6A0.6,0.6 0 0,1 8.1,18H11.2L10.5,11.2H1.8A0.8,0.8 0 0,1 1,10.4V8.2A0.8,0.8 0 0,1 1.8,7.4H10.4V6C10.4,4.8 10.5,3.8 10.9,3H8.4Z') },
    twin: { name: 'Twin propeller', size: 24, art: shape('M12,1C13.1,1 13.6,2.6 13.6,4.4V8.2H15.8V6.2H14.1V5.1H19.7V6.2H18V8.3L23.2,9V11.2L18,11.5V12.8H15.8V11.6L13.6,11.7L13,18.6L16.6,19.4V21.2L12.6,21L12,22.4L11.4,21L7.4,21.2V19.4L11,18.6L10.4,11.7L8.2,11.6V12.8H6V11.5L0.8,11.2V9L6,8.3V6.2H4.3V5.1H9.9V6.2H8.2V8.2H10.4V4.4C10.4,2.6 10.9,1 12,1Z') },
    bizjet: { name: 'Private jet', size: 21, art: shape('M12,0.8C12.9,1.6 13.3,3.4 13.3,5.4V9.6L21.8,15V16.8L13.3,14.6V15H15.6V18.6H13.6L13.4,19.4L16.8,21.6V23L12,22.2L7.2,23V21.6L10.6,19.4L10.4,18.6H8.4V15H10.7V14.6L2.2,16.8V15L10.7,9.6V5.4C10.7,3.4 11.1,1.6 12,0.8Z') },
    airliner: { name: 'Airliner', size: 25, art: shape('M12,0.6C13.2,0.6 13.8,2.4 13.8,4.2V8.2L16,9.6V7.6H18.2V11L23.2,14.2V16L13.8,13.2V18.4L16.8,20.8V22.2L12,21.2L7.2,22.2V20.8L10.2,18.4V13.2L0.8,16V14.2L5.8,11V7.6H8V9.6L10.2,8.2V4.2C10.2,2.4 10.8,0.6 12,0.6Z') },
    heavy: { name: 'Heavy airliner', size: 32, art: shape('M12,0.2C13.6,0.2 14.3,2.2 14.3,4.2V7.6L15.7,8.5V6.4H17.5V9.6L19.6,10.9V9H21.2V11.9L23.9,13.6V15.4L14.3,12.8V18.2L18.1,21V22.6L12,21.4L5.9,22.6V21L9.7,18.2V12.8L0.1,15.4V13.6L2.8,11.9V9H4.4V10.9L6.5,9.6V6.4H8.3V8.5L9.7,7.6V4.2C9.7,2.2 10.4,0.2 12,0.2Z') },
    fighter: { name: 'Military jet', size: 22, art: shape('M12,0.4L13.2,5.2L14.2,9L21.4,15.6V17.4L14.8,17L15.6,18.4L18.4,21V22.4L13.6,21.4L13,22.8H11L10.4,21.4L5.6,22.4V21L8.4,18.4L9.2,17L2.6,17.4V15.6L9.8,9L10.8,5.2Z') },
    copter: { name: 'Helicopter', size: 24, art: shape('M12,3.6C14,3.6 14.9,5.8 14.9,8.4C14.9,10.8 14,12.8 12.8,13.6L12.5,20H15V21.4H9V20H11.5L11.2,13.6C10,12.8 9.1,10.8 9.1,8.4C9.1,5.8 10,3.6 12,3.6Z') + blades(12, 8.6, 8.4, 45) },
    tandem: { name: 'Tandem-rotor helicopter', size: 30, art: shape('M12,2.6C13.6,2.6 14.3,3.8 14.3,5.4V19.4C14.3,20.8 13.4,21.6 12,21.6C10.6,21.6 9.7,20.8 9.7,19.4V5.4C9.7,3.8 10.4,2.6 12,2.6Z') + blades(12, 6, 5.8, 45) + blades(12, 18, 5.8, 45) },
    osprey: { name: 'Osprey tiltrotor', size: 30, art: shape('M12,2.4C13.5,2.4 14.1,4 14.1,5.8V8H19.6V11.2H14.1V15.6L13,19.4H16V18H17.2V22.4H16V21.2H8V22.4H6.8V18H8V19.4H11L9.9,15.6V11.2H4.4V8H9.9V5.8C9.9,4 10.5,2.4 12,2.4Z') + blades(5, 8.6, 4.9, 0) + blades(19, 8.6, 4.9, 0) },
  };
  // Type codes are the ICAO ones, such as C172, B738 or V22. First match wins.
  const TYPES = [
    ['osprey', /^(V22|B609|A609)$/],
    ['tandem', /^(H46|H47|B107)$/],
    ['copter', /^(R22|R44|R66|H60|S70|S76|S92|S61|S64|S65|H53S?|H53|H64|H500|H2|UH1Y?|HUCO|B0[567]|B06T|B105|B212|B222|B230|B407|B412|B42[79]|B430|B47G|B505|BK17|AS[356][0-9]|AS32|EC[0-9]{2}|EC?1[1-7][0-9]|EH10|A109|A119|A139|A149|A169|A189|MD52|MD60|EXPL|EN28|EN48|G2CA|LYNX|NH90|GAZL)$/],
    ['fighter', /^(F1[4-8]|F18[A-Z]|F22|F35|F4|F5|F104|T38|T45|A4|A10|AV8B?|HAR|HAWK|L39|L159|M346|MB33|B1|SB39|EUFI|RFAL|TOR)$/],
    ['heavy', /^(A124|A225|A30[0B6]|A3ST|A310|A33[0-9]|A34[0-9]|A35[0-9K]|A38[0-9]|B74[0-9SRD]|BLCF|B76[0-9]|B77[0-9LWX]|B78[0-9X]|B52|C17|C5|C5M|DC10|MD11|L101|IL[79]6|IL62|K35[ERT]|E3[A-Z]*|E6|VC10|DC8[0-9Q]|B70[0-9])$/],
    ['bizjet', /^(C25[0-9A-Z]|C5[0125][0-9A-Z]|C56[0-9X]|C65[0-9]|C68[0-9A]|C700|C750|CL[36][0-9]|GLEX|GL[5-8]T|GLF[2-6]|GA[4-8]C|G[12][0-9]{2}|GALX|ASTR|WW24|FA[125]0|FA[5-9]X|F900|F2TH|E35L|E5[05]P|E54[05]|E550|LJ[0-9]{2}|H25[A-C]|HA4T|PRM1|BE40|HDJT|EA50|SF50|PC24|MU30|SBR[12]|J328)$/],
    ['airliner', /^(A19N|A2[01]N|A31[89]|A32[01]|B46[1-3]|RJ[0-9]{2}|B71[27]|B72[0-9]|B73[0-9]|B3[789XJ]M|B75[23]|BCS[13]|MD[89][0-9]|DC9[0-9]?|CRJ[0-9X]|E13[0-9]|E14[05]|E45X|E1[79][0-9]|E75[LS]|E29[05]|F70|F100|P8|C919|AJ27|SU95)$/],
    ['twin', /^(BE(9[LT]|10|20|30|50|55|56|58|60|65|70|76|80|95|99|18)|B350|B190|PA(23|27|30|31|34|39|44)|PAY[1-4]|PA?ZT|C303|C310|C320|C33[567]|C340|C40[24]|C41[14]|C42[15]|C441|DA42|DA62|DH8[A-D]|DHC[4-7]|AT[47][0-9]|SW[234]|SF34|SB20|E110|E12[01]|D228|D328|MU2|P68|P180|AC[5-9][0-9A-Z]|AEST|C130|C30J|C160|A400|E2|C2|P3|C295|CN35|JS[34][0-9]|SH[37][036]|L410|F27|F50|DC3T?)$/],
  ];
  const WORDS = [
    ['osprey', /\bV-?22|OSPREY/i], ['tandem', /CHINOOK|SEA KNIGHT|\bCH-?4[67]/i],
    ['copter', /HELICOPTER|ROBINSON R|BLACK ?HAWK|SEA ?HAWK|EUROCOPTER|SUPER STALLION/i],
    ['bizjet', /GULFSTREAM|LEARJET|CITATION|CHALLENGER|FALCON|PHENOM|PRAETOR|LEGACY|HONDAJET|GLOBAL (EXPRESS|[5-8])/i],
  ];
  const BROADCAST = { A1: 'prop', A3: 'airliner', A4: 'airliner', A5: 'heavy', A6: 'fighter', A7: 'copter' };
  function kindOf(code, words, category, airline, speed) {
    const type = code.toUpperCase();
    const known = TYPES.find(([, test]) => test.test(type)) || WORDS.find(([, test]) => test.test(words));
    if (known) return known[0];
    // A listed type that none of these cover is nearly always a light aircraft.
    if (type) return category === 'A7' ? 'copter' : category === 'A5' ? 'heavy' : category === 'A3' ? 'airliner' : 'prop';
    return BROADCAST[category] || (airline || speed > 300 ? 'airliner' : category === 'A2' && speed > 200 ? 'bizjet' : 'prop');
  }
  const RADAR = 'M12,2A10,10 0 1,0 22,12H20A8,8 0 1,1 12,4V2M12,6A6,6 0 1,0 18,12H16A4,4 0 1,1 12,8V6M12,10A2,2 0 1,0 14,12L19.8,6.2L18.4,4.8L12.6,10.1A2,2 0 0,0 12,10Z';
  const LOCATE = 'M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M3.05,13H1V11H3.05C3.5,6.83 6.83,3.5 11,3.05V1H13V3.05C17.17,3.5 20.5,6.83 20.95,11H23V13H20.95C20.5,17.17 17.17,20.5 13,20.95V23H11V20.95C6.83,20.5 3.5,17.17 3.05,13M12,5A7,7 0 0,0 5,12A7,7 0 0,0 12,19A7,7 0 0,0 19,12A7,7 0 0,0 12,5Z';
  const LEVELS = [
    { below: 3000, color: '#ef6c00', text: 'Below 3,000 ft' },
    { below: 10000, color: '#0288d1', text: '3,000–10,000 ft' },
    { below: Infinity, color: '#5c6bc0', text: 'Above 10,000 ft' },
  ];
  const COMPASS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
  const compass = (degrees) => COMPASS[Math.round(degrees / 45) % 8];
  const number = (value) => (typeof value === 'number' && Number.isFinite(value) ? value : null);
  const text = (value) => (typeof value === 'string' ? value.trim() : '');
  const level = (feet) => LEVELS.find((item) => (feet ?? Infinity) < item.below) || LEVELS[2];

  const CSS = `
    :host { display: block; }
    ha-card { padding: 12px 0 10px; }
    .title { padding: 4px 16px 12px; font-size: var(--ha-card-header-font-size, 24px); line-height: 1.2;
      color: var(--ha-card-header-color, var(--primary-text-color)); }
    .head { display: grid; grid-template-columns: 40px minmax(0, 1fr); align-items: center; margin: 0 12px 12px;
      padding: 10px 12px 10px 4px; border-radius: 12px; background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.08); }
    .head svg { margin: 0 auto; color: var(--primary-color, #03a9f4); }
    .head.low svg { color: #ef6c00; }
    .head.quiet svg { color: var(--secondary-text-color); }
    .head b { display: block; font-size: 14px; line-height: 20px; font-weight: 500; }
    .head span { font-size: 12px; line-height: 17px; }
    .credit { padding: 2px 16px 0; font-size: 11px; color: var(--secondary-text-color); }
    .credit a { color: inherit; }
    .map { position: relative; isolation: isolate; height: 340px; margin: 0 12px; border-radius: 14px;
      overflow: hidden; background: var(--secondary-background-color, #e5e5e5); }
    #map { position: absolute; inset: 0; background: none; font: inherit; }
    .center { position: absolute; z-index: 1000; top: 10px; right: 10px; display: flex; align-items: center;
      gap: 6px; height: 40px; min-width: 40px; padding: 0 9px; border: none; border-radius: 20px; cursor: pointer;
      font: 500 13px/1 var(--ha-font-family-body, Roboto, sans-serif);
      background: var(--card-background-color, #fff); color: var(--primary-color, #03a9f4);
      box-shadow: 0 1px 5px rgba(0, 0, 0, 0.35); }
    .center span { display: none; padding-right: 4px; }
    .center.moved span { display: inline; }
    svg { display: block; flex: none; overflow: visible; fill: currentColor; }
    .notice { position: absolute; z-index: 1000; left: 10px; top: 10px; max-width: 60%; padding: 7px 10px;
      border-radius: 10px; font-size: 12px; background: var(--card-background-color, #fff);
      color: var(--primary-text-color); box-shadow: 0 1px 5px rgba(0, 0, 0, 0.3); }
    [hidden] { display: none !important; }
    .craft { display: flex; align-items: center; justify-content: center; }
    .craft svg { filter: drop-shadow(0 0 1.5px #fff) drop-shadow(0 0 1.5px #fff); }
    .craft.far svg { opacity: 0.6; }
    .craft.still svg { opacity: 0.75; }
    .craft.picked .ride { border-radius: 50%; background: rgba(255, 255, 255, 0.85); box-shadow: 0 0 0 2px currentColor; }
    .ride { display: flex; align-items: center; justify-content: center; width: 100%; height: 100%; will-change: transform; }
    .name .ride { display: block; }
    .glide .leaflet-marker-icon.craft, .glide .leaflet-tooltip.name { transition: transform 0.9s linear; }
    .leaflet-tooltip.name { --halo: var(--card-background-color, #fff); margin: 0; padding: 0; border: none;
      background: none; box-shadow: none; font-size: 10px; line-height: 12px; font-weight: 500;
      color: var(--primary-text-color); opacity: 0.85 !important;
      text-shadow: 0 0 2px var(--halo), 0 0 2px var(--halo), 0 0 3px var(--halo), 0 0 3px var(--halo); }
    .leaflet-tooltip.name.picked { font-size: 11px; font-weight: 700; opacity: 1 !important; }
    .leaflet-tooltip.name::before { display: none; }
    .home { box-sizing: border-box; border: 3px solid #fff; border-radius: 50%;
      background: var(--primary-color, #03a9f4); box-shadow: 0 0 4px rgba(0, 0, 0, 0.5); }
    .maplibregl-map { overflow: hidden; }
    .maplibregl-canvas { position: absolute; left: 0; top: 0; }
    .maplibregl-control-container, .maplibregl-canary { display: none; }
    .leaflet-control-zoom { display: none; }
    @media (hover: hover) and (pointer: fine) { .leaflet-control-zoom { display: block; } }
    .leaflet-bar.leaflet-control-zoom { border: none; border-radius: 10px; overflow: hidden; box-shadow: 0 1px 5px rgba(0, 0, 0, 0.35); }
    .leaflet-bar.leaflet-control-zoom a { background: var(--card-background-color, #fff); color: var(--primary-color, #03a9f4);
      border-color: var(--divider-color, #ddd); }
    .leaflet-bar.leaflet-control-zoom a.leaflet-disabled { opacity: 0.4; }
    .leaflet-control-attribution { font-size: 9px !important; opacity: 0.75;
      background: var(--card-background-color, #fff) !important; }
    .key { display: flex; flex-wrap: wrap; gap: 2px 14px; margin: 8px 16px 2px; font-size: 11px;
      color: var(--secondary-text-color); }
    .key i { display: inline-block; width: 8px; height: 8px; margin-right: 5px; border-radius: 50%; }
    .list { margin: 2px 12px 4px; }
    .row { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; width: 100%;
      min-height: 52px; padding: 5px 4px; border: none; border-radius: 10px; background: none; cursor: pointer;
      font: inherit; text-align: left; color: var(--primary-text-color); }
    .row.picked { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.09); }
    .row > div { min-width: 0; }
    .row > div:first-child { display: flex; justify-content: center; width: 32px; }
    .main { font-size: 14px; line-height: 20px; }
    .sub { font-size: 12px; line-height: 17px; color: var(--secondary-text-color); }
    .row .main { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .end .sub { white-space: nowrap; }
    .end { text-align: right; padding-left: 8px; }
    .more { padding: 0 8px 10px 44px; font-size: 12px; line-height: 18px; color: var(--secondary-text-color); }
    .more a { color: var(--primary-color); }
    .photo { width: fit-content; max-width: 100%; margin: 6px 0 4px; }
    .photo img { display: block; width: 200px; max-width: 100%; min-height: 100px; border-radius: 10px;
      background: var(--secondary-background-color, #e5e5e5); }
    .photo div { font-size: 11px; line-height: 16px; }
    .photo .note { padding-top: 2px; color: var(--primary-text-color); }
    .empty { padding: 12px 4px; font-size: 13px; color: var(--secondary-text-color); }
    .rest { padding: 4px 4px 6px 44px; font-size: 12px; color: var(--secondary-text-color); }
  `;

  // Leaflet's own version rounds to whole pixels, which shows at walking pace.
  const exact = (map, place) => map.project(place)._subtract(map.getPixelOrigin());

  // One shared copy of the map library, kept out of other cards' way.
  let library;
  const loadLibrary = () => {
    library ??= new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = FOLDER + 'leaflet.js' + VERSION;
      script.onload = () => resolve(window.L.noConflict());
      script.onerror = () => { library = undefined; reject(new Error('map library')); };
      document.head.append(script);
    });
    return library;
  };

  // The background map is drawn by a second library, loaded once when first needed.
  let painter;
  const loadPainter = (L) => {
    const add = (file) => new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = FOLDER + file + VERSION;
      script.onload = resolve;
      script.onerror = () => reject(new Error(file));
      document.head.append(script);
    });
    painter ??= (async () => {
      if (!window.maplibregl) await add('maplibre-gl.js');
      const other = window.L; // The connector looks for Leaflet under this name.
      window.L = L;
      try { await add('leaflet-maplibre-gl.js'); } finally {
        if (other === undefined) delete window.L; else window.L = other;
      }
    })().catch((error) => { painter = undefined; throw error; });
    return painter;
  };
  const styles = {};
  const loadStyle = (name) => {
    styles[name] ??= fetch('https://tiles.openfreemap.org/styles/' + name, { referrerPolicy: 'no-referrer' })
      .then((reply) => { if (!reply.ok) throw new Error('map style'); return reply.json(); })
      .then((style) => {
        // Road numbers and names compete with the aircraft; places stay.
        style.layers = style.layers.filter((layer) => !(layer.type === 'symbol' && /shield|highway|road/i.test(layer.id)));
        // Quieter place names, and freeways that show.
        const dark = name === 'dark';
        for (const layer of style.layers) {
          if (layer.type === 'symbol' && layer.layout?.['text-field']) {
            layer.paint = { ...layer.paint, 'text-halo-color': dark ? '#0c0c0c' : '#ffffff',
              'text-color': layer.id.includes('water') ? (dark ? '#5f7383' : '#8496a3') : dark ? '#8d949b' : '#7b828a' };
          } else if (layer.type === 'line' && /motorway.*inner/.test(layer.id)) {
            layer.paint = { ...layer.paint, 'line-color': dark ? '#3b3f44' : '#c3c9cf' };
          }
        }
        return style;
      }).catch((error) => { delete styles[name]; throw error; });
    return styles[name];
  };

  const element = (tag, className, content) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (content !== undefined) el.textContent = content;
    return el;
  };
  const icon = (path, size, turn = 0) =>
    '<svg viewBox="0 0 24 24" width="' + size + '" height="' + size + '" style="transform:rotate(' +
    Number(turn) + 'deg)">' + (path[0] === '<' ? path : '<path d="' + path + '"/>') + '</svg>';

  const lower = (word) => word[0] + word.slice(1).toLowerCase();
  // "BOEING 737 MAX 8" -> "Boeing 737 Max 8"; codes such as "CRJ" stay.
  const modelName = (value) => text(value).replace(/[A-Z]{4,}|MAX/g, lower);
  // "COUNTY OF SAN DIEGO" -> "County of San Diego"; company endings are dropped.
  const operatorName = (value) => text(value).replace(/[ ,]+(INC|CO|CORP|LLC|LTD|LP)\.?$/i, '')
    .replace(/[A-Z]{3,}/g, lower).replace(/ (OF|AND|THE|The|And)(?= )/g, (word) => word.toLowerCase());
  // Owners are named only for airline flights and public agencies, since the
  // registry lists private people too.
  const AIRLINE = /^[A-Z]{3}[0-9][A-Z0-9]{0,4}$/;
  const AGENCY = /\b(COUNTY|CITY|STATE|POLICE|SHERIFF|UNITED STATES|US|AIR FORCE|NAVY|MARINE|ARMY|COAST GUARD|DEPARTMENT|DEPT|HOSPITAL|AIR METHODS)\b/i;

  const LONGEST = 40; // Seconds an aircraft is carried forward without news.
  const AHEAD = 45000; // Milliseconds of path given to the browser at a time.
  const EASE = 10000; // Milliseconds over which a wrong guess is put right.

  // Where an aircraft should be at a given moment, and which way it points.
  function predict(item, moment) {
    const left = Math.max(0, 1 - (moment - item.since) / EASE);
    let lat = item.lat + item.error[0] * left;
    let lon = item.lon + item.error[1] * left;
    let track = item.track ?? 0;
    const seconds = Math.min(item.longest ?? LONGEST, Math.max(0, (moment - item.fixed) / 1000));
    if (item.speed && item.track !== null && seconds) {
      const rad = Math.PI / 180;
      const turning = item.turn ? Math.min(seconds, 15) : seconds; // Turns are not assumed to last.
      const step = item.speed / 3600 / 60; // Degrees of latitude per second.
      const end = track + item.turn * turning;
      const middle = (track + end) / 2 * rad;
      const half = item.turn * turning * rad / 2;
      const chord = step * turning * (half ? Math.sin(half) / half : 1);
      const rest = step * (seconds - turning);
      lat += chord * Math.cos(middle) + rest * Math.cos(end * rad);
      lon += (chord * Math.sin(middle) + rest * Math.sin(end * rad)) / Math.cos(item.lat * rad);
      track = end;
    }
    return { lat, lon, track };
  }

  // Who flies it, from the three letters that start a flight number. The registry
  // gives the legal owner instead, often a bank that leases the aircraft out.
  const AIRLINES = {
    AAL: 'American Airlines', AAY: 'Allegiant Air', ABX: 'ABX Air', ACA: 'Air Canada', AFR: 'Air France', AMX: 'Aeromexico',
    ASA: 'Alaska Airlines', ASH: 'Mesa Airlines', ATN: 'Air Transport International', BAW: 'British Airways',
    CKS: 'Kalitta Air', CMP: 'Copa Airlines', CPA: 'Cathay Pacific', DAL: 'Delta Air Lines', DLH: 'Lufthansa',
    EDV: 'Endeavor Air', EJA: 'NetJets', ENY: 'Envoy Air', FDX: 'FedEx', FFT: 'Frontier Airlines', GTI: 'Atlas Air',
    HAL: 'Hawaiian Airlines', JAL: 'Japan Airlines', ANA: 'All Nippon Airways', JBU: 'JetBlue', JIA: 'PSA Airlines',
    JSX: 'JSX', KAL: 'Korean Air', KLM: 'KLM', LXJ: 'Flexjet', MXY: 'Breeze Airways', NKS: 'Spirit Airlines', PDT: 'Piedmont Airlines',
    QXE: 'Horizon Air', RCH: 'US Air Force', RPA: 'Republic Airways', SCX: 'Sun Country Airlines', SKW: 'SkyWest Airlines',
    SWA: 'Southwest Airlines', UAL: 'United Airlines', UPS: 'UPS', VIV: 'Viva', VOI: 'Volaris', WJA: 'WestJet',
    WGN: 'Western Global Airlines', POE: 'Porter Airlines',
  };
  const LENDER = /\b(BANK|TRUST|TRUSTEE|LEAS(E|ING)|CAPITAL|FINANC\w*|AIRCRAFT HOLDINGS?)\b/i;
  const operatorOf = (flight, owner) => {
    const airline = AIRLINE.test(flight);
    if (airline && AIRLINES[flight.slice(0, 3)]) return AIRLINES[flight.slice(0, 3)];
    if (LENDER.test(owner)) return ''; // The list then shows the model.
    return airline || AGENCY.test(owner) ? operatorName(owner) : '';
  };

  // Airliners usually arrive with a type code and no name.
  const MODELS = {
    A19N: 'Airbus A319neo', A20N: 'Airbus A320neo', A21N: 'Airbus A321neo', A318: 'Airbus A318', A319: 'Airbus A319',
    A320: 'Airbus A320', A321: 'Airbus A321', A306: 'Airbus A300-600', A310: 'Airbus A310', A332: 'Airbus A330-200',
    A333: 'Airbus A330-300', A338: 'Airbus A330-800neo', A339: 'Airbus A330-900neo', A343: 'Airbus A340-300',
    A346: 'Airbus A340-600', A359: 'Airbus A350-900', A35K: 'Airbus A350-1000', A388: 'Airbus A380-800',
    B712: 'Boeing 717', B733: 'Boeing 737-300', B734: 'Boeing 737-400', B735: 'Boeing 737-500', B736: 'Boeing 737-600',
    B737: 'Boeing 737-700', B738: 'Boeing 737-800', B739: 'Boeing 737-900', B37M: 'Boeing 737 MAX 7',
    B38M: 'Boeing 737 MAX 8', B39M: 'Boeing 737 MAX 9', B3XM: 'Boeing 737 MAX 10', B744: 'Boeing 747-400',
    B748: 'Boeing 747-8', B752: 'Boeing 757-200', B753: 'Boeing 757-300', B762: 'Boeing 767-200', B763: 'Boeing 767-300',
    B764: 'Boeing 767-400', B772: 'Boeing 777-200', B77L: 'Boeing 777-200LR', B773: 'Boeing 777-300',
    B77W: 'Boeing 777-300ER', B788: 'Boeing 787-8', B789: 'Boeing 787-9', B78X: 'Boeing 787-10', BCS1: 'Airbus A220-100',
    BCS3: 'Airbus A220-300', CRJ2: 'Bombardier CRJ200', CRJ7: 'Bombardier CRJ700', CRJ9: 'Bombardier CRJ900',
    CRJX: 'Bombardier CRJ1000', E135: 'Embraer ERJ-135', E145: 'Embraer ERJ-145', E170: 'Embraer E170',
    E75S: 'Embraer E175', E75L: 'Embraer E175', E190: 'Embraer E190', E195: 'Embraer E195', E290: 'Embraer E190-E2',
    E295: 'Embraer E195-E2', MD11: 'McDonnell Douglas MD-11', DH8D: 'De Havilland Dash 8 Q400', V22: 'Bell Boeing V-22 Osprey',
    H47: 'Boeing CH-47 Chinook', H60: 'Sikorsky H-60 Hawk', H53: 'Sikorsky CH-53', H53S: 'Sikorsky CH-53E Super Stallion',
    F18: 'Boeing F/A-18 Hornet', F18H: 'Boeing F/A-18 Hornet', F18S: 'Boeing F/A-18 Super Hornet', F35: 'Lockheed Martin F-35',
    B350: 'Beechcraft King Air 350', GLF5: 'Gulfstream V', GLF6: 'Gulfstream G650', B407: 'Bell 407', C172: 'Cessna 172 Skyhawk', C182: 'Cessna 182 Skylane', P28A: 'Piper PA-28 Cherokee', SR22: 'Cirrus SR22',
    P8: 'Boeing P-8 Poseidon', C17: 'Boeing C-17 Globemaster III', C130: 'Lockheed C-130 Hercules', C30J: 'Lockheed C-130J Hercules',
  };

  // How far a place is from the middle of the map, in miles, and which way.
  function fromMiddle(home, lat, lon) {
    const rad = Math.PI / 180;
    const dLat = (lat - home[0]) * rad;
    const dLon = (lon - home[1]) * rad;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(home[0] * rad) * Math.cos(lat * rad) * Math.sin(dLon / 2) ** 2;
    const y = Math.sin(dLon) * Math.cos(lat * rad);
    const x = Math.cos(home[0] * rad) * Math.sin(lat * rad) - Math.sin(home[0] * rad) * Math.cos(lat * rad) * Math.cos(dLon);
    return { miles: 7917.5 * Math.asin(Math.sqrt(a)), bearing: (Math.atan2(y, x) / rad + 360) % 360 };
  }

  function readAircraft(raw, home) {
    const lat = number(raw?.lat);
    const lon = number(raw?.lon);
    if (lat === null || lon === null || !raw.hex) return null;
    // Same limits as the banner: in the air, position at most 30 seconds old.
    if (raw.alt_baro === 'ground' || (number(raw.seen_pos) ?? 999) > 30) return null;
    const flight = text(raw.flight);
    return {
      id: String(raw.hex), lat, lon, flight,
      name: flight || text(raw.r) || 'Unidentified',
      registration: text(raw.r), code: text(raw.t),
      model: MODELS[text(raw.t).toUpperCase()] || modelName(raw.desc) || text(raw.t),
      operator: operatorOf(flight, text(raw.ownOp)),
      altitude: number(raw.alt_baro) ?? number(raw.alt_geom),
      speed: number(raw.gs), track: number(raw.track) ?? number(raw.true_heading),
      climb: number(raw.baro_rate) ?? number(raw.geom_rate) ?? 0,
      seen: number(raw.seen_pos), turn: number(raw.track_rate), kind: kindOf(text(raw.t), text(raw.desc), raw.category, AIRLINE.test(flight), number(raw.gs) ?? 0),
      ...fromMiddle(home, lat, lon),
    };
  }

  const distance = (a, b) => { // Miles, great circle.
    const rad = Math.PI / 180;
    const h = Math.sin((b.lat - a.lat) * rad / 2) ** 2
      + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin((b.lon - a.lon) * rad / 2) ** 2;
    return 7917.5 * Math.asin(Math.sqrt(h));
  };
  const JETS = ['airliner', 'heavy', 'bizjet'];

  // Routes are looked up by flight number, and flight numbers are reused, so each
  // leg is checked against where the aircraft is and what it is doing.
  // Returns minutes to landing, or why the leg cannot be the one being flown.
  function arrival(item, route) {
    const { from, to } = route;
    if ([from.lat, from.lon, to.lat, to.lon].some((value) => value === null) || !item.speed) return {};
    const whole = distance(from, to);
    const gone = distance(from, item);
    const left = distance(item, to);
    if (gone + left > whole * 1.08 + 40) return { doubt: true };
    // Low down, but far from both airports.
    if (JETS.includes(item.kind) && (item.altitude ?? Infinity) < 12000 && gone > 100 && left > 100) return { doubt: true };
    // Climbing out next to the airport it should be landing at, or the reverse.
    if (left < 40 && left < gone && item.climb > 300) return { doubt: true };
    if (gone < 40 && gone < left && item.climb < -300) return { doubt: true };
    if (left < 8 && item.climb < -150) return { minutes: 0 };
    const mph = item.speed * 1.15078;
    // Close in, aircraft slow down; far out, a climbing jet has yet to speed up.
    const near = Math.min(left, 60);
    const minutes = near / Math.max(90, Math.min(mph, 230)) * 60
      + (left - near) / Math.max(90, JETS.includes(item.kind) ? Math.max(mph, 490) : mph) * 60;
    return { minutes: Math.max(1, Math.round(minutes)) };
  }

  // A flight number can cover several legs, such as Miami, Chicago, San Diego. This
  // finds the one being flown: it must fit, and lie closest to the way ahead.
  function currentLeg(item, stops) {
    const rad = Math.PI / 180;
    let best = null;
    for (let i = 0; i + 1 < stops.length; i += 1) {
      const leg = { from: stops[i], to: stops[i + 1] };
      const when = arrival(item, leg);
      if (when.doubt) continue;
      const x = (leg.to.lon - item.lon) * Math.cos(item.lat * rad);
      const y = leg.to.lat - item.lat;
      const ahead = item.track === null ? 0
        : (x * Math.sin(item.track * rad) + y * Math.cos(item.track * rad)) / (Math.hypot(x, y) || 1);
      if (!best || ahead > best.ahead) best = { ...leg, minutes: when.minutes, ahead };
    }
    return best;
  }

  // What the two cards share. What differs is under "for aircraft" further down,
  // and in the card for ships after it.
  class ChannelNinerCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: 'open' });
      this._aircraft = [];
      this._markers = new Map();
      this._sides = new Map();
      this._routes = new Map();
      this._photos = new Map();
      this._picked = null;
      this._lastGood = 0;
    }

    static getStubConfig() { return {}; }

    static getConfigForm() {
      const yes = { boolean: {} };
      return {
        schema: [
          { name: 'title', selector: { text: {} } },
          { name: 'rows', default: 5, selector: { number: { min: 0, max: 30, mode: 'box' } } },
          { name: 'height', default: 340, selector: { number: { min: 160, max: 1200, step: 10, mode: 'box', unit_of_measurement: 'px' } } },
          { type: 'grid', name: '', schema: [
            { name: 'summary', default: true, selector: yes },
            { name: 'labels', default: true, selector: yes },
            { name: 'photos', default: true, selector: yes },
            { name: 'predict', default: true, selector: yes },
          ] },
          { name: 'tile_url', selector: { text: {} } },
        ],
        computeLabel: (field) => ({ title: 'Title', rows: 'Aircraft in the list', height: 'Height of the map',
          summary: 'Summary on top', labels: 'Names on the map', photos: 'Photographs', predict: 'Smooth motion',
          tile_url: 'Other map source' }[field.name]),
        computeHelper: (field) => ({ rows: 'The nearest ones. The rest are faded on the map.',
          photos: 'Shown for an aircraft you tap: the aircraft itself, or one of the same model.',
          predict: 'Moves aircraft along their expected path between updates.',
          tile_url: 'Leave empty for the plain light and dark map. Otherwise an address with {z}, {x} and {y}.' }[field.name]),
      };
    }

    setConfig(config) {
      this._config = { rows: 5, height: 340, summary: true, labels: true, predict: true, photos: true, ...config };
      this._config.rows = Math.max(0, Number(this._config.rows) || 0);
      if (!this._built) return;
      // Changed in the editor: start afresh.
      this.disconnectedCallback();
      if (this.isConnected) this.connectedCallback();
    }

    set hass(hass) {
      this._hass = hass;
      if (this.isConnected && !this._built) this._build();
      const dark = Boolean(hass.themes?.darkMode);
      if (this._map && dark !== this._dark) this._setTiles(dark);
    }

    connectedCallback() {
      if (this._hass && !this._built) this._build();
      this._seen = new IntersectionObserver((entries) => {
        this._onScreen = entries.at(-1).isIntersecting;
        this._listen();
        this._move();
      });
      this._seen.observe(this);
      this._wake = () => { this._listen(); this._move(); };
      document.addEventListener('visibilitychange', this._wake);
    }

    disconnectedCallback() {
      this._seen?.disconnect();
      this._resize?.disconnect();
      document.removeEventListener('visibilitychange', this._wake);
      clearTimeout(this._mover);
      this._onScreen = false;
      this._listen();
      this._map?.remove();
      this._map = null;
      this._tiles = null;
      this._pictures = false;
      this._credited = false;
      this._framed = null;
      this._markers.clear();
      this._built = false;
    }

    getCardSize() { return 6 + this._config.rows; }

    getGridOptions() { return { columns: 12, min_columns: 6, rows: 'auto' }; }

    // Another middle for the map than the home, from the card's settings.
    get _middle() {
      const [lat, lon] = Array.isArray(this._config.center) ? this._config.center.map((value) => number(value)) : [];
      return number(lat) !== null && number(lon) !== null && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? [lat, lon] : null;
    }

    get _home() {
      return this._middle ?? this._sky?.center ?? [this._hass.config.latitude, this._hass.config.longitude];
    }

    get _range() { return this._sky?.range ?? 10; }

    _length(miles, digits = 1) {
      return this._sky?.metric ? (miles * 1.609344).toFixed(digits) + ' km' : miles.toFixed(digits) + ' mi';
    }

    async _build() {
      this._built = true;
      const style = element('style');
      style.textContent = CSS;
      const sheet = element('link');
      sheet.rel = 'stylesheet';
      sheet.href = FOLDER + 'leaflet.css' + VERSION;
      const card = element('ha-card');
      const frame = element('div', 'map');
      this._mapEl = element('div');
      this._mapEl.id = 'map';
      this._button = element('button', 'center');
      this._button.type = 'button';
      const recenter = 'Recenter on ' + (this._middle ? text(this._config.center_name) || 'the middle' : 'home');
      this._button.title = recenter;
      this._button.setAttribute('aria-label', recenter);
      this._button.innerHTML = icon(LOCATE, 22);
      this._button.append(element('span', '', 'Recenter'));
      this._button.addEventListener('click', () => this._recenter());
      this._notice = element('div', 'notice');
      this._notice.hidden = true;
      frame.append(this._mapEl, this._button, this._notice);
      frame.style.height = (Number(this._config.height) || 340) + 'px';
      this._head = element('div', 'head');
      this._head.hidden = true;
      const key = element('div', 'key');
      for (const item of this._levels) {
        const dot = element('i');
        dot.style.background = item.color;
        const label = element('span');
        label.append(dot, item.text);
        key.append(label);
      }
      this._list = element('div', 'list');
      if (this._config.title) card.append(element('div', 'title', String(this._config.title)));
      const credit = element('div', 'credit');
      this._thanks = credit;
      this._thank();
      card.append(this._head, frame, key, this._list, credit);
      this.shadowRoot.replaceChildren(sheet, style, card);
      this._drawList();
      try {
        const [L] = await Promise.all([loadLibrary(), new Promise((done) => {
          sheet.onload = done;
          sheet.onerror = done;
        })]);
        if (!this.isConnected || this._map) return;
        this._startMap(L);
      } catch (error) {
        frame.hidden = true; // The list still works without the map.
        key.hidden = true;
      }
    }

    _startMap(L) {
      this._L = L;
      const map = L.map(this._mapEl, { zoomControl: false, minZoom: 6, maxZoom: 15, zoomSnap: 0.25 });
      this._map = map;
      map.attributionControl.setPrefix(false);
      L.control.zoom({ position: 'bottomleft' }).addTo(map);
      this._wheelOnlyWhenPointed();
      this._start = L.layerGroup().addTo(map);
      this._frame();
      map.fitBounds(this._area);
      this._setTiles(Boolean(this._hass.themes?.darkMode));
      // Only a move made by hand counts as "moved".
      const moved = () => this._button.classList.add('moved');
      map.on('dragstart', moved);
      map.on('zoomstart', () => { if (!this._auto) moved(); });
      map.on('moveend', () => this._move());
      this._mapEl.classList.toggle('glide', !this._config.predict);
      this._resize = new ResizeObserver(() => {
        map.invalidateSize({ animate: false });
        if (!this._button.classList.contains('moved')) this._recenter();
      });
      this._resize.observe(this._mapEl);
      this._drawMap();
    }

    // The ring, the home dot and the area shown, as set in the integration.
    _frame() {
      const { _L: L } = this;
      const home = this._home;
      const meters = 1609.344;
      const near = this._sky?.near ?? 5;
      const key = [home, near, this._range].join();
      if (key === this._framed) return false;
      this._framed = key;
      this._area = L.latLng(home).toBounds(2 * (this._range + 0.5) * meters);
      this._start.clearLayers();
      L.circle(home, { radius: near * meters, color: '#607d8b', weight: 1.5, opacity: 0.8,
        dashArray: '5 6', fillColor: '#607d8b', fillOpacity: 0.05, interactive: false }).addTo(this._start);
      L.marker(home, { interactive: false, keyboard: false, zIndexOffset: -500,
        icon: L.divIcon({ className: 'home', iconSize: [16, 16] }) }).addTo(this._start);
      return true;
    }

    // Holds the wheel back from the map until the mouse itself has moved over it.
    _wheelOnlyWhenPointed() {
      let armed = false;
      let spot = null;
      const el = this._mapEl;
      const here = (event) => event.screenX + ',' + event.screenY;
      el.onpointerenter = (event) => { spot = here(event); armed = false; };
      el.onpointermove = (event) => { if (here(event) !== spot) armed = true; };
      el.onpointerdown = () => { armed = true; };
      el.onpointerleave = () => { armed = false; };
      el.parentElement.addEventListener('wheel', (event) => { if (!armed) event.stopPropagation(); }, { capture: true, passive: true });
    }

    async _setTiles(dark) {
      this._dark = dark;
      const { _L: L, _map: map } = this;
      if (this._pictures) { this._tone(dark, true); return; }
      if (!this._config.tile_url) {
        try {
          const [style] = await Promise.all([loadStyle(dark ? 'dark' : 'positron'), loadPainter(L)]);
          if (this._map !== map || this._dark !== dark) return;
          const layer = L.maplibreGL({ style, interactive: false, attributionControl: false, fadeDuration: 0,
            pane: 'tilePane' });
          this._tiles?.remove();
          this._tiles = layer.addTo(map);
          // Drawn, or drawn anew for another part or zoom.
          layer.getMaplibreMap().on('idle', () => { if (this._tiles === layer) this._chart(); });
          this._tone(dark, false);
          if (!this._credited) {
            this._credited = true;
            map.attributionControl.addAttribution(this._link('https://openfreemap.org', 'OpenFreeMap') + ' '
              + this._link('https://www.openmaptiles.org/', '© OpenMapTiles') + ' '
              + this._link('https://www.openstreetmap.org/copyright', '© OpenStreetMap'));
          }
          return;
        } catch (error) {
          console.warn('channel-niner-card: using OpenStreetMap pictures instead.', error);
          if (this._map !== map || this._tiles) return;
        }
      }
      this._pictures = true;
      this._tone(this._dark, true);
      this._tiles = L.tileLayer(this._config.tile_url || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19,
        // OpenStreetMap refuses requests that do not name the site they come from.
        referrerPolicy: 'strict-origin-when-cross-origin',
        attribution: '© ' + this._link('https://www.openstreetmap.org/copyright', 'OpenStreetMap') }).addTo(map);
    }

    _link(url, name) {
      return '<a href="' + url + '" target="_blank" rel="noreferrer">' + name + '</a>';
    }

    // Pictures are muted, and inverted in dark mode; the plain map needs little.
    _tone(dark, pictures) {
      this._map.getPane('tilePane').style.filter = !pictures ? (dark ? 'brightness(1.6)' : 'contrast(1.1)') : dark
        ? 'invert(1) hue-rotate(180deg) saturate(0.4) brightness(0.95) contrast(0.85)'
        : 'saturate(0.45) brightness(1.06) contrast(0.9)';
    }

    _recenter() {
      if (!this._map) return;
      this._auto = true;
      this._map.fitBounds(this._area, { animate: false });
      this._auto = false;
      this._button.classList.remove('moved');
    }

    // Listens only while on screen; the integration then downloads more often.
    _listen() {
      clearTimeout(this._retry);
      const want = Boolean(this._onScreen && !document.hidden && this._hass && this.isConnected);
      if (!want) {
        this._stop?.then((stop) => stop?.()).catch(() => {});
        this._stop = null;
        return;
      }
      if (this._stop) return;
      const attempt = this._hass.connection.subscribeMessage((sky) => {
        if (this._stop !== attempt) return;
        this._receive(sky);
      }, this._request);
      this._stop = attempt;
      attempt.catch((error) => {
        if (this._stop !== attempt) return;
        this._stop = null;
        this._receive({ ok: false, aircraft: [], problem: ['not_ready', 'unknown_command', 'ships_off'].includes(error?.code) && error.code });
        this._retry = setTimeout(() => this._listen(), 15000);
      });
    }

    _receive(sky) {
      this._sky = sky.problem === undefined ? sky : { ...this._sky, ok: false, headline: null, problem: sky.problem };
      if (sky.ok) this._accept(this._listed(sky), Date.now(), sky.stamp);
      else {
        this._failed = true;
        // Old positions are worse than none.
        if (Date.now() - this._lastGood > this._patience) this._aircraft = [];
      }
      if (this._map && this._frame() && !this._button.classList.contains('moved')) this._recenter();
      this._thank();
      this._draw();
    }

    _accept(list, time, stamp) {
      const home = this._home;
      const now = Date.now();
      const read = now - Math.min(this._patience, Math.max(0, now - (number(stamp) ? (stamp > 1e11 ? stamp : stamp * 1000) : time)));
      const before = new Map(this._aircraft.map((item) => [item.id, item]));
      this._aircraft = list.map((raw) => this._read(raw, home)).filter(Boolean)
        .sort((a, b) => this._rank(a) - this._rank(b) || a.miles - b.miles);
      for (const item of this._aircraft) {
        const old = before.get(item.id);
        item.fixed = read - item.seen * 1000;
        item.since = now;
        item.error = [0, 0];
        const gap = old ? (item.fixed - old.fixed) / 1000 : 0;
        if (item.turn === null && gap > 0 && gap < 3) item.turn = old.turn;
        else if (item.turn === null && gap >= 3 && gap < 35 && item.track !== null && old.track !== null) {
          item.turn = (((item.track - old.track) % 360 + 540) % 360 - 180) / gap;
        }
        item.turn = Math.abs(item.turn ?? 0) < 0.3 ? 0 : Math.max(-4, Math.min(4, item.turn));
        item.longest = this._reach(item) ?? (old && old.fixed === item.fixed ? old.longest : item.longest);
        // Start from where it is drawn now, and ease over to the new course.
        if (old && this._config.predict && now - old.since < this._ahead) {
          const drawn = predict(old, now);
          const right = predict(item, now);
          item.error = [drawn.lat - right.lat, drawn.lon - right.lon];
        }
      }
      this._lastGood = time;
      this._failed = false;
    }

    _draw() {
      if (!this.isConnected || !this._built || !this._notice) return;
      this._notice.hidden = !this._failed;
      this._notice.textContent = this._sky?.problem
        ? this._setUpHint(this._sky.problem) : 'Live positions are unavailable. Trying again…';
      // The summary is worded from the home, so it does not go with another middle.
      const { headline, details, route, low } = this._middle ? {} : this._sky ?? {};
      this._head.hidden = !this._config.summary || !headline;
      if (headline) {
        this._head.className = 'head' + (low ? ' low' : this._calm ? ' quiet' : '');
        const words = element('div');
        words.append(element('b', '', headline), element('span', '', details + (route ? ' Route: ' + route + '.' : '')));
        this._head.innerHTML = icon(this._sign, 24);
        this._head.append(words);
      }
      this._drawMap();
      this._drawList();
    }

    _drawMap() {
      const { _L: L, _map: map } = this;
      if (!L || !map) return;
      const present = new Set();
      this._aircraft.forEach((item, index) => {
        present.add(item.id);
        const picked = item.id === this._picked;
        const size = picked ? 34 : 28;
        const far = !picked && index >= this._config.rows;
        const kind = this._kinds[item.kind];
        const look = 'craft ' + item.kind + (picked ? ' picked' : far ? ' far' : item.still ? ' still' : '');
        const symbol = () => L.divIcon({ className: look, iconSize: [size, size],
          html: '<div class="ride">' + icon(kind.art, kind.size, this._where(item, 0).track ?? 0) + '</div>' });
        let marker = this._markers.get(item.id);
        if (!marker) {
          const start = this._where(item, 0);
          marker = L.marker([start.lat, start.lon], { icon: symbol(), title: item.name });
          marker.update = function () { // As in Leaflet, without rounding to whole pixels.
            if (this._icon && this._map) this._setPos(exact(this._map, this._latlng));
            return this;
          };
          marker.addTo(map);
          marker.on('click', () => this._pick(item.id));
          this._markers.set(item.id, marker);
        } else {
          if (marker._look !== look) marker.setIcon(symbol());
        }
        marker._look = look;
        marker.getElement().style.color = this._color(item);
        marker.setZIndexOffset(picked ? 1000 : 0);
      });
      for (const [id, marker] of this._markers) {
        if (present.has(id)) continue;
        marker.remove();
        this._markers.delete(id);
        this._sides.delete(id);
      }
      this._move();
    }

    // For how many seconds it can go on without news, if the map tells. Aircraft are not held up by land.
    _reach() { return undefined; }

    // Once the map is drawn, or shows another part.
    _chart() {}

    _where(item, ahead) {
      return this._config.predict ? predict(item, Date.now() + ahead) : item;
    }

    // Sends every aircraft along its expected path. Leaflet holds the starting
    // point; the part inside it, .ride, travels from there.
    _move() {
      clearTimeout(this._mover);
      const map = this._map;
      if (!map || map._animatingZoom) return;
      if (this._config.predict) {
        const now = Date.now();
        // A fixed start keeps to the clock even if the browser is slow to begin.
        const clock = performance.now();
        for (const item of this._aircraft) {
          const marker = this._markers.get(item.id);
          if (!marker) continue;
          const start = predict(item, now);
          const from = exact(map, start);
          marker.setLatLng([start.lat, start.lon]);
          const path = [];
          const turns = [];
          const ahead = this._ahead;
          const step = item.speed ? ahead / 90 : ahead; // At rest, the ends will do.
          for (let ms = 0; ms <= ahead; ms += ms < EASE ? 500 : Math.max(1000, step)) {
            const next = predict(item, now + ms);
            const to = exact(map, next);
            path.push({ offset: ms / ahead, transform: 'translate(' + (to.x - from.x).toFixed(3) + 'px,' + (to.y - from.y).toFixed(3) + 'px)' });
            turns.push({ offset: ms / ahead, transform: 'rotate(' + next.track.toFixed(1) + 'deg)' });
          }
          marker._path = path;
          const inside = marker.getElement().firstElementChild;
          marker._ride?.cancel();
          marker._spin?.cancel();
          marker._ride = inside.animate(path, { duration: this._ahead, fill: 'forwards' });
          marker._spin = inside.firstElementChild.animate(turns, { duration: this._ahead, fill: 'forwards' });
          marker._ride.startTime = clock;
          marker._spin.startTime = clock;
          this._carryName(marker);
        }
      } else {
        for (const item of this._aircraft) this._markers.get(item.id)?.setLatLng([item.lat, item.lon]);
      }
      this._placeNames();
      this._watchNames();
    }

    // Names travel with their aircraft, in step with it.
    _carryName(marker) {
      const inside = marker.getTooltip()?.getElement()?.querySelector('.ride');
      if (!inside || !marker._ride) return;
      marker._nameRide?.cancel();
      marker._nameRide = inside.animate(marker._path, { duration: this._ahead, fill: 'forwards' });
      marker._nameRide.startTime = marker._ride.startTime;
    }

    // Aircraft drift past each other between downloads, so look again now and then.
    _watchNames() {
      clearTimeout(this._mover);
      if (!this._config.predict || !this._onScreen || document.hidden || !this._aircraft.length) return;
      this._mover = setTimeout(() => { this._placeNames(); this._watchNames(); }, 4000);
    }

    // Each name goes on the first side of its aircraft where it covers no other
    // aircraft, name or the home dot. With no free side it is left off; the list
    // still has it, and a tapped aircraft is always named.
    _placeNames() {
      const { _L: L, _map: map } = this;
      if (!L || !map) return;
      const size = map.getSize();
      const point = (item, ahead = 0) => {
        const spot = this._where(item, ahead);
        return map.latLngToContainerPoint([spot.lat, spot.lon]);
      };
      // Room for where things are now and where they will be at the next look.
      const both = (a, b) => ({ x: Math.min(a.x, b.x), y: Math.min(a.y, b.y),
        w: Math.max(a.x + a.w, b.x + b.w) - Math.min(a.x, b.x), h: Math.max(a.y + a.h, b.y + b.h) - Math.min(a.y, b.y) });
      const box = (x, y, w, h) => ({ x, y, w, h });
      const around = (p, r) => box(p.x - r, p.y - r, 2 * r, 2 * r);
      const hits = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
      const taken = this._aircraft.map((item) => {
        const reach = item.id === this._picked ? 17 : this._kinds[item.kind].size / 2 - 1;
        return { id: item.id, ...both(around(point(item), reach), around(point(item, 4000), reach)) };
      });
      taken.push(around(map.latLngToContainerPoint(this._home), 8), ...[this._button, this._mapEl.querySelector('.leaflet-control-zoom')].filter((el) => el?.offsetWidth)
        .map((el) => box(el.offsetLeft - 3, el === this._button ? el.offsetTop - 3 : size.y - el.offsetHeight - 13, el.offsetWidth + 6, el.offsetHeight + 6)));
      const wanted = new Set(this._aircraft
        .filter((item, index) => item.id === this._picked || (this._config.labels && index < this._config.rows)));
      const order = [...wanted].sort((a, b) => (b.id === this._picked) - (a.id === this._picked));
      for (const item of this._aircraft) if (!wanted.has(item)) this._name(item, null);
      for (const item of order) {
        const picked = item.id === this._picked;
        const p = point(item);
        const later = point(item, 4000);
        const shift = (b) => both(b, box(b.x + later.x - p.x, b.y + later.y - p.y, b.w, b.h));
        const w = this._width(item.name, picked);
        const h = 12;
        const gap = picked ? 20 : this._kinds[item.kind].size / 2 + 2;
        const spots = {
          right: box(p.x + gap, p.y - h / 2, w, h),
          left: box(p.x - gap - w, p.y - h / 2, w, h),
          bottom: box(p.x - w / 2, p.y + gap, w, h),
          top: box(p.x - w / 2, p.y - gap - h, w, h),
        };
        const last = this._sides.get(item.id);
        const sides = Object.keys(spots).sort((a, b) => (b === last) - (a === last));
        const free = sides.find((side) => {
          const s = shift(spots[side]);
          return s.x >= 2 && s.y >= 2 && s.x + s.w <= size.x - 2 && s.y + s.h <= size.y - 2
            && !taken.some((other) => other.id !== item.id && hits(s, other));
        });
        const side = free || (picked ? 'bottom' : null);
        this._name(item, side, gap, picked);
        if (side) {
          this._sides.set(item.id, side);
          taken.push(shift(spots[side]));
        }
      }
    }

    _width(name, picked) {
      this._pen ??= document.createElement('canvas').getContext('2d');
      const font = getComputedStyle(this._mapEl).fontFamily || 'sans-serif';
      this._pen.font = (picked ? '700 11px ' : '500 10px ') + font;
      return Math.ceil(this._pen.measureText(name).width) + 2;
    }

    _name(item, side, gap, picked) {
      const marker = this._markers.get(item.id);
      if (!marker) return;
      const key = side && [side, gap, item.name].join();
      if (marker._nameKey === key) return;
      marker._nameKey = key;
      marker.unbindTooltip();
      if (!side) return;
      const offset = { right: [gap, 0], left: [-gap, 0], bottom: [0, gap], top: [0, -gap] }[side];
      const text = element('div', 'ride', item.name);
      marker.bindTooltip(text, { permanent: true, direction: side, offset, className: 'name' + (picked ? ' picked' : '') });
      const tip = marker.getTooltip();
      tip._updatePosition = function () { this._setPosition(exact(this._map, this._latlng)); };
      tip._updatePosition();
      this._carryName(marker);
      // Only the aircraft just chosen has its name fly in; others change in place.
      if (this._fly !== item.id) return;
      this._fly = null;
      const el = tip.getElement();
      const place = el.style.transform;
      el.animate([{ transform: 'translate3d(0,0,0)' }, { transform: place }], { duration: 900 });
    }

    _drawList() {
      if (!this._list) return;
      const rows = this._aircraft.slice(0, this._config.rows);
      const picked = this._aircraft.find((item) => item.id === this._picked);
      if (picked && !rows.includes(picked)) rows.unshift(picked);
      if (!rows.length) {
        this._list.replaceChildren(element('div', 'empty', this._failed ? 'Waiting for live positions.'
          : this._lastGood ? this._none : 'Loading ' + this._many + '…'));
        return;
      }
      const others = this._aircraft.length - rows.length;
      this._list.replaceChildren(...rows.flatMap((item) => {
        const row = element('button', 'row' + (item === picked ? ' picked' : ''));
        row.type = 'button';
        const symbol = element('div');
        symbol.style.color = this._color(item);
        symbol.innerHTML = icon(this._kinds[item.kind].art, Math.max(24, this._kinds[item.kind].size), item.track ?? 0);
        symbol.title = this._kinds[item.kind].name;
        const what = element('div');
        what.append(element('div', 'main', item.name),
          element('div', 'sub', this._describe(item)));
        const where = element('div', 'end');
        where.append(element('div', 'main', this._measure(item)),
        element('div', 'sub', this._length(item.miles) + ' ' + compass(item.bearing)));
        row.append(symbol, what, where);
        row.addEventListener('click', () => this._pick(item.id));
        return item === picked ? [row, this._details(item)] : [row];
      }), ...(others > 0 ? [element('div', 'rest', '+' + others + ' farther out, faded on the map. Tap one for details.')] : []));
    }

    // ------------------------------------------------------- for aircraft

    get _request() { return { type: 'channel_niner/subscribe' }; }

    get _kinds() { return KINDS; }

    get _levels() { return LEVELS; }

    get _sign() { return RADAR; }

    get _calm() { return !this._aircraft.some((item) => item.miles <= this._sky.near); }

    get _many() { return 'aircraft'; }

    get _none() { return 'No aircraft in the air within ' + this._length(this._range, 0) + '.'; }

    // Milliseconds: of path drawn at a time, and before old positions are dropped.
    get _ahead() { return AHEAD; }

    get _patience() { return 90000; }

    _setUpHint() { return 'Add Channel Niner under Settings, Devices & services.'; }

    _listed(sky) { return sky.aircraft; }

    _read(raw, home) { return readAircraft(raw, home); }

    _rank() { return 0; }

    _color(item) { return level(item.altitude).color; }

    _thank() {
      this._thanks.innerHTML = 'Positions: ' + this._link('https://adsb.fi', 'adsb.fi') + ' · Routes: ' + this._link('https://www.adsb.lol', 'adsb.lol');
    }

    _describe(item) { return [item.operator, item.model].filter(Boolean).join(' · ') || 'Type not reported'; }

    _measure(item) {
      const arrow = item.climb > 150 ? ' ↑' : item.climb < -150 ? ' ↓' : '';
      if (item.altitude === null) return 'Altitude n/a';
      // Not corrected for air pressure, so it can read below zero by the sea.
      if (item.altitude < 100) return 'Near ground' + arrow;
      return item.altitude.toLocaleString(this._hass.locale?.language) + ' ft' + arrow;
    }

    _photoRequest(item) {
      return /^[0-9a-f]{6}$/i.test(item.id) && { type: 'channel_niner/photo', hex: item.id, registration: item.registration, model: item.code.slice(0, 8) };
    }

    // Those from Wikimedia Commons have a license. The year is worth knowing: ships are repainted.
    _photoCredit(found) {
      if (!('license' in found)) return ['© ' + (text(found.photographer) || 'Photographer not named'), 'airport-data.com'];
      return ['Photo: ' + (text(found.photographer) || 'not named'), text(found.year), text(found.license), 'Wikimedia Commons'].filter(Boolean);
    }

    _lookUp(item) {
      this._lookUpRoute(item.flight);
      this._lookUpPhoto(item);
    }

    _details(item) {
      const box = element('div', 'more');
      const stops = this._routes.get(item.flight);
      const leg = stops && currentLeg(item, stops);
      if (stops?.length === 0 || (stops && !leg)) box.append(element('div', '', 'Route not available'));
      if (leg) {
        const { minutes } = leg;
        box.append(element('div', '', 'Route: ' + leg.from.name + ' → ' + leg.to.name));
        if (minutes === 0) box.append(element('div', '', 'Landing now'));
        else if (minutes) {
          const time = new Date(Date.now() + minutes * 60000).toLocaleTimeString(this._hass.locale?.language, { hour: 'numeric', minute: '2-digit',
            ...({ 12: { hour12: true }, 24: { hour12: false } }[this._hass.locale?.time_format]) });
          const length = minutes < 60 ? minutes + ' min' : Math.floor(minutes / 60) + ' hr ' + (minutes % 60) + ' min';
          box.append(element('div', '', 'Estimated arrival: ' + time + ' your time (in ' + length + ')'));
        }
      }
      const motion = [item.speed === null ? '' : (this._sky?.metric ? Math.round(item.speed * 1.852) + ' km/h' : Math.round(item.speed * 1.15078) + ' mph'),
        item.track === null ? '' : 'heading ' + compass(item.track)].filter(Boolean).join(', ');
      const facts = [KINDS[item.kind].name, item.registration, motion].filter(Boolean).join(' · ');
      if (facts) box.append(element('div', '', facts));
      const link = element('a', '', 'Follow on adsb.fi');
      link.href = 'https://globe.adsb.fi/?icao=' + encodeURIComponent(item.id);
      link.target = '_blank';
      link.rel = 'noreferrer';
      box.append(link);
      const photo = this._photos.get(item.id);
      if (photo) box.append(photo);
      return box;
    }

    _pick(id) {
      this._picked = this._picked === id ? null : id;
      this._fly = this._picked;
      this._draw();
      const item = this._aircraft.find((one) => one.id === this._picked);
      if (item) this._lookUp(item);
    }

    // The same picture stays in place while the list around it is redrawn. It is
    // loaded by the browser from the site named below it, and not stored.
    async _lookUpPhoto(item) {
      const request = this._config.photos && this._photoRequest(item);
      if (!request || this._photos.has(item.id)) return;
      this._photos.set(item.id, null);
      try {
        const { photo: found } = await this._hass.callWS(request);
        if (!found) return;
        const frame = element('div', 'photo');
        const page = () => {
          const link = element('a');
          link.href = found.link;
          link.target = '_blank';
          link.rel = 'noreferrer';
          return link;
        };
        const picture = element('img');
        picture.alt = text(found.note) || text(found.title) || 'Photograph of ' + (item.registration || item.name);
        picture.title = text(found.title);
        picture.referrerPolicy = 'no-referrer';
        picture.onerror = () => { this._photos.set(item.id, null); frame.remove(); };
        picture.src = found.image;
        const over = page();
        over.append(picture);
        const credits = this._photoCredit(found);
        const site = page();
        site.textContent = credits.pop();
        const credit = element('div', 'by', credits.join(' · ') + ' · ');
        credit.append(site);
        frame.append(over);
        if (text(found.note)) frame.append(element('div', 'note', text(found.note)));
        frame.append(credit);
        this._photos.set(item.id, frame);
      } catch (error) {
        this._photos.delete(item.id);
      }
      this._drawList();
    }

    // A flight number's stops, from adsb.lol. Missing for some flights.
    async _lookUpRoute(flight) {
      if (!AIRLINE.test(flight) || this._routes.has(flight)) return;
      this._routes.set(flight, null);
      try {
        const { stops } = await this._hass.callWS({ type: 'channel_niner/route', callsign: flight });
        this._routes.set(flight, stops.map((stop) => ({ lat: stop.lat, lon: stop.lon, name: stop.city + ' (' + stop.code + ')' })));
      } catch (error) {
        this._routes.delete(flight);
      }
      this._drawList();
    }
  }

  // ------------------------------------------------------------------ ships

  // From above, bow up. Windows, hatches and pipes are cut out in white.
  const cut = (d) => '<path d="' + d + '" fill="#fff" opacity="0.8"/>';
  const hull = (wide, from, to) => { // A pointed bow and a square stern.
    const [l, r] = [12 - wide / 2, 12 + wide / 2];
    const shoulder = from + wide * 0.95;
    return shape(`M12,${from}C${12 + wide * 0.3},${from + wide * 0.25} ${r},${from + wide * 0.6} ${r},${shoulder}V${to - 0.8}Q${r},${to} ${r - 0.8},${to}H${l + 0.8}Q${l},${to} ${l},${to - 0.8}V${shoulder}C${l},${from + wide * 0.6} ${12 - wide * 0.3},${from + wide * 0.25} 12,${from}Z`);
  };
  const SHIPS = {
    cruise: { name: 'Cruise ship', size: 32, art: hull(7, 0.3, 23.7) + cut('M10.2,7.5H13.8V9H10.2ZM9.8,10.2H10.8V20.6H9.8ZM13.2,10.2H14.2V20.6H13.2ZM11.4,11.4H12.6V14H11.4ZM11.4,15.6H12.6V19.6H11.4Z') },
    passenger: { name: 'Passenger vessel', size: 24, art: hull(8, 2, 22) + cut('M9.8,9.4H14.2V11H9.8ZM9.8,12.4H14.2V18.8H9.8Z') },
    cargo: { name: 'Cargo ship', size: 32, art: hull(7, 0.3, 23.7) + cut('M10,6.6H14V9H10ZM10,10H14V12.4H10ZM10,13.4H14V15.8H10ZM9.6,19H14.4V20.8H9.6Z') },
    tanker: { name: 'Tanker', size: 32, art: hull(7.4, 0.3, 23.7) + cut('M11.6,5.6H12.4V17.6H11.6ZM9.8,9.4H14.2V10.2H9.8ZM9.8,13.2H14.2V14H9.8ZM9.6,19H14.4V20.8H9.6Z') },
    military: { name: 'Military vessel', size: 30, art: hull(5.6, 0.2, 23.8) + cut('M11.6,4.4H12.4V6.6H11.6ZM10.6,7.4H13.4V9H10.6ZM10.4,11H13.6V15.6H10.4ZM10.6,18H13.4V21.4H10.6Z') },
    fishing: { name: 'Fishing vessel', size: 20, art: hull(8, 2.4, 21.6) + cut('M9.8,8.6H14.2V12H9.8ZM11.5,13.4H12.5V19.8H11.5Z') },
    tug: { name: 'Tug', size: 20, art: hull(10.4, 3, 21) + cut('M9,9.6H15V14H9ZM11,16H13V18H11Z') },
    service: { name: 'Service vessel', size: 22, art: hull(8, 2, 22) + cut('M9.8,8H14.2V11.2H9.8ZM11.3,13H12.7V14.6H14.3V16H12.7V17.6H11.3V16H9.7V14.6H11.3Z') },
    fast: { name: 'High-speed craft', size: 22, art: shape('M12,1L15.4,9L16.4,21.6H13.2L12,18.6L10.8,21.6H7.6L8.6,9Z') + cut('M10.6,9.4H13.4V12.6H10.6Z') },
    sail: { name: 'Sailing vessel', size: 20, art: hull(6.4, 1.4, 22.4) + '<path d="M12,6.4Q19.4,11 17.4,18.4L12,16.4Z" stroke="#fff" stroke-width="0.8"/>' },
    pleasure: { name: 'Pleasure craft', size: 18, art: hull(8.6, 2, 22) + cut('M9.4,10.4Q12,8.6 14.6,10.4V12.4H9.4ZM9.8,14H14.2V18.6H9.8Z') },
    other: { name: 'Vessel', size: 20, art: hull(7.4, 2, 22) },
  };
  const SHIP_COLORS = [
    { color: '#ef6c00', text: 'Cargo, tanker', kinds: ['cargo', 'tanker'] },
    { color: '#0288d1', text: 'Passenger', kinds: ['cruise', 'passenger', 'fast'] },
    { color: '#00897b', text: 'Pleasure, sail', kinds: ['pleasure', 'sail'] },
    { color: '#5c6bc0', text: 'Working, military, other', kinds: [] },
  ];
  const FERRY = 'M6,6H18V9.96L12,8L6,9.96M3.94,19H4C5.6,19 7,18.12 8,17C9,18.12 10.4,19 12,19C13.6,19 15,18.12 16,17C17,18.12 18.4,19 20,19H20.05L21.95,12.31C22.03,12.06 22,11.78 21.89,11.54C21.76,11.3 21.55,11.12 21.29,11.04L20,10.62V6C20,4.89 19.1,4 18,4H15V1H9V4H6A2,2 0 0,0 4,6V10.62L2.71,11.04C2.45,11.12 2.24,11.3 2.11,11.54C2,11.78 1.97,12.06 2.05,12.31M20,21C18.61,21 17.22,20.53 16,19.67C13.56,21.38 10.44,21.38 8,19.67C6.78,20.53 5.39,21 4,21H2V23H4C5.37,23 6.74,22.65 8,22C10.5,23.3 13.5,23.3 16,22C17.26,22.65 18.62,23 20,23H22V21H20Z';

  // Seconds a ship is carried forward without news. Some places are heard from only every five minutes.
  const AFLOAT = 480; // Where the map shows water all the way.
  const UNCHARTED = 180; // Where it cannot tell.

  class ChannelNinerShipsCard extends ChannelNinerCard {
    static getConfigForm() {
      const form = super.getConfigForm();
      const own = { rows: 'Ships in the list', resting: 'Ships at rest' };
      const help = { rows: 'Ships under way come first, then the nearest. The rest are faded on the map.',
        resting: 'Docked or at anchor. Large means 100 meters (330 feet) or longer.',
        photos: 'Shown for a ship you tap: the ship itself, or for some a sister ship. Few small boats have one.',
        predict: 'Moves ships along their course between updates. Positions can be several minutes old.' };
      const names = ['title', 'rows', 'height', 'tile_url'];
      const [title, rows, height, tiles] = names.map((name) => form.schema.find((field) => field.name === name));
      const switches = form.schema.find((field) => field.type === 'grid').schema;
      return {
        schema: [title, rows, { name: 'resting', default: 'large', selector: { select: { mode: 'dropdown', options: [
          { value: 'large', label: 'Show large ships' }, { value: 'all', label: 'Show all' }, { value: 'none', label: 'Hide' }] } } },
        height, { type: 'grid', name: '', schema: switches }, tiles],
        computeLabel: (field) => own[field.name] ?? form.computeLabel(field),
        computeHelper: (field) => help[field.name] ?? form.computeHelper(field),
      };
    }

    get _request() {
      const { resting } = this._config;
      return { type: 'channel_niner/subscribe_ships', resting: ['all', 'none'].includes(resting) ? resting : 'large' };
    }

    get _kinds() { return SHIPS; }

    get _levels() { return SHIP_COLORS; }

    get _sign() { return FERRY; }

    get _calm() { return Boolean(this._sky?.calm); }

    get _many() { return 'ships'; }

    get _none() {
      if (this._sky?.silent) return ('No ship reports from this area. ' + (this._head.hidden ? text(this._sky.details) : '')).trim();
      const resting = this._sky?.at_rest;
      return 'No ships under way within ' + this._length(this._range, 0) + '.' + (resting ? ' ' + resting + ' at rest, not shown.' : '');
    }

    get _ahead() { return 150000; }

    get _patience() { return 900000; }

    _setUpHint(problem) {
      return problem === 'ships_off'
        ? 'Turn on "Also look for ships" under Settings, Devices & services, Channel Niner, Configure.' : super._setUpHint();
    }

    _listed(sky) { return sky.ships; }

    _read(raw, home) {
      const moving = raw.speed > 0;
      return { id: raw.id, name: raw.name, lat: raw.lat, lon: raw.lon, kind: SHIPS[raw.kind] ? raw.kind : 'other',
        still: !moving, speed: raw.speed, longest: UNCHARTED,
        track: moving ? raw.course ?? raw.heading : raw.heading ?? raw.course, turn: 0, climb: 0,
        seen: Math.max(0, Date.now() / 1000 - raw.heard), heard: raw.heard, length: raw.length, destination: raw.destination,
        flag: raw.flag, imo: raw.imo, ...(this._middle ? fromMiddle(home, raw.lat, raw.lon) : { miles: raw.miles, bearing: raw.bearing }) };
    }

    _accept(list, time) { super._accept(list, time, time); }

    // Along its course to the last of the water, so that a ship coming in to dock does not go on into town.
    _reach(item) {
      if (item.still || !item.speed || item.track === null || item.track === undefined) return undefined;
      const chart = !this._pictures && this._tiles?.getMaplibreMap?.();
      // Until it is drawn, all but the last view would seem to be land. It is looked at again then.
      if (!chart?.loaded()) return undefined;
      const layers = this._waters(chart);
      if (!layers.length) return undefined;
      const { clientWidth: width, clientHeight: height } = chart.getCanvas();
      const bare = { ...item, error: [0, 0], longest: AFLOAT };
      const spot = (seconds) => {
        const { lat, lon } = predict(bare, item.fixed + seconds * 1000);
        const at = chart.project([lon, lat]);
        if (at.x < 0 || at.y < 0 || at.x > width || at.y > height) return null; // Out of sight.
        return { x: at.x, y: at.y, wet: chart.queryRenderedFeatures(at, { layers }).length > 0 };
      };
      const first = spot(0);
      if (!first) return undefined;
      const second = item.speed * 1852 / 3600; // Meters.
      const step = Math.max(AFLOAT / 100, 40 / second);
      let last = first.wet ? 0 : null;
      for (let at = step; at <= AFLOAT; at += step) {
        const here = spot(at);
        if (!here) return AFLOAT;
        if (here.wet) last = at;
        // At its berth the map may have it on the quay: it has 200 meters to find the water.
        else if (last !== null || at * second > 200) return last ?? 0;
      }
      return AFLOAT;
    }

    _waters(chart) {
      return chart.getStyle().layers.filter((layer) => layer.type === 'fill' && (layer['source-layer'] ?? layer.id) === 'water').map((layer) => layer.id);
    }

    _chart() {
      if (!this._config.predict) return;
      const now = Date.now();
      let changed = false;
      for (const item of this._aircraft) {
        const reach = this._reach(item);
        if (reach === undefined || Math.abs(reach - item.longest) < 1) continue;
        const drawn = predict(item, now);
        item.longest = reach;
        item.since = now;
        item.error = [0, 0];
        if (this._charted) { // Not at first, when nobody has seen it elsewhere.
          const right = predict(item, now);
          item.error = [drawn.lat - right.lat, drawn.lon - right.lon];
        }
        changed = true;
      }
      this._charted = true;
      if (changed) this._move();
    }

    _rank(item) { return item.still ? 1 : 0; }

    _color(item) { return (SHIP_COLORS.find((group) => group.kinds.includes(item.kind)) ?? SHIP_COLORS.at(-1)).color; }

    _thank() {
      const parts = (this._sky?.credits ?? [{ name: 'Open Waters AIS', url: 'https://openwaters.io/ais/' }]).map(({ name, url }) => {
        const part = element(/^https:\/\//.test(url) ? 'a' : 'span', '', name);
        if (part.localName === 'a') Object.assign(part, { href: url, target: '_blank', rel: 'noreferrer' });
        return part;
      });
      this._thanks?.replaceChildren('Positions: ', ...parts.flatMap((part, index) => (index ? [', ', part] : [part])));
    }

    _size(item) {
      if (!item.length) return '';
      return this._sky?.metric ? Math.round(item.length) + ' m' : Math.round(item.length * 3.28084).toLocaleString(this._hass.locale?.language) + ' ft';
    }

    _describe(item) { return [SHIPS[item.kind].name, this._size(item)].filter(Boolean).join(' · '); }

    _measure(item) { return item.still ? 'At rest' : item.speed.toFixed(item.speed < 10 ? 1 : 0) + ' knots'; }

    _photoRequest(item) { return (item.imo || (item.flag === 'US' && item.length >= 90)) && { type: 'channel_niner/ship_photo', ship: item.id }; }

    _lookUp(item) { this._lookUpPhoto(item); }

    _details(item) {
      const box = element('div', 'more');
      if (item.destination) box.append(element('div', '', (item.still ? 'Destination entered: ' : 'Bound for ') + item.destination));
      if (!item.still) {
        const speed = this._sky?.metric ? Math.round(item.speed * 1.852) + ' km/h' : Math.round(item.speed * 1.15078) + ' mph';
        box.append(element('div', '', speed + (item.track === null ? '' : ', heading ' + compass(item.track))));
      }
      let country = '';
      try {
        country = item.flag && new Intl.DisplayNames([this._hass.locale?.language || 'en'], { type: 'region' }).of(item.flag);
      } catch (error) { /* An unknown flag is left out. */ }
      const minutes = Math.round((Date.now() / 1000 - item.heard) / 60);
      box.append(element('div', '', [country && 'Flag: ' + country, 'Heard ' + (minutes < 1 ? 'just now' : minutes + ' min ago')].filter(Boolean).join(' · ')));
      const link = element('a', '', 'Look up on MarineTraffic');
      link.href = 'https://www.marinetraffic.com/en/ais/details/ships/mmsi:' + encodeURIComponent(item.id);
      link.target = '_blank';
      link.rel = 'noreferrer';
      box.append(link);
      const photo = this._photos.get(item.id);
      if (photo) box.append(photo);
      return box;
    }
  }

  window.customCards = window.customCards || [];
  for (const [type, card, name, description] of [
    ['channel-niner-card', ChannelNinerCard, 'Channel Niner', 'A live map and list of the aircraft flying near home.'],
    ['channel-niner-ships-card', ChannelNinerShipsCard, 'Channel Niner Ships', 'A live map and list of the ships near home.'],
  ]) {
    if (!customElements.get(type)) customElements.define(type, card);
    if (!window.customCards.some((other) => other.type === type)) {
      window.customCards.push({ type, name, description, preview: false,
        documentationURL: 'https://github.com/FortranFour/channel-niner' });
    }
  }
})();
