# Plan Técnico: Proyecto 2 - Investments & Portfolio Analytics Pipeline

## Objetivo y Contexto

Construir un pipeline ETL relacional en Python con **Pandas**, **Apache Parquet** y **SQLite** que simule el procesamiento de datos de un broker de inversiones. A diferencia del Proyecto 1 (una única tabla plana), este proyecto introduce **modelado estrella (Fact & Dimension tables)**, consolidación de lotes mensuales (`pd.concat`), cruces relacionales (`pd.merge`), auditoría de integridad referencial, matrices cruzadas (`pivot_table`) y persistencia en base de datos relacional (`to_sql` / `read_sql`).

---

## Arquitectura del Modelo Estrella (Star Schema)

```mermaid
flowchart TD
    T1["trades_2026_01.csv"] --> CONCAT["pd.concat()"]
    T2["trades_2026_02.csv"] --> CONCAT
    T3["trades_2026_03.csv"] --> CONCAT
    CONCAT --> FACT["Tabla de Hechos: trades"]
    
    A["assets.csv<br>(ticker, asset_type, sector)"] -->|pd.merge| FACT
    I["investors.csv<br>(investor_id, country, risk_profile)"] -->|pd.merge| FACT
    M["market_prices.csv<br>(ticker, current_price_usd)"] -->|pd.merge| FACT
    
    FACT --> ANZ["src/analyze.py<br>(P&L, KPIs, pivot_table)"]
    FACT --> LOAD["src/load.py<br>(Parquet + SQLite + JSON)"]
```

---

## Módulos a Desarrollar

### 1. Ingesta Multi-Tabla y Consolidación (`src/extract.py`)
* **Conceptos clave**: `Path.glob("trades_*.csv")`, `pd.concat(..., ignore_index=True)`, lectura de dimensiones (`assets`, `investors`, `market_prices`).
* **Salida**: Diccionario con los 4 DataFrames crudos (`trades`, `assets`, `investors`, `market_prices`) + diagnóstico inicial.

### 2. Limpieza, Integridad Referencial y Cruces (`src/transform.py`)
* **Limpieza individual**:
  * Normalización de `ticker` (`.str.strip().str.upper()`), `side` (`BUY`/`SELL`), `country`, `risk_profile`.
  * Fechas mixtas con `pd.to_datetime(..., format='mixed')`.
  * Duplicados en `trade_id` (`drop_duplicates`).
  * Imputación de comisiones nulas (`0.0`) y descarte de `quantity <= 0` o `price_usd` nulo.
* **Cruces relacionales (`pd.merge`)**:
  * Cruce `trades` + `assets` usando `how='left', indicator=True` para detectar **tickers huérfanos** (operaciones de activos inexistentes) y aislarlos.
  * Cruce con `investors` (`how='left'`) y `market_prices` (`how='left'`).
  * Detección de **inversores inactivos** (registrados en `investors` sin operaciones en `trades`).
* **Cálculos financieros vectorizados**:
  * `gross_amount_usd = quantity * price_usd`
  * `net_cashflow_usd`: negativo si es `BUY` (sale dinero), positivo si es `SELL` (entra dinero), descontando `commission_usd`.
  * `signed_quantity`: `+quantity` para `BUY`, `-quantity` para `SELL` (permite calcular la tenencia neta actual).

### 3. Capa Analítica y Matrices Cruzadas (`src/analyze.py`)
* **KPIs Globales**: Volumen total operado, comisiones recaudadas, cantidad de operaciones y tasa de inversores activos.
* **Posición y Valuación de Cartera (P&L)**: Tenencia neta por activo (`signed_quantity.sum()`), valor de mercado actual vs. costo invertido.
* **Tabla Dinámica (`pd.pivot_table`)**:
  * Matriz de **Volumen Operado por Sector (filas) vs. Perfil de Riesgo (columnas)**.
  * Matriz de **Volumen por Tipo de Activo (filas) vs. Mes (columnas)**.

### 4. Carga en Parquet, SQLite y JSON (`src/load.py`)
* **Apache Parquet**: `data/processed/trades_enriched.parquet`.
* **Base de Datos SQLite (`sqlite3`)**: `data/processed/investments.db` cargando las tablas limpias (`fact_trades`, `dim_assets`, `dim_investors`, `dim_market_prices`) con `df.to_sql(..., if_exists='replace', index=False)`.
* **Validación SQL**: Ejecutar consultas reales con `pd.read_sql()` contra `investments.db` para verificar la carga.
* **JSON**: `data/processed/portfolio_report.json`.

### 5. Orquestador (`main.py`)
* Ejecuta el flujo completo `Extract -> Transform -> Analyze -> Load -> SQL Verification` midiendo el tiempo total.
