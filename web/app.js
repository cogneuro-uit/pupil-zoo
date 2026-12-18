const main = document.querySelector("main");
const {recordings, specimens} = catalog;
const byId = id => specimens.find(s => s.id === id);
const windowsFor = id => specimens.filter(s => s.recording === id);
const drift = "eye_ratio_drift";
const isLong = s => s.signature === drift;
const section = html => '<section class="panel">' + html + '</section>';
const seconds = ms => Number((ms / 1000).toFixed(3)) + " s";
const duration = ms => ms >= 60000 ? Number((ms / 60000).toFixed(1)) + " min" : seconds(ms);
const size = n => n >= 1e6 ? (n / 1e6).toFixed(1) + " MB" : Math.ceil(n / 1000) + " KB";
const span = s => (s.start / 1000) + "–" + seconds(s.end);
const download = (item, title) => `<a class="button" href="data/${item.file}" download>${title} ↓ <small>${size(item.bytes)}</small></a>`;
const back = '<a href="#guide">← Field guide</a>';
const chip = (key, label, selected) => `<button data-key="${key}" aria-pressed="${selected}">${label}</button>`;
const issue = id => `<a href="#report/${id}">Report a sighting →</a>`;

function reportError(error) {
  console.error(error);
  main.innerHTML = section("<h1>Couldn’t open this exhibit</h1><p>Check that the local build is complete, then reload.</p>" + back);
}

function guide() {
  main.replaceChildren(document.querySelector("#gate").content.cloneNode(true));
  main.insertAdjacentHTML("beforeend", `
    <div class="row heading"><h2>Spot the signature</h2>
      <div class="chips" id="scales">${["All", "Seconds", "Minutes", "Whole sessions"].map((v,i) => chip(v,v,!i)).join("")}</div>
    </div>
    <div id="filters" hidden>
      <input type="search" aria-label="Search the collection" placeholder="Search names, aliases or specimen IDs">
      <select aria-label="Tracker"><option value="">All trackers</option>${[...new Set(Object.values(recordings).map(r => r.tracker))].map(t => `<option>${t}</option>`).join("")}</select>
      <select aria-label="Eye"><option value="">Either eye</option><option value="both">Both eyes</option><option value="right">Right eye focus</option></select>
      <button id="clear">Clear</button>
    </div>
    <div class="cards" aria-live="polite"></div>`);
  const filters = main.querySelector("#filters");
  const [search, tracker, eye] = filters.querySelectorAll("input,select");
  let scale = "All";
  function update() {
    const cards = main.querySelector(".cards");
    cards.innerHTML = Object.entries(exhibits).map(([key, entry]) => {
      const items = specimens.filter(s => {
        const r = recordings[s.recording];
        const match = [entry.title, entry.alias, key.replaceAll("_"," "), s.id, r.id, r.tracker, recordingNames[r.id]].join(" ").toLowerCase();
        return s.signature === key && match.includes(search.value.trim().toLowerCase())
          && (!tracker.value || r.tracker === tracker.value)
          && (!eye.value || (key === "comb" ? "right" : "both") === eye.value)
          && (scale === "All" || (scale === "Seconds" && s.end-s.start < 60000)
            || (scale === "Minutes" && s.end-s.start >= 60000)
            || (scale === "Whole sessions" && r.id === "eyelink_04"));
      });
      if (!items.length) return "";
      const s = items.find(x => x.id === entry.preview) || items[0];
      const r = recordings[s.recording];
      const overview = isLong(s) && scale !== "Seconds" && !search.value.toUpperCase().startsWith("PZ");
      const id = overview ? r.id : s.id;
      return `<a class="card" href="#${overview ? "recording" : "specimen"}/${id}">
        <svg viewBox="0 0 320 106" preserveAspectRatio="none" data-trace="${id}" data-eye="${entry.eye}" aria-hidden="true"></svg>
        <h3>${entry.title}</h3>
        <div class="row"><span>${entry.alias} · ${duration(overview ? r.end : s.end-s.start + 2*s.pad)}</span><b>→</b></div></a>`;
    }).join("") || section("No matching specimens. Try another timescale or tracker.");
    if (cards.children.length === 4) cards.insertAdjacentHTML("beforeend", `
      <a class="archives" href="#recordings">
        <p class="label">Behind the exhibits</p>
        <h2>Explore the recordings →</h2>
        <p>${specimens.length} specimens from ${Object.keys(recordings).length} recordings, with both eyes and the original time axis.</p>
      </a>`);
    cards.querySelectorAll("svg").forEach(el => thumbnail(el).catch(reportError));
  }
  const scaleButtons = main.querySelectorAll("#scales button");
  scaleButtons.forEach(el => el.onclick = () => {
    scale = el.dataset.key;
    scaleButtons.forEach(b => b.setAttribute("aria-pressed", b === el));
    update();
  });
  main.querySelector("#match").onclick = () => {
    filters.hidden = false;
    search.focus();
    filters.scrollIntoView({block:"center"});
  };
  main.querySelector(".surprise").onclick = async event => {
    const gate = main.querySelector(".gate");
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      event.currentTarget.disabled = true;
      gate.style.backgroundImage = 'url("tarsier.svg#blink")';
      await new Promise(resolve => setTimeout(resolve, 240));
      if (!gate.isConnected) return;
    }
    location.hash = "specimen/" + specimens[Math.floor(Math.random()*specimens.length)].id;
  };
  filters.oninput = update;
  main.querySelector("#clear").onclick = () => {
    search.value = tracker.value = eye.value = "";
    scaleButtons[0].click();
  };
  update();
}

