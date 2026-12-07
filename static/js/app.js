const $ = (id) => document.getElementById(id);
const file = $("file");
file.addEventListener("change", async () => {
  const selected = file.files[0];
  $("filename").textContent = selected?.name || "No file selected";
  $("preview").textContent = "Awaiting input...";
  if (!selected) return;
  const text = await selected.slice(0, 65536).text();
  if (file.files[0] !== selected) return;
  $("preview").textContent =
    text
      .split(/\r\n|\r|\n/)
      .map((line, i) => `${String(i + 1).padStart(3, "0")}  ${line}`)
      .join("\n") + (selected.size > 65536 ? "\n[Preview truncated]" : "");
});
$("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const selected = file.files[0];
  if (!selected) return;
  const button = event.currentTarget.querySelector("button");
  button.disabled = true;
  file.disabled = true;
  $("log").textContent = "$ Analyzing " + selected.name + "...";
  $("status").textContent =
    $("state").textContent =
    $("count").textContent =
      "--";
  $("status").className = "";
  $("trace").replaceChildren();
  $("diagnostics").textContent = "Awaiting results...";
  try {
    const body = new FormData();
    body.append("file", selected);
    const response = await fetch("/api/analyze", { method: "POST", body });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Analysis failed");
    $("status").textContent = result.status;
    $("status").className = result.status.toLowerCase();
    $("state").textContent = result.final_state;
    $("count").textContent = result.trace.length;
    $("log").textContent =
      "$ analyze " +
      selected.name +
      "\n[OK] Analysis complete.\n[RESULT] " +
      result.status;
    for (const entry of result.trace) {
      const row = document.createElement("tr");
      for (const value of [
        entry.step,
        entry.line,
        entry.symbol,
        `${entry.from_state} → ${entry.to_state}`,
      ]) {
        const cell = row.insertCell();
        cell.textContent = value;
      }
      if (entry.to_state === "qT") row.className = "rejected";
      $("trace").append(row);
    }
    const a = result.anomaly;
    $("diagnostics").textContent = a
      ? `[${a.type}]\nStep ${a.step} / Line ${a.line}\nState: ${a.previous_state}\nReceived: ${a.received_symbol}\nExpected: ${a.expected_symbols.join(", ")}\n${a.explanation}`
      : result.status === "INCOMPLETE"
        ? "Incomplete session. Expected: " + result.expected_at_eof.join(", ")
        : "No violations detected within the modeled scope.";
  } catch (error) {
    $("log").textContent = "[ERROR] " + error.message;
    $("diagnostics").textContent = "Analysis unavailable.";
  } finally {
    button.disabled = false;
    file.disabled = false;
  }
});
