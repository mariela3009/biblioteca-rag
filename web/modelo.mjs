const LIBRERIA = 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1';
const MODELO = 'onnx-community/Qwen2.5-1.5B-Instruct';
let generador;

async function cargarModelo() {
  const { env, pipeline } = await import(LIBRERIA);
  env.allowLocalModels = false;
  env.backends.onnx.wasm.numThreads = 1;
  return pipeline('text-generation', MODELO, {
    device: 'wasm',
    dtype: 'q4',
    revision: '9f9c976052bfb08a20793f0c3013563dc095c966',
    progress_callback: ({ status, file, progress }) => {
      if (status === 'progress' && file?.endsWith('.onnx')) {
        self.postMessage({ estado: 'cargando', porcentaje: Math.round(progress) });
      }
    },
  });
}

self.addEventListener('message', async ({ data: { pregunta, fragmentos } }) => {
  try {
    generador ??= cargarModelo();
    const ejecutar = await generador;
    self.postMessage({ estado: 'generando' });
    const contexto = fragmentos.map(fuente => `${fuente.seccion}: ${fuente.texto}`).join('\n\n');
    const resultado = await ejecutar([
      { role: 'system', content: 'Contesta en español con una o dos oraciones. Usa los datos del contexto y conserva las condiciones de la fuente.' },
      { role: 'user', content: 'Contexto: La biblioteca de ejemplo abre los lunes a las 08:00.\nPregunta: ¿A qué hora abre el lunes?' },
      { role: 'assistant', content: 'La biblioteca abre el lunes a las 08:00.' },
      { role: 'user', content: `Contexto:\n${contexto}\n\nPregunta: ${pregunta}` },
    ], { max_new_tokens: 105, do_sample: false, return_full_text: false });
    const salida = resultado[0].generated_text.at(-1).content.trim();
    self.postMessage({ estado: 'listo', respuesta: salida });
  } catch {
    generador = undefined;
    self.postMessage({ estado: 'error' });
  }
});
