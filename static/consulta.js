const formulario = document.querySelector('#consulta');
const progreso = document.querySelector('#progreso');
const boton = formulario.querySelector('button[type="submit"]');

formulario.addEventListener('submit', () => {
  progreso.hidden = false;
  boton.disabled = true;
});

window.addEventListener('pageshow', () => {
  progreso.hidden = true;
  boton.disabled = false;
});
