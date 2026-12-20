(function () {
  var el = H.el, S = H.svg;
  H.load().then(function (d) {
    H.chrome("river", "River of schools");
    var main = document.getElementById("main");
    main.appendChild(el("h1", {text: "River of schools: who thought what, and when"}));
    main.appendChild(el("p", {class: "lead", text: "Each row is a school of thought. Time runs left to right. Click a dot to read about it."}));
    main.appendChild(el("div", {class: "wlfbox"}, el("p", {html: "<strong>Where today's research fits:</strong> our paper on propaganda on Persian Twitter around Woman Life Freedom (under revision) sits at the right-hand end of the river."}), el("a", {class: "btn", href: d.wlf_url}, "Read about our research")));
    // legend in words
    var lg = el("div", {class: "legend"});
    lg.appendChild(el("span", {}, S("svg", {viewBox: "0 0 46 14"}, S("path", {d: "M44 7H4M10 2L3 7l7 5", class: "lg-b"})), "Solid line: this idea builds on an older one (the arrow points back to it)"));
    lg.appendChild(el("span", {}, S("svg", {viewBox: "0 0 46 14"}, S("path", {d: "M44 7H4M10 2L3 7l7 5", class: "lg-c"})), "Dashed red line: this challenges an older one"));
    lg.appendChild(el("span", {class: "deskonly", text: "Time is squeezed between the breaks marked //, so the 1920s to 1960s, 1988 and 2016 onward are all readable."}));
    main.appendChild(lg);
    var evs = d.events.concat([d.wlf]);
    var lanes = d.lanes.map(function (l) { return l.id; }).concat(["wlf"]);
    // ---- desktop SVG ----
    var W = 900, LX = 122, LH = 160, TOP = 52, H_ = TOP + lanes.length * LH + 6;
    var segs = [[1920, 1962, 138, 372], [1986, 1990, 410, 500], [2014, 2024.6, 540, 878]];
    function X(y) { for (var k = 0; k < segs.length; k++) { var s = segs[k]; if (y <= s[1] + .01) return s[2] + (y - s[0]) / (s[1] - s[0]) * (s[3] - s[2]); } return segs[2][3]; }
    var cy = {}; lanes.forEach(function (l, n) { cy[l] = TOP + n * LH + LH / 2; });
    var pos = {};
    lanes.forEach(function (l) {
      var list = evs.filter(function (e) { return e.lane === l; }).sort(function (a, b) { return a.year - b.year; });
      var slots = [[], [], [], []], order = [0, 1, 2, 3], lastx = -99;
      list.forEach(function (e) {
        var x = e.isWlf ? W - 44 : X(e.year); if (x - lastx < 17) x = lastx + 17; lastx = x;
        var wlines = wrap((e.isWlf ? "" : e.year + " ") + e.short, 20), w = 6.4 * Math.max.apply(null, wlines.map(function (s) { return s.length; })) + 6, chosen = 0;
        for (var k = 0; k < 4; k++) { var s = slots[order[k]]; if (!s.length || s[s.length - 1] < x - w / 2 - 8) { chosen = order[k]; break; } if (k === 3) chosen = order[3]; }
        slots[chosen].push(x + w / 2);
        pos[e.id] = {x: x, y: cy[l], slot: chosen, lines: wlines};
      });
    });
    function wrap(t, n) { var words = t.split(" "), lines = [], cur = ""; words.forEach(function (w) { if ((cur + " " + w).trim().length > n && cur) { lines.push(cur); cur = w; } else cur = (cur + " " + w).trim(); }); lines.push(cur); return lines; }
    var svg = S("svg", {viewBox: "0 0 " + W + " " + H_, role: "group", "aria-label": "River of schools of thought"});
    var defs = S("defs");
    [["ab", "var(--fg)"], ["ac", "var(--challenge)"]].forEach(function (m) { defs.appendChild(S("marker", {id: m[0], viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "11", markerHeight: "11", markerUnits: "userSpaceOnUse", orient: "auto-start-reverse"}, S("path", {d: "M0 0L10 5L0 10z", fill: m[1]}))); });
    svg.appendChild(defs);
    lanes.forEach(function (l, n) {
      svg.appendChild(S("rect", {x: 0, y: TOP + n * LH, width: W, height: LH, class: "lanebg" + (n % 2 ? " alt" : "")}));
      svg.appendChild(S("path", {d: "M" + (LX - 14) + " " + cy[l] + "H" + (W - 6), class: "lane-line"}));
      var nm = (l === "wlf" ? "Our research" : d.lane[l]).split(" and "); 
      var t = S("text", {x: 12, y: cy[l] - 6 * (nm.length - 1), class: "lane-name", fill: l === "wlf" ? "var(--accent)" : "var(--l-" + l + ")"});
      wrap(l === "wlf" ? "Our research" : d.lane[l], 15).forEach(function (s, k) { t.appendChild(S("tspan", {x: 12, dy: k ? 16 : 0, text: s})); }); svg.appendChild(t);
    });
    // axis: ticks
    [[1920, 1940, 1960], [1988], [2016, 2020, 2024]].forEach(function (g) { g.forEach(function (y) { svg.appendChild(S("text", {x: X(y), y: 22, "text-anchor": "middle", class: "axis", text: y})); svg.appendChild(S("path", {d: "M" + X(y) + " 28v" + (H_ - 28), stroke: "var(--line)", "stroke-dasharray": "2 6"})); }); });
    [(372 + 410) / 2, (500 + 540) / 2].forEach(function (x) { svg.appendChild(S("text", {x: x, y: 22, "text-anchor": "middle", class: "axis", text: "//"})); svg.appendChild(S("path", {d: "M" + x + " 28v" + (H_ - 28), stroke: "var(--muted)", "stroke-width": 1.5})); });
    var KEY = {lippmann1922: 1, peopleschoice1944: 1, hermanchomsky1988: 1, woolley2016: 1, bail2020: 1, roozenbeek2022: 1, wlf: 1};
    var gE = S("g"), gN = S("g"); svg.appendChild(gE); svg.appendChild(gN);
    var edges = [];
    evs.forEach(function (e) { e.links.forEach(function (l) {
      var a = pos[e.id], b = pos[l.to], dx = Math.abs(a.x - b.x), sameLane = e.lane === d.by[l.to].lane;
      var r = 7, ex = b.x + (a.x > b.x ? r + 3 : -r - 3), sx = a.x - (a.x > b.x ? r : -r), sy = a.y, ey = b.y, p;
      if (sameLane) { var by = a.y + 40 + (l.type === "challenges" ? 14 : 0); p = "M" + sx + " " + sy + "C" + (sx - dx * .2) + " " + by + " " + (ex + dx * .2) + " " + by + " " + ex + " " + (ey + 9); }
      else { var m = Math.max(40, dx * .5); p = "M" + sx + " " + sy + "C" + (sx - m) + " " + sy + " " + (ex + m) + " " + ey + " " + ex + " " + ey; }
      var path = S("path", {d: p, class: "edge " + (l.type === "challenges" ? "c" : "b"), "marker-end": "url(#" + (l.type === "challenges" ? "ac" : "ab") + ")"});
      gE.appendChild(path); edges.push({from: e.id, to: l.to, path: path});
    }); });
    var nodes = {};
    evs.forEach(function (e) {
      var p = pos[e.id], g = S("g", {class: "dotg" + (KEY[e.id] ? " key" : ""), tabindex: 0, role: "button", "aria-label": (e.isWlf ? "" : e.year + ": ") + e.short + " (" + (e.isWlf ? "our research" : d.lane[e.lane]) + ")", transform: "translate(" + p.x + " " + p.y + ")"});
      var col = e.isWlf ? "var(--accent)" : "var(--l-" + e.lane + ")";
      g.appendChild(S("circle", {class: "halo", r: 14}));
      g.appendChild(e.isWlf ? S("path", {d: "M0 -10L10 0L0 10L-10 0z", fill: col, stroke: "var(--card)", "stroke-width": 2}) : S("circle", {r: 7, fill: col, stroke: "var(--card)", "stroke-width": 2}));
      var up = p.slot % 2 === 0, lvl = p.slot < 2 ? 0 : 1, n = p.lines.length, lh = 14;
      var yy = up ? -(15 + lvl * 38) - (n - 1) * lh : 15 + lvl * 38 + 11;
      var anc = p.x > W - 70 ? "end" : "middle", ox = anc === "end" ? 12 : 0;
      var t = S("text", {x: ox, y: yy, "text-anchor": anc, class: "lbl"});
      var yr = p.lines;
      yr.forEach(function (s, k) { t.appendChild(S("tspan", {x: ox, dy: k ? lh : 0, text: s})); });
      if (lvl) g.appendChild(S("path", {d: "M0 " + (up ? -8 : 8) + "V" + (up ? yy + n * lh - 8 : yy - 12), stroke: "var(--muted)", "stroke-width": 1, class: "ldr"}));
      g.appendChild(t);
      g.addEventListener("click", function () { select(e.id); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(e.id); } });
      gN.appendChild(g); nodes[e.id] = {g: g, t: t};
    });
    var allBtn = el("button", {class: "hbtn", type: "button", "aria-pressed": "false", onclick: function () { var on = !svg.classList.contains("all"); svg.classList.toggle("all", on); allBtn.setAttribute("aria-pressed", on); allBtn.textContent = on ? "Hide all links" : "Show all links"; }}, "Show all links");
    var box = el("div", {class: "chartbox"}, el("div", {class: "tools"}, el("span", {class: "src", text: "Links are drawn for the selected dot. Hover or focus a dot to read its label."}), allBtn), svg), side = el("aside", {class: "side", "aria-live": "polite"});
    var sel = null;
    function showCard() { side.textContent = ""; if (!sel) { side.appendChild(el("div", {class: "card empty", text: "Select a dot to see what it says, its source, and what it builds on or challenges."})); return; } side.appendChild(H.eventCard(d, d.by[sel], select, "h2")); }
    function select(id) {
      sel = id; var rel = {}; rel[id] = 1;
      edges.forEach(function (ed) { var on = ed.from === id || ed.to === id; ed.path.classList.toggle("hi", on); if (on) { rel[ed.from] = 1; rel[ed.to] = 1; } });
      svg.classList.add("dim", "has");
      Object.keys(nodes).forEach(function (k) { nodes[k].g.classList.toggle("sel", k === id); nodes[k].g.classList.toggle("rel", !!rel[k]); nodes[k].t.classList.toggle("rel", !!rel[k]); nodes[k].t.classList.toggle("sel", k === id); });
      showCard(); renderMobile();
    }
    var wrapEl = el("div", {class: "wrap"}, box, side); main.appendChild(wrapEl); showCard();
    // ---- phone list ----
    var vl = el("div", {class: "vlist"}); main.appendChild(vl);
    var active = {}; d.lanes.forEach(function (l) { active[l.id] = true; });
    function renderMobile() {
      vl.textContent = "";
      var chips = el("div", {class: "chips", role: "group", "aria-label": "Show schools"});
      d.lanes.forEach(function (l) { chips.appendChild(el("button", {type: "button", class: "chip " + l.id, "aria-pressed": active[l.id] ? "true" : "false", onclick: function () { active[l.id] = !active[l.id]; renderMobile(); }}, el("span", {text: (active[l.id] ? "✓ " : "") + l.name}))); });
      vl.appendChild(chips);
      vl.appendChild(el("p", {class: "src", text: "Tap a school to hide or show it. Tap an event to open it. Arrows are written out in words inside each event."}));
      var last = null;
      evs.slice().sort(function (a, b) { return (a.isWlf ? 9999 : a.year) - (b.isWlf ? 9999 : b.year); }).forEach(function (e) {
        if (!e.isWlf && !active[e.lane]) return;
        var dec = e.isWlf ? "Today" : Math.floor(e.year / 10) * 10 + "s";
        if (dec !== last) { vl.appendChild(el("h2", {class: "vdec", text: dec})); last = dec; }
        var open = sel === e.id;
        vl.appendChild(el("button", {type: "button", class: "vitem " + e.lane, "aria-expanded": open ? "true" : "false", onclick: function () { sel = open ? null : e.id; renderMobile(); }},
          el("span", {class: "chip " + e.lane, text: e.isWlf ? "Our research" : d.lane[e.lane]}), " ", el("strong", {text: e.isWlf ? "" : String(e.year)}), el("b", {text: e.short})));
        if (open) vl.appendChild(H.eventCard(d, e, function (id) { select(id); }, "h3"));
      });
    }
    renderMobile();
  });
})();
