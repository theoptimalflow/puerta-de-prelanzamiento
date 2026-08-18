#!/usr/bin/env python3
"""
La puerta que corres ANTES de activar una campaña.

No es el vigilante. El vigilante mira lo que ya has enviado y te avisa; a esas
alturas avisar no sirve de nada. La puerta bloquea el lanzamiento.

Comparten comprobaciones y tienen contratos OPUESTOS:

    puerta      sale con 1 si algo falla   → tu script de lanzamiento se para
    vigilante   sale con 0 siempre         → tu cron diario no se muere

Confundirlos es el fallo: un vigilante que bloquea te tumba la automatización
nocturna, y una puerta que solo informa deja pasar todo.

Y una cosa que la puerta NO puede hacer, porque no existe todavía: leer el texto
de los mensajes. En la mayoría de plataformas la generación es PEREZOSA, cada
variable nace cuando el contacto llega a su paso. En una campaña sin lanzar no
hay texto. Lo que sí existe y sí se audita es la COBERTURA de los tokens.

No toca ninguna API, no lanza nada y no escribe nada.

Uso:
    python3 puerta.py contactos.csv secuencia.txt
    python3 puerta.py contactos.csv secuencia.txt --vigilante
    python3 puerta.py contactos.csv secuencia.txt --minimo 95

Formato de secuencia.txt, un paso por línea:

    nombre del paso | tokens que usa, separados por comas
"""

import argparse
import csv
import sys
from collections import Counter

MINIMO_POR_DEFECTO = 90.0


def pct(x, d=1):
    return f"{x * 100:.{d}f}".replace(".", ",") + "%"


def lee_secuencia(ruta, cabecera):
    pasos, desconocidos = [], set()
    with open(ruta, encoding="utf-8-sig") as f:
        for n, linea in enumerate(f, 1):
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            t = [x.strip() for x in linea.split("|")]
            if len(t) != 2:
                sys.exit(f"Línea {n}: esperaba «nombre del paso | token, token, ...»")
            tokens = [x.strip() for x in t[1].split(",") if x.strip()]
            if not tokens:
                sys.exit(f"Línea {n}: el paso «{t[0]}» no declara ningún token.")
            for tk in tokens:
                if tk not in cabecera:
                    desconocidos.add(tk)
            pasos.append({"nombre": t[0], "tokens": tokens})
    if not pasos:
        sys.exit(f"{ruta} no tiene ningún paso.")
    return pasos, desconocidos


def main():
    ap = argparse.ArgumentParser(description="Puerta de pre-lanzamiento: cobertura de tokens.")
    ap.add_argument("contactos")
    ap.add_argument("secuencia")
    ap.add_argument("--minimo", type=float, default=MINIMO_POR_DEFECTO,
                    help=f"Cobertura mínima por paso, en %% (por defecto {MINIMO_POR_DEFECTO:g})")
    ap.add_argument("--vigilante", action="store_true",
                    help="Modo informe: sale con 0 aunque falle. Para el cron, NO para lanzar")
    a = ap.parse_args()

    try:
        with open(a.contactos, newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            cab = lector.fieldnames or []
            filas = list(lector)
    except FileNotFoundError:
        sys.exit(f"No encuentro: {a.contactos}")
    if not filas:
        sys.exit("El CSV de contactos está vacío.")

    pasos, desconocidos = lee_secuencia(a.secuencia, cab)
    n = len(filas)
    modo = "VIGILANTE (solo informa)" if a.vigilante else "PUERTA (bloquea)"

    print(f"\n{'=' * 76}\n  {modo} · {n} contactos · {len(pasos)} pasos\n{'=' * 76}")

    # 🔴 Un token declarado que no existe como columna no es un aviso: es un paso
    # que va a fallar en el 100% de los contactos y que aquí saldría al 100% de
    # cobertura si lo tratáramos como campo vacío.
    if desconocidos:
        print(f"\n  🔴 TOKENS DECLARADOS QUE NO EXISTEN EN EL CSV")
        for tk in sorted(desconocidos):
            print(f"     · {tk}")
        print(f"\n     Columnas disponibles: {', '.join(cab)}")
        print(f"     Un token que no existe no se rellena «vacío»: no se rellena nunca.")
        print(f"     O está mal escrito, o falta enriquecer ese campo.\n")
        print(f"{'=' * 76}\n")
        return 0 if a.vigilante else 1

    cob_token = {}
    for tk in sorted({t for p in pasos for t in p["tokens"]}):
        cob_token[tk] = sum(1 for f in filas if (f.get(tk) or "").strip()) / n

    print(f"\n  COBERTURA POR TOKEN")
    for tk, c in sorted(cob_token.items(), key=lambda x: x[1]):
        barra = "█" * int(c * 20) + "·" * (20 - int(c * 20))
        print(f"    {tk:<18} {barra}  {pct(c)}")

    print(f"\n  COBERTURA POR PASO  (contactos con TODOS sus tokens)")
    fallos, sin_nada = [], 0
    for p in pasos:
        completos = sum(1 for f in filas if all((f.get(t) or "").strip() for t in p["tokens"]))
        c = completos / n
        # El token que estrangula: el de menor cobertura del paso.
        cuello = min(p["tokens"], key=lambda t: cob_token[t])
        marca = "🔴" if c * 100 < a.minimo else "✅"
        print(f"    {marca} {p['nombre'][:34]:<34} {pct(c):>7}"
              f"   cuello: {cuello} ({pct(cob_token[cuello])})")
        if c * 100 < a.minimo:
            fallos.append((p["nombre"], c, cuello))

    # Contactos que caen en TODOS los pasos: no deberían estar en la campaña.
    for f in filas:
        if all(not all((f.get(t) or "").strip() for t in p["tokens"]) for p in pasos):
            sin_nada += 1

    print(f"\n{'-' * 76}")
    if sin_nada:
        print(f"  ⚠️  {sin_nada} contactos ({pct(sin_nada / n)}) NO completan NINGÚN paso.")
        print(f"     Esos no van a recibir un mensaje peor: van a recibir el genérico")
        print(f"     en toda la secuencia. Sácalos de la campaña, no los enriquezcas más.")

    if fallos:
        print(f"\n  🔴 NO LANZAR. {len(fallos)} paso(s) por debajo del {a.minimo:g}%:")
        for nombre, c, cuello in fallos:
            print(f"     · {nombre}: {pct(c)}, y el cuello es «{cuello}»")
        print(f"\n     Arreglar el cuello de un paso suele arreglar varios: mira la")
        print(f"     cobertura por token de arriba antes de tocar la secuencia.")
    else:
        print(f"\n  ✅ Los {len(pasos)} pasos superan el {a.minimo:g}% de cobertura.")

    print(f"\n{'-' * 76}")
    print("  Esto NO audita el texto de los mensajes: en una campaña sin lanzar")
    print("  todavía no existe. Audita cobertura y estructura, que es lo que hay.")
    if a.vigilante:
        print("\n  Modo vigilante: sale con 0 aunque haya fallos, para no matar tu cron.")
    print(f"\n{'=' * 76}\n")

    return 0 if a.vigilante else (1 if fallos else 0)


if __name__ == "__main__":
    sys.exit(main())
