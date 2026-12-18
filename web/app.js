const main = document.querySelector("main");
const section = html => '<section class="panel">' + html + '</section>';
const seconds = ms => Number((ms / 1000).toFixed(3)) + " s";
const duration = ms => ms >= 60000 ? Number((ms / 60000).toFixed(1)) + " min" : seconds(ms);
const size = n => n >= 1e6 ? (n / 1e6).toFixed(1) + " MB" : Math.ceil(n / 1000) + " KB";
const span = s => s.kind === "image" ? "Figure" : (s.start / 1000) + "–" + seconds(s.end);
const download = (item, title, main) => main
  ? `<a class="ticket" href="data/${item.file}" download>${title} <small>${size(item.bytes)}</small><span>↓</span></a>`
  : `<a class="button" href="data/${item.file}" download>${title} ↓ <small>${size(item.bytes)}</small></a>`;
const back = '<a href="#guide">← Field guide</a>';
const repository = "https://github.com/cogneuro-uit/pupil-zoo";
const chip = (key, label, selected) => `<button data-key="${key}" aria-pressed="${selected}">${label}</button>`;
const issue = id => `<a href="#report/${id}">Report a sighting →</a>`;

function reportError(error) {
  console.error(error);
  main.innerHTML = section("<h1>Couldn’t open this exhibit</h1><p>Check that the local build is complete, then reload.</p>" + back);
}

