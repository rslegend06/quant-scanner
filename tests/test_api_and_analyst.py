import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

import ai_analyst
import api
import scanner_core

VIEW = {'verdict': 'WAIT', 'bullish_thesis': 'Good.', 'key_risks': ['One.', 'Two.'], 'catalyst_summary': 'None.'}


@pytest.fixture
def client(fake_data):
    return TestClient(api.app)


@pytest.fixture
def claude(monkeypatch):
    """A local stand-in for the Claude API, so the real SDK builds and parses the request."""
    state = {'requests': [], 'status': 200, 'stop_reason': 'end_turn', 'text': json.dumps(VIEW)}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['content-length'])))
            state['requests'].append((self.headers, body))
            payload = {
                'id': 'msg_1', 'type': 'message', 'role': 'assistant', 'model': body['model'],
                'content': [{'type': 'text', 'text': state['text']}] if state['text'] else [],
                'stop_reason': state['stop_reason'], 'stop_sequence': None,
                'usage': {'input_tokens': 1, 'output_tokens': 1},
            } if state['status'] == 200 else {'type': 'error', 'error': {'type': 'x', 'message': 'no'}}
            data = json.dumps(payload).encode()
            self.send_response(state['status'])
            self.send_header('content-type', 'application/json')
            self.send_header('content-length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'test')
    monkeypatch.setenv('ANTHROPIC_BASE_URL', f'http://127.0.0.1:{server.server_port}')
    monkeypatch.setenv('NO_PROXY', '127.0.0.1')
    yield state
    server.shutdown()


def test_scan_logs_signals_and_history_returns_them(client):
    scan = client.get('/api/scan?tickers=abc').json()
    assert len(scan) == 49 and 'df_daily' not in scan[0]
    assert [r['strength'] for r in scan] == sorted((r['strength'] for r in scan), reverse=True)
    history = client.get('/api/signal-history?ticker=ABC').json()
    assert [h['ticker'] for h in history] == ['ABC']


def test_chart_leaves_gaps_null(client, fake_data, monkeypatch):
    from conftest import make_bars

    def short(symbol, period='2y'):
        df = make_bars(100)
        df.attrs['source'] = 'Short'
        return df
    monkeypatch.setattr(fake_data, 'get_history', short)
    chart = client.get('/api/ticker/AAPL/chart').json()
    assert set(chart['sma200']) == {None}
    assert chart['bb_upper'][-1] > chart['sma20'][-1] > chart['bb_lower'][-1]


def test_bad_input(client):
    assert client.get('/api/ticker/NOPE').status_code == 404
    assert client.get('/api/ticker/NOPE/chart').status_code == 404
    assert client.get('/api/analyst/bad ticker!').status_code == 400
    assert client.get('/api/scan?exit_mode=bogus').status_code == 422
    assert client.get('/api/signal-history').json() == []


def test_prediction(client):
    assert len(client.get('/api/prediction/AAPL?days=10').json()['predictions']) == 10


def test_analyst_without_key_uses_rules(client):
    report = client.get('/api/analyst/AAPL').json()
    assert report['source'] == 'rules' and 'ANTHROPIC_API_KEY' in report['note']
    assert report['verdict'] in ('BUY', 'SELL', 'WAIT') and report['key_risks']


def test_analyst_with_key(client, claude):
    report = client.get('/api/analyst/AAPL').json()
    assert report['source'] == 'ai' and report['verdict'] == 'WAIT' and report['model'] == 'claude-opus-5-6'
    headers, body = claude['requests'][0]
    assert body['output_config']['effort'] == 'medium'
    assert body['output_config']['format']['type'] == 'json_schema'
    assert body['fallbacks'] == 'default' and 'server-side-fallback-2026-07-01' in headers['anthropic-beta']
    assert json.loads(body['messages'][0]['content'])['technicals']['ticker'] == 'AAPL'

    client.get('/api/analyst/AAPL')
    assert len(claude['requests']) == 1  # cached


@pytest.mark.parametrize('change', [
    {'status': 401}, {'status': 404}, {'status': 400}, {'stop_reason': 'refusal', 'text': ''},
    {'stop_reason': 'max_tokens', 'text': '{"verdict": "BU'}, {'stop_reason': 'schema_enforcement_failed', 'text': '{}'},
])
def test_analyst_failures_fall_back_to_rules(client, claude, change):
    claude.update(change)
    report = client.get('/api/analyst/AAPL').json()
    assert report['source'] == 'rules' and report['note']


def test_model_and_daily_limit_settings(client, claude, monkeypatch):
    monkeypatch.setenv('ANALYST_MODEL', 'claude-sonnet-5-6')
    monkeypatch.setenv('ANALYST_DAILY_LIMIT', '1')
    assert client.get('/api/analyst/AAPL').json()['model'] == 'claude-sonnet-5-6'
    assert 'Daily limit' in client.get('/api/analyst/MSFT').json()['note']
    assert len(claude['requests']) == 1
