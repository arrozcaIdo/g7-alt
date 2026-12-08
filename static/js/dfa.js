(function () {
  "use strict";

  // SVG namespace used to create diagram elements.
  const NS = "http://www.w3.org/2000/svg";

  // Node coordinates for each DFA layout.
  const main = {
    q0: [65, 210],
    q1: [255, 210],
    q2: [465, 210],
    q3: [710, 210],
    q4: [710, 405],
    q5: [465, 405],
    q6: [255, 405],
    q7: [65, 405],
    q13: [65, 610],
    q8: [255, 610],
    q9: [465, 610],
    q10: [1030, 210],
    q11: [1030, 405],
    q12: [1030, 610],
    q14: [465, 65],
    qT: [950, 65],
  };
  const eod = Object.fromEntries(
    Array.from({ length: 6 }, (_, i) => [`d${i}`, [75 + i * 190, 145]]),
  );

  // Display labels for the End-of-Data states.
  const captions = [
    "Start",
    "CR",
    "CR LF",
    "CR LF .",
    "CR LF . CR",
    "Complete",
  ];
  // Main routes use [source, destination, path, label x, label y].
  const mainRoutes = [
    ["q0", "q1", "M 95 210 H 220", 157, 197],
    ["q1", "q2", "M 285 210 H 430", 357, 197],
    ["q2", "q3", "M 495 210 H 675", 585, 197],
    ["q3", "q2", "M 683 227 Q 587 300 492 231", 587, 275],
    ["q3", "q14", "M 684 193 L 496 83", 600, 120],
    ["q14", "q1", "M 440 83 L 282 190", 340, 120],
    ["q3", "q10", "M 736 195 Q 870 135 1000 195", 870, 151],
    ["q10", "q3", "M 1004 226 Q 870 285 740 226", 870, 280],
    ["q3", "q4", "M 710 240 V 370", 766, 320],
    ["q4", "q5", "M 680 405 H 500", 590, 392],
    ["q5", "q6", "M 435 405 H 290", 362, 392],
    ["q6", "q7", "M 225 405 H 100", 162, 392],
    ["q7", "q6", "M 90 423 Q 160 485 230 423", 160, 475],
    ["q5", "q2", "M 465 375 V 245", 510, 330],
    ["q7", "q2", "M 88 385 Q 225 300 435 225", 245, 305],
    ["q7", "q13", "M 65 435 V 575", 100, 520],
    ["q13", "q8", "M 95 610 H 220", 157, 597],
    ["q8", "q9", "M 285 610 H 430", 357, 597],
    ["q9", "q3", "M 489 591 C 610 525 640 340 691 240", 610, 510],
    ["q3", "q11", "M 735 229 L 1002 385", 875, 323],
    ["q11", "q12", "M 1030 435 V 575", 945, 520],
    ["q8", "q8", "M 238 585 C 195 505 315 505 272 582", 255, 515],
  ];

  // End-of-Data routes use the same coordinate format.
  const eodRoutes = [
    ...Array.from({ length: 5 }, (_, i) => [
      `d${i}`,
      `d${i + 1}`,
      `M ${105 + i * 190} 145 H ${230 + i * 190}`,
      170 + i * 190,
      132,
    ]),
    ...[0, 1].map((i) => [
      `d${i}`,
      `d${i}`,
      `M ${60 + i * 190} 119 C ${15 + i * 190} 45 ${135 + i * 190} 45 ${90 + i * 190} 116`,
      75 + i * 190,
      58,
    ]),
    ["d2", "d1", "M 435 164 C 410 250 310 250 280 170", 360, 240],
    ["d4", "d1", "M 815 168 C 770 370 300 370 260 180", 540, 335],
  ];

  // Creates an SVG element with optional attributes and text.
  function el(tag, attrs = {}, text) {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      n.setAttribute(k, String(v));
    }
    if (text !== undefined) {
      n.textContent = text;
    }
    return n;
  }

  // Adds the arrowhead markers used by transition paths.
  function defs(svg) {
    const d = el("defs");
    for (const [id, color] of [
      ["muted", "#648e91"],
      ["active", "#77edca"],
      ["invalid", "#ff888b"],
    ]) {
      const m = el("marker", {
        id: `dfa-arrow-${id}`,
        markerWidth: 8,
        markerHeight: 8,
        refX: 7,
        refY: 4,
        orient: "auto",
        markerUnits: "userSpaceOnUse",
      });
      m.append(el("path", { d: "M0 0 L7 4 L0 8 Z", fill: color }));
      d.append(m);
    }
    svg.append(d);
  }

  // Adds a transition path and selects its arrowhead color.
  function path(svg, d, kind = "") {
    const p = el("path", {
      d,
      class: `graph-line ${kind}`,
      "marker-end": `url(#dfa-arrow-${kind === "is-invalid" ? "invalid" : kind === "is-active" ? "active" : "muted"})`,
    });
    svg.append(p);
    return p;
  }

  // Adds a transition label to the SVG.
  function label(svg, x, y, text, kind = "") {
    svg.append(
      el(
        "text",
        {
          x,
          y,
          "text-anchor": "middle",
          class: `graph-label dfa-edge-label ${kind}`,
        },
        text,
      ),
    );
  }

  // Adds an explanatory note to the SVG.
  function note(svg, x, y, text, kind = "") {
    svg.append(
      el(
        "text",
        { x, y, "text-anchor": "middle", class: `dfa-note ${kind}` },
        text,
      ),
    );
  }

  // Builds a route for a transition without a predefined path.
  function dynamicRoute(from, to, pos, mode) {
    const a = pos[from];
    const b = pos[to];
    if (!a || !b) {
      return null;
    }

    const [x, y] = a;
    const [u, v] = b;
    if (from === to) {
      return [
        from,
        to,
        `M ${x - 15} ${y - 26} C ${x - 60} ${y - 100} ${x + 60} ${y - 100} ${x + 15} ${y - 30}`,
        x,
        y - 90,
      ];
    }

    if (mode === "eod" && to === "d0") {
      const h = 285 + Number(from.slice(1)) * 15;
      return [
        from,
        to,
        `M ${x - 15} ${y + 26} C ${x - 30} ${h} 90 ${h} 75 180`,
        (x + 75) / 2,
        (y + 26) * 0.25 + h * 0.75 + 18,
      ];
    }

    const dx = u - x;
    const dy = v - y;
    const length = Math.hypot(dx, dy);
    const ux = dx / length;
    const uy = dy / length;
    const sx = x + 30 * ux;
    const sy = y + 30 * uy;
    const ex = u - 35 * ux;
    const ey = v - 35 * uy;
    const bend = 65;
    const cx = (sx + ex) / 2 - uy * bend;
    const cy = (sy + ey) / 2 + ux * bend;
    return [
      from,
      to,
      `M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}`,
      (sx + ex) / 4 + cx / 2,
      (sy + ey) / 4 + cy / 2 - 12,
    ];
  }

  // Animates a marker along a route unless reduced motion is enabled.
  function animate(svg, p, bad, duration) {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }
    const length = p.getTotalLength();
    if (!length) {
      return;
    }
    const start = p.getPointAtLength(0);
    const dot = el("circle", {
      r: 4.5,
      cx: start.x,
      cy: start.y,
      class: `transition-packet${bad ? " invalid" : ""}`,
      "pointer-events": "none",
      "aria-hidden": "true",
    });
    svg.append(dot);
    let t0;
    // Advances the marker along the route.
    function tick(t) {
      if (!dot.isConnected) {
        return;
      }
      if (t0 === undefined) {
        t0 = t;
      }
      const f = Math.min(1, (t - t0) / Math.max(1, duration));
      const point = p.getPointAtLength(f * length);
      dot.setAttribute("cx", point.x);
      dot.setAttribute("cy", point.y);
      if (f < 1) {
        requestAnimationFrame(tick);
      }
    }
    requestAnimationFrame(tick);
  }

  // Renders the selected DFA and highlights its current transition.
  function render(svg, mode, metadata, steps = [], index = 0, interval = 1000) {
    if (!svg || !metadata) {
      return;
    }
    const isMain = mode === "main";
    const model = metadata[isMain ? "smtp" : "eod"];
    if (!model) {
      return;
    }
    const pos = isMain ? main : eod;
    const routes = isMain ? mainRoutes : eodRoutes;
    svg.replaceChildren();
    const column = svg.closest(".graph-column");
    if (column) {
      column.classList.toggle("is-eod", !isMain);
      const trap = column.querySelector(".graph-legend .legend-dot.trap");
      if (trap) {
        trap.parentElement.hidden = !isMain;
      }
    }
    svg.setAttribute("viewBox", isMain ? "0 0 1110 730" : "0 0 1110 395");
    svg.style.setProperty("--transition-duration", `${interval * 0.85}ms`);
    defs(svg);
    const start =
      !isMain && steps.length && steps[0].index > 1
        ? steps[0].from_state
        : model.initial;
    const active = index > 0 ? steps[index - 1] : null;
    const current = active ? active.to_state : start;
    const bad = isMain && current === "qT";
    const visited = new Set([start]);
    const pairs = new Set();
    for (const s of steps.slice(0, index)) {
      visited.add(s.from_state);
      visited.add(s.to_state);
      pairs.add(`${s.from_state}:${s.to_state}`);
    }
    const labels = [];
    let activePath = null;
    const visible = routes.filter((r) =>
      Object.values(model.transitions[r[0]] || {}).includes(r[1]),
    );
    const key = (r) => `${r[0]}:${r[1]}`;
    const activeKey = active ? `${active.from_state}:${active.to_state}` : "";
    path(svg, isMain ? "M 8 210 H 30" : "M 8 145 H 40");
    for (const r of visible) {
      const [from, to, d] = r;
      if (key(r) !== activeKey) {
        path(svg, d, pairs.has(key(r)) ? "is-traversed" : "");
      }
    }
    if (active) {
      const r =
        visible.find((r) => key(r) === activeKey) ||
        dynamicRoute(active.from_state, active.to_state, pos, mode);
      if (r) {
        activePath = path(svg, r[2], bad ? "is-invalid" : "is-active");
        labels.push([
          r[3],
          r[4],
          isMain ? active.symbol : active.byte_class,
          bad ? "invalid" : "active",
        ]);
      }
    }
    for (const [id, [x, y]] of Object.entries(pos)) {
      const g = el("g", {
        class: [
          "graph-node",
          id === current ? "current" : "",
          visited.has(id) ? "visited" : "",
          bad && id === "qT" ? "invalid" : "",
          id === "qT" ? "trap-base" : "",
        ]
          .filter(Boolean)
          .join(" "),
      });
      g.append(el("circle", { cx: x, cy: y, r: 30 }));
      if (id === (isMain ? "q12" : "d5")) {
        g.append(
          el("circle", { cx: x, cy: y, r: 24, class: "dfa-accept-ring" }),
        );
      }
      g.append(el("text", { x, y: y + 5, "text-anchor": "middle" }, id));
      const name = isMain
        ? model.states[id] || id
        : captions[Number(id.slice(1))];
      if (id !== "qT") {
        g.append(
          el(
            "text",
            { x, y: y + 47, "text-anchor": "middle", class: "node-caption" },
            name,
          ),
        );
      }
      g.append(el("title", {}, `${id}: ${name}`));
      svg.append(g);
    }
    for (const args of labels) {
      label(svg, ...args);
    }
    if (isMain) {
      note(svg, 950, 118, "Undefined transitions → qT", "trap");
      note(
        svg,
        555,
        724,
        "Additional valid RSET / QUIT transitions appear when executed.",
      );
    } else {
      note(
        svg,
        555,
        22,
        "Each state tracks the matched prefix of CR LF DOT CR LF.",
      );
      note(svg, 1025, 77, "Emits END_OF_DATA");
      note(svg, 1025, 94, "and halts");
      note(
        svg,
        555,
        385,
        "Additional reset transitions to d0 appear when executed.",
      );
    }
    if (activePath) {
      animate(svg, activePath, bad, interval * 0.85);
    }
    svg.setAttribute(
      "aria-label",
      `${isMain ? "Main SMTP" : "End-of-Data"} DFA: currently ${current}`,
    );
  }
  window.ALTGraph = { render };
})();
