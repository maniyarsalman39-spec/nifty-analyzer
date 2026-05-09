"""
NIFTY Options Analyzer — 24x7 WhatsApp Alert Bot
Uses: nsepython + Claude API + Twilio WhatsApp
"""

import os
import json
import requests
from datetime import datetime
import pytz

# ── CONFIG ─────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM = os.environ.get("TWILIO_FROM", "whatsapp:+14155238886")  # Twilio sandbox number
TWILIO_TO = os.environ.get("TWILIO_TO", "whatsapp:+91XXXXXXXXXX")     # Tera number

IST = pytz.timezone("Asia/Kolkata")


# ── MARKET HOURS CHECK ─────────────────────────────────
def is_market_open():
    now = datetime.now(IST)
    weekday = now.weekday()  # 0=Mon, 6=Sun
    if weekday >= 5:  # Weekend
        return False, "weekend"
    hour, minute = now.hour, now.minute
    total_min = hour * 60 + minute
    market_open = 9 * 60 + 15   # 9:15 AM
    market_close = 15 * 60 + 30  # 3:30 PM
    if total_min < market_open:
        return False, "pre_market"
    if total_min > market_close:
        return False, "post_market"
    return True, "open"


# ── NSE DATA FETCH ─────────────────────────────────────
def fetch_nifty_option_chain():
    """Fetch NIFTY option chain from NSE"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.nseindia.com/option-chain",
    }
    session = requests.Session()
    # First hit homepage to get cookies
    session.get("https://www.nseindia.com", headers=headers, timeout=10)
    session.get("https://www.nseindia.com/option-chain", headers=headers, timeout=10)

    url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"
    resp = session.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def parse_option_chain(data):
    """Extract key metrics from raw NSE data"""
    records = data.get("records", {})
    filtered = data.get("filtered", {})

    spot_price = records.get("underlyingValue", 0)
    expiry_dates = records.get("expiryDates", [])
    nearest_expiry = expiry_dates[0] if expiry_dates else "N/A"

    chain_data = records.get("data", [])

    call_oi_map = {}
    put_oi_map = {}
    total_call_oi = 0
    total_put_oi = 0

    rows = []
    for item in chain_data:
        strike = item.get("strikePrice", 0)
        ce = item.get("CE", {})
        pe = item.get("PE", {})

        if ce:
            c_oi = ce.get("openInterest", 0)
            c_chg = ce.get("changeinOpenInterest", 0)
            c_ltp = ce.get("lastPrice", 0)
            call_oi_map[strike] = c_oi
            total_call_oi += c_oi
        else:
            c_oi = c_chg = c_ltp = 0

        if pe:
            p_oi = pe.get("openInterest", 0)
            p_chg = pe.get("changeinOpenInterest", 0)
            p_ltp = pe.get("lastPrice", 0)
            put_oi_map[strike] = p_oi
            total_put_oi += p_oi
        else:
            p_oi = p_chg = p_ltp = 0

        rows.append({
            "strike": strike,
            "call_oi": c_oi, "call_chg_oi": c_chg, "call_ltp": c_ltp,
            "put_oi": p_oi, "put_chg_oi": p_chg, "put_ltp": p_ltp,
        })

    # Key levels
    max_call_oi_strike = max(call_oi_map, key=call_oi_map.get) if call_oi_map else 0
    max_put_oi_strike = max(put_oi_map, key=put_oi_map.get) if put_oi_map else 0
    pcr = round(total_put_oi / total_call_oi, 2) if total_call_oi > 0 else 0

    # Max Pain — strike where total OI loss is minimum
    max_pain = calculate_max_pain(rows)

    # Top 5 strikes around spot for summary
    spot_range = [r for r in rows if abs(r["strike"] - spot_price) <= 500]
    spot_range.sort(key=lambda x: x["strike"])

    chain_text = "Strike | C-OI | C-ChgOI | C-LTP | P-LTP | P-ChgOI | P-OI\n"
    chain_text += "-" * 65 + "\n"
    for r in spot_range:
        chain_text += (
            f"{r['strike']:6} | {r['call_oi']:7} | {r['call_chg_oi']:+7} | "
            f"{r['call_ltp']:6.1f} | {r['put_ltp']:6.1f} | {r['put_chg_oi']:+7} | {r['put_oi']:7}\n"
        )

    return {
        "spot": spot_price,
        "expiry": nearest_expiry,
        "pcr": pcr,
        "max_call_oi_strike": max_call_oi_strike,
        "max_put_oi_strike": max_put_oi_strike,
        "max_pain": max_pain,
        "total_call_oi": total_call_oi,
        "total_put_oi": total_put_oi,
        "chain_text": chain_text,
    }


def calculate_max_pain(rows):
    """Calculate max pain strike"""
    strikes = [r["strike"] for r in rows]
    min_loss = float("inf")
    max_pain_strike = 0
    for target in strikes:
        total_loss = 0
        for r in rows:
            # Call writers lose if target > strike
            if target > r["strike"]:
                total_loss += (target - r["strike"]) * r["call_oi"]
            # Put writers lose if target < strike
            if target < r["strike"]:
                total_loss += (r["strike"] - target) * r["put_oi"]
        if total_loss < min_loss:
            min_loss = total_loss
            max_pain_strike = target
    return max_pain_strike


# ── AI ANALYSIS ────────────────────────────────────────
def get_ai_analysis(parsed):
    system_prompt = """You are an expert NIFTY Options Trading Analyst.
