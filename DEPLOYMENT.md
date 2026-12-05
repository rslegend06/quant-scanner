# Quant Stock Scanner — Deployment Guide

## Architecture

```
┌─────────────────────┐     HTTPS      ┌─────────────────────┐
│   Hostinger         │ ─────────────► │   Railway/Render    │
│   (Static Frontend) │                │   (FastAPI Backend) │
│   index.html        │ ◄───────────── │   api.py            │
└─────────────────────┘   JSON API     └─────────────────────┘
```

- **Frontend**: Single `index.html` (HTML/CSS/JS) — deploy to Hostinger static hosting
- **Backend**: FastAPI (`api.py`) — deploy to Railway, Render, or Fly.io (free tiers available)
- **Data**: Yahoo Finance (yfinance) — no API keys needed

---

## 1. Deploy Backend (Railway — Recommended)

### Option A: Railway (Easiest, Free Tier)

1. Push this folder to GitHub:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/quant-scanner.git
   git push -u origin main
   ```

2. Go to [railway.app](https://railway.app) → "New Project" → "Deploy from GitHub repo"

3. Select your repo → Railway auto-detects `Dockerfile` and `railway.toml`

4. Wait for deploy (2-3 min) → Copy your URL: `https://your-app.railway.app`

### Option B: Render (Free Tier)

1. Push to GitHub (same as above)

2. Go to [render.com](https://render.com) → "New" → "Web Service" → Connect GitHub

3. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn api:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/health`

4. Deploy → Copy URL: `https://your-app.onrender.com`

### Option C: Fly.io (Free Tier)

```bash
flyctl launch --dockerfile Dockerfile
flyctl deploy
```

### Option D: VPS (DigitalOcean, Linode, etc.)

```bash
# On server
docker build -t quant-scanner .
docker run -d -p 8000:8000 --restart unless-stopped quant-scanner
# Add nginx reverse proxy + SSL
```

---

## 2. Configure Frontend

Edit `index.html` and replace the API_BASE URL:

```javascript
// Line ~18 in index.html
const API_BASE = 'https://YOUR_BACKEND_URL.railway.app';  // ← REPLACE THIS
```

**Important**: Use the exact backend URL (no trailing slash).

---

## 3. Deploy Frontend to Hostinger

### Method 1: Hostinger File Manager (Easiest)

1. Log into Hostinger hPanel → **File Manager**
2. Navigate to `public_html` (or your domain folder)
3. Upload `index.html` (drag & drop or "Upload" button)
4. Rename to `index.html` if needed
5. Done! Visit `https://yourdomain.com`

### Method 2: FTP (FileZilla)

1. Hostinger → **FTP Accounts** → Create/get credentials
2. FileZilla → Connect with:
   - Host: `ftp.yourdomain.com` (or IP)
   - Username: `yourusername@yourdomain.com`
   - Password: FTP password
   - Port: 21
3. Upload `index.html` to `public_html/`

### Method 3: GitHub Pages (Free Alternative)

If you don't need Hostinger specifically:
1. Push `index.html` to a GitHub repo
2. Settings → Pages → Deploy from branch → `main` / `root`
3. URL: `https://username.github.io/repo-name`

---

## 4. Verify Deployment

1. Visit your frontend URL
2. Check market banner shows correct ET time
3. Click **"Run Fresh Scan"** — should load 15 stocks in ~10-15 seconds
4. Switch tabs: Overview → Charts → Signal History
5. Select a stock in Charts tab → verify candlestick + RSI/MACD render

---

## 5. Custom Domain (Optional)

**Hostinger**: Add domain in hPanel → DNS zone → point A record to Hostinger IP

**Backend**: Railway/Render auto-provides HTTPS subdomain. For custom domain:
- Railway: Settings → Domains → Add custom domain
- Render: Settings → Custom Domains

---

## 6. Local Development

```bash
# Terminal 1: Backend
pip install -r requirements.txt
uvicorn api:app --reload --port 8000

# Terminal 2: Frontend (any static server)
npx serve .  # or: python -m http.server 3000

# Edit index.html → change API_BASE to 'http://localhost:8000'
```

---

## 7. API Endpoints Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/market-status` | GET | Current ET time + session |
| `/api/scan?tickers=AAPL,MSFT` | GET | Scan default + custom tickers |
| `/api/ticker/{TICKER}` | GET | Full analysis for one ticker |
| `/api/ticker/{TICKER}/chart` | GET | 120 days OHLC + indicators |
| `/api/signal-history?ticker=AAPL&limit=50` | GET | Historical signals from CSV |
| `/api/default-tickers` | GET | List of 15 default tickers |

---

## 8. Troubleshooting

| Issue | Fix |
|-------|-----|
| CORS errors | Backend has `allow_origins=["*"]` — should work |
| Scan times out | Reduce tickers or increase Railway/Render timeout |
| `signals_log.csv` not found | First scan creates it automatically |
| Chart not loading | Check browser console → network tab for API errors |
| "Market: CLOSED" always | Backend uses server time — deploy to US region (Railway: `us-west1`) |

---

## 9. Cost Estimate

| Service | Free Tier | Paid Tier |
|---------|-----------|-----------|
| Railway | 500 hrs/mo | $5/mo |
| Render | 750 hrs/mo | $7/mo |
| Fly.io | 3 shared VMs | $2/mo |
| Hostinger | — | $2.99/mo (shared) |
| **Total** | **$0** | **~$5-10/mo** |

---

## 10. Files Summary

```
quant-scanner/
├── api.py              # FastAPI backend
├── analyze_market.py   # Analysis engine (shared)
├── index.html          # Static frontend (deploy to Hostinger)
├── requirements.txt    # Python deps
├── Dockerfile          # Container for Railway/Fly/Render
├── railway.toml        # Railway config
├── render.yaml         # Render config
├── .gitignore
├── signals_log.csv     # Created at runtime
├── test_api.py         # Local test script
└── DEPLOYMENT.md       # This file
```

---

## Quick Start Commands

```bash
# 1. Test locally
pip install -r requirements.txt
uvicorn api:app --reload

# 2. Deploy backend to Railway
railway login
railway init
railway up

# 3. Update index.html with Railway URL, upload to Hostinger
```

---

**Need help?** Check Railway/Render logs for Python errors. Most common: missing `pytz` or `yfinance` version issues — pin versions in `requirements.txt`.