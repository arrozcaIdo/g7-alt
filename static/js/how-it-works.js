"use strict";

// Builds an interactive transition demo from the DFA metadata.
function mountDemo(root, model, mode) {
  const select = root.querySelector("select");
  const step = root.querySelector("[data-step]");
  const reset = root.querySelector("[data-reset]");
  const display = root.querySelector(".demo-state");
  const expected = root.querySelector(".demo-expected");
  const log = root.querySelector(".demo-log");
  const symbols = [
    ...new Set(Object.values(model.transitions).flatMap(Object.keys)),
  ];
  let current = model.initial;
  for (const symbol of symbols) {
    select.add(new Option(symbol, symbol));
  }
  const table = document.createElement("table");
  table.className = "trace-table";
  const header = table.createTHead().insertRow();
  for (const value of ["State", ...symbols]) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = value;
    header.append(th);
  }
  const body = table.createTBody();
  for (const [state, edges] of Object.entries(model.transitions)) {
    const row = body.insertRow();
    for (const value of [
      state,
      ...symbols.map((s) => edges[s] ?? (mode === "smtp" ? "qT" : "—")),
    ]) {
      row.insertCell().textContent = value;
    }
  }
  root.querySelector(".demo-table").append(table);

  // Updates the state display and disables controls at terminal states.
  function update() {
    const trap = current === "qT";
    const complete = model.accepting.includes(current);
    display.textContent = `${current} · ${model.states[current]}`;
    display.classList.toggle("trap", trap);
    expected.textContent = trap
      ? "Invalid transition. Reset to try again."
      : mode === "eod" && complete
        ? "Terminator recognized. Reset to try again."
        : `Defined inputs: ${Object.keys(model.transitions[current] || {}).join(", ") || "none"}`;
    step.disabled = select.disabled = trap || (mode === "eod" && complete);
    reset.disabled = false;
  }
  step.addEventListener("click", () => {
    const symbol = select.value;
    const from = current;
    current =
      model.transitions[from]?.[symbol] ?? (mode === "smtp" ? "qT" : from);
    const item = document.createElement("li");
    item.textContent = `${from} → ${current} · ${symbol}`;
    log.append(item);
    log.scrollTop = log.scrollHeight;
    update();
  });
  reset.addEventListener("click", () => {
    current = model.initial;
    log.replaceChildren();
    update();
  });
  update();
}

// Load DFA metadata and mount each demo on the documentation page.
(async () => {
  try {
    const response = await fetch("/api/meta");
    if (!response.ok) throw Error("Metadata unavailable");
    const models = await response.json();
    for (const root of document.querySelectorAll("[data-demo]")) {
      mountDemo(root, models[root.dataset.demo], root.dataset.demo);
    }
  } catch {
    for (const root of document.querySelectorAll("[data-demo]")) {
      root.querySelector(".demo-state").textContent =
        "Model unavailable. Reload the page or check /api/meta.";
    }
  }
})();