Analyze option chain data and give a concise trading setup.
Keep response under 400 words. Use emojis for WhatsApp readability.
Format strictly as shown — no extra text."""

    user_msg = f"""Analyze this NIFTY option chain data:

SPOT: {parsed['spot']}
EXPIRY: {parsed['expiry']}
PCR: {parsed['pcr']}
Max Call OI Strike (Resistance): {parsed['max_call_oi_strike']}
Max Put OI Strike (Support): {parsed['max_put_oi_strike']}
Max Pain: {parsed['max_pain']}
Total Call OI: {parsed['total_call_oi']}
Total Put OI: {parsed['total_put_oi']}

OPTION CHAIN (±500 from spot):
{parsed['chain_text']}

Give analysis in this format:
📊 NIFTY OPTIONS ANALYSIS
🕐 [current IST time]
📈 Spot: [value]

🔍 KEY LEVELS
Resistance: [strike]
Support: [strike]
Max Pain: [strike]
PCR: [value] → [sentiment]

🧠 MARKET BIAS
[2 lines — bullish/bearish/sideways and why]

🔥 SMART MONEY
[2 lines — what smart money is doing]

🎯 TRADE SETUP
[If trade: Trade type | Strike | Entry | SL | T1 | T2 | Confidence%]
[If no trade: ❌ NO TRADE — reason]

⚠️ Risk 2-5% max | R:R min 1:2"""

    headers = {
        "Content-Type": "application/json",
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
    }
    body = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 1000,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_msg}],
    }
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers=headers,
        json=body,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    return "".join(b.get("text", "") for b in data.get("content", []))


# ── WHATSAPP SEND ──────────────────────────────────────
def send_whatsapp(message):
    url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}/Messages.json"
    payload = {
        "From": TWILIO_FROM,
        "To": TWILIO_TO,
        "Body": message,
    }
    resp = requests.post(
        url,
        data=payload,
        auth=(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN),
        timeout=15,
    )
    resp.raise_for_status()
    print(f"✅ WhatsApp sent! SID: {resp.json().get('sid')}")


# ── MAIN ───────────────────────────────────────────────
def main():
    now_ist = datetime.now(IST).strftime("%d %b %Y %I:%M %p IST")
    is_open, status = is_market_open()

    print(f"[{now_ist}] Market status: {status}")

    # Market open alert (runs at 9:15 AM via scheduler)
    if status == "pre_market":
        msg = (
            "🔔 *NIFTY Market Opening Soon!*\n"
            f"🕐 {now_ist}\n\n"
            "📊 Fetching option chain analysis...\n"
            "Analysis will follow in next run (9:15 AM)."
        )
        send_whatsapp(msg)
        return

    if not is_open:
        print(f"Market closed ({status}). No analysis sent.")
        return

    # Fetch and analyze
    print("Fetching NSE option chain...")
    raw_data = fetch_nifty_option_chain()
    parsed = parse_option_chain(raw_data)

    print(f"Spot: {parsed['spot']} | PCR: {parsed['pcr']} | Max Pain: {parsed['max_pain']}")

    print("Getting AI analysis...")
    analysis = get_ai_analysis(parsed)

    print("Sending WhatsApp...")
    send_whatsapp(analysis)
    print("Done!")


if __name__ == "__main__":
    main()
