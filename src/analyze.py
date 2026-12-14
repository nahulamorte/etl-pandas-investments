import pandas as pd

def get_global_kpis(enriched_trades, orphan_trades, inactive_investors, investors) -> dict:
    return {
        "total_volume_usd": round(float(enriched_trades['gross_amount_usd'].sum()), 2),
        "total_commission_usd": round(float(enriched_trades['commission_usd'].sum()), 2),
        "valid_trades_count": len(enriched_trades),
        "orphan_trades_count": len(orphan_trades),
        "total_investors": len(investors),
        "inactive_investors_count": len(inactive_investors),
        "active_investors_count": len(investors) - len(inactive_investors)
    }

def get_portfolio_valuation(enriched_trades) -> pd.DataFrame:
    df_valuation = (enriched_trades.groupby(['ticker', 'asset_name', 'asset_type', 'sector']).
                    agg(
        net_units = ('signed_quantity', 'sum'),
        net_cashflow_usd = ('net_cashflow_usd', 'sum'),
        current_price_usd = ('current_price_usd', 'first'),
        total_volume_usd = ('gross_amount_usd', 'sum'),
        trades_count = ('trade_id', 'count')
    )
    .reset_index()
    )

    df_valuation["market_value_usd"] = (df_valuation["net_units"] * df_valuation["current_price_usd"]).round(2)
    df_valuation["pnl_usd"] = (df_valuation["market_value_usd"] + df_valuation["net_cashflow_usd"]).round(2)
    df_valuation["net_units"] = df_valuation["net_units"].round(4)
    df_valuation["net_cashflow_usd"] = df_valuation["net_cashflow_usd"].round(2)
    df_valuation["total_volume_usd"] = df_valuation["total_volume_usd"].round(2)


    df_valuation = df_valuation.sort_values(by="pnl_usd", ascending=False).reset_index(drop=True)

    return df_valuation


def get_volume_pivot_by_sector_risk(enriched_trades: pd.DataFrame) -> pd.DataFrame:
    pivot = (enriched_trades.pivot_table(
        values="gross_amount_usd",
        index = "sector",
        columns = "risk_profile",
        aggfunc = "sum",
        fill_value = 0
    ).round(2)
    .reset_index())

    pivot.columns.name = None

    return pivot

def get_monthly_volume_by_asset_type(enriched_trades: pd.DataFrame) -> pd.DataFrame:
    pivot = (enriched_trades.pivot_table(
        values = "gross_amount_usd",
        index = "trade_month",
        columns ="asset_type",
        aggfunc = "sum",
        fill_value = 0
    ).round(2)
    .reset_index()
             )

    pivot.columns.name = None

    return pivot


def generate_portfolio_report(transformed_tables: dict[str, pd.DataFrame]) -> dict:
    return {
        "global_kpis": get_global_kpis(
            enriched_trades=transformed_tables["enriched_trades"],
            orphan_trades=transformed_tables["orphan_trades"],
            inactive_investors=transformed_tables["inactive_investors"],
            investors=transformed_tables["investors"]
        ),
        "portfolio_valuation": get_portfolio_valuation(transformed_tables["enriched_trades"]),
        "volume_pivot_by_sector_risk": get_volume_pivot_by_sector_risk(transformed_tables["enriched_trades"]),
        "monthly_volume_by_asset_type": get_monthly_volume_by_asset_type(transformed_tables["enriched_trades"])
    }