import requests
for t in ['TSLA', 'NVDA', 'MSFT', 'V']:
    r = requests.get(f'http://localhost:8000/api/prediction/{t}?days=21')
    if r.status_code == 200:
        d = r.json()
        print(f'{t}: ${d["current_price"]} -> ${d["predictions"][-1]["price"]} ({d["expected_return_pct"]:+.1f}%) | Trend: {d["trend"]} | Vol: {d["volatility_annualized"]:.1f}%')
    else:
        print(f'{t}: Error {r.status_code}')