function specimenList(items, selected) {
  return `<div class="list">${items.map(s => `
    <a href="#specimen/${s.id}" ${s.id === selected ? 'aria-current="page"' : ''}>
      <small class="tag">${s.id}</small><strong>${span(s)}</strong>
      <span>${s.control ? "Fast recovery · comparison" : exhibits[s.signature].alias}</span>→
    </a>`).join("")}</div>`;
}

function plotPanel(item, highlight, overview) {
  const entry = exhibits[highlight.signature];
  const methods = overview ? [] : entry.methods;
  const eyes = {left:"Left", right:"Right", both:"Both"};
  if (isLong(highlight)) eyes.ratio = "L / R";
  return section(`<div class="row">
    <div class="chips" id="eyes">${Object.entries(eyes).map(([k,v]) => chip(k,v,k===entry.eye)).join("")}</div>
    <button id="reset">Reset zoom</button></div>
    <div id="plot" role="region" aria-label="Pupil measurements over time"></div>
    ${isLong(highlight) ? '<p class="caption ratio-note">Above 1, the left pupil measures larger. Below 1, the right measures larger.</p>' : ""}
    <p class="caption">${overview ? "Median per time bin. Shading shows the min–max range in area views. Orange marks the selected window." :
    "Orange marks the catalog window. Gaps are missing or masked samples."} Drag to zoom. Click a legend entry to hide its line.</p>
    ${methods.length ? `<div class="actions methods"><strong>Compare fixes</strong>${methods.map(m => `<label><input type="checkbox" value="${m}"> ${methodNames[m]}</label>`).join("")}</div>
      <details><summary>Method settings</summary><p>${entry.settings} Computed on the parent recording with pypillometry revision <code>${catalog.revision.slice(0,8)}</code>.</p></details>` : ""}`);
}

function connectPlot(item, highlight) {
  const el = main.querySelector("#plot");
  const controls = main.querySelectorAll("#eyes button");
  function render() {
    const eye = main.querySelector('#eyes [aria-pressed="true"]').dataset.key;
    const note = main.querySelector(".ratio-note");
    if (note) note.hidden = eye !== "ratio";
    const methods = [...main.querySelectorAll(".methods input:checked")].map(c => c.value);
    drawPlot(el, item, eye, methods, [highlight]).catch(reportError);
  }
  controls.forEach(b => b.onclick = () => {
    controls.forEach(c => c.setAttribute("aria-pressed", c === b));
    render();
  });
  main.querySelectorAll(".methods input").forEach(c => c.onchange = render);
  main.querySelector("#reset").onclick = () => Plotly.relayout(el, {"xaxis.autorange":true, "yaxis.autorange":true});
  render();
}

