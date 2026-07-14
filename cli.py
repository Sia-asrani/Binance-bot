"""CLI based interaction for users
typer and rich for enhanced features"""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, FloatPrompt
from rich.table import Table

from bot.client import BinanceAPIError, BinanceClient
from bot.config import Config
from bot.logging_config import setup_logging
from bot.models import OrderRequest, OrderResponse, OrderType, Side
from bot.orders import execute_order

app = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet Trading Bot (USDT-M)",
    add_completion=False,
    invoke_without_command=True,
)
console = Console()

# added interactive prompts - fallback
_SIDE_CHOICES = [s.value for s in Side]
_TYPE_CHOICES = [t.value for t in OrderType]


def _prompt_inputs(
    symbol: Optional[str],
    side: Optional[Side],
    order_type: Optional[OrderType],
    quantity: Optional[float],
    price: Optional[float],
    stop_price: Optional[float],
) -> tuple[str, Side, OrderType, float, Optional[float], Optional[float]]:
    """Interactively fill in any missing fields with Rich prompts."""
    console.print(
        Panel(
            "[bold cyan]Binance Futures Testnet Trading Bot[/]\n"
            "[dim]Fill in the order details below. Press Enter after each value.[/]",
            border_style="cyan",
        )
    )

    if symbol is None:
        symbol = Prompt.ask("[bold]Symbol[/]", default="BTCUSDT", console=console)

    if side is None:
        raw = Prompt.ask("[bold]Side[/]", choices=_SIDE_CHOICES, console=console)
        side = Side(raw)

    if order_type is None:
        raw = Prompt.ask("[bold]Order type[/]", choices=_TYPE_CHOICES, console=console)
        order_type = OrderType(raw)

    if quantity is None:
        quantity = FloatPrompt.ask("[bold]Quantity[/]", console=console)

    # Conditional prompts based on order type
    if order_type == OrderType.LIMIT and price is None:
        price = FloatPrompt.ask("[bold]Limit price[/]", console=console)

    if order_type == OrderType.STOP_MARKET and stop_price is None:
        stop_price = FloatPrompt.ask("[bold]Stop trigger price[/]", console=console)

    return symbol, side, order_type, quantity, price, stop_price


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


def _response_table(data: OrderResponse) -> Table:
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
    try:
        cfg = Config()  # type: ignore[call-arg]
    except Exception as exc:
        console.print(Panel(f"[red bold]Config error:[/] {exc}", title="Startup Failed"))
        raise typer.Exit(1)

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

    async with BinanceClient(cfg.api_key, cfg.api_secret, cfg.base_url) as client:
        with console.status("[bold cyan]Placing order...[/]", spinner="dots"):
            resp = await execute_order(client, req)

        console.print(_response_table(resp))
        console.print(f"[dim]Rate limit weight: {client.rate_weight}/1200[/]")
        console.print(Panel("[green bold]Order placed successfully!", border_style="green"))



@app.command()
def order(
    symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="Trading pair (e.g. BTCUSDT)"),
    side: Optional[Side] = typer.Option(None, "--side", "-d", help="BUY or SELL"),
    order_type: Optional[OrderType] = typer.Option(None, "--type", "-t", help="MARKET, LIMIT, or STOP_MARKET"),
    quantity: Optional[float] = typer.Option(None, "--qty", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price (required for LIMIT)"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", "-sp", help="Trigger price (required for STOP_MARKET)"),
) -> None:
    """Place a futures order on Binance Testnet."""
    setup_logging(console)

    # Interactive mode if any required field is missing
    needs_prompt = any(v is None for v in (symbol, side, order_type, quantity))
    if needs_prompt:
        symbol, side, order_type, quantity, price, stop_price = _prompt_inputs(
            symbol, side, order_type, quantity, price, stop_price
        )

    try:
        asyncio.run(_run(symbol, side, order_type, quantity, price, stop_price))  # type: ignore[arg-type]
    except BinanceAPIError as exc:
        console.print(Panel(f"[red bold]Binance API error:[/] {exc}", title="Order Failed"))
        raise typer.Exit(1)
    except ConnectionError as exc:
        console.print(Panel(f"[red bold]Network failure:[/] {exc}", title="Connection Failed"))
        raise typer.Exit(1)


if __name__ == "__main__":
    app()

