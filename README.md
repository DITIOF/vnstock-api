# vnstock API Backend

A FastAPI backend for Vietnamese stock data using vnstock library.

## Endpoints

- `GET /api/stock/{symbol}` - Get price + foreign data for a stock
- `GET /health` - Health check

## Local Development

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Deploy to Railway

1. Push to GitHub
2. Connect Railway to repo
3. Deploy automatically
