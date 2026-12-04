'use strict';

const messages = {
  de: {
    repo: 'Projekt auf GitHub', language: 'Sprache', title: 'Steinmühle erkunden',
    intro: 'Vergleiche, wie sich die simulierte Hitze verändert, wenn Pflaster durch Rasen ersetzt wird.',
    results: 'Ergebnisse vergleichen', sketch: 'Maßnahmen skizzieren', quantity: 'Ergebnisgröße',
    surface: 'Oberflächentemperatur', radiant: 'Mittlere Strahlungstemperatur', utci: 'Gefühlte Hitze (UTCI)',
    time: 'Modellortszeit', baseline: 'Ist · Pflaster', intervention: 'Soll · Rasen', difference: 'Unterschied · Ist − Soll',
    reading: 'Positive Unterschiede zeigen niedrigere Werte im Soll. Hellgrau markiert Zellen ohne Ausgabewert. Die Karten zeigen einen PALM-Oberflächenlauf mit vorgegebener Lufttemperatur und Wind.',
    sketchNote: 'Markiere, wo du Rasen oder Bäume vorsehen würdest. Deine Skizze dient der Planung. Dafür werden keine Werte berechnet.',
    tool: 'Maßnahme', grass: 'Rasenfläche', tree: 'Baum', undo: 'Rückgängig', reset: 'Skizze leeren',
    grassHelp: 'Wähle zwei gegenüberliegende Ecken der Fläche.', treeHelp: 'Wähle einen Standort für den Baum.',
    keyHelp: 'Auf der Karte kannst du auch die Pfeiltasten und Enter verwenden.',
    first: 'Erste Ecke gesetzt. Wähle die gegenüberliegende Ecke.', small: 'Die Fläche muss in beiden Richtungen mindestens 1 m messen.',
    empty: 'Die Skizze ist leer.', count: n => `Maßnahmen in der Skizze: ${n}`,
    position: (x, y) => `${x} m von Westen, ${y} m von Süden`,
    attribution: 'Gebäude: HVBG Hessen (dl-de/zero-2-0). Belagsvorschläge: © OpenStreetMap-Mitwirkende (ODbL).',
    sources: 'Datenherkunft', methods: 'Methodenbericht', map: 'Standortkarte für die Skizze', view: 'Ansicht',
  },
  en: {
    repo: 'Project on GitHub', language: 'Language', title: 'Explore Steinmühle',
    intro: 'Compare how simulated heat changes when paving is replaced with grass.',
    results: 'Compare results', sketch: 'Sketch interventions', quantity: 'Result',
    surface: 'Surface temperature', radiant: 'Mean radiant temperature', utci: 'Heat stress (UTCI)',
    time: 'Local model time', baseline: 'Baseline · Paving', intervention: 'Scenario · Grass', difference: 'Difference · Baseline − Scenario',
    reading: 'Positive differences indicate lower values in the scenario. Light grey cells have no output value. The maps show a PALM surface run with prescribed air temperature and wind.',
    sketchNote: 'Mark where you would place grass or trees. The sketch is for planning. It has no computed results.',
    tool: 'Intervention', grass: 'Grass area', tree: 'Tree', undo: 'Undo', reset: 'Clear sketch',
    grassHelp: 'Choose two opposite corners of the area.', treeHelp: 'Choose a location for the tree.',
    keyHelp: 'On the map, you can also use the arrow keys and Enter.',
    first: 'First corner placed. Choose the opposite corner.', small: 'The area must measure at least 1 m in both directions.',
    empty: 'The sketch is empty.', count: n => `Interventions in the sketch: ${n}`,
    position: (x, y) => `${x} m from the west, ${y} m from the south`,
    attribution: 'Buildings: HVBG Hessen (dl-de/zero-2-0). Suggested land cover: © OpenStreetMap contributors (ODbL).',
    sources: 'Data provenance', methods: 'Methods report', map: 'Site map for sketching', view: 'View',
  },
};

const byId = id => document.getElementById(id);
const tabs = ['results', 'sketch'];
const panels = [['baseline', 'ist'], ['intervention', 'soll'], ['difference', 'differenz']];
const quantityNames = ['surface', 'radiant', 'utci'];
const canvas = byId('drawing');
const context = canvas.getContext('2d');
const marks = [];
let firstCorner = null;
let cursor = null;
let sketchFeedback = null;
let locale = 'de';

function localTime(hours) {
  const minutes = Math.round(hours * 60);
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
}

function renderLegend(target, colors, labels) {
  const bar = document.createElement('div');
  bar.className = 'legend-bar';
  bar.style.background = `linear-gradient(to right, ${colors.join(',')})`;
  const row = document.createElement('div');
  row.className = 'legend-labels';
  for (const label of labels) {
    const span = document.createElement('span');
    span.textContent = label;
    row.append(span);
  }
  target.replaceChildren(bar, row);
}

