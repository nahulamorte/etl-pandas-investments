# Investments & Portfolio Analytics ETL Pipeline (Pandas + SQLite)

Pipeline de **Ingeniería de Datos** multi-tabla construido en Python con **Pandas**, **Apache Parquet** y **SQLite**. El proyecto simula el procesamiento de datos de un broker de inversiones bajo un **Esquema Estrella (Star Schema)**: consolida lotes mensuales de operaciones, normaliza claves, audita integridad referencial, calcula valuación y P&L (ganancia/pérdida) de cartera, genera matrices analíticas con `pivot_table()` y carga el modelo completo tanto en almacenamiento columnar (**Parquet**) como en una base de datos relacional (**SQLite**) validada con consultas SQL.

---

## 🚀 Características Principales

* **Ingesta Multi-Archivo (`src/extract.py`):**
  * Detección dinámica de lotes mensuales (`trades_*.csv`) mediante `pathlib.Path.glob()`.
  * Consolidación vertical eficiente en una única llamada a `pd.concat(..., ignore_index=True)`.
  * Carga de tablas de dimensiones (`assets`, `investors`, `market_prices`) en un diccionario estructurado.

* **Limpieza, Cruces Relacionales y Auditoría (`src/transform.py`):**
  * Saneamiento modular por tabla antes del cruce (normalización de claves `ticker` e `investor_id`, parseo de fechas mixtas, deduplicación por llave primaria e imputación de comisiones nulas).
  * **Auditoría de Integridad Referencial**: cruce `pd.merge(..., how="left", indicator=True)` para aislar operaciones con tickers inexistentes (`audit_orphan_trades`) en lugar de perderlas silenciosamente.
  * **Detección de Inversores Inactivos**: identificación mediante `~Series.isin()` de clientes registrados sin operaciones (`audit_inactive_investors`).
  * **Cálculos Financieros Vectorizados (`np.where`)**: cálculo de volumen bruto (`gross_amount_usd`), tenencia firmada (`signed_quantity`: `+BUY` / `-SELL`) y flujo de caja neto descontando comisiones (`net_cashflow_usd`).

* **Capa Analítica y Matrices Cruzadas (`src/analyze.py`):**
  * **KPIs Globales**: volumen total operado, comisiones recaudadas, tasa de actividad de inversores y métricas de calidad.
  * **Valuación de Portfolio y P&L**: agrupación por activo con Named Aggregations (`.agg()`), valuación a precio de mercado actual (`market_value_usd`) y cálculo de ganancia/pérdida real (`pnl_usd`).
  * **Matrices Dinámicas (`pd.pivot_table`)**: cruce de volumen por *Sector vs. Perfil de Riesgo* y evolución *Mes vs. Tipo de Activo*.

* **Persistencia Multi-Destino y Validación SQL (`src/load.py`):**
  * **Apache Parquet (`pyarrow`)**: exportación columnar optimizada de `trades_enriched.parquet`.
  * **Base de Datos Relacional (`sqlite3`)**: carga idempotente (`if_exists="replace"`) de las 6 tablas del Esquema Estrella y auditoría en `investments.db` mediante `df.to_sql()`.
  * **Validación SQL (`pd.read_sql`)**: consulta `INNER JOIN` + `GROUP BY` directa sobre `investments.db` para verificar consistencia entre Pandas y SQL.
  * **Reporte Ejecutivo JSON**: serialización de KPIs y DataFrames (`orient="records"`) en `portfolio_report.json`.

---

## 🏗️ Arquitectura del Pipeline (Esquema Estrella)

```mermaid
flowchart LR
    subgraph RAW ["1. Capa Raw (data/raw/)"]
        T1["trades_2026_01..03.csv<br>(3 lotes mensuales)"]
        DIM["assets.csv<br>investors.csv<br>market_prices.csv"]
    end

    subgraph ETL ["2. Procesamiento Modular (src/)"]
        EXT["src/extract.py<br>Path.glob + pd.concat"]
        TRF["src/transform.py<br>Limpieza + pd.merge + np.where"]
        ANZ["src/analyze.py<br>P&L + pd.pivot_table"]
        LOD["src/load.py<br>Parquet + SQLite + JSON"]
    end

    subgraph OUT ["3. Capa Procesada (data/processed/)"]
        PQ[("trades_enriched.parquet<br>Almacenamiento Columnar")]
        DB[("investments.db<br>SQLite Star Schema (6 tablas)")]
        JS[("portfolio_report.json<br>Reporte Ejecutivo")]
    end

    T1 & DIM --> EXT --> TRF --> ANZ
    TRF --> LOD --> PQ
    TRF --> LOD --> DB
    ANZ --> LOD --> JS
```

---

## 📂 Estructura del Proyecto

```text
etl-pandas-investments/
├── data/
│   ├── raw/                     # Lotes mensuales y dimensiones crudas (ignorados en Git)
│   │   └── .gitkeep
│   └── processed/               # Parquet, SQLite y reporte JSON (ignorados en Git)
│       └── .gitkeep
├── docs/
│   └── PLAN_TECNICO.md          # Documento de diseño y arquitectura
├── src/
│   ├── __init__.py
│   ├── extract.py               # Ingesta multi-archivo y consolidación con pd.concat
│   ├── transform.py             # Limpieza, pd.merge, auditoría y cálculos vectorizados
│   ├── analyze.py               # KPIs globales, valuación P&L y pivot_table
│   └── load.py                  # Exportación a Parquet, JSON y SQLite + validación SQL
├── generar_datos.py             # Generador de datos relacionales con anomalías controladas
├── main.py                      # Orquestador del pipeline end-to-end
├── requirements.txt             # Dependencias fijadas (pandas, pyarrow)
├── .gitignore
└── README.md
```

---

## 📊 Resultados y Validación del Pipeline

Ejecución completa end-to-end (`python main.py`):

* **Volumen total operado:** `$3,795,769.36`
* **Comisiones recaudadas:** `$1,273.19`
* **Integridad de operaciones:** `342` válidas enriquecidas | `6` huérfanas aisladas (`ENRN`, `FAKE`)
* **Actividad de clientes:** `22` inversores activos | `3` inactivos detectados (`INV-023` a `INV-025`)
* **Tiempo total de ejecución:** `~0.24 segundos`

### Volumen por Sector (Validado vía SQL `INNER JOIN` sobre `investments.db`)

| Sector | Operaciones | Volumen Total (USD) |
| :--- | :---: | :---: |
| **Digital Assets** | 69 | $2,245,085.00 |
| **Technology** | 106 | $949,008.22 |
| **Broad Market** | 54 | $426,262.52 |
| **Finance** | 56 | $117,787.09 |
| **Energy** | 57 | $57,626.53 |

---

## 🛠️ Requisitos e Instalación

* Python 3.10 o superior.

```bash
# 1. Clonar el repositorio
git clone https://github.com/TU_USUARIO/etl-pandas-investments.git
cd etl-pandas-investments

# 2. Crear y activar entorno virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
```

---

## 💻 Uso

```bash
# 1. Generar el dataset relacional crudo en data/raw/
python generar_datos.py

# 2. Ejecutar el pipeline completo (Extract -> Transform -> Analyze -> Load -> SQL Validation)
python main.py
```

También es posible probar cada módulo de forma independiente:
```bash
python -m src.extract
python -m src.analyze
python -m src.load
```

---

## 📄 Licencia

Proyecto desarrollado bajo licencia MIT con fines de formación y portfolio profesional en Ingeniería de Datos.
