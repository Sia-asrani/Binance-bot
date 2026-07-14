"""CLI based interaction for users
typer and rich for enhanced features"""

from __future__ import annotations
import asyncio
import logging
import sys
from typing import Optional
import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceAPIError, BinanceClient
from bot.config import Config
from bot.models import OrderRequest, OrderType, Side
from bot.orders import execute_order

app = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet Trading Bot (USDT-M) — async, resilient, premium.",
    add_completion=False,
)
console = Console()


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(console=console, rich_tracebacks=True, show_path=False),
            logging.FileHandler("trading_bot.log", encoding="utf-8"),
        ],
    )


def _request_table(req: OrderRequest) -> Table:
    t = Table(title="Order Request", show_header=False, border_style="cyan", pad_edge=True)
    t.add_column("Field", style="bold")
    t.add_column("Value", style="green")
    t.add_row("Symbol", req.symbol)
    t.add_row("Side", req.side.value)
    t.add_row("Type", req.type.value)
    t.add_row("Quantity", str(req.quantity))
    if req.price:
        t.add_row("Price", str(req.price))
    if req.stop_price:
        t.add_row("Stop Price", str(req.stop_price))
    if req.time_in_force:
        t.add_row("Time In Force", req.time_in_force)
    return t


def _response_table(data: dict) -> Table:
    t = Table(title="Order Response", show_header=False, border_style="green", pad_edge=True)
    t.add_column("Field", style="bold")
    t.add_column("Value", style="yellow")
    for k, v in {
        "Order ID": data.order_id,
        "Status": data.status,
        "Symbol": data.symbol,
        "Side": data.side,
        "Type": data.type,
        "Orig Qty": data.orig_qty,
        "Executed Qty": data.executed_qty,
        "Price": data.price,
        "Avg Price": data.avg_price,
    }.items():
        t.add_row(k, str(v))
    return t


async def _run(
    symbol: str,
    side: Side,
    order_type: OrderType,
    quantity: float,
    price: Optional[float],
    stop_price: Optional[float],
) -> None:
    # Validate config at startup
    try:
        cfg = Config()  # type: ignore[call-arg]
    except Exception as exc:
        console.print(Panel(f"[red bold]Config error:[/] {exc}", title="Startup Failed"))
        raise typer.Exit(1)

    # Build & validate order request
    try:
        req = OrderRequest(
            symbol=symbol.upper(),
            side=side,
            type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        console.print(Panel(f"[red bold]Validation error:[/] {exc}", title="Invalid Input"))
        raise typer.Exit(1)

    console.print(_request_table(req))

    # Execute
    async with BinanceClient(cfg.api_key, cfg.api_secret, cfg.base_url) as client:
        with console.status("[bold cyan]Placing order…[/]", spinner="dots"):
            resp = await execute_order(client, req)

        console.print(_response_table(resp))
        console.print(
            f"[dim]Rate limit weight: {client.rate_weight}/1200[/]"
        )
        console.print(Panel("[green bold]Order placed successfully!", border_style="green"))


@app.command()
def order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g. BTCUSDT)"),
    side: Side = typer.Option(..., "--side", "-d", help="BUY or SELL"),
    order_type: OrderType = typer.Option(..., "--type", "-t", help="MARKET, LIMIT, or STOP_MARKET"),
    quantity: float = typer.Option(..., "--qty", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price (required for LIMIT)"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", "-sp", help="Trigger price (required for STOP_MARKET)"),
) -> None:
    """Place a futures order on Binance Testnet."""
    _setup_logging()
    try:
        asyncio.run(_run(symbol, side, order_type, quantity, price, stop_price))
    except BinanceAPIError as exc:
        console.print(Panel(f"[red bold]Binance API error:[/] {exc}", title="Order Failed"))
        raise typer.Exit(1)
    except ConnectionError as exc:
        console.print(Panel(f"[red bold]Network failure:[/] {exc}", title="Connection Failed"))
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
