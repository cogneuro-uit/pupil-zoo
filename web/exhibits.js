// The raw, versioned catalog stays available to consumers. Escape contributed
// text once for the HTML templates. File names are assigned by the exporter.
function escapeText(text) {
  return text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
const guideData = JSON.parse(JSON.stringify(catalog), (_, value) =>
  typeof value === "string" ? escapeText(value) : value);
const {animals, recordings, specimens} = guideData;
const byId = id => specimens.find(s => s.id === id || s.aliases?.includes(id));
const windowsFor = id => specimens.filter(s => s.recording === id).sort((a,b) => a.start - b.start);
const exampleOf = (s, id) => s.animals.some(a => a.id === id && a.role === "example");
const animalFor = s => animals[s.signature] || {title:"Unidentified", subtitle:"Unclassified specimen"};
const titleOf = s => s.control ? animalFor(s).title + " · comparison" : animalFor(s).title;
const trackerOf = s => recordings[s.recording]?.tracker || s.tracker;
const preferredEye = (entry, s) => s.eyes?.length === 1 ? s.eyes[0] : entry.eye || s.eye || "both";

function figureGallery(s) {
  if (!s.views.length) return "";
  const title = s.views.length > 1 ? "Contributor figures" : "Contributor figure";
  return `<section class="figures"><h2>${title}</h2>
    ${s.views.map(view => `<figure class="panel">
      <a href="data/${view.file}" target="_blank" rel="noopener">
        <img src="data/${view.file}" alt="${view.alt}">
      </a>
      <figcaption><strong>${view.caption}</strong>
        <div class="meta">${[view.software, view.processing, view.credit, view.license].filter(Boolean).join(" · ")}</div>
        <a href="data/${view.file}" target="_blank" rel="noopener">View full size ↗</a>
      </figcaption>
    </figure>`).join("")}</section>`;
}

// Thumbnails are drawn by thumbnails() once the cards are on the page.
function preview(s, trace, eye) {
  return s.kind === "image" ? `<img src="data/${s.views[0].file}" alt="${s.views[0].alt}">`
    : `<svg viewBox="0 0 320 106" preserveAspectRatio="none" data-trace="${trace}"
        data-eye="${eye}" aria-hidden="true"></svg>`;
}
const thumbnails = root => root.querySelectorAll("svg[data-trace]")
  .forEach(el => thumbnail(el).catch(reportError));
const featured = items => {
  const traces = items.filter(s => s.kind === "trace");
  const pool = traces.length ? traces : items;
  return pool.find(x => x.featured) || pool[0];
};

function specimenCard(s, selected) {
  const extras = [trackerOf(s),
    Object.keys(s.channels).length && "signals", s.kind === "trace" && s.views.length && "figure"];
  return `<a class="card specimen" href="#specimen/${s.id}" ${s.id === selected ? 'aria-current="page"' : ""}>
    ${preview(s, s.id, preferredEye(animalFor(s), s))}
    <div class="row"><strong>${s.id}</strong><small>${s.kind === "image" ? "Figure" : duration(s.end - s.start)}</small></div>
    <small>${extras.filter(Boolean).join(" · ")}</small></a>`;
}
const gallery = (items, selected) =>
  `<div class="cards gallery">${items.map(s => specimenCard(s, selected)).join("")}</div>`;

function previewCard(key, entry, items, scale, query) {
  const s = featured(items);
  const r = recordings[s.recording];
  const overview = r && (entry.eye === "ratio" || scale === "Whole sessions") &&
    scale !== "Seconds" && !items.some(x => [x.id,...(x.aliases || [])].some(alias => alias.toLowerCase() === query));
  const length = s.kind === "image" ? "Figure" : duration(overview ? r.end - r.start : s.end - s.start + 2*s.pad);
  const count = items.filter(x => x.views.length).length;
  return `<a class="card" href="#animal/${key}">
    ${preview(s, overview ? r.id : s.id, preferredEye(entry,s))}
    <div class="row"><h3>${entry.title}</h3><small>${length}</small></div>
    <div class="row"><span>${entry.subtitle}</span><b>→</b></div>
    ${count ? '<small class="photo">Includes contributor figures</small>' : ""}</a>`;
}

// Resources stay on GitHub or their own site. The page only links to them.
function resourceBox(entry) {
  const items = Object.values(entry.resources || {});
  const link = (href, label) => `<a href="${href}" target="_blank" rel="noopener">${label}</a>`;
  return items.length ? `<section class="resources"><h2>Code &amp; resources</h2><div class="resource-list">${items.map(r => `
    <div class="resource"><p class="label">${[r.kind, r.language, r.author].filter(Boolean).join(" · ")}</p>
      <p class="title">${link(r.url, r.title + " ↗")}</p><p>${r.description}</p>
      ${r.viewer || r.raw ? `<p class="links">${[r.viewer && link(r.viewer, "nbviewer ↗"),
        r.raw && link(r.raw, "raw file ↗")].filter(Boolean).join(" · ")}</p>` : ""}
    </div>`).join("")}</div></section>` : "";
}

// Articles are rendered from markdown at build time, with raw HTML disabled.
const article = key => window.articles.animals[key] || {lead: "", intro: "", body: "", references: ""};

function animalPage(key) {
  const entry = animals[key];
  const examples = specimens.filter(s => exampleOf(s,key));
  const comparisons = specimens.filter(s => s.animals.some(a => a.id === key && a.role === "comparison"));
  const s = examples.length && featured(examples);
  document.title = entry.title + " · Pupil Zoo";
  main.innerHTML = `<div class="animal">${back}<h1>${entry.title}</h1><p class="label">${entry.subtitle}</p>
    <div class="intro"><div class="article">${article(key).intro}</div>
      ${s ? `<figure class="example">${s.kind === "trace" ? plotPanel(s, s, false, true) : preview(s, s.id)}
        <figcaption><a href="#specimen/${s.id}">${s.id} · ${s.kind === "trace" ? "open for signals and data" : "open the specimen"} →</a></figcaption>
      </figure>` : ""}</div>
    <article class="article">${article(key).body}</article>
    ${resourceBox(entry)}
    <h2>Specimens</h2>${examples.length ? gallery(examples, s?.id) : "<p>No specimens yet.</p>"}
    ${comparisons.length ? "<h3>Comparisons</h3>" + gallery(comparisons) : ""}
    <div class="article">${article(key).references}</div></div>`;
  if (s?.kind === "trace") connectPlot(s, s);
  thumbnails(main);
}

function articleTeaser(key) {
  if (!animals[key]) return "";
  return `<a class="archives" href="#animal/${key}"><p class="label">Artifact</p>
    <h3>${animals[key].title} →</h3><p>Signature, possible origins, lookalikes and approaches</p></a>`;
}

function details(id, selected) {
  const overview = Object.hasOwn(recordings,id);
  const s = overview ? windowsFor(id).find(w => w.id === selected) || windowsFor(id)[0] : byId(id);
  if (!s) return specimensPage();
  const r = recordings[s.recording];
  const external = s.source?.external;
  const entry = animalFor(s);
  const item = overview ? r : s;
  const hasTrace = s.kind === "trace";
  const name = overview ? r.file : titleOf(s);
  const rate = (r || s).sampling_rate;
  const meta = overview ? [r.tracker, rate + " Hz", duration(r.end - r.start), r.authors.join(", "), r.license]
    : [trackerOf(s), rate && rate + " Hz", span(s), s.contributor, s.license].filter(Boolean);
  const labels = s.animals.map(a => `<a href="#animal/${a.id}">${animals[a.id].title}${a.role === "example" ? "" : " · " + a.role}</a>`);
  const other = specimens.filter(x => x.id !== s.id && (!r || x.recording !== r.id) &&
    s.animals.some(a => exampleOf(x,a.id)));
  const figures = !overview && s.views.length;
  document.title = name + " · Pupil Zoo";
  const crumbs = overview ? ['<a href="#specimens">Specimens</a>', selected && `<a href="#specimen/${s.id}">${s.id}</a>`, "Whole recording"]
    : [labels.join(" / ") || '<a href="#unclassified">Unclassified</a>', s.id];
  main.innerHTML = `<div class="crumbs">${[back, ...crumbs].filter(Boolean).join(" / ")}</div>
    <div class="row"><h1>${name}</h1><button id="copy" class="tag" title="Copy link">${overview ? "Recording" : "Specimen"} · ${id} ⧉</button></div>
    <p class="meta">${meta.join(" · ")}</p>
    ${overview ? `<p>${r.description}</p>` : window.articles.specimens[s.id] || article(s.signature).lead}
    ${figures && hasTrace ? '<button id="compare" aria-pressed="false">Compare with contributor figure</button>' : ""}
    <div id="views">
      ${hasTrace ? plotPanel(item,s,overview) : ""}
      ${figures ? figureGallery(s) : ""}
    </div>
    ${overview ? `<div class="actions downloads">
        <a class="ticket" href="#specimen/${s.id}">Open ${s.id} <span>→</span></a>${recordingDownload(r)}${readingLink(r)}</div>
      <h2>Specimens in this recording</h2>${gallery(windowsFor(r.id), s.id)}` : `
      ${hasTrace ? `<div class="actions downloads">${download(s, "Snippet CSV", true)}${external ? recordingDownload(external) : ""}</div>` : ""}
      ${r ? `<p class="source"><strong>Source</strong> ${r.file} · ${r.tracker} · ${duration(r.end - r.start)} ·
        <a href="#recording/${r.id}/${s.id}">Whole recording →</a> ·
        <a href="${fileHref(r)}">${fileType(r)} ↓</a> <small>${size(r.bytes)}</small> · ${readingLink(r)}</p>` : ""}
      ${external ? `<p class="source"><strong>Source</strong> ${[external.file, external.description].filter(Boolean).join(" · ")} ·
        <a href="${external.url}">Archive ↗</a> · <a href="${fileHref(external)}">${fileType(external)} ↓</a>
        <small>${size(external.bytes)}</small> · ${readingLink(external)}<br>
        <small>The snippet's times are on this recording's clock.</small></p>` : ""}
      ${other.length ? '<h2>More of this artifact</h2>' + gallery(other) : ""}
      ${r ? `<details class="also"><summary>Also in ${r.file} (${windowsFor(r.id).length})</summary>
        ${gallery(windowsFor(r.id), s.id)}</details>` : ""}`}
    <div class="columns">
      <div>${animals[entry.related] ? `<h3>Look again</h3><a href="#animal/${entry.related}">${animals[entry.related].title} →</a>` : ""}
        <p>${issue(id)}</p></div>
      <div>${articleTeaser(s.signature)}</div>
    </div>`;
  if (hasTrace) connectPlot(item,s);
  thumbnails(main);
  const compare = main.querySelector("#compare");
  if (compare && matchMedia("(max-width:899px)").matches) compare.textContent = "View contributor figure ↓";
  if (compare) compare.onclick = () => {
    if (matchMedia("(max-width:899px)").matches) {
      main.querySelector(".figures").scrollIntoView();
      return;
    }
    const active = main.querySelector("#views").classList.toggle("comparing");
    compare.setAttribute("aria-pressed",active);
    compare.textContent = active ? "Expand zoo plot" : "Compare with contributor figure";
    if (window.Plotly) Plotly.Plots.resize(main.querySelector("#plot"));
  };
  main.querySelector("#copy").onclick = async e => {
    const button = e.currentTarget;
    try {
      await navigator.clipboard.writeText(location.href);
      button.textContent = id + " · Copied";
    } catch { window.prompt("Copy the local link", location.href); }
  };
}

function fileType(r) {
  const type = r.file.split(".").pop().toLowerCase();
  return type === "h5" ? "HDF5" : type.toUpperCase();
}
// Archive files have a citable landing page (url) and, usually, a direct download.
const fileHref = f => f.download || f.url;
const recordingDownload = r =>
  `<a class="button" href="${fileHref(r)}">Recording ${fileType(r)} ↓ <small>${size(r.bytes)}</small></a>`;

// The reading guide covers the zoo's own format. Other formats keep their
// original documentation, which the archive page links to.
function readingLink(f) {
  return f.format === "zoo-hdf5" ? '<a href="#reading">How to read the data</a>'
    : `<a href="${f.url}">Format documentation</a>`;
}

function readingPage() {
  document.title = "Read a recording · Pupil Zoo";
  const example = recordings.eyelink_02;
  main.innerHTML = `<article class="reading">
    <a href="#specimens">← Specimens</a>${window.readingGuide}</article>`;
  const article = main.querySelector(".reading");
  article.querySelector("h1").insertAdjacentHTML("afterend", `<div class="actions">
    ${example ? recordingDownload(example) : ""}
    ${["Python","MATLAB","R"].map(lang => `<button class="jump">${lang}</button>`).join("")}
  </div>`);
  article.querySelectorAll(".jump").forEach(b => b.onclick = () => {
    article.querySelector("#" + b.textContent.toLowerCase()).scrollIntoView();
  });
  for (const pre of article.querySelectorAll("pre")) {
    const copy = document.createElement("button");
    copy.textContent = "Copy code";
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        copy.textContent = "Copied";
      } catch {
        window.getSelection().selectAllChildren(pre);
        copy.textContent = "Selected · use Copy";
      }
    };
    pre.after(copy);
  }
}

