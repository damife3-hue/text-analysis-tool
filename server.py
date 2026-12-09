# Importing flask module in the project is mandatory
# An object of flask class is our WSGI application.
from flask import Flask, abort, request
from flask_cors import CORS
from stockAnalyze import getCompanyStockInfo
from analyze import analyzeText
import json

f = open('test/result.json')
stockDataTest = json.load(f)

# Flask constructor takes the name of
# current module (__name__) as argument.
app = Flask(__name__)
CORS(app)

# The route() function of the Flask is a decorator
# which tells the application which URL should call
# the associated function.
@app.route('/health', methods=["GET"])
def healthCheck():
    return 'Flask server is up and running!'

@app.route('/analyze-stock/<ticker>', methods=["GET"])
def analyzeStock(ticker):
    # return stockDataTest
    if len(ticker) > 5 or not ticker.isidentifier():
        abort(400,'Invalid ticker symbol')
    try:
        analysis = getCompanyStockInfo(ticker)
    except NameError as e:
        abort(404,e)
    except Exception as e:
        print(f'Something went wrong running the stock analysis: {e}')
        abort(500,'Something went wrong running the stock analysis')
    return analysis

@app.route('/analyze-text/', methods=["POST"])
def analyzeTextHandler():
    data = request.get_json()
    if "text" not in data or not data["text"]:
        abort(400,'no text provided to analyze')
    analysis = analyzeText(data["text"])
    return analysis

@app.route('/debug-yf/<ticker>', methods=["GET"])
def debugYf(ticker):
    import yfinance as yf
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="5d")
        info = t.info
        return {
            "history_rows": len(hist),
            "info_keys": list(info.keys())[:10] if info else None,
        }
    except Exception as e:
        return {"error_type": type(e).__name__, "message": str(e)}, 500

@app.route('/debug-yf2/<ticker>', methods=["GET"])
def debugYf2(ticker):
    import yfinance as yf
    t = yf.Ticker(ticker)
    out = {}

    def probe(name, fn):
        try:
            r = fn()
            out[name] = f"ok: {len(r)} items" if hasattr(r, "__len__") else f"ok: {r}"
        except Exception as e:
            out[name] = f"{type(e).__name__}: {str(e)[:150]}"

    probe("info", lambda: t.info)
    probe("fast_info", lambda: dict(t.fast_info))
    probe("history", lambda: t.history(period="1mo"))
    probe("financials", lambda: t.financials)
    probe("balance_sheet", lambda: t.balance_sheet)
    probe("news", lambda: t.news)
    return out

# main driverfunction
if __name__ == '__main__':
    # run() method of Flask class runs the application
    # on the local development server
    app.run(host="0.0.0.0") #host="0.0.0.0" exposes to the subnet