function details(id, selected) {
  const overview = !!recordings[id];
  const s = overview ? windowsFor(id).find(w => w.id === selected) || windowsFor(id)[0] : byId(id);
  if (!s) return guide();
  const r = recordings[s.recording];
  const entry = exhibits[s.signature];
  const item = overview ? r : s;
  const siblings = windowsFor(r.id);
  const others = Object.values(recordings).filter(x => x.id !== r.id && windowsFor(x.id)[0].signature === s.signature);
  const name = overview ? recordingNames[id] : s.control ? "A fast recovery" : entry.title;
  const title = overview ? "Recording" : "Specimen";
  document.title = name + " · Pupil Zoo";
  main.innerHTML = `<div class="crumbs">${back} / <a href="#recordings">Recordings</a>
    ${overview ? "" : `/ <a href="#recording/${r.id}/${s.id}">${r.id}</a>`}</div>
    <div class="row"><h1>${name}</h1><button id="copy" class="tag" title="Copy link">${title} · ${id} ⧉</button></div>
    <p class="meta">${r.tracker} · ${r.sampling_rate} Hz · ${overview ? duration(r.end) : span(s)} · ${entry.alias}</p>
    <p>${overview ? r.description : s.control ? "This blink recovers quickly. Compare it with windows 2, 3 and 6 in this recording." : entry.description}</p>
    ${plotPanel(item, s, overview)}
    <div class="actions downloads">
      ${overview ? `<a class="ticket" href="#specimen/${s.id}">Open ${s.id} <span>→</span></a>` : `<a class="ticket" href="#recording/${r.id}/${s.id}">View in recording <span>→</span></a>${download(s, "Snippet CSV")}`}
      ${download(r,"Recording HDF5")}<a href="#recordings">Source dataset →</a>
    </div>
    <div class="columns">
      <div>
        <h2>Windows in ${r.id}</h2>
        ${specimenList(siblings, s.id)}
        ${others.length ? '<h3>More from this exhibit</h3>' + others.map(recordingLink).join("") : ""}
        <h3>Look again</h3><a href="#specimen/${exhibits[entry.related].preview}">${exhibits[entry.related].title} →</a>
      </div>
      <div>
        <aside><strong>Keeper’s notes</strong><p>${entry.note}</p></aside>
        <h3>What might explain it?</h3><p>${entry.cause}</p>
        <h3>What can you try?</h3><p>${entry.method}</p>
        ${issue(id)}
      </div>
    </div>`;
  connectPlot(item, s);
  main.querySelector("#copy").onclick = async e => {
    const button = e.currentTarget;
    try {
      await navigator.clipboard.writeText(location.href);
      button.textContent = id + " · Copied";
    } catch { window.prompt("Copy the local link", location.href); }
  };
}

function recordingLink(r) {
  return `<a class="record" href="#recording/${r.id}"><strong>${recordingNames[r.id]}</strong>
    <span>${r.id} · ${duration(r.end)} · ${r.sampling_rate} Hz</span></a>`;
}

function collection() {
  main.innerHTML = `${back}<h1>Recordings</h1>
    <p class="label">${specimens.length} curated windows · ${Object.keys(recordings).length} recordings</p>
    <p>${catalog.title} · <a href="${catalog.url}">Figshare 35230645</a> (private). These local HDF5 exports contain both pupil channels and validity flags for the full duration available in each source file. Only 04 is documented as a whole session.</p>
    <div class="actions">${download(catalog.bundle, "All pupil data ZIP")}<a class="button" href="data/catalog.json" download>Manifest &amp; checksums ↓</a>
    <button id="all">Show all windows</button></div>
    ${Object.values(recordings).sort((a,b) => a.id.localeCompare(b.id)).map(r => section(`
      <div class="row">${recordingLink(r)}${download(r, "HDF5")}</div>
      <p>${r.tracker} · ${r.description}</p>
      <details><summary>${windowsFor(r.id).length} specimen windows</summary>${specimenList(windowsFor(r.id))}</details>`)).join("")}`;
  main.querySelector("#all").onclick = e => {
    const open = !!main.querySelector("details:not([open])");
    main.querySelectorAll("details").forEach(d => d.open = open);
    e.target.textContent = open ? "Collapse windows" : "Show all windows";
  };
}

