"""S232: consultar menos a MIROVA sin perder pasadas."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "polling"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import poll  # noqa: E402
import pytest  # noqa: E402
import ritmo  # noqa: E402
from test_adelgazar_png import (SIG, T0, VOL, _Resp, consultar, eventos_viirs_peor_dia, guardados,  # noqa: E402,F401
                                repo, url)

A = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


def test_un_disparo_cada_5_min_consulta_cada_30(tmp_path):
    ruta, estado, veces = tmp_path / "r" / "e.json", {}, []
    for i in range(288):                       # un día de disparos, con segundos de diferencia
        t = A + timedelta(minutes=5 * i, seconds=(i * 7) % 40)
        if ritmo.toca(ritmo.leer(ruta), t):
            veces.append(t)
            ritmo.guardar(ruta, ritmo.leer(ruta), t, False, False)
    assert len(veces) == 48


def test_sin_estado_o_con_estado_ilegible_se_consulta(tmp_path):
    malo = tmp_path / "m.json"
    malo.write_text("{roto")
    assert ritmo.toca(ritmo.leer(malo), A) and ritmo.toca(ritmo.leer(tmp_path / "no"), A)
    assert ritmo.toca({"ultima": (A + timedelta(days=1)).isoformat()}, A)   # reloj adelantado


def test_la_espera_crece_con_las_fallas_y_tiene_tope():
    assert [ritmo.espera_min(n) for n in (0, 1, 2, 9)] == [30, 60, 120, 120]


def test_tif_detenidos_una_vez_al_dia_y_siempre_si_vuelven():
    viejo = datetime(2026, 9, 22, 11, tzinfo=timezone.utc)
    assert ritmo.toca_tif({}, viejo, A)
    assert not ritmo.toca_tif({"ultimo_tif": (A - timedelta(hours=5)).isoformat()}, viejo, A)
    assert ritmo.toca_tif({"ultimo_tif": (A - timedelta(hours=24)).isoformat()}, viejo, A)
    assert ritmo.toca_tif({"ultimo_tif": A.isoformat()}, A - timedelta(hours=8), A)


def test_sin_cambios_es_una_sola_consulta_y_no_baja_contenido(repo):
    _, srv, mp = repo
    u = url("VIIRS375", "Latest10NTI")
    srv.publicar(u, T0, SIG + b"a")
    consultar(mp, "VIIRS375", ahora=T0)
    srv.consultas.clear()
    consultar(mp, "VIIRS375", ahora=T0 + timedelta(minutes=30))
    assert srv.consultas.count(u) == 1


def test_consulta_a_ritmo_fijo_de_30_min_no_pierde_pasadas(repo):
    """El peor día medido, mirado sólo en los minutos 0 y 30: dos versiones pueden caer entre consultas."""
    import json
    tmp_path, srv, mp = repo
    ev, pasadas, k = eventos_viirs_peor_dia(), [], 0
    t = T0
    while t <= ev[-1][0] + timedelta(hours=1):
        while k < len(ev) and ev[k][0] <= t:
            pasadas += [f"P{len(pasadas):04d}"] * ev[k][1]
            srv.publicar(url("VIIRS375", "Latest10NTI"), ev[k][0], SIG + json.dumps({"p": pasadas[-10:], "k": k}).encode())
            k += 1
        consultar(mp, "VIIRS375", ahora=t)
        t += timedelta(minutes=30)
    vistas = set()
    for f in guardados(tmp_path, "VIIRS375", "Latest10NTI"):
        vistas.update(json.loads(f.read_bytes()[len(SIG):])["p"])
    assert len(pasadas) >= 40 and set(pasadas[:-10]) <= vistas


def test_servidor_caido_corta_la_corrida_y_cuenta_la_falla(repo):
    tmp_path, srv, mp = repo
    srv.get = lambda url, timeout=None, headers=None: srv.consultas.append(url) or _Resp(503)
    est = tmp_path / "e.json"
    mp.setattr(sys, "argv", ["poll.py", "--skip-tif", "--estado", str(est)])
    assert poll.main() == 0
    assert len(srv.consultas) == poll.FALLAS_SEGUIDAS_MAX and ritmo.leer(est)["fallos"] == 1


def test_la_sesion_dice_quien_es():
    ua = poll.crear_sesion().headers["User-Agent"]
    assert "github.com/MendozaVolcanic/mirova-tif-archive" in ua and "Mozilla" not in ua and "@" not in ua
