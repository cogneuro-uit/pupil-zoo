// Local script loading keeps the guide usable directly from disk.
window.traces = {};
const scripts = new Map();
function loadScript(src) {
  if (!scripts.has(src)) scripts.set(src, new Promise((resolve, reject) => {
    const tag = document.createElement("script");
    tag.src = src;
    tag.onload = resolve;
    tag.onerror = () => reject(new Error("Could not open " + src));
    document.head.append(tag);
  }));
  return scripts.get(src);
}

async function trace(id) {
  await loadScript("data/" + id + ".js");
  return window.traces[id];
}

const colors = { left: "#105545", right: "#a14727", standard: "#345dbc",
  kink: "#8e3980", masked: "#345dbc", ratio: "#105545" };
const methodNames = Object.fromEntries(Object.entries(methods).map(([id,m]) => [id,m.title]));

async function thumbnail(el) {
  const data = await trace(el.dataset.trace);
  const keys = el.dataset.eye === "both" ? ["left", "right"] : [el.dataset.eye];
  const values = keys.flatMap(k => data[k]).filter(Number.isFinite);
  if (!values.length) return;
  const min = values.reduce((a,b) => Math.min(a,b));
  const range = values.reduce((a,b) => Math.max(a,b)) - min || 1;
  el.innerHTML = keys.map(key => {
    let path = "", move = true;
    data[key].forEach((v, i) => {
      if (v === null) { move = true; return; }
      const x = 320 * (data.time[i] - data.time[0]) / (data.time.at(-1) - data.time[0]);
      const y = 95 - 83 * (v - min) / range;
      path += (move ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1);
      move = false;
    });
    const guide = key === "ratio" && min < 1 && min + range > 1 ?
      '<path d="M0 ' + (95 - 83 * (1-min) / range) + 'h320" stroke="#856546" stroke-dasharray="4 4"/>' : "";
    return guide + '<path d="' + path + '" stroke="' + colors[key] + '" ' +
      (keys.length > 1 && key === "right" ? 'stroke-dasharray="5 3"' : '') +
      ' fill="none" stroke-width="' + (values.length > 2500 ? 1.1 : 2) +
      '" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
  }).join("");
}

async function drawPlot(el, item, eye, methods, highlights = []) {
  const [data] = await Promise.all([trace(item.id), loadScript("plotly.js")]);
  if (!el.isConnected) return;
  const overview = !!(data.leftMin || data.rightMin);
  const ratio = eye === "ratio";
  const eyes = eye === "both" ? ["left", "right"] : [eye];
  const unit = overview && item.end >= 60000 ? 60000 : 1000;
  const x = data.time.map(t => t / unit);
  const lines = [];
  for (const key of eyes) {
    const name = ratio ? "L / R" : (key === "left" ? "Left" : "Right");
    const line = {color: colors[key], width: 2, dash: eye === "both" && key === "right" ? "dash" : "solid"};
    if (overview && !ratio) {
      for (const edge of ["Min", "Max"]) lines.push({
        x, y: data[key + edge], mode: "lines", line: {width: 0}, hoverinfo: "skip",
        showlegend: false, legendgroup: key, fill: edge === "Max" ? "tonexty" : "none",
        fillcolor: colors[key] + "20"
      });
    }
    lines.push({x, y: data[key], name, mode: "lines", legendgroup: key, line});
    if (!ratio) for (const method of methods) {
      lines.push({x, y: data[method + "_" + key], mode: "lines",
        name: methodNames[method] + (eyes.length > 1 ? " · " + name : ""),
        line: {...line, width: 2.5, color: colors[method] || "#345dbc"}});
    }
  }
  const shapes = highlights.map(s => ({
    type: "rect", x0: s.start / unit, x1: s.end / unit, y0: 0, y1: 1, yref: "paper",
    layer: "below", line: {width: overview ? 2 : 0, color: "#d57b26"}, fillcolor: "#ffbf4b40"
  }));
  if (ratio) shapes.push({type: "line", xref: "paper", x0: 0, x1: 1, y0: 1, y1: 1,
    line: {color: "#80694c", dash: "dot", width: 1.5}});
  const axis = {gridcolor: "#e4e8db", zeroline: false, automargin: true};
  await Plotly.react(el, lines, {
    paper_bgcolor: "transparent", plot_bgcolor: "#faf9ee",
    font: {family: "Lato, Arial, sans-serif", size: 13, color: "#143f35"},
    hovermode: "x unified", margin: {l: 64, r: 18, t: 12, b: 50},
    xaxis: {...axis, title: unit === 60000 ? "Recording time (min)" : "Recording time (s)"},
    yaxis: {...axis, title: ratio ? "Left / right" : item.measure},
    showlegend: true, legend: {orientation: "h", y: 1.04, yanchor: "bottom"},
    shapes
  }, {responsive: true, displaylogo: false, displayModeBar: false, doubleClick: "reset"});
}
