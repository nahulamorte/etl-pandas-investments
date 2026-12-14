import pandas as pd

def get_global_kpis(enriched_trades, orphan_trades, inactive_investors, investors) -> dict:
    return {
        "total_volume_usd": enriched_trades['gross_amount_usd'].sum().round(2),
        "total_commission_usd": enriched_trades['commission_usd'].sum().round(2),
        "valid_trades_count": len(enriched_trades)
        "orphan_trades_count": len(orphan_trades),
        "total_investors": len(investors),
        "inactive_investors_count": len(inactive_investors),
        "active_investors_count": len(investors) - len(inactive_investors)
    }

def get_portfolio_valuation(enriched_trades) -> pd.DataFrame:
    return None

def get_volume_pivot_by_sector_risk(enriched_trades) -> pd.DataFrame:
    return None

def get_monthly_volume_by_asset_type(enriched_trades) -> pd.DataFrame:
    return None


