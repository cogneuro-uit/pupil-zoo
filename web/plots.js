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

const colors = { left: "#105545", right: "#a14727", ratio: "#105545" };
const signalColor = i => ["#345dbc", "#8e3980", "#b07a00", "#2a8c8c"][i % 4];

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

// Extra channels share a panel per unit below the pupil trace.
function channelPanels(item, shown) {
  const panels = new Map();
  for (const [key, c] of Object.entries(item.channels || {})) {
    if (!shown.includes(key)) continue;
    if (!panels.has(c.unit)) panels.set(c.unit, []);
    panels.get(c.unit).push(key);
  }
  return [...panels];
}

// Between two lines with gaps, Plotly's "tonexty" only fills the last stretch
// correctly. Outline each stretch as a closed shape instead, all in one trace.
function rangeOutline(x, low, high) {
  const outline = {x: [], y: []};
  for (let start = 0, stop; start < x.length; start = stop + 1) {
    stop = low.indexOf(null, start);
    if (stop < 0) stop = x.length;
    if (stop === start) continue;
    outline.x.push(...x.slice(start, stop), ...x.slice(start, stop).reverse(), null);
    outline.y.push(...high.slice(start, stop), ...low.slice(start, stop).reverse(), null);
  }
  return outline;
}

async function drawPlot(el, item, eye, highlights = [], shown = []) {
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
      lines.push({
        ...rangeOutline(x, data[key + "Min"], data[key + "Max"]), mode: "lines", line: {width: 0},
        hoverinfo: "skip", showlegend: false, legendgroup: key, fill: "toself", fillcolor: colors[key] + "20"
      });
    }
    lines.push({x, y: data[key], name, mode: "lines", legendgroup: key, line});
  }
  const panels = channelPanels(item, shown);
  // Grow the container by a fixed share of its styled height per extra panel.
  const base = Number(el.dataset.base ||= el.clientHeight);
  el.style.height = base * (1 + .45 * panels.length) + "px";
  const share = panels.length ? .62 : 1, gap = .05;
  const height = panels.length && (1 - share - gap * panels.length) / panels.length;
  const domains = panels.map((_, i) => {
    const top = 1 - share - gap * (i + 1) - height * i;
    return [top - height, top];
  });
  panels.forEach(([unit, keys], i) => keys.forEach((key, j) => lines.push({
    x, y: data["channel_" + key], mode: "lines", name: item.channels[key].label,
    yaxis: "y" + (i + 2), line: {width: 1.6, color: signalColor(j)}
  })));
  const shapes = highlights.map(s => ({
    type: "rect", x0: s.start / unit, x1: s.end / unit, y0: 0, y1: 1, yref: "paper",
    layer: "below", line: {width: overview ? 2 : 0, color: "#d57b26"}, fillcolor: "#ffbf4b40"
  }));
  if (ratio) shapes.push({type: "line", xref: "paper", x0: 0, x1: 1, y0: 1, y1: 1,
    line: {color: "#80694c", dash: "dot", width: 1.5}});
  for (const e of overview ? [] : item.events || []) shapes.push({type: "line", x0: e.time_ms / unit,
    x1: e.time_ms / unit, yref: "paper", y0: 0, y1: 1, line: {color: "#6b5a8e", dash: "dash", width: 1.2}});
  const annotations = (overview ? [] : item.events || []).map(e => ({x: e.time_ms / unit, y: 1,
    yref: "paper", text: e.label, showarrow: false, yanchor: "top", xanchor: "left",
    font: {size: 11, color: "#6b5a8e"}}));
  const axis = {gridcolor: "#e4e8db", zeroline: false, automargin: true};
  const extra = Object.fromEntries(panels.map(([unit], i) => ["yaxis" + (i + 2),
    {...axis, domain: domains[i], title: {text: unit, font: {size: 12}}}]));
  await Plotly.react(el, lines, {
    paper_bgcolor: "transparent", plot_bgcolor: "#faf9ee",
    font: {family: "Lato, Arial, sans-serif", size: 13, color: "#143f35"},
    hovermode: "x unified", margin: {l: 64, r: 18, t: 12, b: 50}, height: el.clientHeight,
    xaxis: {...axis, title: {text: unit === 60000 ? "Recording time (min)" : "Recording time (s)"},
      anchor: panels.length ? "y" + (panels.length + 1) : "y"},
    yaxis: {...axis, title: {text: ratio ? "Left / right" : item.measure}, domain: [1 - share, 1]},
    ...extra, annotations,
    showlegend: true, legend: {orientation: "h", y: 1.04, yanchor: "bottom"},
    shapes
  }, {responsive: true, displaylogo: false, displayModeBar: false, doubleClick: "reset"});
}
