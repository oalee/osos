(function () {
  var el = H.el, S = H.svg;
  var ART = {
    // 1: newspaper -> head with a picture in a thought bubble
    c1: function () { return '<rect class="sfill" x="20" y="35" width="90" height="110" rx="6"/><rect class="sacc" x="30" y="46" width="70" height="22" rx="3"/><path class="sline" d="M30 82h70M30 96h70M30 110h50M30 124h60"/><path class="sline" d="M122 90h42"/><path class="sline" d="M156 82l10 8-10 8"/><circle class="sfill" cx="230" cy="105" r="30"/><path class="sline" d="M200 150c0-22 60-22 60 0"/><circle class="sfill" cx="262" cy="42" r="30"/><circle class="sfill" cx="246" cy="76" r="5"/><circle class="sfill" cx="238" cy="88" r="3"/><path class="sred" d="M246 50l12-10 8 10 10-14"/><text class="st" x="190" y="164">picture in the head</text>'; },
    // 2: opinion leader passing a message, with a small shield
    c2: function () { return '<circle class="sfill" cx="50" cy="90" r="24"/><path class="sline" d="M76 90h42"/><circle class="sacc" cx="145" cy="90" r="22"/><path class="sline" d="M168 78l40-32M168 90h42M168 102l40 32"/><circle class="sfill" cx="228" cy="42" r="14"/><circle class="sfill" cx="232" cy="90" r="14"/><circle class="sfill" cx="228" cy="138" r="14"/><path class="sgrn" d="M278 56l24 8v22c0 18-14 28-24 32-10-4-24-14-24-32V64z"/><text class="st" x="22" y="140">media</text><text class="st" x="108" y="136">trusted person</text><text class="st" x="246" y="30">shield</text>'; },
    // 3: funnel with filters
    c3: function () { return '<path class="sfill" d="M40 30h240l-80 60v40h-80V90z"/><path class="sline" d="M80 52h160M120 72h80"/><circle class="sred" cx="95" cy="40" r="3"/><path class="sacc" d="M144 136h32v16h-32z"/><text class="st" x="52" y="24">owners · advertisers · sources</text><text class="st" x="186" y="148">the news we see</text>'; },
    // 4: bots amplifying to a crowd
    c4: function () { return '<rect class="sfill" x="24" y="60" width="52" height="46" rx="8"/><circle class="sacc" cx="42" cy="80" r="5"/><circle class="sacc" cx="60" cy="80" r="5"/><path class="sline" d="M42 96h18M50 60v-14"/><circle class="sfill" cx="50" cy="40" r="5"/><path class="sline" d="M86 70l60-30M86 83l62 0M86 96l60 32"/><g class="sfill"><circle cx="170" cy="40" r="10"/><circle cx="170" cy="83" r="10"/><circle cx="170" cy="128" r="10"/><circle cx="214" cy="60" r="10"/><circle cx="214" cy="106" r="10"/><circle cx="258" cy="83" r="10"/></g><path class="sline" d="M180 42l24 14M180 83l24-20M180 128l24-20M224 62l24 18M224 104l24-16"/><text class="st" x="14" y="130">fake accounts</text><text class="st" x="196" y="158">spread</text>'; },
    // 5: magnifier over a crowd + test
    c5: function () { return '<g class="sfill"><circle cx="60" cy="50" r="10"/><circle cx="100" cy="90" r="10"/><circle cx="60" cy="130" r="10"/><circle cx="140" cy="50" r="10"/><circle cx="150" cy="130" r="10"/></g><circle class="sfill" cx="195" cy="85" r="44"/><circle class="sacc" cx="180" cy="80" r="6"/><circle class="sacc" cx="210" cy="95" r="6"/><path class="sline" d="M227 117l36 36"/><path class="sgrn" d="M270 40l16 6v16c0 12-9 20-16 22-7-2-16-10-16-22V46z"/><text class="st" x="150" y="24">did views change?</text>'; },
    // 6: speech bubbles with a hashtag + question
    c6: function () { return '<path class="sfill" d="M30 30h150a12 12 0 0 1 12 12v50a12 12 0 0 1-12 12h-90l-26 22v-22h-34a12 12 0 0 1-12-12V42a12 12 0 0 1 12-12z"/><path class="sline" d="M58 58h78M58 76h50"/><path class="sfill" d="M150 112h120a12 12 0 0 1 12 12v22a12 12 0 0 1-12 12h-24v18l-24-18h-72a12 12 0 0 1-12-12v-22a12 12 0 0 1 12-12z"/><text class="st" x="166" y="140">Persian Twitter</text><circle class="sfill" cx="262" cy="50" r="26"/><path class="sline" d="M254 40l-4 20M268 40l-4 20M246 47h28M244 55h28"/>'; }
  };
  var CH = [
    {key: "c1", when: "1920s and 30s", title: "Opinion can be shaped", ids: ["lippmann1922", "lasswell1927", "bernays1928", "ipa1937"],
      say: "After the First World War, thinkers noticed that most of us know the world only through newspapers and posters. Lippmann, Lasswell and Bernays asked whether the people who control those pictures can steer what a nation thinks, and a first school began teaching people to spot the tricks.",
      scene: "A newspaper sends a picture into a person's head."},
    {key: "c2", when: "1940s to 1960s", title: "Maybe it is less powerful than feared", ids: ["peopleschoice1944", "katz1955", "mcguire1961"],
      say: "When researchers actually asked voters, campaigns changed few minds and mostly strengthened what people already believed. Messages seemed to travel through trusted people around us, and one psychologist showed we can be 'vaccinated' against persuasion.",
      scene: "Media reach a trusted person, who passes the message on. A shield stands for resistance."},
    {key: "c3", when: "1988", title: "Who decides what the news says?", ids: ["hermanchomsky1988", "bineham1988"],
      say: "Herman and Chomsky argued that ownership, advertising and official sources filter the news before it reaches us. In the same year another scholar questioned whether the all-powerful 'needle' model of media was ever a real theory.",
      scene: "News passes through filters and comes out narrower."},
    {key: "c4", when: "2016 to 2018", title: "Bots, algorithms and fake accounts", ids: ["woolley2016", "allcott2017", "woolley2018", "vosoughi2018"],
      say: "Social media let small groups send messages through automation and fake accounts, and researchers named it computational propaganda. Studies showed false stories travel faster than true ones, yet the average person saw little fake news.",
      scene: "A few fake accounts push a message out to a growing crowd."},
    {key: "c5", when: "2020 to 2023", title: "Testing the fear", ids: ["bail2020", "sanmartino2020", "roozenbeek2022", "eady2023"],
      say: "Large studies of Russian troll accounts on Twitter found narrow exposure and no measurable change in views. Meanwhile short 'prebunking' videos and automatic detection tools offered ways to defend against manipulation and to measure it.",
      scene: "A magnifying glass checks whether a crowd's views really changed."},
    {key: "c6", when: "Today", title: "Where our research fits", ids: ["wlf"], now: true,
      say: "Researchers agree that organised online campaigns exist, but how much they change beliefs at scale is still debated, and most studies cover one platform. Our paper looks at propaganda on Persian Twitter around Woman Life Freedom, using the detection tools from the last chapters, and it is written openly so anyone can check it.",
      scene: "Speech bubbles on Persian Twitter, under the magnifying glass."}
  ];
  H.load().then(function (d) {
    var i = Math.max(0, Math.min(CH.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1)), script = false;
    var main = document.getElementById("main");
    H.chrome("story", "Story in chapters");
    var host = el("div");
    main.appendChild(el("h1", {text: "How ideas about propaganda developed"}));
    main.appendChild(el("p", {class: "lead", text: "A story in six short chapters, from the 1920s to today. Use the arrow keys or the buttons."}));
    main.appendChild(el("p", {}, el("a", {class: "linkbtn", href: "/en/#/osos/wlf-propaganda"}, "Back to the first case")));
    main.appendChild(host);
    function people(c) {
      var seen = {}, ul = el("ul", {class: "people", "aria-label": "Key people and works"});
      c.ids.forEach(function (id) { var e = d.by[id], a = e.work.authors; if (!seen[a]) { seen[a] = 1; ul.appendChild(el("li", {text: a + ", " + e.work.year})); } });
      return ul;
    }
    function scriptText() {
      return CH.map(function (c, n) {
        var srcs = c.ids.map(function (id) { var w = d.by[id].work; return w.authors + " (" + w.year + "), " + w.title; });
        return {h: "Chapter " + (n + 1) + ". " + c.title + "  (" + c.when + ")", scene: c.scene, say: c.say, srcs: srcs};
      });
    }
    function renderScript() {
      var box = el("div", {class: "script", id: "script"}), plain = [];
      scriptText().forEach(function (s) {
        box.appendChild(el("h3", {text: s.h})); box.appendChild(el("div", {class: "meta", text: "On screen: " + s.scene}));
        box.appendChild(el("p", {text: s.say, style: "margin:.4em 0"})); box.appendChild(el("div", {class: "meta", text: "Sources: " + s.srcs.join("; ")}));
        plain.push(s.h + "\nOn screen: " + s.scene + "\nNarration: " + s.say + "\nSources: " + s.srcs.join("; ") + "\n");
      });
      box.appendChild(el("p", {}, el("button", {class: "btn", type: "button", onclick: function (ev) { navigator.clipboard && navigator.clipboard.writeText(plain.join("\n")); ev.target.textContent = "Copied"; }}, "Copy script")));
      return box;
    }
    function render() {
      host.textContent = "";
      var c = CH[i], stage = el("div", {class: "stage"});
      var dots = el("div", {class: "dots", role: "group", "aria-label": "Chapters"});
      CH.forEach(function (_, n) { dots.appendChild(el("button", {type: "button", "aria-label": "Chapter " + (n + 1) + ": " + CH[n].title, "aria-current": n === i ? "true" : "false", class: n < i ? "done" : "", onclick: function () { go(n); }}, String(n + 1))); });
      stage.appendChild(dots);
      var art = el("div", {class: "art", role: "img", "aria-label": c.scene});
      var sv = S("svg", {viewBox: "0 0 320 170"}); sv.innerHTML = ART[c.key](); art.appendChild(sv);
      var body = el("div", {class: "body"}, el("div", {class: "when", text: "Chapter " + (i + 1) + " of " + CH.length + " · " + c.when}), el("h2", {text: c.title}), el("p", {class: "say", text: c.say}), people(c));
      if (c.now) {
        body.appendChild(el("p", {}, el("a", {class: "btn", href: d.wlf_url}, "Read about our research")));
        body.appendChild(el("p", {}, el("a", {class: "btn", href: "../river/"}, "See the river of schools of thought")));
        body.appendChild(el("p", {class: "src", text: "Where the debate stands (not rated): " + d.now.text}));
      }
      var det = el("details", {class: "deeper"}, el("summary", {class: "hbtn", style: "display:inline-block"}, "Go deeper: " + (c.now ? "what our paper builds on" : c.ids.length + " events and their sources")));
      var evs = el("div", {class: "evs"});
      (c.now ? d.wlf_builds_on.concat([]) : c.ids).forEach(function (id) { evs.appendChild(H.eventCard(d, d.by[id], null, "h3")); });
      if (c.now) { evs.insertBefore(el("p", {class: "src", text: "Our paper cites these works from the history:"}), evs.firstChild); }
      det.appendChild(evs); body.appendChild(det);
      stage.appendChild(el("div", {class: "nav"}, el("button", {class: "btn ghost", type: "button", disabled: i === 0 ? "" : null, onclick: function () { go(i - 1); }}, "Back"), el("button", {class: "btn", type: "button", disabled: i === CH.length - 1 ? "" : null, onclick: function () { go(i + 1); }}, "Next chapter")));
      stage.appendChild(el("article", {class: "card chap"}, art, body));
      stage.appendChild(el("div", {class: "nav"}, el("button", {class: "btn ghost", type: "button", disabled: i === 0 ? "" : null, onclick: function () { go(i - 1); }}, "Back"), el("button", {class: "btn", type: "button", disabled: i === CH.length - 1 ? "" : null, onclick: function () { go(i + 1); }}, "Next chapter")));
      stage.appendChild(el("p", {class: "hint", text: "Tip: left and right arrow keys move between chapters."}));
      host.appendChild(stage);
    }
    function go(n) { if (n < 0 || n >= CH.length) return; i = n; history.replaceState(null, "", "#" + (n + 1)); render(); window.scrollTo(0, 0); }
    document.addEventListener("keydown", function (ev) { if (script || /input|textarea|summary/i.test(ev.target.tagName) && ev.key === " ") return; if (ev.key === "ArrowRight") go(i + 1); else if (ev.key === "ArrowLeft") go(i - 1); });
    render();
  });
})();
