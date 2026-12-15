import time
from src.extract import extract_all
from src.transform import transform_all
from src.analyze import generate_portfolio_report
from src.load import (
    save_to_parquet,
    save_report_to_json,
    save_to_sqlite,
    run_sql_validation,
)


def main() -> None:
    print("=" * 65)
    print("  INICIANDO PIPELINE ETL DE INVERSIONES (PANDAS + SQLITE)")
    print("=" * 65)

    start_time = time.time()

    # 1. EXTRACT
    print("\n[1/5] Extrayendo lotes mensuales y dimensiones...")
    raw_tables = extract_all()
    for name, df in raw_tables.items():
        print(f"      - {name:14s}: {df.shape[0]} filas x {df.shape[1]} columnas")

    # 2. TRANSFORM
    print("\n[2/5] Limpiando, cruzando tablas (merge) y auditando integridad...")
    transformed = transform_all(raw_tables)
    print(f"      - Trades válidos enriquecidos : {len(transformed['enriched_trades'])}")
    print(f"      - Trades huérfanos aislados   : {len(transformed['orphan_trades'])}")
    print(f"      - Inversores inactivos        : {len(transformed['inactive_investors'])}")

    # 3. ANALYZE
    print("\n[3/5] Calculando KPIs, valuación de cartera (P&L) y pivot tables...")
    report = generate_portfolio_report(transformed)

    # 4. LOAD
    print("\n[4/5] Persistiendo en Parquet, JSON y SQLite (Star Schema)...")
    save_to_parquet(transformed["enriched_trades"])
    save_report_to_json(report)
    save_to_sqlite(transformed)

    # 5. SQL VALIDATION
    print("\n[5/5] Validando base de datos SQLite con consulta SQL (JOIN + GROUP BY)...")
    sql_summary = run_sql_validation()
    print(sql_summary.to_string(index=False))

    elapsed = time.time() - start_time
    kpis = report["global_kpis"]
    top_asset = report["portfolio_valuation"].iloc[0]

    # RESUMEN EJECUTIVO
    print("\n" + "=" * 65)
    print("  RESUMEN EJECUTIVO DEL PORTFOLIO")
    print("=" * 65)
    print(f"  • Volumen total operado : ${kpis['total_volume_usd']:,.2f}")
    print(f"  • Comisiones totales    : ${kpis['total_commission_usd']:,.2f}")
    print(f"  • Operaciones válidas   : {kpis['valid_trades_count']} (Huérfanas: {kpis['orphan_trades_count']})")
    print(f"  • Inversores activos    : {kpis['active_investors_count']} / {kpis['total_investors']}")
    print(f"  • Activo líder en P&L   : {top_asset['ticker']} (${top_asset['pnl_usd']:,.2f})")
    print(f"  • Tiempo de ejecución   : {elapsed:.2f} segundos")
    print("=" * 65)
    print("  PIPELINE COMPLETADO CON ÉXITO")
    print("=" * 65)


if __name__ == "__main__":
    main()
