# Investments & Portfolio Analytics ETL (Pandas + SQLite)

Pipeline de ingeniería de datos multi-tabla construido con **Pandas**, **Apache Parquet** y **SQLite** para consolidar, auditar y analizar operaciones de inversión bajo un **Esquema Estrella (Star Schema)**.

## Arquitectura del Proyecto

```text
etl-pandas-investments/
├── data/
│   ├── raw/                  # Lotes mensuales (trades) + dimensiones (assets, investors, market_prices)
│   └── processed/            # Parquet consolidado, base SQLite y reportes JSON
├── docs/
│   └── PLAN_TECNICO.md       # Documento de arquitectura y diseño
├── src/
│   ├── __init__.py
│   ├── extract.py            # Ingesta multi-archivo y pd.concat()
│   ├── transform.py          # Limpieza, pd.merge() y auditoría de integridad
│   ├── analyze.py            # KPIs financieros, P&L y pivot_table()
│   └── load.py               # Persistencia en Parquet, SQLite (to_sql) y JSON
├── generar_datos.py          # Generador de mock data relacional
├── main.py                   # Orquestador del pipeline
├── requirements.txt
└── README.md
```
