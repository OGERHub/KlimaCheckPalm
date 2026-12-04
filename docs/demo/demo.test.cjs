// Exercise the page's actual event handlers without a web server.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const folder = process.argv[2];
assert.ok(folder, 'Pass the generated Pages folder');
const html = fs.readFileSync(path.join(folder, 'index.html'), 'utf8');
const shapes = [];
const drawing = {
  clearRect() { shapes.length = 0; }, fillRect() {}, beginPath() {}, fill() {}, stroke() {},
  strokeRect(...bounds) { shapes.push(['rectangle', ...bounds]); },
  arc(...bounds) { shapes.push(['tree', ...bounds]); },
};
function element() {
  const handlers = {};
  return {
    style: {}, dataset: {}, children: [], attrs: {}, addEventListener(name, fn) { handlers[name] = fn; },
    fire(name, details = {}) { handlers[name]({target: this, preventDefault() {}, ...details}); },
    setAttribute(name, value) { this.attrs[name] = value; },
    append(child) { this.children.push(child); }, replaceChildren(...children) { this.children = children; },
    getContext() { return drawing; },
    getBoundingClientRect() { return {left: 100, top: 50, width: 299, height: 305}; },
  };
}
const elements = new Map(Array.from(html.matchAll(/\bid="([^"]+)"/g), m => [m[1], element()]));
const el = id => elements.get(id);
for (const [id, value] of [['language', 'de'], ['quantity', '0'], ['tool', 'grass']]) el(id).value = value;
el('drawing').width = 598;
el('drawing').height = 610;
const root = {};
const document = {
  getElementById: el, createElement: element, documentElement: root,
  querySelectorAll: () => Array.from(html.matchAll(/data-text="([^"]+)"/g), m => ({dataset: {text: m[1]}})),
};
const script = name => fs.readFileSync(path.join(folder, name), 'utf8');
vm.runInNewContext(`${script('daten.js')}\n${script('demo.js')}`, {document});
assert.equal(el('hour').textContent, '15:00');
assert.equal(el('difference').src, 'karten/differenz-0-3.png');
for (let time = 0; time <= 5; time++) {
  el('time').value = time;
  el('time').fire('input');
  for (let quantity = 0; quantity <= 2; quantity++) {
    el('quantity').value = quantity;
    el('quantity').fire('change');
    for (const [id, name] of [['baseline', 'ist'], ['intervention', 'soll'], ['difference', 'differenz']]) {
      assert.equal(el(id).src, `karten/${name}-${quantity}-${time}.png`);
      assert.ok(fs.existsSync(path.join(folder, el(id).src)));
    }
  }
}
el('language').value = 'en';
el('language').fire('change');
assert.equal(root.lang, 'en');
assert.match(el('baseline').alt, /Baseline.*UTCI/);
el('show-sketch').fire('click');
assert.equal(el('results').hidden, true);
assert.equal(el('sketch').hidden, false);
el('drawing').fire('click', {clientX: 110, clientY: 70});
assert.match(el('status').textContent, /First corner/);
el('drawing').fire('click', {clientX: 130, clientY: 100});
assert.deepEqual(shapes, [['rectangle', 20, 40, 40, 60]]);
el('tool').value = 'tree';
el('tool').fire('change');
el('drawing').fire('keydown', {key: 'ArrowRight'});
el('drawing').fire('keydown', {key: 'Enter'});
assert.equal(shapes[1][0], 'tree');
assert.equal(shapes[1][3], 8);
el('undo').fire('click');
assert.equal(shapes.length, 1);
el('reset').fire('click');
assert.equal(shapes.length, 0);
assert.equal(el('undo').disabled, true);
el('show-results').fire('click');
assert.equal(el('sketch').hidden, true);
assert.equal(el('difference').src, 'karten/differenz-2-5.png');
console.log('54 Kartenansichten, Deutsch/Englisch, Szenarioskizze, Tastatur, Rückgängig und Zurücksetzen geprüft.');