function guide() {
  main.replaceChildren(document.querySelector("#gate").content.cloneNode(true));
  main.insertAdjacentHTML("beforeend", `
    <div class="row heading"><h2>Meet the animals</h2>
      <div class="chips" id="scales">${["All", "Seconds", "Minutes", "Whole sessions"].map((v,i) => chip(v,v,!i)).join("")}</div>
    </div>
    <div id="filters" hidden>
      <input type="search" aria-label="Search the collection" placeholder="Search names, aliases or specimen IDs">
      <select aria-label="Tracker"><option value="">All trackers</option>${[...new Set(specimens.map(trackerOf).filter(Boolean))].map(t => `<option>${t}</option>`).join("")}</select>
      <select aria-label="Eye"><option value="">Either eye</option><option value="left">Left eye focus</option><option value="both">Both eyes</option><option value="right">Right eye focus</option></select>
      <button id="clear">Clear</button>
    </div>
    <div class="cards" aria-live="polite"></div>`);
  const filters = main.querySelector("#filters");
  const [search, tracker, eye] = filters.querySelectorAll("input,select");
  let scale = "All";
  function update() {
    const cards = main.querySelector(".cards");
    const query = search.value.trim().toLowerCase();
    cards.innerHTML = Object.entries(animals).map(([key, entry]) => {
      const tags = [entry.title, entry.subtitle, ...(entry.aliases || [])];
      const items = specimens.filter(s => {
        const r = recordings[s.recording];
        const text = [...tags, s.id, ...(s.aliases || []), trackerOf(s), r?.file, s.contributor,
          ...s.views.map(v => v.software)].join(" ").toLowerCase();
        return exampleOf(s,key) && text.includes(query)
          && (!tracker.value || trackerOf(s) === tracker.value)
          && (!eye.value || s.eye === eye.value)
          && (scale === "All" || (scale === "Seconds" && s.end-s.start < 60000)
            || (scale === "Minutes" && s.end-s.start >= 60000)
            || (scale === "Whole sessions" && r?.scope === "session"));
      });
      if (items.length) return previewCard(key,entry,items,scale,query);
      if (!specimens.some(s => exampleOf(s,key)) && scale === "All" &&
          !eye.value && !tracker.value && tags.join(" ").toLowerCase().includes(query)) {
        return `<a class="card" href="#animal/${key}"><h3>${entry.title}</h3>${entry.subtitle} →</a>`;
      }
      return "";
    }).join("") || section("No matches. Try another name, timescale or tracker.");
    if (specimens.length && !query && scale === "All" && !tracker.value && !eye.value)
      cards.insertAdjacentHTML("beforeend", `
      <a class="archives" href="#specimens">
        <p class="label">Behind the exhibits</p>
        <h2>Explore the collection →</h2>
        <p>${specimens.length} specimens · ${Object.keys(animals).length} artifacts</p>
      </a>`);
    thumbnails(cards);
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
  main.querySelector(".surprise").hidden = !specimens.length;
  const gate = main.querySelector(".gate");
  async function enter(hash) {
    if (gate.dataset.blinking) return;
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      gate.dataset.blinking = "true";
      const eyes = gate.querySelector("#mascot-eyes");
      const blink = eyes.animate([
        {transform:"scaleY(1)"}, {transform:"scaleY(.05)", offset:.38},
        {transform:"scaleY(.05)", offset:.52}, {transform:"scaleY(1)"}
      ], {duration:250, easing:"ease-in-out"});
      await blink.finished;
    }
    if (gate.isConnected) location.hash = hash;
  }
  main.querySelector(".cards").onclick = event => {
    const card = event.target.closest("a.card");
    if (!card || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    enter(card.hash);
  };
  main.querySelector(".surprise").onclick = () => {
    enter("specimen/" + specimens[Math.floor(Math.random()*specimens.length)].id);
  };
  filters.oninput = update;
  main.querySelector("#clear").onclick = () => {
    search.value = tracker.value = eye.value = "";
    scaleButtons[0].click();
  };
  update();
}

// The compact panel keeps the eye choice only; the specimen page has the rest.
function plotPanel(item, highlight, overview, compact) {
  const entry = animalFor(highlight);
  const overlays = overview || compact ? [] : Object.entries(item.overlays);
  const eyes = {};
  if (item.eyes.includes("left")) eyes.left = "Left";
  if (item.eyes.includes("right")) eyes.right = "Right";
  if (item.eyes.length === 2) eyes.both = "Both";
  if (entry.eye === "ratio" && eyes.both) eyes.ratio = "L / R";
  return section(`<div class="row">
    <div class="chips" id="eyes">${Object.entries(eyes).map(([k,v]) => chip(k,v,k===preferredEye(entry,item))).join("")}</div>
    ${compact ? "" : '<button id="reset">Reset zoom</button>'}</div>
    ${!overview && !compact && Object.keys(item.channels || {}).length ? `<div class="chips" id="channels"><strong>Signals</strong>
      ${Object.entries(item.channels).map(([k, c]) => chip(k, c.label, true)).join("")}</div>` : ""}
    <div id="plot" role="region" aria-label="Pupil measurements over time"></div>
    ${compact ? "" : `${eyes.ratio ? '<p class="caption ratio-note">Above 1, the left pupil measures larger. Below 1, the right measures larger.</p>' : ""}
    <p class="caption">${overview ? "Median per time bin. Shading shows the min–max range in area views. Orange marks the selected window." :
    "Orange marks the catalog window. Gaps are missing or masked samples."} Drag to zoom. Click a legend entry to hide its line.</p>`}
    ${overlays.length ? `<div class="overlays"><h3>Overlays</h3>${overlays.map(([key, o], i) => `
      <div class="overlay">
        <label><input type="checkbox" value="${key}"><span class="swatch" style="background:${overlayColor(i)}"></span><strong>${o.label}</strong></label>
        <p>${o.description}${o.contributor ? " · " + o.contributor : ""}</p>
        <p>${o.link ? `<a href="${o.link}" target="_blank" rel="noopener">Details ↗</a> · ` : ""}<a href="data/${o.file}" download>CSV ↓</a></p>
      </div>`).join("")}</div>` : ""}`);
}

function connectPlot(item, highlight) {
  const el = main.querySelector("#plot");
  const controls = main.querySelectorAll("#eyes button");
  function render() {
    const eye = main.querySelector('#eyes [aria-pressed="true"]').dataset.key;
    const note = main.querySelector(".ratio-note");
    if (note) note.hidden = eye !== "ratio";
    const overlays = [...main.querySelectorAll(".overlays input:checked")].map(c => c.value);
    const shown = [...main.querySelectorAll('#channels [aria-pressed="true"]')].map(b => b.dataset.key);
    drawPlot(el, item, eye, overlays, [highlight], shown).catch(reportError);
  }
  controls.forEach(b => b.onclick = () => {
    controls.forEach(c => c.setAttribute("aria-pressed", c === b));
    render();
  });
  main.querySelectorAll(".overlays input").forEach(c => c.onchange = render);
  main.querySelectorAll("#channels button").forEach(b => b.onclick = () => {
    b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true");
    render();
  });
  const reset = main.querySelector("#reset");
  if (reset) reset.onclick = () => Plotly.relayout(el, {"xaxis.autorange":true, "yaxis.autorange":true});
  render();
}

function report(id) {
  const ref = byId(id) || Object.hasOwn(recordings, id) || Object.hasOwn(animals,id) ? id : "";
  main.innerHTML = `${back}<h1>Report a sighting</h1>
    <p>Bring a screenshot from your own software, a trace, or both. This form saves a draft locally. You can also attach your image directly in a <a href="${repository}/issues/new?template=sighting.yml" target="_blank" rel="noopener">GitHub sighting issue ↗</a>.</p>
    <form class="panel">
      <label>Animal, specimen or recording<input name="ref" value="${ref}" placeholder="Optional ID"></label>
      <label>Tracker and setup<input name="tracker" placeholder="Model, sampling rate, task"></label>
      <label>What did you see?<textarea required name="observation" rows="5"></textarea></label>
      <label>Contributor figure · PNG or JPEG<input name="figure" type="file" accept="image/png,image/jpeg"></label>
      <img id="preview" hidden alt="Preview of your figure">
      <label>Software and display settings<input name="software" placeholder="How did you display the signal?"></label>
      <label>Figure credit and permission to reuse<input name="credit"></label>
      <label>Possible explanation or public reference<textarea name="evidence" rows="3"></textarea></label>
      <p>GitHub issues are public. Check the image, filename and metadata for identifiers and share only cleared material.</p>
      <div class="actions"><button type="submit" class="button">Download sighting ↓</button>
        <a class="button" href="${repository}/issues/new?template=sighting.yml" target="_blank" rel="noopener">Open a GitHub issue ↗</a></div>
    </form>`;
  const form = main.querySelector("form");
  const preview = form.querySelector("#preview");
  form.elements.figure.onchange = () => {
    const image = form.elements.figure.files[0];
    preview.hidden = !image;
    if (preview.src) URL.revokeObjectURL(preview.src);
    if (image) preview.src = URL.createObjectURL(image);
  };
  form.onsubmit = async e => {
    e.preventDefault();
    const f = new FormData(e.target);
    let text = `# Sighting ${f.get("ref")}\n\n## Tracker and setup\n${f.get("tracker")}\n\n## Observation\n${f.get("observation")}\n\n## Evidence\n${f.get("evidence")}\n`;
    if (f.get("figure").size) {
      const image = f.get("figure");
      if (!["image/jpeg","image/png"].includes(image.type)) return alert("Choose a PNG or JPEG.");
      const reader = new FileReader();
      const data = await new Promise((resolve, reject) => {
        reader.onerror = () => reject(reader.error);
        reader.onload = () => resolve(reader.result);
        reader.readAsDataURL(image);
      });
      text += `\n## Contributor figure\n${f.get("software")}\n\n${f.get("credit")}\n\n![Sighting](${data})\n`;
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], {type:"text/markdown"}));
    link.download = "sighting.md";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
}

