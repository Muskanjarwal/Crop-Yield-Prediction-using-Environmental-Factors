const data = await (await fetch("data.json")).json();
const { districts, crops, metrics } = data;
const $ = (selector) => document.querySelector(selector);
const percent = (value) => `${Math.round(value * 100)}%`;

function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function fill(select, options) {
  select.replaceChildren(...options.map(([value, text]) => new Option(text, value)));
}

let current = 0;
let shownCrop = 0;

// --- Map: district centres, drawn in proportion (1 degree of longitude is shorter than latitude) ---
const SHRINK = Math.cos((22 * Math.PI) / 180);
const x = (d) => (d.lon - 68) * SHRINK * 10 + 8;
const y = (d) => (37 - d.lat) * 10 + 8;
const SVG = "http://www.w3.org/2000/svg";
$("#map").setAttribute("viewBox", "0 0 290 320");
const dots = districts.map((d, i) => {
  const dot = document.createElementNS(SVG, "circle");
  dot.setAttribute("cx", x(d));
  dot.setAttribute("cy", y(d));
  dot.setAttribute("r", 3);
  const title = document.createElementNS(SVG, "title");
  title.textContent = `${d.name}, ${d.state}`;
  dot.append(title);
  dot.addEventListener("click", () => choose(i));
  $("#map").append(dot);
  return dot;
});

function drawMap() {
  $("#map-title").textContent = `Where ${crops[shownCrop]} is a main crop`;
  $("#crop").value = shownCrop;
  dots.forEach((dot, i) => {
    const grows = districts[i].crops.some(([crop]) => crop === shownCrop);
    dot.setAttribute("class", `${grows ? "grows" : ""} ${i === current ? "here" : ""}`);
    dot.setAttribute("r", i === current ? 6 : 3);
  });
  $("#map").append(dots[current]); // keep the chosen district on top
}

function cropButton(crop) {
  const button = make("button", "", crops[crop]);
  button.type = "button";
  button.title = "Show on the map";
  button.addEventListener("click", () => {
    shownCrop = crop;
    drawMap();
  });
  return button;
}

// --- District report ---
function ideaCard([crop, count, examples, typical]) {
  const item = make("li");
  item.append(cropButton(crop));
  item.append(make("p", "", `Grown in ${count} of the ${data.similar} districts with the closest climate in other states, such as ${examples
    .map((e) => districts[e].name).join(", ")}.`));
  if (typical) item.append(make("p", "yield", `Typical yield there: ${typical} t/ha`));
  return item;
}

function localRow([crop, share, season, harvest], largest) {
  const item = make("li");
  const bar = make("span", "bar");
  bar.append(make("i"));
  bar.firstChild.style.width = `${(share / largest) * 100}%`;
  const facts = [season === "Whole Year" ? "All year" : season];
  if (harvest) {
    const usual = data.typicalYield[crop];
    const ratio = harvest / usual;
    const compared = ratio > 1.1 ? "above" : ratio < 0.9 ? "below" : "close to";
    facts.push(`${harvest} t/ha, ${compared} the typical ${usual}`);
  }
  item.append(cropButton(crop), make("span", "share", `${share}%`), bar, make("span", "note", facts.join(" · ")));
  return item;
}

function render() {
  const d = districts[current];
  $("#place").textContent = `${d.name}, ${d.state}`;
  $("#climate").textContent = `Average ${d.temp}°C · ${d.rain.toLocaleString("en-IN")} mm of rain a year · ${d.humidity}% humidity in the monsoon`;
  $("#ideas").replaceChildren(...d.ideas.map(ideaCard));
  $("#ideas-note").textContent = d.ideas.length
    ? "These cover less than 1% of the crop area here, but the climate looks right for them."
    : "No strong suggestion. The crops that suit this climate are already grown here, or too few similar districts exist.";
  $("#local").replaceChildren(...d.crops.map((row) => localRow(row, d.crops[0][1])));
  const scene = $(".scene").style;
  scene.setProperty("--heat", Math.min(1, Math.max(0, d.temp / 30)));
  scene.setProperty("--cloud", d.humidity / 100);
  scene.setProperty("--rain", Math.min(1, 0.15 + d.rain / 2000));
  scene.setProperty("--dry", Math.max(0, 1 - d.rain / 1000));
  drawMap();
}

function choose(index) {
  current = index;
  const d = districts[index];
  $("#state").value = d.state;
  fill($("#district"), inState(d.state));
  $("#district").value = index;
  shownCrop = (d.ideas[0] ?? d.crops[0])[0];
  history.replaceState(null, "", `#${encodeURIComponent(`${d.state}/${d.name}`)}`);
  render();
}

const inState = (state) =>
  districts.map((d, i) => [i, d.name, d.state]).filter((d) => d[2] === state)
    .sort((a, b) => a[1].localeCompare(b[1]));
const find = (state, name) => districts.findIndex((d) => d.state === state && d.name === name);

fill($("#state"), [...new Set(districts.map((d) => d.state))].sort().map((s) => [s, s]));
const mapped = new Set(districts.flatMap((d) => d.crops.map(([crop]) => crop)));
fill($("#crop"), [...mapped].map((c) => [c, crops[c]]).sort((a, b) => a[1].localeCompare(b[1])));
$("#state").addEventListener("change", (e) => choose(Number(inState(e.target.value)[0][0])));
$("#district").addEventListener("change", (e) => choose(Number(e.target.value)));
$("#crop").addEventListener("change", (e) => {
  shownCrop = Number(e.target.value);
  drawMap();
});
$("form").addEventListener("submit", (e) => e.preventDefault());

for (let i = 0; i < 16; i++) $(".plants").append(make("i"));
for (let i = 0; i < 14; i++) $(".rain").append(make("i"));
$("#accuracy").textContent =
  `How good is it? We hid whole states and asked the model what grows there. ${percent(metrics.model.top3_grown)} of its top three crops were really grown, compared with ${percent(metrics.common.top3_grown)} when just guessing India's most common crops. Tested on ${metrics.districts} districts and ${metrics.crops} crops.`;

let linked = -1;
try {
  linked = find(...decodeURIComponent(location.hash.slice(1)).split("/"));
} catch { /* a broken link just opens the default district */ }
choose(linked >= 0 ? linked : Math.max(0, find("Maharashtra", "Yavatmal")));
