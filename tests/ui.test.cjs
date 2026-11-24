const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const html = readFileSync(join(__dirname, '../index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function openEditor(fetch) {
  const elements = {
    rawInput: { value: '', focus() { this.focused = true; } },
    sheetPreview: { textContent: 'Aperçu précédent', classList: new Set() },
    generateSheet: { disabled: false },
    sheetStatus: { textContent: '' },
  };
  const window = {};
  const context = vm.createContext({ window, fetch, document: { getElementById: id => elements[id] } });
  vm.runInContext(script, context);
  return { elements, generate: context.densify, loadSample: window.onload };
}

test('une saisie vide ne lance pas la génération et place le focus dans les notes', async () => {
  const { elements, generate } = openEditor(() => assert.fail('Requête inattendue'));
  await generate();
  assert.equal(elements.rawInput.focused, true);
  assert.match(elements.sheetStatus.textContent, /Ajoutez vos notes/);
});

test('la génération garde les caractères et les retours à la ligne du texte renvoyé', async () => {
  const output = '<formule>\nA < B';
  const { elements, generate } = openEditor(async (url, options) => {
    assert.equal(url, '/api/densify');
    assert.deepEqual(JSON.parse(options.body), { text: 'Mes notes' });
    return { ok: true, json: async () => ({ densified_markdown: output }) };
  });
  elements.rawInput.value = 'Mes notes';
  await generate();
  assert.equal(elements.sheetPreview.textContent, output);
  assert.equal(elements.sheetPreview.classList.has('generated'), true);
  assert.equal(elements.generateSheet.disabled, false);
});

test('une erreur permet de réessayer et garde le contenu de l’aperçu', async () => {
  const { elements, generate } = openEditor(async () => ({ ok: false }));
  elements.rawInput.value = 'Mes notes';
  await generate();
  assert.equal(elements.sheetPreview.textContent, 'Aperçu précédent');
  assert.match(elements.sheetStatus.textContent, /Réessayez/);
  assert.equal(elements.generateSheet.disabled, false);
});
