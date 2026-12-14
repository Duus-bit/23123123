const $ = (id) => document.getElementById(id);

let demos = {};
let selectedAlgos = new Set();

function piecesToText(pieces) {
  return pieces
    .map((p) => {
      const rot = p.can_rotate === false ? " norot" : "";
      return `${p.id} ${p.width} ${p.height}${rot}`;
    })
    .join("\n");
}

function parsePieces(text) {
  return text
    .split(/\n+/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      const parts = line.split(/\s+/);
      if (parts.length < 3) {
        throw new Error(`Ugyldig linje ${i + 1}: "${line}"`);
      }
      const [id, w, h, flag] = parts;
      return {
        id,
        width: Number(w),
        height: Number(h),
        can_rotate: flag !== "norot",
      };
    });
}

function fillDemoSelect() {
  const sel = $("demo");
  sel.innerHTML = "";
  for (const name of Object.keys(demos)) {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    sel.appendChild(opt);
  }
}

function loadDemo(name) {
  const demo = demos[name];
  if (!demo) return;
  $("stock-w").value = demo.stock.width;
  $("stock-h").value = demo.stock.height;
  $("kerf").value = demo.stock.kerf ?? 0;
  $("pieces").value = piecesToText(demo.pieces);
}

function renderAlgoList(algorithms) {
  const box = $("algo-list");
  box.innerHTML = "";
  selectedAlgos = new Set(algorithms.map((a) => a.name));
  for (const a of algorithms) {
    const label = document.createElement("label");
    label.className = "algo-item";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = true;
    cb.value = a.name;
    cb.addEventListener("change", () => {
      if (cb.checked) selectedAlgos.add(a.name);
      else selectedAlgos.delete(a.name);
    });
    const text = document.createElement("div");
    text.innerHTML = `<strong>${a.name}</strong><span>${a.description}</span>`;
    label.append(cb, text);
    box.appendChild(label);
  }
}

function renderResults(payload) {
  const board = $("leaderboard");
  const gallery = $("gallery");
  board.innerHTML = "";
  gallery.innerHTML = "";

  const best = payload.results[0];
  const stats = [
    ["Bedst util.", `${best?.utilization ?? 0}%`],
    ["Placeret", `${best?.placed ?? 0}/${payload.piece_count}`],
    ["Stock", `${payload.stock.width}×${payload.stock.height}`],
    ["Kerf", String(payload.stock.kerf)],
  ];
  stats.forEach(([label, value], i) => {
    const el = document.createElement("div");
    el.className = "stat" + (i === 0 ? " winner" : "");
    el.style.animationDelay = `${i * 0.05}s`;
    el.innerHTML = `<div class="label">${label}</div><div class="value">${value}</div>`;
    board.appendChild(el);
  });

  payload.results.forEach((r, i) => {
    const card = document.createElement("article");
    card.className = "card";
    card.style.animationDelay = `${0.05 + i * 0.06}s`;
    card.innerHTML = `
      <header>
        <h3>${r.algorithm}${i === 0 ? " ★" : ""}</h3>
        <p class="meta">${r.utilization}% · ${r.runtime_ms} ms · ${r.placed} pcs</p>
      </header>
      <div class="svg-wrap">${r.svg}</div>
      <p class="notes">waste ${r.waste_area} · cuts ${r.cuts}${r.notes ? " · " + r.notes : ""}${
        r.unplaced ? ` · unplaced ${r.unplaced}` : ""
      }</p>
    `;
    gallery.appendChild(card);
  });
}

async function runBenchmark(mode = "custom") {
  const status = $("status");
  status.textContent = "Kører…";
  $("btn-run").disabled = true;
  try {
    const body = {
      mode,
      stock: {
        width: Number($("stock-w").value),
        height: Number($("stock-h").value),
        kerf: Number($("kerf").value || 0),
      },
      algorithms: [...selectedAlgos],
      exact_max_nodes: Number($("exact-nodes").value || 25000),
      seed: Number($("seed").value || 42),
      n: Number($("n-random").value || 12),
    };
    if (mode !== "random") {
      body.pieces = parsePieces($("pieces").value);
    }
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Fejl");
    if (mode === "random") {
      // Reflect generated size fields already in stock; pieces unknown — keep textarea
      $("stock-w").value = data.stock.width;
      $("stock-h").value = data.stock.height;
      $("kerf").value = data.stock.kerf;
    }
    renderResults(data);
    const winner = data.results[0];
    status.textContent = `Færdig — ${data.results.length} algoer. Vinder: ${winner.algorithm} (${winner.utilization}%).`;
  } catch (err) {
    status.textContent = err.message || String(err);
  } finally {
    $("btn-run").disabled = false;
  }
}

async function boot() {
  const [algoRes, demoRes] = await Promise.all([
    fetch("/api/algorithms"),
    fetch("/api/demos"),
  ]);
  const algoData = await algoRes.json();
  const demoData = await demoRes.json();
  demos = demoData.demos;
  fillDemoSelect();
  renderAlgoList(algoData.algorithms);
  loadDemo($("demo").value || Object.keys(demos)[0]);

  $("btn-load-demo").addEventListener("click", () => loadDemo($("demo").value));
  $("demo").addEventListener("change", () => loadDemo($("demo").value));
  $("btn-random").addEventListener("click", () => runBenchmark("random"));
  $("btn-run").addEventListener("click", () => runBenchmark("custom"));

  await runBenchmark("custom");
}

boot().catch((err) => {
  $("status").textContent = "Kunne ikke starte: " + err.message;
});
