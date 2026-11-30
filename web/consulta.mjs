import { crearBuscador } from './busqueda.mjs';

const formulario = document.querySelector('#consulta');
const entrada = document.querySelector('#pregunta');
const progreso = document.querySelector('#progreso');
const aviso = document.querySelector('#aviso');
const resultado = document.querySelector('#resultado');
const respuesta = document.querySelector('#respuesta');
const fuentes = document.querySelector('#fuentes');
const botones = [...document.querySelectorAll('button')];
let worker;
let corpus;

function estado(texto = '') {
  progreso.hidden = !texto;
  progreso.textContent = texto;
}

function mostrarFuentes(fragmentos) {
  fuentes.replaceChildren();
  if (!fragmentos.length) return;
  const encabezado = document.createElement('h3');
  encabezado.textContent = 'Fragmentos recuperados';
  fuentes.append(encabezado);
  for (const [pos, fragmento] of fragmentos.entries()) {
    const detalle = document.createElement('details');
    const titulo = document.createElement('summary');
    const texto = document.createElement('p');
    const ficha = document.createElement('small');
    detalle.open = pos === 0;
    titulo.textContent = fragmento.seccion;
    texto.textContent = fragmento.texto;
    ficha.textContent = `${fragmento.documento} · ${fragmento.id}`;
    detalle.append(titulo, texto, ficha);
    fuentes.append(detalle);
  }
}

function generar(pregunta, fragmentos) {
  return new Promise((resolve, reject) => {
    worker ??= new Worker(new URL('./modelo.mjs', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }) => {
      if (data.estado === 'cargando') {
        const avance = Number.isFinite(data.porcentaje) ? ` · ${data.porcentaje}%` : '…';
        estado(`Descargando el modelo${avance}`);
      }
      if (data.estado === 'generando') estado('Generando respuesta en este dispositivo…');
      if (data.estado === 'listo') resolve(data.respuesta);
      if (data.estado === 'error') reject(new Error('Modelo no disponible'));
    };
    worker.onerror = () => {
      worker.terminate();
      worker = undefined;
      reject(new Error('No se pudo iniciar el modelo'));
    };
    worker.postMessage({ pregunta, fragmentos });
  });
}

formulario.addEventListener('submit', async evento => {
  evento.preventDefault();
  const pregunta = entrada.value.trim();
  if (!pregunta) return;
  botones.forEach(boton => { boton.disabled = true; });
  resultado.hidden = true;
  aviso.hidden = true;
  estado('Buscando en los documentos…');
  let fragmentos = [];
  try {
    if (!corpus) {
      const solicitud = await fetch('./corpus.json');
      if (!solicitud.ok) throw new Error('Corpus no disponible');
      corpus = await solicitud.json();
    }
    fragmentos = crearBuscador(corpus)(pregunta);
    if (fragmentos.length) estado('Cargando el modelo…');
    const texto = fragmentos.length ? await generar(pregunta, fragmentos) : '';
    const abstencion = !texto || /^SIN_EVIDENCIA[.!]?$/i.test(texto);
    respuesta.textContent = abstencion ? corpus.sinEvidencia : texto;
    mostrarFuentes(fragmentos);
    resultado.hidden = false;
  } catch {
    respuesta.textContent = '';
    mostrarFuentes(fragmentos);
    resultado.hidden = fragmentos.length === 0;
    aviso.textContent = fragmentos.length
      ? 'El modelo no se pudo ejecutar en este dispositivo. Puedes leer los fragmentos recuperados.'
      : 'No se pudieron cargar los documentos. Vuelve a intentarlo.';
    aviso.hidden = false;
  } finally {
    estado();
    botones.forEach(boton => { boton.disabled = false; });
  }
});

document.querySelectorAll('#ejemplos button').forEach(boton => {
  boton.addEventListener('click', () => {
    entrada.value = boton.textContent.trim();
    formulario.requestSubmit();
  });
});
