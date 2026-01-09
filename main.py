"""
vnstock API Backend
FastAPI server providing Vietnamese stock data via vnstock library.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import traceback

app = FastAPI(
    title="vnstock API",
    description="Vietnamese stock data API using vnstock library",
    version="1.0.0"
)

# Disable CORS (server-to-server only)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


class PriceData(BaseModel):
    current: float
    open: float
    high: float
    low: float
    change: float
    change_pct: float
    volume: int


class ForeignData(BaseModel):
    volume: Optional[int] = None
    room: Optional[int] = None
    holding_ratio: Optional[float] = None
    max_ratio: Optional[float] = None


class StockResponse(BaseModel):
    success: bool
    symbol: str
    price: Optional[PriceData] = None
    foreign: Optional[ForeignData] = None
    timestamp: str
    error: Optional[str] = None


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "vnstock-api"}


@app.get("/api/stock/{symbol}", response_model=StockResponse)
async def get_stock_data(symbol: str):
    """
    Get comprehensive stock data including price and foreign investor info.
    
    - **symbol**: Stock symbol (e.g., ACB, VNM, FPT)
    """
    symbol = symbol.upper()
    timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S+07:00")
    
    try:
        # Import vnstock here to avoid cold start issues
        from vnstock import Vnstock
        
        # Get stock data from VCI source
        stock = Vnstock().stock(symbol=symbol, source='VCI')
        
        # Get trading stats (includes price + foreign data)
        trading_data = stock.company.trading_stats()
        
        if trading_data.empty:
            return StockResponse(
                success=False,
                symbol=symbol,
                timestamp=timestamp,
                error="No data found"
            )
        
        # Extract data from first row
        row = trading_data.iloc[0]
        
        # Parse price data
        current_price = float(row.get('match_price', 0) or row.get('close', 0) or 0)
        open_price = float(row.get('open', 0) or row.get('ref_price', 0) or 0)
        high_price = float(row.get('high', 0) or 0)
        low_price = float(row.get('low', 0) or 0)
        
        # Calculate change
        price_change = current_price - open_price if open_price > 0 else 0
        price_change_pct = (price_change / open_price * 100) if open_price > 0 else 0
        
        # Get volume
        volume = int(row.get('total_volume', 0) or 0)
        
        price_data = PriceData(
            current=current_price,
            open=open_price,
            high=high_price,
            low=low_price,
            change=round(price_change, 2),
            change_pct=round(price_change_pct, 2),
            volume=volume
        )
        
        # Parse foreign data
        foreign_volume = row.get('foreign_volume', None)
        foreign_room = row.get('foreign_room', None)
        holding_ratio = row.get('current_holding_ratio', None)
        max_ratio = row.get('max_holding_ratio', None)
        
        foreign_data = ForeignData(
            volume=int(foreign_volume) if foreign_volume else None,
            room=int(foreign_room) if foreign_room else None,
            holding_ratio=float(holding_ratio) if holding_ratio else None,
            max_ratio=float(max_ratio) if max_ratio else None
        )
        
        return StockResponse(
            success=True,
            symbol=symbol,
            price=price_data,
            foreign=foreign_data,
            timestamp=timestamp
        )
        
    except Exception as e:
        print(f"Error fetching {symbol}: {traceback.format_exc()}")
        return StockResponse(
            success=False,
            symbol=symbol,
            timestamp=timestamp,
            error=str(e)
        )


@app.get("/api/stocks")
async def get_multiple_stocks(symbols: str):
    """
    Get data for multiple stocks at once.
    
    - **symbols**: Comma-separated stock symbols (e.g., ACB,VNM,FPT)
    """
    symbol_list = [s.strip().upper() for s in symbols.split(",")]
    results = []
    
    for symbol in symbol_list[:10]:  # Limit to 10 stocks
        data = await get_stock_data(symbol)
        results.append(data)
    
    return {"stocks": results}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
