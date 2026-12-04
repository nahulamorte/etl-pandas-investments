"""
Script generador de datos relacionales (Esquema Estrella) para el proyecto
Investments & Portfolio Analytics ETL.

Genera:
- data/raw/assets.csv            (Dimensión de activos financieros)
- data/raw/investors.csv         (Dimensión de inversores, algunos sin operaciones)
- data/raw/market_prices.csv     (Precios actuales de mercado para valuación)
- data/raw/trades_2026_01.csv    (Lote mensual de operaciones - Enero)
- data/raw/trades_2026_02.csv    (Lote mensual de operaciones - Febrero)
- data/raw/trades_2026_03.csv    (Lote mensual de operaciones - Marzo)

Incluye anomalías controladas del mundo real:
- Tickers huérfanos / delisted que no existen en assets.csv
- Registros duplicados (mismo trade_id)
- Inconsistencias de texto (mayúsculas, espacios)
- Formatos de fecha mixtos
- Comisiones nulas, precios nulos y cantidades <= 0
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

RAW_DIR = Path(__file__).resolve().parent / "data" / "raw"

ASSETS = [
    ("AAPL", "Apple Inc.", "Stock", "Technology", 215.0),
    ("MSFT", "Microsoft Corp.", "Stock", "Technology", 430.0),
    ("NVDA", "NVIDIA Corp.", "Stock", "Technology", 135.0),
    ("MELI", "MercadoLibre Inc.", "Stock", "Technology", 1950.0),
    ("SPY", "SPDR S&P 500 ETF", "ETF", "Broad Market", 585.0),
    ("QQQ", "Invesco QQQ Trust", "ETF", "Broad Market", 510.0),
    ("BTC", "Bitcoin", "Crypto", "Digital Assets", 92000.0),
    ("ETH", "Ethereum", "Crypto", "Digital Assets", 3400.0),
    ("YPF", "YPF Sociedad Anonima", "ADR", "Energy", 38.5),
    ("XOM", "Exxon Mobil Corp.", "Stock", "Energy", 118.0),
    ("GGAL", "Grupo Financiero Galicia", "ADR", "Finance", 62.0),
    ("JPM", "JPMorgan Chase & Co.", "Stock", "Finance", 245.0),
]

ORPHAN_TICKERS = ["ENRN", "FAKE"]

PAISES_SUCIOS = [
    "Argentina", " argentina ", "ARGENTINA",
    "España", "españa",
    "México", " méxico ",
    "Chile", "Uruguay"
]

PERFILES_RIESGO = ["Conservador", "Moderado", "Agresivo"]
NOMBRES = [
    "Martín Gómez", "Lucía Fernández", "Carlos Pérez", "Sofía Rodríguez",
    "Diego López", "Valentina Díaz", "Mateo Sánchez", "Camila Romero",
    "Nicolás Torres", "Julieta Álvarez", "Lucas Ruiz", "Agustina Sosa",
    "Tomás Ramírez", "Florencia Castro", "Joaquín Morales", "Paula Ortiz",
    "Facundo Silva", "Micaela Núñez", "Santiago Medina", "Belén Herrera",
    "Ignacio Vargas", "Catalina Ríos", "Emiliano Vega", "Renata Molina",
    "Bruno Acuña"
]


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def generate_assets() -> None:
    rows = []
    for ticker, name, asset_type, sector, _ in ASSETS:
        rows.append({
            "ticker": f" {ticker.lower()} " if ticker in ("YPF", "GGAL") else ticker,
            "asset_name": name,
            "asset_type": asset_type,
            "sector": sector,
        })
    write_csv(RAW_DIR / "assets.csv", rows)


def generate_investors() -> None:
    rows = []
    base_reg = datetime(2024, 1, 1)
    for idx, nombre in enumerate(NOMBRES, start=1):
        reg_date = base_reg + timedelta(days=random.randint(0, 650))
        rows.append({
            "investor_id": f"INV-{idx:03d}",
            "investor_name": nombre,
            "country": random.choice(PAISES_SUCIOS),
            "risk_profile": random.choice(PERFILES_RIESGO),
            "registration_date": reg_date.strftime("%Y-%m-%d"),
        })
    write_csv(RAW_DIR / "investors.csv", rows)


def generate_market_prices() -> None:
    rows = []
    for ticker, _, _, _, base_price in ASSETS:
        # Variación de mercado entre -12% y +18% respecto al precio base
        variation = random.uniform(-0.12, 0.18)
        current_price = round(base_price * (1 + variation), 2)
        rows.append({
            "ticker": ticker,
            "current_price_usd": current_price,
            "price_date": "2026-03-31",
        })
    write_csv(RAW_DIR / "market_prices.csv", rows)


def generate_monthly_trades() -> None:
    # Dejamos a INV-023, INV-024 y INV-025 sin operaciones (inversores inactivos)
    active_investors = [f"INV-{i:03d}" for i in range(1, 23)]
    asset_map = {t: p for t, _, _, _, p in ASSETS}
    valid_tickers = list(asset_map.keys())

    trade_counter = 1001
    months = [
        (2026, 1, 31, 110),
        (2026, 2, 28, 120),
        (2026, 3, 31, 130),
    ]

    for year, month, max_day, n_trades in months:
        rows = []
        for i in range(n_trades):
            trade_id = f"TRD-{trade_counter}"
            trade_counter += 1

            day = random.randint(1, max_day)
            dt = datetime(year, month, day, random.randint(9, 17), random.randint(0, 59), random.randint(0, 59))
            trade_date = dt.strftime("%d/%m/%Y %H:%M") if i % 18 == 0 else dt.strftime("%Y-%m-%d %H:%M:%S")

            investor_id = random.choice(active_investors)

            # Inyectar ~2 tickers huérfanos por mes
            if i in (25, 75):
                ticker = random.choice(ORPHAN_TICKERS)
                base_price = 50.0
            else:
                ticker = random.choice(valid_tickers)
                base_price = asset_map[ticker]

            # Ensuciar algunos tickers y lados
            ticker_raw = f" {ticker.lower()} " if i % 20 == 0 else ticker
            side = random.choices(["BUY", "SELL"], weights=[0.7, 0.3])[0]
            if i % 15 == 0:
                side = f" {side.lower()} "

            # Precio con leve volatilidad mensual
            if i % 55 == 0:
                price_usd = None  # Nulo crítico
            else:
                price_usd = round(base_price * random.uniform(0.92, 1.08), 2)

            # Cantidad (fraccionaria para Crypto, entera para el resto)
            if i % 60 == 0:
                quantity = -2  # Anomalía
            elif ticker in ("BTC", "ETH"):
                quantity = round(random.uniform(0.05, 1.5), 4)
            else:
                quantity = random.randint(1, 25)

            # Comisión (algunas nulas para imputar con 0.0)
            if i % 14 == 0:
                commission_usd = None
            else:
                commission_usd = round(random.choice([0.0, 1.5, 2.99, 4.95, 9.99]), 2)

            rows.append({
                "trade_id": trade_id,
                "trade_date": trade_date,
                "investor_id": investor_id,
                "ticker": ticker_raw,
                "side": side,
                "quantity": quantity,
                "price_usd": price_usd,
                "commission_usd": commission_usd,
            })

        # Inyectar 2 registros duplicados por mes para practicar deduplicación
        rows.append(dict(rows[5]))
        rows.append(dict(rows[12]))

        filename = RAW_DIR / f"trades_{year}_{month:02d}.csv"
        write_csv(filename, rows)
        print(f"Generado: {filename.name} ({len(rows)} filas)")


def main() -> None:
    print("Generando dataset relacional de inversiones...")
    generate_assets()
    generate_investors()
    generate_market_prices()
    generate_monthly_trades()
    print(f"¡Listo! Todos los archivos fueron creados en: {RAW_DIR}")


if __name__ == "__main__":
    main()
