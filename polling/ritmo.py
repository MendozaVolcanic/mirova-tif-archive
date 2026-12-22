"""
ritmo.py: decide si toca consultar a MIROVA, para no pedirle más de lo necesario.

POR QUÉ. El disparador externo llama al workflow cada 5 min y cada corrida hacía 198 consultas: 57.816 el
2026-12-21, casi todas para saber que nada había cambiado. Consultar cada 30 min no pierde pasadas: el mosaico
Latest10NTI trae las 10 últimas y, desde el 2026-10-22, en 30 min aparecieron como máximo 2 versiones (7.762
versiones, 11 volcanes, 3 sensores). El ritmo se decide acá y no en el disparador, así no depende de una cuenta externa.

El estado (última consulta, último repaso de GeoTIFF, fallas seguidas) vive en la caché de Actions. Si se pierde,
se consulta: perder una captura es peor que repetir una consulta.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

INTERVALO_MIN = 30
HOLGURA_MIN = 3            # el disparo llega con segundos de diferencia; sin holgura 30 min serían 35
ESPERA_MAX_MIN = 120       # tope de la espera creciente cuando el servidor no responde
TIF_ACTIVO = timedelta(days=3)
TIF_REPASO = timedelta(hours=23, minutes=30)


def leer(ruta: Path | None) -> dict:
    try:
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _hora(estado: dict, clave: str) -> datetime | None:
    try:
        h = datetime.fromisoformat(estado[clave])
        return h if h.tzinfo else None
    except (KeyError, ValueError, TypeError):
        return None


def fallos(estado: dict) -> int:
    try:
        return max(0, int(estado.get("fallos") or 0))
    except (TypeError, ValueError):
        return 0


def rotar(lista: list, ahora: datetime) -> list:
    """Cada corrida parte en otro punto: si las imágenes de un volcán fallan siempre y cortan la corrida, los demás
    igual se consultan en las siguientes."""
    if not lista:
        return lista
    k = int(ahora.timestamp() // (INTERVALO_MIN * 60)) * 17 % len(lista)
    return lista[k:] + lista[:k]


def testigos(targets: list) -> list:
    """Un GeoTIFF por sensor. Se miran en cada corrida mientras están detenidos: si uno cambia, se revisan todos."""
    vistos: dict = {}
    for t in targets:
        vistos.setdefault(t.sensor, t)
    return list(vistos.values())


def espera_min(n: int) -> int:
    """30 min; tras fallas seguidas, 60 y 120 (tope)."""
    return min(INTERVALO_MIN * 2 ** min(max(0, n), 8), ESPERA_MAX_MIN)


def toca(estado: dict, ahora: datetime) -> bool:
    ultima = _hora(estado, "ultima")
    if ultima is None or ultima > ahora:
        return True
    return ahora - ultima >= timedelta(minutes=espera_min(fallos(estado)) - HOLGURA_MIN)


def toca_tif(estado: dict, ultimo_cambio: datetime | None, ahora: datetime) -> bool:
    """Los GeoTIFF no cambian desde el 2026-09-22: basta un repaso completo al día,
    más los testigos de cada corrida. Si vuelven a cambiar, se siguen siempre."""
    if ultimo_cambio is None or ahora - ultimo_cambio < TIF_ACTIVO:
        return True
    repaso = _hora(estado, "ultimo_tif")
    return repaso is None or ahora - repaso >= TIF_REPASO


def guardar(ruta: Path, estado: dict, ahora: datetime, reviso_tif: bool, fallo: bool) -> dict:
    nuevo = dict(estado, ultima=ahora.isoformat(), fallos=fallos(estado) + 1 if fallo else 0)
    if reviso_tif and not fallo:
        nuevo["ultimo_tif"] = ahora.isoformat()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(nuevo), encoding="utf-8")
    return nuevo


if __name__ == "__main__":
    print("toca=" + str(toca(leer(sys.argv[1]), datetime.now(timezone.utc))).lower())
