import json
from pathlib import Path
import pandas as pd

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
    print("--- [TEST] Carga finalizada exitosamente ---")