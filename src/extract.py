import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = BASE_DIR / "data" / "raw"

def extract_trades(raw_dir: Path) -> pd.DataFrame:
    files = sorted(raw_dir.glob("trades_*.csv"))
    if not files:
        raise FileNotFoundError(f"No trade files found in {raw_dir}")

    dfs = [pd.read_csv(file) for file in files]

    df_trades = pd.concat(dfs, ignore_index=True)
    return df_trades


def extract_all(raw_dir: Path = DEFAULT_RAW_DIR) -> dict[str, pd.DataFrame]:
    df_trades = extract_trades(raw_dir)
    df_assets = pd.read_csv(raw_dir / "assets.csv")
    df_investors = pd.read_csv(raw_dir / "investors.csv")
    df_market_prices = pd.read_csv(raw_dir/ "market_prices.csv")

    return {
        "trades": df_trades,
        "assets": df_assets,
        "investors": df_investors,
        "market_prices": df_market_prices,
    }

if __name__ == "__main__":
    tables = extract_all()
    for name, df in tables.items():
        print(f"Tabla '{name}': {df.shape} | Nulos totales: {df.isna().sum().sum()}")





