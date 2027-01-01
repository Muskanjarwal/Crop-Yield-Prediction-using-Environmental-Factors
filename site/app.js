import { recommend } from "./predict.js";

const model = await (await fetch("model.json")).json();

// Same order as model.features
const FIELDS = [
  { id: "N", label: "Nitrogen", unit: "", max: 200, step: 1, soil: true },
  { id: "P", label: "Phosphorus", unit: "", max: 200, step: 1, soil: true },
  { id: "K", label: "Potassium", unit: "", max: 250, step: 1, soil: true },
  { id: "temperature", label: "Temperature", unit: " °C", max: 50, step: 0.5 },
  { id: "humidity", label: "Humidity", unit: "%", max: 100, step: 1 },
  { id: "ph", label: "Soil pH", unit: "", max: 14, step: 0.1 },
  { id: "rainfall", label: "Rainfall", unit: " mm", max: 1000, step: 5 },
];
const EXAMPLES = {
  wet: [80, 48, 40, 23.5, 82, 6.4, 235],
  dry: [40, 68, 80, 19, 17, 7.3, 80],
  impossible: [0, 0, 0, 5, 10, 9.5, 1000],
};
const NAMES = {
  blackgram: "Black gram", kidneybeans: "Kidney beans", mothbeans: "Moth beans",
  mungbean: "Mung beans", pigeonpeas: "Pigeon peas",
};
const nameOf = (crop) => NAMES[crop] ?? crop[0].toUpperCase() + crop.slice(1);
const $ = (selector) => document.querySelector(selector);

function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

const values = [...EXAMPLES.wet];
const controls = FIELDS.map((field, i) => {
  const row = make("div", "control");
  const label = make("label", "", field.label);
  const number = make("input");
  const slider = make("input");
  label.htmlFor = number.id = `value-${field.id}`;
  number.type = "number";
  slider.type = "range";
  slider.setAttribute("aria-label", `${field.label} slider`);
  for (const input of [number, slider]) {
    Object.assign(input, { min: 0, max: field.max, step: field.step });
    input.addEventListener("input", () => {
      if (input.value === "") return;
      values[i] = Math.min(field.max, Math.max(0, Number(input.value)));
      (input === number ? slider : number).value = values[i];
      render();
    });
  }
  number.step = "any";
  number.addEventListener("change", () => (number.value = values[i]));
  const box = make("span", "box");
  box.append(number, make("span", "", field.unit.trim()));
  row.append(label, box, slider);
  $(field.soil ? "#soil" : "#field").append(row);
  return { number, slider };
});

function setValues(next) {
  next.forEach((value, i) => {
    values[i] = value;
    controls[i].number.value = controls[i].slider.value = value;
  });
  render();
}

function cropCard(match, place) {
  const item = make("li", place === 0 ? "best" : "");
  const head = make("div", "head");
  head.append(make("h3", "", nameOf(match.crop)));
  head.append(make("span", "", `${match.checks.filter((k) => k.status === "suits").length} of ${match.checks.length} in the usual range`));
  const list = make("ul");
  for (const { feature: i, status } of match.checks) {
    const field = FIELDS[i];
    const low = model.low[match.index][i];
    const high = model.high[match.index][i];
    // Scale each bar to the data, so the crop's range is easy to see.
    const span = model.max[i] * 1.05;
    const percent = (v) => Math.min(100, (v / span) * 100);
    const row = make("li", status);
    const bar = make("span", "bar");
    const band = make("i", "band");
    band.style.left = `${percent(low)}%`;
    band.style.width = `${Math.max(2, percent(high) - percent(low))}%`;
    const dot = make("i", "dot");
    dot.style.left = `${percent(values[i])}%`;
    bar.append(band, dot);
    const digits = field.id === "ph" ? 1 : 0;
    const range = `${low.toFixed(digits)} to ${high.toFixed(digits)}${field.unit}`;
    const side = values[i] < low ? "low" : "high";
    const note = { suits: `suits ${range}`, close: `slightly ${side}, ${range}`, off: `too ${side}, ${range}` };
    row.append(make("span", "", field.label), bar,
      make("span", "note", note[status]));
    list.append(row);
  }
  item.append(head, list);
  return item;
}

function drawScene() {
  const [, , , temperature, humidity, ph, rainfall] = values;
  const scene = $(".scene").style;
  scene.setProperty("--heat", Math.min(1, temperature / 40));
  scene.setProperty("--cloud", humidity / 100);
  scene.setProperty("--rain", Math.min(1, rainfall / 250));
  scene.setProperty("--ph", Math.min(1, Math.max(0, (ph - 4) / 5)));
}

function render() {
  const hasTest = $("#has-test").checked;
  $("#soil").hidden = !hasTest;
  const result = recommend(model, values.map((v, i) => (FIELDS[i].soil && !hasTest ? null : v)));
  const warning = $("#warning");
  warning.hidden = result.reliable;
  if (!result.reliable) {
    const names = result.outside.map((i) => FIELDS[i].label.toLowerCase()).join(", ");
    warning.textContent = names
      ? `There is no reliable match. These values are outside anything in the data: ${names}.`
      : "There is no reliable match. None of the 22 crops suits this combination of values.";
  }
  $(".key").hidden = !result.reliable;
  const shown = result.reliable ? result.top.filter((match) => match.suitable) : [];
  $("#results").replaceChildren(...shown.map(cropCard));
  drawScene();
}

for (let i = 0; i < 16; i++) $(".plants").append(make("i"));
for (let i = 0; i < 14; i++) $(".rain").append(make("i"));
for (const button of document.querySelectorAll("[data-example]"))
  button.addEventListener("click", () => setValues(EXAMPLES[button.dataset.example]));
$("#has-test").addEventListener("change", render);
$("form").addEventListener("submit", (event) => event.preventDefault());
setValues(EXAMPLES.wet);