function report(id) {
  const ref = byId(id) || Object.hasOwn(recordings, id) ? id : "";
  main.innerHTML = `${back}<h1>Report a sighting</h1>
    <p>Draft a GitHub issue for the keepers. This local edition saves a Markdown file on your device. The public repository will accept reports once it opens.</p>
    <form class="panel">
      <label>Specimen or recording<input name="ref" value="${ref}" placeholder="Optional ID"></label>
      <label>Tracker and setup<input name="tracker" placeholder="Model, sampling rate, task"></label>
      <label>What did you see?<textarea required name="observation" rows="5"></textarea></label>
      <label>Possible explanation or public reference<textarea name="evidence" rows="3"></textarea></label>
      <p>Leave out personal identifiers, private data and access links.</p>
      <button type="submit" class="button">Download sighting ↓</button>
    </form>`;
  main.querySelector("form").onsubmit = e => {
    e.preventDefault();
    const f = new FormData(e.target);
    const text = `# Sighting ${f.get("ref")}\n\n## Tracker and setup\n${f.get("tracker")}\n\n## Observation\n${f.get("observation")}\n\n## Evidence\n${f.get("evidence")}\n`;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], {type:"text/markdown"}));
    link.download = "sighting.md";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
}

function route() {
  const [page, id, selected] = location.hash.slice(1).split("/");
  const active = {recording:"recordings", specimen:"guide"}[page] || page || "guide";
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#" + active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  const previous = main.querySelector("#plot");
  if (previous && window.Plotly) Plotly.purge(previous);
  document.title = "Pupil Zoo";
  if (page === "specimen" && byId(id) || page === "recording" && Object.hasOwn(recordings,id)) details(id, selected);
  else if (page === "recordings") collection();
  else if (page === "report") report(id);
  else if (page === "mysteries") main.innerHTML = `${back}<h1>Unsolved mysteries</h1>
    <p>We can describe these patterns. Their causes are still open for discussion.</p>
    ${section(`<h2>Why does the larger pupil switch sides?</h2><p>${exhibits[drift].cause}</p>
    ${["eyelink_05","eyelink_06"].map(id => recordingLink(recordings[id])).join("")}
    <p>${issue("eyelink_05")}</p>`)}`;
  else if (page === "about") main.innerHTML = `${back}<h1>About the zoo</h1>
    ${section(`<h2>A field guide for curious eyes</h2>
    <p>Start with a shape. Open a specimen, compare its lookalikes and follow it back to the recording. Each signature describes a visible pattern. Keeper’s notes offer interpretations you can investigate.</p>
    <p>The pupil area is in arbitrary EyeLink units. CSV and HDF5 files share recording-relative timestamps in milliseconds. Validity 1 means observed and unmasked. Displayed traces omit invalid samples. Short windows include 300 ms of context per side. Viewing windows are not event annotations.</p>
    <p>Each HDF5 file has a <code>/samples</code> group with time_ms, pupil_left, pupil_right, valid_left and valid_right. The <a href="data/catalog.json">catalog</a> includes checksums, source identifiers and preprocessing notes. Method overlays are separate estimates.</p>
    <p>Local research preview based on the <a href="#recordings">private artifact recordings</a> and pypillometry’s artifact zoo, revision <code>${catalog.revision.slice(0,8)}</code>. Keep the data and rendered site private.</p>
    ${issue("")}`)}`;
  else guide();
  main.focus({preventScroll:true});
  window.scrollTo(0,0);
}
window.addEventListener("hashchange", route);
route();
