(function () {
  var el = H.el, S = H.svg;
  H.load().then(function (d) {
    H.chrome("tree", "Family tree of works");
    var main = document.getElementById("main");
    main.appendChild(el("h1", {text: "Family tree of works: who built on whom"}));
    main.appendChild(el("p", {class: "lead", text: "Each box is a key work, oldest at the top. Choose a work to see what it built on and who built on it."}));
    main.appendChild(el("div", {class: "wlfbox"}, el("p", {html: "<strong>Where today's research fits:</strong> our paper on propaganda on Persian Twitter around Woman Life Freedom (a 2023 thesis, being revised in 2026) is the last box, at the bottom, joined to the works it cites."}), el("a", {class: "btn", href: d.wlf_url}, "Read about our research")));
    var lg = el("div", {class: "legend deskonly"});
    lg.appendChild(el("span", {}, S("svg", {viewBox: "0 0 46 14"}, S("path", {d: "M4 7H42M36 2l7 5-7 5", class: "lg-b"})), "Solid line: the newer work builds on the older one (arrow points to the newer)"));
    lg.appendChild(el("span", {}, S("svg", {viewBox: "0 0 46 14"}, S("path", {d: "M4 7H42M36 2l7 5-7 5", class: "lg-c"})), "Dashed red line: the newer work challenges the older one"));
    main.appendChild(lg);
    var evs = d.events.concat([d.wlf]), lanes = d.lanes.map(function (l) { return l.id; });
    var CW = 218, NW = 196, NH = 58, RH = 84, LX = 52, TOP = 40;
    var order = d.events.slice().sort(function (a, b) { return a.year - b.year || lanes.indexOf(a.lane) - lanes.indexOf(b.lane); });
    var rows = [], row = {};
    order.forEach(function (e) {
      var last = rows[rows.length - 1];
      if (last && last.year === e.year && !last.lanes[e.lane]) { last.lanes[e.lane] = 1; row[e.id] = rows.length - 1; }
      else { rows.push({year: e.year, lanes: (function () { var o = {}; o[e.lane] = 1; return o; })()}); row[e.id] = rows.length - 1; }
    });
    rows.push({year: "2023→26", lanes: {}}); row.wlf = rows.length - 1;
    var W = LX + lanes.length * CW + 6, Ht = TOP + rows.length * RH + 6;
    var pos = {};
    d.events.forEach(function (e) { pos[e.id] = {x: LX + lanes.indexOf(e.lane) * CW + CW / 2, y: TOP + row[e.id] * RH + RH / 2}; });
    pos.wlf = {x: LX + 2 * CW, y: TOP + row.wlf * RH + RH / 2};
    var svg = S("svg", {viewBox: "0 0 " + W + " " + Ht, role: "group", "aria-label": "Family tree of works"});
    var defs = S("defs");
    [["ab", "var(--fg)"], ["ac", "var(--challenge)"]].forEach(function (m) { defs.appendChild(S("marker", {id: m[0], viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "11", markerHeight: "11", markerUnits: "userSpaceOnUse", orient: "auto"}, S("path", {d: "M0 0L10 5L0 10z", fill: m[1]}))); });
    svg.appendChild(defs);
    d.lanes.forEach(function (l, n) { svg.appendChild(S("text", {x: LX + n * CW + CW / 2, y: 22, "text-anchor": "middle", class: "colhead", fill: "var(--l-" + l.id + ")", text: l.name.length > 24 ? l.name.replace(" and ", " & ") : l.name})); });
    rows.forEach(function (r, n) { var y = TOP + n * RH + RH / 2; svg.appendChild(S("path", {d: "M" + (LX - 6) + " " + y + "H" + W, class: "rowline"})); svg.appendChild(S("text", {x: 6, y: y + 4, class: "yr", text: r.year})); });
    var gE = S("g"), gN = S("g"); svg.appendChild(gE); svg.appendChild(gN);
    var edges = [];
    evs.forEach(function (e) { e.links.forEach(function (l) {
      var c = pos[e.id], p = pos[l.to], same = Math.abs(c.x - p.x) < 5, ch = l.type === "challenges", path;
      if (same && row[e.id] - row[l.to] > 1) { var xr = p.x + NW / 2, o = 34 + (ch ? 10 : 0); path = "M" + xr + " " + p.y + "C" + (xr + o) + " " + p.y + " " + (xr + o) + " " + (c.y) + " " + xr + " " + c.y; }
      else { var sy = p.y + NH / 2, ey = c.y - NH / 2 - 3, m = (ey - sy) * .5; path = "M" + p.x + " " + sy + "C" + p.x + " " + (sy + m) + " " + c.x + " " + (ey - m) + " " + c.x + " " + ey; }
      var el_ = S("path", {d: path, class: "edge " + (ch ? "c" : "b"), "marker-end": "url(#" + (ch ? "ac" : "ab") + ")"}); gE.appendChild(el_); edges.push({from: l.to, to: e.id, path: el_});
    }); });
    function wrap(t, n, max) { var words = t.split(" "), lines = [], cur = ""; words.forEach(function (w) { if ((cur + " " + w).trim().length > n && cur) { lines.push(cur); cur = w; } else cur = (cur + " " + w).trim(); }); lines.push(cur); if (lines.length > max) { lines = lines.slice(0, max); lines[max - 1] = lines[max - 1].replace(/\s*\S*$/, "") + "…"; } return lines; }
    var nodes = {};
    evs.forEach(function (e) {
      var p = pos[e.id], col = e.isWlf ? "var(--accent)" : "var(--l-" + e.lane + ")", w = e.isWlf ? 300 : NW;
      var g = S("g", {class: "nd", tabindex: 0, role: "button", "aria-label": e.work.authors + " " + e.work.year + ": " + e.short, transform: "translate(" + (p.x - w / 2) + " " + (p.y - NH / 2) + ")"});
      g.appendChild(S("rect", {width: w, height: NH, rx: 9, stroke: col}));
      var au = e.work.authors; if (au.length > 22) au = au.slice(0, 21).replace(/\s*\S*$/, "") + "…";
      g.appendChild(S("text", {x: 10, y: 17, class: "a", text: (e.isWlf ? "2023 thesis, revised 2026" : e.year + " · " + au) + (!e.isWlf && e.work.year != e.year ? " (" + e.work.year + ")" : "")}));
      wrap(e.isWlf ? "Our WLF paper" : e.short, 31, 2).forEach(function (s, k) { g.appendChild(S("text", {x: 10, y: 34 + k * 14, class: "t", text: s})); });
      g.addEventListener("click", function () { select(e.id); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(e.id); } });
      gN.appendChild(g); nodes[e.id] = g;
    });
    var allBtn = el("button", {class: "hbtn", type: "button", onclick: function () { var on = !svg.classList.contains("all"); svg.classList.toggle("all", on); allBtn.textContent = on ? "Hide all links" : "Show all links"; }}, "Show all links");
    var box = el("div", {class: "chartbox"}, el("div", {class: "tools"}, el("span", {class: "src", text: "Links are drawn for the selected work."}), allBtn), svg), side = el("aside", {class: "side", "aria-live": "polite"}), sel = null;
    function showCard() { side.textContent = ""; side.appendChild(sel ? H.eventCard(d, d.by[sel], select, "h2") : el("div", {class: "card empty", text: "Select a work to see what it built on, who built on it, and where to read it."})); }
    function select(id) {
      sel = id; var rel = {}; rel[id] = 1;
      edges.forEach(function (ed) { var on = ed.from === id || ed.to === id; ed.path.classList.toggle("hi", on); if (on) { rel[ed.from] = rel[ed.to] = 1; } });
      svg.classList.add("dim", "has");
      Object.keys(nodes).forEach(function (k) { nodes[k].classList.toggle("sel", k === id); nodes[k].classList.toggle("rel", !!rel[k]); });
      showCard(); renderMobile();
    }
    main.appendChild(el("div", {class: "wrap"}, box, side)); showCard();
    var vl = el("div", {class: "vlist"}); main.appendChild(vl);
    function renderMobile() {
      vl.textContent = "";
      vl.appendChild(el("p", {class: "src", text: "Oldest first. Tap a work to see its source and its family."}));
      evs.slice().sort(function (a, b) { return (a.isWlf ? 9999 : a.year) - (b.isWlf ? 9999 : b.year); }).forEach(function (e) {
        var open = sel === e.id, from = e.out.map(function (l) { return H.REL[l.type] + " " + d.by[l.to].work.authors + " " + d.by[l.to].work.year; });
        vl.appendChild(el("button", {type: "button", class: "vitem " + e.lane, "aria-expanded": open ? "true" : "false", onclick: function () { sel = open ? null : e.id; renderMobile(); }},
          el("strong", {text: e.isWlf ? "Our research · 2023 thesis, revised 2026" : e.year + " · " + e.work.authors}), el("b", {text: e.short}), from.length ? el("small", {text: "↑ " + from.join("; ")}) : null));
        if (open) vl.appendChild(H.eventCard(d, e, function (id) { select(id); }, "h3"));
      });
    }
    renderMobile();
  });
})();