function route() {
  const [page, rawId, windowId] = location.hash.slice(1).split("/");
  const id = page === "specimen" ? byId(rawId)?.id : rawId;
  const selected = windowId && byId(windowId)?.id;
  const active = {mysteries:"unclassified", recordings:"specimens", reading:"specimens", recording:"specimens", specimen:"guide", animal:"guide"}[page] || page || "guide";
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#" + active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  const image = main.querySelector("#preview");
  if (image?.src) URL.revokeObjectURL(image.src);
  const previous = main.querySelector("#plot");
  if (previous && window.Plotly) Plotly.purge(previous);
  document.title = "Pupil Zoo";
  if (page === "specimen" && id || page === "recording" && Object.hasOwn(recordings,id)) details(id, selected);
  else if (page === "specimens" || page === "recordings") specimensPage();
  else if (page === "reading") readingPage();
  else if (page === "report") report(id);
  else if (page === "animal" && Object.hasOwn(animals,id)) animalPage(id);
  else if (page === "unclassified" || page === "mysteries") unclassified();
  else if (page === "about") main.innerHTML = `${back}<h1>About the zoo</h1>
    ${section(`<h2>A field guide for curious eyes</h2>
    <p>Start with a shape. Open a specimen, compare its lookalikes and follow it back to the recording. Each artifact page describes the signature and discusses possible origins, lookalikes and approaches, with references.</p>
    <p>Check the vertical axis for units. CSV and HDF5 files share recording-relative timestamps in milliseconds. Validity 1 means observed and unmasked. Displayed traces omit invalid samples. The manifest records viewing context for each window. Viewing windows are not event annotations.</p>
    <p><a href="#reading">Read a recording in Python, MATLAB or R</a>. Each zoo HDF5 file has a <code>/samples</code> group with time_ms, pupil_left, pupil_right, valid_left and valid_right. The <a href="data/catalog.json">catalog</a> includes checksums, source identifiers and preprocessing notes. Overlays are processed traces contributed with their own description.</p>
    <p>The zoo plot comes first wherever samples are available. Contributor figures preserve the view from other software. Some specimens have a figure only.</p>
    ${Object.values(animals).map(a => `<p><a href="#animal/${a.id}">${a.title}</a> · ${a.subtitle}</p>`).join("")}
    ${issue("")}`)}`;
  else guide();
  main.focus({preventScroll:true});
  window.scrollTo(0,0);
}
window.addEventListener("hashchange", route);
route();