function renderResults() {
  const quantity = Number(byId('quantity').value);
  const timeIndex = Number(byId('time').value);
  const time = localTime(demoDaten.hours[timeIndex]);
  const strings = messages[locale];
  const scale = demoDaten.scales[quantity];
  byId('hour').textContent = time;
  byId('time').setAttribute('aria-valuetext', time);
  for (const [id, file] of panels) {
    const image = byId(id);
    image.src = `karten/${file}-${quantity}-${timeIndex}.png`;
    image.alt = `${strings[id]} · ${strings[quantityNames[quantity]]} · ${time}`;
    if (id === 'difference') {
      renderLegend(byId(`legend-${id}`), scale.difference_colors, [`−${scale.difference_max} K`, '0', `+${scale.difference_max} K`]);
    } else {
      renderLegend(byId(`legend-${id}`), scale.colors, [`${scale.min} °C`, `${scale.max} °C`]);
    }
  }
}

function selectView(next) {
  for (const tab of tabs) {
    byId(tab).hidden = next !== tab;
    byId(`show-${tab}`).setAttribute('aria-pressed', String(next === tab));
  }
}

function screen(point) {
  return {x: point.x * canvas.width / demoDaten.width_m, y: point.y * canvas.height / demoDaten.height_m};
}

function renderSketch() {
  const strings = messages[locale];
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.lineWidth = 2;
  context.strokeStyle = '#174a31';
  context.fillStyle = '#31a36599';
  for (const mark of marks) {
    const start = screen(mark.start);
    if (mark.end) {
      const end = screen(mark.end);
      context.fillRect(start.x, start.y, end.x - start.x, end.y - start.y);
      context.strokeRect(start.x, start.y, end.x - start.x, end.y - start.y);
    } else {
      const radius = 4 * canvas.width / demoDaten.width_m;
      context.beginPath();
      context.arc(start.x, start.y, radius, 0, Math.PI * 2);
      context.fill();
      context.stroke();
    }
  }
  for (const point of [firstCorner, cursor]) {
    if (!point) continue;
    const {x, y} = screen(point);
    context.fillStyle = '#173b46';
    context.fillRect(x - 6, y - 1, 13, 3);
    context.fillRect(x - 1, y - 6, 3, 13);
  }
  const tool = byId('tool').value;
  byId('instructions').textContent = `${strings[`${tool}Help`]} ${strings.keyHelp}`;
  byId('status').textContent = sketchFeedback ? strings[sketchFeedback] : marks.length ? strings.count(marks.length) : strings.empty;
  byId('distance').textContent = cursor ? strings.position(Math.round(cursor.x), Math.round(demoDaten.height_m - cursor.y)) : '';
  byId('undo').disabled = !firstCorner && !marks.length;
  byId('reset').disabled = byId('undo').disabled;
}

function pointInMap(x, y) {
  return {x: Math.max(0, Math.min(demoDaten.width_m, x)), y: Math.max(0, Math.min(demoDaten.height_m, y))};
}

function place(point) {
  sketchFeedback = null;
  if (byId('tool').value === 'tree') {
    marks.push({start: point});
  } else if (!firstCorner) {
    firstCorner = point;
    sketchFeedback = 'first';
  } else if (Math.abs(point.x - firstCorner.x) < 1 || Math.abs(point.y - firstCorner.y) < 1) {
    sketchFeedback = 'small';
  } else {
    marks.push({start: firstCorner, end: point});
    firstCorner = null;
  }
  renderSketch();
}

function setLanguage(lang) {
  locale = lang;
  document.documentElement.lang = lang;
  const strings = messages[lang];
  for (const element of document.querySelectorAll('[data-text]')) element.textContent = strings[element.dataset.text];
  byId('views').setAttribute('aria-label', strings.view);
  canvas.setAttribute('aria-label', strings.map);
  renderResults();
  renderSketch();
}

for (const tab of tabs) byId(`show-${tab}`).addEventListener('click', () => selectView(tab));
byId('language').addEventListener('change', event => setLanguage(event.target.value));
byId('quantity').addEventListener('change', renderResults);
byId('time').addEventListener('input', renderResults);
byId('tool').addEventListener('change', () => { firstCorner = null; sketchFeedback = null; renderSketch(); });
byId('undo').addEventListener('click', () => {
  if (firstCorner) firstCorner = null;
  else marks.pop();
  sketchFeedback = null;
  renderSketch();
});
byId('reset').addEventListener('click', () => { marks.length = 0; firstCorner = null; sketchFeedback = null; renderSketch(); });
canvas.addEventListener('click', event => {
  const box = canvas.getBoundingClientRect();
  cursor = pointInMap((event.clientX - box.left) * demoDaten.width_m / box.width, (event.clientY - box.top) * demoDaten.height_m / box.height);
  place(cursor);
});
canvas.addEventListener('keydown', event => {
  const moves = {ArrowLeft: [-2, 0], ArrowRight: [2, 0], ArrowUp: [0, -2], ArrowDown: [0, 2]};
  const move = moves[event.key];
  if (!move && event.key !== 'Enter' && event.key !== 'Escape') return;
  event.preventDefault();
  cursor ??= {x: demoDaten.width_m / 2, y: demoDaten.height_m / 2};
  if (move) cursor = pointInMap(cursor.x + move[0], cursor.y + move[1]);
  else if (event.key === 'Enter') { place(cursor); return; }
  else { firstCorner = null; sketchFeedback = null; }
  renderSketch();
});
byId('time').max = demoDaten.hours.length - 1;
byId('time').value = demoDaten.hours.reduce((best, h, i, all) => Math.abs(h - 15) < Math.abs(all[best] - 15) ? i : best, 0);
setLanguage(byId('language').value);
