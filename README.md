# mirova-tif-archive

> **Los archivos de este repositorio son de MIROVA**, Universidad de Turín, Italia ([mirovaweb.it](https://www.mirovaweb.it/)). No son un
> producto nuestro. Se guardan para investigación, sin fines comerciales. Ver [Atribución y condiciones de uso](#atribución-y-condiciones-de-uso).
>
> *All files here belong to MIROVA, University of Turin. Kept for non-commercial research; see the terms below.*

Archivo histórico de **GeoTIFF, KMZ e imágenes PNG** publicados por MIROVA para los
**11 volcanes chilenos** que sigue, en los 3 sensores
de infrarrojo medio (MIR):

| Sensor   | Banda | URL pattern (`{V}` = nombre MIROVA)                                                |
| -------- | ----- | ---------------------------------------------------------------------------------- |
| MODIS    | B21   | `https://www.mirovaweb.it/OUTPUTweb/MIROVA/MODIS/VOLCANOES/{V}/{V}_MODIS_B21.tif`  |
| VIIRS750 | M13   | `…/VIIRS750/VOLCANOES/{V}/{V}_VIIRS750_M13.tif`                                    |
| VIIRS375 | I04   | `…/VIIRS375/VOLCANOES/{V}/{V}_VIIRS375_I04.tif`                                    |

KMZ análogo: `…/{V}_{SENSOR}_Last_GE.kmz`.

## Por qué este repo

- En `mirovaweb.it` los archivos TIF/KMZ son **sobreescritos en cada nueva
  pasada del satélite** (~3-6 h). Sin scraping, el histórico se pierde.
- `latest.php` (que ya scrapea
  [Mirova-v1](https://github.com/MendozaVolcanic/Mirova-v1)) reporta solo
  **1 detección por burst**: si un sensor pasa varias veces en pocos
  minutos, ~80% de las pasadas no quedan registradas. El TIF, en cambio, se
  reescribe en cada pasada — por polling Last-Modified capturamos las que
  `latest.php` se pierde.
- TIF + KMZ permiten **verificación pixel-level** vs nuestra implementación
  en [VRP-chile](https://github.com/MendozaVolcanic/VRP-chile)
  (regla R2 de `docs/PROCESS_RULES_S33.md`).

## Estructura

```
mirova-tif-archive/
├── config/
│   └── volcanoes.yml          # 11 Tier A con id MIROVA y URL stem
├── polling/
│   ├── poll.py                # script de polling Last-Modified
│   └── requirements.txt
├── data/
│   ├── tif/{Volcano}/{YYYYMMDD_HHMMSS}_{sensor}.tif
│   └── kmz/{Volcano}/{YYYYMMDD_HHMMSS}_{sensor}.kmz
├── index.csv                  # log: vol, sensor, last_modified, md5, file_path
├── .github/workflows/poll.yml # schedule nativo */30min (S103) + workflow_dispatch
└── README.md
```

`index.csv` es la fuente de verdad sobre qué se descargó cuándo. El
timestamp del nombre de archivo es el **acquisition time del satélite**
(cuándo el sensor adquirió la imagen), parseado del header de
`volcanoMap.php`. Esto es distinto del HTTP `Last-Modified` del TIF —
MIROVA puede republicar la misma adquisición múltiples veces con
distintos `Last-Modified`, así que naming por adquisición es lo correcto.

Columnas del index:
- `captured_at_utc`: cuándo nuestro polling hizo el download.
- `acquisition_utc`: cuándo el satélite tomó la imagen (parseado de
  `volcanoMap.php` "Last Update"). Vacío para filas legacy pre-fix.
- `last_modified_utc`: HTTP Last-Modified del archivo en MIROVA al
  momento del download.
- `md5`: hash del contenido del TIF. Filas con mismo md5 = misma
  adquisición republicada.

## Cómo se actualiza

Cada **30 minutos** (`polling/ritmo.py`), aunque el disparador externo llegue cada 5: las corridas de más terminan sin tocar el servidor de MIROVA.

- **Mosaicos `Latest10NTI`:** una consulta condicional por imagen. Si no cambió, MIROVA responde 304 y no se descarga nada.
- **Gráficos acumulados** (`VRP`, `logVRP`, `Dist`): se guarda la primera versión del día UTC y no se pregunta más hasta el día siguiente.
- **GeoTIFF:** no cambian desde el 2026-09-22. Se repasan todos una vez al día y uno por sensor cada 30 minutos; si uno cambia, se revisan todos.
- **Cuidado con el servidor:** pausa entre consultas, espera creciente ante errores, corte de la corrida si no responde, e identificación del proyecto en cada consulta.

| Consultas al día a mirovaweb.it | Antes (2026-12-21, 292 corridas) | Ahora (medido el 2026-12-23, 292 corridas) |
|---|---|---|
| Total | unas 58.600 | 3.459 |

El mosaico trae las 10 últimas pasadas. Con las 7.761 versiones publicadas desde el 2026-10-22, consultar cada 30 minutos no deja ninguna fuera.
Los disparadores están en `.github/workflows/poll.yml` y `docs/CRON_JOB_SETUP.md`.

## Volcanes monitoreados

| MIROVA ID | Nombre código MIROVA | Nombre común     |
| --------- | -------------------- | ---------------- |
| 355030    | Isluga               | Isluga           |
| 355100    | Lascar               | Láscar           |
| 355120    | Lastarria            | Lastarria        |
| 357010    | Tupungatito          | Tupungatito      |
| 357040    | PlanchonPeteroa      | Planchón-Peteroa |
| 357070    | ChillanNevadosde     | Nevados de Chillán |
| 357090    | Copahue              | Copahue          |
| 357110    | Llaima               | Llaima           |
| 357120    | Villarrica           | Villarrica       |
| 357150    | PuyehueCordonCaulle  | Puyehue-Cordón Caulle |
| 358041    | Chaiten              | Chaitén          |

## Atribución y condiciones de uso

**Fuente: MIROVA** (Middle InfraRed Observation of Volcanic Activity), Departamento de Ciencias de la Tierra, Universidad de Turín, Italia.
Contacto: el que publica [su página de créditos](https://www.mirovaweb.it/NRT/credits.php).

Según esa página («Use of Data», leída el 2026-12-22):

- se puede copiar, compartir y citar **sin fines comerciales y con atribución a MIROVA**;
- alterar, transformar o usar con fines comerciales requiere su permiso explícito.

Quien use estos archivos debe cumplir esas condiciones: este repositorio no otorga ninguna licencia sobre ellos. Para uso científico, MIROVA pide citar una o más de estas referencias:

- Coppola et al. (2016), [10.1144/SP426.5](https://doi.org/10.1144/SP426.5)
- Coppola et al. (2020), [10.3389/feart.2019.00362](https://doi.org/10.3389/feart.2019.00362)
- Massimetti et al. (2020), [10.3390/rs12050820](https://doi.org/10.3390/rs12050820)
- Campus et al. (2022), [10.3390/s22051713](https://doi.org/10.3390/s22051713)

Este archivo no está afiliado a MIROVA. Si MIROVA prefiere que algo no esté aquí, se retira: [abrir un issue](https://github.com/MendozaVolcanic/mirova-tif-archive/issues).
