import pandas as pd
import numpy as np

def clean_assets(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()

    df_clean = df_clean.dropna(subset=["ticker", "asset_name", "asset_type"])

    df_clean['sector'] = df_clean['sector'].str.strip().str.title()
    df_clean['sector'] = df_clean['sector'].replace('', None).fillna('Desconocido')

    df_clean['ticker'] = df_clean['ticker'].str.strip().str.upper()

    df_clean["asset_name"] = df_clean["asset_name"].str.strip()
    df_clean["asset_type"] = df_clean["asset_type"].str.strip()
    df_clean = df_clean.drop_duplicates(subset=["ticker"], keep="first")

    return df_clean

def clean_investors(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()

    df_clean = df_clean.drop_duplicates(subset=["investor_id"], keep="first")

    df_clean = df_clean.dropna(subset=["investor_id", "investor_name", "risk_profile"])

    df_clean['country'] = df_clean['country'].str.strip().str.title()
    df_clean['country'] = df_clean['country'].replace('', None).fillna('Desconocido')

    df_clean['investor_name'] = df_clean['investor_name'].str.strip().str.title()
    df_clean['risk_profile'] = df_clean['risk_profile'].str.strip().str.title()
    df_clean['registration_date'] = pd.to_datetime(df_clean['registration_date'], errors='coerce')

    return df_clean


def clean_market_prices(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()


    df_clean['ticker'] = df_clean['ticker'].str.strip().str.upper()
    df_clean = df_clean.drop_duplicates(subset=['ticker'], keep='first')

    df_clean['current_price_usd'] = pd.to_numeric(df_clean['current_price_usd'], errors='coerce')
    df_clean = df_clean[df_clean['current_price_usd'] > 0]

    df_clean['price_date'] = pd.to_datetime(df_clean['price_date'], errors='coerce')

    return df_clean


def clean_trades(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()

    df_clean = df_clean.drop_duplicates(subset=["trade_id"], keep="first")

    df_clean['trade_date'] = pd.to_datetime(df_clean['trade_date'], format='mixed', dayfirst=True, errors='coerce')

    df_clean['ticker'] = df_clean['ticker'].str.strip().str.upper()

    df_clean['side'] = df_clean['side'].str.strip().str.upper()
    df_clean = df_clean[df_clean['side'].isin(['BUY', 'SELL'])]

    df_clean['quantity'] = pd.to_numeric(df_clean['quantity'], errors='coerce')
    df_clean = df_clean[df_clean['quantity'] > 0]

    df_clean['price_usd'] = pd.to_numeric(df_clean['price_usd'], errors='coerce')
    df_clean = df_clean[df_clean['price_usd'] > 0]
    df_clean = df_clean.dropna(subset=['price_usd'])

    df_clean['commission_usd'] = pd.to_numeric(df_clean['commission_usd'], errors='coerce')
    df_clean['commission_usd'] = pd.to_numeric(df_clean['commission_usd'], errors='coerce').fillna(0.0)
    df_clean = df_clean[df_clean['commission_usd'] >= 0]

    return df_clean

def enrich_trades(trades, assets, investors, market_prices):

    merged = pd.merge(trades, assets, on="ticker", how="left", indicator=True)

    orphan_trades = merged[merged["_merge"] == "left_only"].drop(columns=["_merge"]).copy()
    valid_trades = merged[merged["_merge"] == "both"].drop(columns=["_merge"]).copy()

    enriched = pd.merge(valid_trades, investors, on="investor_id", how="left")

    enriched = pd.merge(enriched, market_prices, on="ticker", how="left")

    inactive_investors = investors[~investors["investor_id"].isin(valid_trades["investor_id"])].copy()

    enriched["gross_amount_usd"] = (enriched["quantity"] * enriched["price_usd"]).round(2)
    enriched["signed_quantity"] = np.where(enriched["side"] == "BUY", enriched["quantity"], -enriched["quantity"])
    enriched["net_cashflow_usd"] = np.where(enriched["side"] == "BUY",
                                            -(enriched["gross_amount_usd"] + enriched["commission_usd"]),
                                            enriched["gross_amount_usd"] -
                                            enriched["commission_usd"]).round(2)
    enriched["trade_month"] = enriched["trade_date"].dt.to_period("M").astype(str)

    return enriched, orphan_trades, inactive_investors


def transform_all(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    df_assets = clean_assets(tables["assets"])
    df_investors = clean_investors(tables["investors"])
    df_market_prices = clean_market_prices(tables["market_prices"])
    df_trades = clean_trades(tables["trades"])

    df_enriched_trades, df_orphan_trades, df_inactive_investors = enrich_trades(
        df_trades, df_assets, df_investors, df_market_prices
    )


    result = {
        "assets": df_assets,
        "investors": df_investors,
        "market_prices": df_market_prices,
        "enriched_trades": df_enriched_trades,
        "orphan_trades": df_orphan_trades,
        "inactive_investors": df_inactive_investors,
    }

    return result