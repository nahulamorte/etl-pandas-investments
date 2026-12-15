import json
from pathlib import Path
import pandas as pd
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

def save_to_parquet(df: pd.DataFrame, output_path: Path | str = PROCESSED_DIR / "trades_enriched.parquet") -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    df.to_parquet(path, engine="pyarrow", index=False)


def save_report_to_json(report: dict, output_path: Path | str = PROCESSED_DIR / "portfolio_report.json") -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok= True)

    serializable_report = {
        "global_kpis": report["global_kpis"],
        "portfolio_valuation": report["portfolio_valuation"].to_dict(orient="records"),
        "volume_pivot_by_sector_risk": report["volume_pivot_by_sector_risk"].to_dict(orient="records"),
        "monthly_volume_by_asset_type": report["monthly_volume_by_asset_type"].to_dict(orient="records")
    }



    with open(path, 'w', encoding='utf-8') as f:
        json.dump(serializable_report, f, ensure_ascii=False, indent=2)


def save_to_sqlite(
    transformed_tables: dict[str, pd.DataFrame],
    db_path: Path | str = PROCESSED_DIR / "investments.db",
) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    table_mapping = {
        "fact_trades": "enriched_trades",
        "dim_assets": "assets",
        "dim_investors": "investors",
        "dim_market_prices": "market_prices",
        "audit_orphan_trades": "orphan_trades",
        "audit_inactive_investors": "inactive_investors",
    }

    with sqlite3.connect(path) as conn:
        for sql_table_name, dict_key in table_mapping.items():
            df = transformed_tables[dict_key]
            df.to_sql(sql_table_name, con=conn, if_exists="replace", index=False)
            print(f"  [SQLite] Tabla '{sql_table_name}' cargada ({len(df)} filas)")

def run_sql_validation(db_path: Path | str = PROCESSED_DIR / "investments.db") -> pd.DataFrame:
    query = """                                                                                                                                                                 
        SELECT                                                                                                                                                               
            a.sector,                                                                                                                                                           
            COUNT(t.trade_id) AS total_trades,                                                                                                                                  
            ROUND(SUM(t.gross_amount_usd), 2) AS total_volume_usd                                                                                                               
        FROM fact_trades t                                                                                                                                                      
        INNER JOIN dim_assets a ON t.ticker = a.ticker                                                                                                                          
        GROUP BY a.sector                                                                                                                                                       
        ORDER BY total_volume_usd DESC;                                                                                                                                         
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql(query, conn)

if __name__ == "__main__":
    from src.extract import extract_all
    from src.transform import transform_all
    from src.analyze import generate_portfolio_report

    print("--- [TEST] Ejecutando flujo completo en load.py ---")
    df_raw = extract_all()
    transformed = transform_all(df_raw)
    report = generate_portfolio_report(transformed)

    save_to_parquet(transformed["enriched_trades"])
    save_report_to_json(report)
    save_to_sqlite(transformed)
    print("\n--- [SQL VALIDATION] Volumen por Sector desde investments.db ---")
    print(run_sql_validation())
    print("\n--- [TEST] Carga finalizada exitosamente ---")