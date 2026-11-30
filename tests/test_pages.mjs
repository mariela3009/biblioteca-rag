import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { crearBuscador } from '../web/busqueda.mjs';

const corpus = JSON.parse(readFileSync(new URL('../dist/corpus.json', import.meta.url), 'utf8'));
const buscar = crearBuscador(corpus);

test('el índice generado en Python se consulta en el navegador', () => {
  assert.equal(corpus.fragmentos.length, 10);
  assert.equal(buscar('¿Puedo extender el préstamo?')[0].id, 'renovaciones-1');
  assert.equal(buscar('¿La biblioteca abre los sábados?')[0].id, 'horarios-2');
  assert.equal(buscar('¿Cómo reservo una sala de estudio?')[0].id, 'servicios-1');
  assert.deepEqual(buscar('¿Cuál es la capital de Francia?'), []);
});
