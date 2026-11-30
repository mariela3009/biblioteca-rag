export function crearBuscador(corpus) {
  const comunes = new Set(corpus.palabrasComunes);
  const idfDesconocido = Math.log(corpus.fragmentos.length + 1) + 1;

  return function buscar(pregunta) {
    const normalizado = pregunta.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '');
    const palabras = normalizado.match(/\b[a-z0-9]{2,}\b/g) ?? [];
    const frecuencias = new Map();
    for (const palabra of palabras) {
      if (!comunes.has(palabra)) {
        frecuencias.set(palabra, (frecuencias.get(palabra) ?? 0) + 1);
      }
    }
    const consulta = [...frecuencias].map(([palabra, veces]) => [
      palabra, veces * (Object.hasOwn(corpus.idf, palabra) ? corpus.idf[palabra] : idfDesconocido),
    ]);
    const norma = Math.hypot(...consulta.map(([, peso]) => peso));
    if (norma === 0) return [];

    return corpus.vectores.map((vector, pos) => ({
      pos,
      similitud: consulta.reduce((suma, [palabra, peso]) => {
        const coincidencia = Object.hasOwn(vector, palabra) ? vector[palabra] : 0;
        return suma + peso * coincidencia / norma;
      }, 0),
    })).filter(resultado => resultado.similitud >= 0.14)
      .sort((a, b) => b.similitud - a.similitud)
      .slice(0, 3)
      .map(resultado => corpus.fragmentos[resultado.pos]);
  };
}
