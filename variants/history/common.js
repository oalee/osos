/* Shared helpers for the history-of-ideas variants. Plain JS, no dependencies. */
var H = (function () {
  var SHORT = {lippmann1922:"Lippmann: pictures in our heads",lasswell1927:"Lasswell: propaganda as technique",bernays1928:"Bernays: persuasion by experts",ipa1937:"Teaching people to spot it",peopleschoice1944:"Voters: campaigns reinforce",katz1955:"Two-step flow of influence",mcguire1961:"Inoculation theory",hermanchomsky1988:"Propaganda model of news",bineham1988:"Was the 'needle' ever a theory?",woolley2016:"Computational propaganda",allcott2017:"Fake news: little seen",woolley2018:"Country case studies",vosoughi2018:"False news spreads faster",bail2020:"Troll exposure: no effect",sanmartino2020:"Detecting techniques automatically",roozenbeek2022:"Prebunking videos help",eady2023:"Troll exposure was narrow",wlf:"Our WLF paper: 2023 thesis, revised 2026"};
  var KIND = {theory: "Idea", finding: "Study result", challenge: "Pushback", method: "Method"};
  var REL = {"builds-on": "builds on", "challenges": "challenges", "supersedes": "replaces"};
  var REL_BY = {"builds-on": "built on by", "challenges": "challenged by", "supersedes": "replaced by"};
  function el(tag, attrs) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === "text") e.textContent = attrs[k]; else if (k === "html") e.innerHTML = attrs[k]; else if (k.slice(0, 2) === "on") e.addEventListener(k.slice(2), attrs[k]); else if (attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]); }
    for (var i = 2; i < arguments.length; i++) { var c = arguments[i]; if (c === null || c === undefined) continue; e.appendChild(typeof c === "string" ? document.createTextNode(c) : c); }
    return e;
  }
  function svg(tag, attrs) {
    var e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (var k in (attrs || {})) { if (k === "text") e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); }
    for (var i = 2; i < arguments.length; i++) if (arguments[i]) e.appendChild(arguments[i]);
    return e;
  }
  function setTheme(t) { document.documentElement.setAttribute("data-theme", t); try { localStorage.setItem("osos-theme", t); localStorage.setItem("osos.theme", t); } catch (e) {} }
  var saved = null; try { saved = localStorage.getItem("osos.theme") || localStorage.getItem("osos-theme"); } catch (e) {}
  setTheme(saved || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  var NAV = [["story", "story", "Story"], ["river", "river", "river"], ["tree", "family tree", "family tree"]];
  function chrome(current, title, lead) {
    var top = el("header", {class: "top"},
      el("a", {class: "brand", href: "../"}, "OSOS · History of ideas"),
      el("span", {class: "ai", text: "Curated by AI, not reviewed by a person"}),
      el("button", {class: "hbtn", type: "button", id: "theme", onclick: function () { setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark"); }}, "Light / dark"));
    // on the site build (build-en.sh sets it): the project this history belongs to
    if (window.OSOS_PART_OF) top.appendChild(el("span", {class: "partof"}, "Part of: ", el("a", {href: window.OSOS_PART_OF.href}, window.OSOS_PART_OF.title)));
    var bar = el("nav", {class: "bar", "aria-label": "Other views"}, el("b", {text: "History of ideas"}));
    NAV.forEach(function (n) { bar.appendChild(el("span", {class: "sep", "aria-hidden": "true"}, "·")); bar.appendChild(n[0] === current ? el("b", {text: n[1]}) : el("a", {href: "../" + n[0] + "/"}, n[1])); });
    bar.appendChild(el("span", {class: "sep", "aria-hidden": "true"}, "·"));
    bar.appendChild(el("a", {href: "https://ososcience.duckdns.org/en/wiki-propaganda/"}, "current site"));
    document.body.insertBefore(top, document.body.firstChild);
    document.body.appendChild(bar);
    document.title = title + " · How ideas about propaganda developed (OSOS)";
  }
  function load() { return fetch("../data.json").then(function (r) { return r.json(); }).then(prep); }
  function prep(d) {
    d.by = {}; d.lane = {};
    d.lanes.forEach(function (l) { d.lane[l.id] = l.name; });
    d.events.forEach(function (e) { d.by[e.id] = e; e.out = []; e.in = []; e.short = SHORT[e.id] || e.title; });
    d.events.forEach(function (e) { e.links.forEach(function (l) { e.out.push(l); d.by[l.to].in.push({type: l.type, to: e.id}); }); });
    // Our paper: built from the works the WLF project cites (graph.yml cited_by), shown as a distinct node.
    var w = {id: "wlf", year: 2023, kind: "paper", lane: "wlf", title: "Our research: propaganda on Persian Twitter around Woman Life Freedom", short: SHORT.wlf, isWlf: true,
      text: "A draft based on a 2023 master's thesis, being revised into a paper in the open (2026) and expected to change. It studies propaganda on Twitter around the Woman Life Freedom movement. It cites the works linked here, so it sits where the debate stands today.",
      links: d.wlf_builds_on.map(function (id) { return {type: "builds-on", to: id}; }), in: [], out: [], work: {title: "Propaganda on Twitter around Woman Life Freedom (draft)", authors: "OSOS project", year: "2023 thesis, revised 2026", link: d.wlf_url}};
    w.out = w.links.slice(); w.links.forEach(function (l) { d.by[l.to].in.push({type: l.type, to: "wlf"}); });
    d.by.wlf = w; d.wlf = w; d.lane.wlf = "Our research";
    return d;
  }
  function relList(d, title, items, select, byWord) {
    if (!items.length) return null;
    var ul = el("ul");
    items.forEach(function (l) { var e = d.by[l.to]; ul.appendChild(el("li", {}, (byWord ? REL_BY : REL)[l.type] + " ", select ? el("button", {type: "button", onclick: function () { select(e.id); }}, e.year + " " + e.short) : el("span", {text: e.year + " " + e.short}))); });
    return el("div", {class: "rel"}, ul);
  }
  /* Card for one event. select(id) makes related events clickable. */
  function eventCard(d, e, select, tag) {
    var c = el("div", {class: "card ev"});
    c.appendChild(el("div", {}, el("span", {class: "chip " + e.lane, text: d.lane[e.lane]}), " ", e.isWlf ? null : el("span", {class: "chip kind", text: KIND[e.kind]}), " ", el("strong", {text: " " + e.year})));
    c.appendChild(el(tag || "h3", {text: e.title}));
    c.appendChild(el("p", {text: e.text, style: "margin:.4em 0"}));
    var w = e.work;
    c.appendChild(el("p", {class: "src"}, "Source: " + w.authors + " (" + w.year + "), " + w.title + ". ", w.link ? el("a", {href: w.link, rel: "noopener"}, e.isWlf ? "Open the project" : "Open the work") : "No link available"));
    var out = e.out.map(function (l) { return l; });
    var a = relList(d, "", out, select, false), b = relList(d, "", e.in, select, true);
    if (a) { c.appendChild(el("div", {class: "rel"}, el("h4", {text: e.isWlf ? "It cites and builds on" : "Where it comes from"}))); a.firstChild.className = ""; c.lastChild.appendChild(a.firstChild); }
    if (b) { c.appendChild(el("div", {class: "rel"}, el("h4", {text: "What came after"}))); c.lastChild.appendChild(b.firstChild); }
    if (!a && !b) c.appendChild(el("p", {class: "src", text: "No direct links to other events are recorded for this one."}));
    return c;
  }
  return {el: el, svg: svg, chrome: chrome, load: load, eventCard: eventCard, KIND: KIND, REL: REL, REL_BY: REL_BY};
})();