// Recordings are the specimens' sources, each linked to its archive.
function recordingRow(r) {
  return `<div class="record"><a href="#recording/${r.id}"><strong>${r.file}</strong></a>
    <span>${r.tracker} · ${duration(r.end - r.start)} · ${r.sampling_rate} Hz · ${windowsFor(r.id).length} specimens
      · ${r.authors.join(", ")} · ${r.license}</span>
    <a href="${r.url}">Archive ↗</a><a href="${fileHref(r)}">${fileType(r)} ↓</a></div>`;
}

function specimensPage() {
  document.title = "Specimens · Pupil Zoo";
  const groups = Object.entries(animals).map(([key, a]) => [key, a, specimens.filter(s => exampleOf(s, key))])
    .filter(([, , items]) => items.length);
  const unidentified = specimens.filter(s => !s.signature);
  const sources = Object.values(recordings);
  main.innerHTML = `${back}<h1>Specimens</h1>
    <p class="label">${specimens.length} specimens · ${groups.length} artifacts</p>
    ${groups.map(([key, a, items]) => `<div class="row group"><h2><a href="#animal/${key}">${a.title}</a></h2>
      <span>${a.subtitle}</span></div>${gallery(items)}`).join("")}
    ${unidentified.length ? `<div class="row group"><h2><a href="#unclassified">Unclassified</a></h2></div>${gallery(unidentified)}` : ""}
    ${section(`<h2>Data &amp; sources</h2>
      <div class="actions">${specimens.length ? download(catalog.bundle, "Specimens ZIP") : ""}
        <a class="button" href="data/catalog.json" download>Manifest &amp; checksums ↓</a></div>
      ${sources.some(r => r.format === "zoo-hdf5") ? '<p><a href="#reading">Read zoo HDF5 files in Python, MATLAB or R →</a></p>' : ""}
      ${sources.length ? `<h3>Recordings</h3><div class="records">${sources.map(recordingRow).join("")}</div>` : ""}`)}`;
  thumbnails(main);
}

function unclassified() {
  document.title = "Unclassified · Pupil Zoo";
  const unidentified = specimens.filter(s => !s.signature);
  main.innerHTML = `${back}<h1>Unclassified</h1>
    <p>Specimens that are not assigned to an artifact yet, such as new submissions. Recognise one? ${issue("")}</p>
    ${unidentified.length ? gallery(unidentified)
      : section("<p>Nothing is waiting right now. New sightings appear here until a keeper assigns them.</p>")}`;
  thumbnails(main);
}
