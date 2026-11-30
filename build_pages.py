import json
import shutil
from dataclasses import asdict
from pathlib import Path

from rag import PALABRAS_COMUNES, SIN_EVIDENCIA, Indice, cargar_fragmentos


def main():
    base = Path(__file__).resolve().parent
    destino = base / "dist"
    shutil.copytree(base / "web", destino, dirs_exist_ok=True)
    shutil.copyfile(base / "static" / "style.css", destino / "style.css")
    indice = Indice(cargar_fragmentos(base / "documentos"))
    datos = {
        "fragmentos": [asdict(fragmento) for fragmento in indice.fragmentos],
        "vectores": indice.vectores,
        "idf": indice.idf,
        "palabrasComunes": sorted(PALABRAS_COMUNES),
        "sinEvidencia": SIN_EVIDENCIA,
    }
    (destino / "corpus.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
