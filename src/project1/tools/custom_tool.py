"""
custom_tool.py
Fetch Form 4 (Insider Trading) filings for the last 7 days (excluding today) from SEC EDGAR daily index.
Also converts previous day's JSON files to structured CSV automatically.
Performs analytics on CSVs and generates text reports.
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
from typing import List, Optional
from pydantic import BaseModel
import re
import pandas as pd
import random
import matplotlib.pyplot as plt



# -------------------------------
# Configure logger
# -------------------------------
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Remove old handlers (to avoid duplicates)
if logger.hasHandlers():
    logger.handlers.clear()

# File handler (everything goes here)
file_handler = logging.FileHandler("app.log")
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
file_handler.setFormatter(file_formatter)

# Console handler (only INFO and above)
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
console_handler.setFormatter(console_formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

# -------------------------------
# Headers for SEC requests
# -------------------------------
def _headers():
    ua = os.getenv("SEC_USER_AGENT")
    if not ua:
        ua = "form4-bot your-email@example.com"
    return {"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}

# -------------------------------
# Pydantic models
# -------------------------------
class TransactionData(BaseModel):
    date: str
    transaction_code: str
    amount: float
    price: Optional[float]

class Form4Data(BaseModel):
    cik: str
    company: str
    form: str
    date_filed: str
    path: str
    transactions: List[TransactionData]

# -------------------------------
# Helper functions to parse HTML/XBRL
# -------------------------------
def fetch_with_retry(url: str, headers: dict, retries=5) -> str:
    for attempt in range(retries):
        resp = requests.get(url, headers=headers)
        if resp.status_code == 200:
            return resp.text
        else:
            wait_time = (2 ** attempt) + random.random()
            print(f"Retry {attempt + 1}/{retries}: {resp.status_code} - waiting {wait_time:.2f}s")
            time.sleep(wait_time)
    resp.raise_for_status()

def parse_form4_html(html: str) -> List[TransactionData]:
    soup = BeautifulSoup(html, "html.parser")
    transactions = []
    for row in soup.find_all("tr"):
        cols = [col.get_text(strip=True) for col in row.find_all("td")]
        if len(cols) >= 4:
            date, code = cols[0], cols[1]
            amount_text = re.sub(r"[^\d.]", "", cols[2])
            price_text = re.sub(r"[^\d.]", "", cols[3]) if len(cols) > 3 else None
            if re.match(r"\d{4}-\d{2}-\d{2}", date) and code.isalpha():
                transactions.append(TransactionData(
                    date=date,
                    transaction_code=code,
                    amount=float(amount_text) if amount_text else 0.0,
                    price=float(price_text) if price_text else None
                ))
    return transactions

def parse_form4_xbrl(html: str) -> List[TransactionData]:
    soup = BeautifulSoup(html, "lxml-xml")
    transactions = []
    for t in soup.find_all("nonDerivativeTransaction"):
        date_tag = t.find("transactionDate")
        code_tag = t.find("transactionCoding")
        amount_tag = t.find("transactionShares")
        price_tag = t.find("transactionPricePerShare")
        date = date_tag.find("value").text if date_tag and date_tag.find("value") else ""
        code = code_tag.find("transactionCode").text if code_tag and code_tag.find("transactionCode") else ""
        amount = float(amount_tag.find("value").text) if amount_tag and amount_tag.find("value") else 0.0
        price = float(price_tag.find("value").text) if price_tag and price_tag.find("value") else None
        transactions.append(TransactionData(
            date=date,
            transaction_code=code,
            amount=amount,
            price=price
        ))
    return transactions

def extract_form4_data(entry: dict) -> Form4Data:
    base_url = "https://www.sec.gov/Archives/"
    url = base_url + entry["path"]
    html = fetch_with_retry(url, _headers())
    transactions = parse_form4_html(html)
    if not transactions:
        transactions = parse_form4_xbrl(html)
    return Form4Data(
        cik=entry["cik"],
        company=entry["company"],
        form=entry["form"],
        date_filed=entry["date_filed"],
        path=url,
        transactions=transactions,
    )

# -------------------------------
# Parse .idx daily index
# -------------------------------
def _parse_idx_text(text):
    lines = text.splitlines()
    start = 0
    for i, L in enumerate(lines[:50]):
        if L.strip().lower().startswith("cik") or (len(L.strip()) > 0 and L.strip().split('|')[0].isdigit()):
            start = i + (1 if L.strip().lower().startswith("cik") else 0)
            break
    filings = []
    for line in lines[start:]:
        if not line.strip():
            continue
        parts = line.split('|')
        if len(parts) < 5:
            continue
        cik, company, form, date_filed, path = parts[:5]
        if form.strip().upper() == "4":
            filings.append({
                "cik": cik.strip(),
                "company": company.strip(),
                "form": form.strip(),
                "date_filed": date_filed.strip(),
                "path": path.strip()
            })
    return filings

# -------------------------------
# Fetch last 7 days Form 4 filings
# -------------------------------
BASE_DAILY_INDEX = "https://www.sec.gov/Archives/edgar/daily-index"

def fetch_form4_last_7_days(json_dir="output/json", max_results_per_day=5000):
    os.makedirs(json_dir, exist_ok=True)
    now = datetime.utcnow()
    end_date = now - timedelta(days=1)
    start_date = end_date - timedelta(days=6)
    year = now.year
    year_url = f"{BASE_DAILY_INDEX}/{year}/index.json"
    r = requests.get(year_url, headers=_headers(), timeout=30)
    r.raise_for_status()
    year_json = r.json()
    qtrs = [item.get("name", "") for item in year_json.get("directory", {}).get("item", []) if item.get("name", "").upper().startswith("QTR")]

    summary = {}
    current_date = end_date
    while current_date >= start_date:
        date_str_idx = current_date.strftime("%Y%m%d")
        date_str_file = current_date.strftime("%Y-%m-%d")
        logger.info(f"Processing date: {date_str_file}")
        daily_filings = []

        for q in qtrs:
            q_url = f"{BASE_DAILY_INDEX}/{year}/{q}/index.json"
            rq = requests.get(q_url, headers=_headers(), timeout=30)
            if rq.status_code != 200:
                continue
            qjson = rq.json()
            for entry in qjson.get("directory", {}).get("item", []):
                fname = entry.get("name", "")
                if date_str_idx in fname:
                    file_url = f"{BASE_DAILY_INDEX}/{year}/{q}/{fname}"
                    rf = requests.get(file_url, headers=_headers(), timeout=30)
                    if rf.status_code != 200:
                        continue
                    if fname.lower().endswith(".idx"):
                        parsed = _parse_idx_text(rf.text)
                        daily_filings.extend(parsed)
                    time.sleep(0.12)
                    if len(daily_filings) >= max_results_per_day:
                        break
            if len(daily_filings) >= max_results_per_day:
                break

        if daily_filings:
            output_path = os.path.join(json_dir, f"form4_{date_str_file}.json")
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(daily_filings, f, indent=2)
            logger.info(f"Saved {len(daily_filings)} filings to {output_path}")
        else:
            logger.info(f"No Form 4 filings found for {date_str_file}")

        summary[date_str_file] = len(daily_filings)
        current_date -= timedelta(days=1)

    return summary

# -------------------------------
# Finnhub config & helpers
# -------------------------------
API_KEY_FINNHUB = os.getenv("FINNHUB_API_KEY", "")
FINNHUB_LOOKUP_URL = "https://finnhub.io/api/v1/search"
TRADE_MAP = {"S":"Sell","P":"Buy/Purchase","G":"Gift","F":"Option Exercise","J":"Other","M":"Other"}

def get_ticker(company_name):
    try:
        params = {"q": company_name, "token": API_KEY_FINNHUB}
        response = requests.get(FINNHUB_LOOKUP_URL, params=params, timeout=10)
        response.raise_for_status()
        results = response.json().get("result", [])
        if results:
            return results[0].get("symbol")
        return None
    except Exception:
        return None

def classify_trade(code):
    return TRADE_MAP.get(code, "Unknown")

def calculate_market_value(shares, price):
    try:
        return float(shares) * float(price)
    except:
        return None

# -------------------------------
# CSV Conversion (Task 2)
# -------------------------------
def generate_csv_from_all_json(json_dir="output/json", csv_dir="output/csv"):
    """
    Convert all JSON files in json_dir to enriched CSV files in csv_dir.
    Enrichment includes ticker lookup, trade type, and market value.
    Errors during ticker lookup are silently ignored.
    """
    if not os.path.exists(json_dir):
        logger.error(f"JSON directory not found: {json_dir}")
        return

    os.makedirs(csv_dir, exist_ok=True)

    json_files = [f for f in os.listdir(json_dir) if f.startswith("form4_") and f.endswith(".json")]
    if not json_files:
        logger.warning("No JSON files found in the JSON folder.")
        return

    logger.info(f"Found {len(json_files)} JSON files for conversion.")
    logger.info("===== Starting CSV conversion and enrichment =====")

    total_files = len(json_files)
    total_size = 0
    success_count = 0

    for file_idx, json_file in enumerate(sorted(json_files), start=1):
        json_path = os.path.join(json_dir, json_file)
        try:
            file_size = os.path.getsize(json_path)
            total_size += file_size
            with open(json_path, "r", encoding="utf-8") as f:
                entries = json.load(f)

            total_entries = len(entries)
            results = []

            # File-level logging
            logger.info(f"[{file_idx}/{total_files}] Processing {json_file} ({total_entries} entries, {file_size} bytes)")

            for entry_idx, entry in enumerate(entries, start=1):
                try:
                    form_data = extract_form4_data(entry)
                    for tx in form_data.transactions:
                        # Enrichment
                        ticker = get_ticker(form_data.company)  # silent on failure
                        trade_type = classify_trade(tx.transaction_code)
                        price = tx.price if tx.price else None
                        market_value = calculate_market_value(tx.amount, price) if price else None

                        results.append({
                            "CIK": form_data.cik,
                            "Company": form_data.company,
                            "Form": form_data.form,
                            "Date Filed": form_data.date_filed,
                            "Transaction Date": tx.date,
                            "Transaction Code": tx.transaction_code,
                            "Trade Type": trade_type,
                            "Ticker": ticker,
                            "Shares": tx.amount,
                            "Price at Transaction": price,
                            "Market Value": market_value
                        })
                except Exception:
                    # Silently ignore per-entry errors
                    pass

                # Progress bar
                sys.stdout.write(f"\r[File {file_idx}/{total_files}] Entry {entry_idx}/{total_entries}")
                sys.stdout.flush()
            print()  # newline after file completion

            if results:
                csv_file = os.path.join(csv_dir, json_file.replace(".json", "_enriched.csv"))
                pd.DataFrame(results).to_csv(csv_file, index=False)
                logger.info(f"Converted {json_file} -> {csv_file} | Transactions: {len(results)}")
                success_count += 1
            else:
                logger.warning(f"No valid transactions in {json_file}. Skipping CSV creation.")

        except Exception as e:
            logger.error(f"Failed to process file {json_file}: {str(e)}")

    logger.info("===== CSV Enrichment Completed =====")
    logger.info(f"Files processed: {success_count}/{total_files} | Total size: {total_size} bytes")

# -------------------------------
# Analytics on all CSV files (Task 3)
# -------------------------------

def analyze_all_csv_to_text(csv_dir="output/csv", text_dir="output/text"):
    """
    Analyze all CSV files in csv_dir and save JSON files (.json) with a dictionary containing:
    - Insider trading metrics
    - Activity patterns
    - Company insights
    - Risk & compliance signals
    """
    if not os.path.exists(csv_dir):
        logger.error(f"CSV directory not found: {csv_dir}")
        return

    os.makedirs(text_dir, exist_ok=True)

    csv_files = [f for f in os.listdir(csv_dir) if f.endswith(".csv")]
    if not csv_files:
        logger.warning(f"No CSV files found in {csv_dir}.")
        return

    logger.info(f"Found {len(csv_files)} CSV files for analysis.")

    for idx, csv_file in enumerate(sorted(csv_files), start=1):
        csv_path = os.path.join(csv_dir, csv_file)
        logger.info(f"[{idx}/{len(csv_files)}] Processing {csv_file}")

        try:
            df = pd.read_csv(csv_path)

            # Normalize columns if they exist
            if 'Price at Transaction' in df.columns:
                df.rename(columns={'Price at Transaction': 'Price'}, inplace=True)
            if 'Transaction Date' in df.columns:
                df.rename(columns={'Transaction Date': 'Date'}, inplace=True)
            if 'Company' in df.columns:
                df.rename(columns={'Company': 'Insider'}, inplace=True)

            # Fill missing columns to avoid crashes
            for col in ['Insider', 'Shares', 'Price', 'Trade Type']:
                if col not in df.columns:
                    logger.warning(f"Column '{col}' missing in {csv_file}. Filling with default values.")
                    if col == 'Insider' or col == 'Trade Type':
                        df[col] = 'UNKNOWN'
                    else:
                        df[col] = 0

            df['Price'] = df['Price'].fillna(0)
            df['Shares'] = df['Shares'].fillna(0)

            # Compute metrics
            df['TradeValue'] = df['Shares'] * df['Price']

            total_shares_company = df.groupby('Insider')['Shares'].sum().to_dict()
            total_shares_insider = df.groupby('Insider')['Shares'].sum().to_dict()
            total_value_company = df.groupby('Insider')['TradeValue'].sum().to_dict()
            avg_trade_size_insider = df.groupby('Insider')['Shares'].mean().to_dict()
            trade_freq_insider = df.groupby('Insider').size().to_dict()

            # Activity patterns
            buy_sell_counts = df.groupby(['Insider', 'Trade Type']).size().unstack(fill_value=0)
            buy_sell_counts['Buy/Sell Ratio'] = buy_sell_counts.get('Buy/Purchase', 0) / buy_sell_counts.get('Sell', 0)
            buy_sell_counts['Buy/Sell Ratio'] = buy_sell_counts['Buy/Sell Ratio'].replace([float('inf'), float('nan')], 'N/A')
            buy_sell_ratio = buy_sell_counts['Buy/Sell Ratio'].to_dict()

            df['SignedShares'] = df.apply(lambda x: x['Shares'] if 'Buy' in str(x['Trade Type']) else -x['Shares'], axis=1)
            net_position_change = df.groupby('Insider')['SignedShares'].sum().to_dict()

            # Company insights
            top_active_insiders = df.groupby('Insider')['Shares'].sum().sort_values(ascending=False).to_dict()
            most_active_companies = df.groupby('Insider')['Shares'].sum().sort_values(ascending=False).to_dict()
            net_buy_sell_company = df.groupby('Insider')['SignedShares'].sum().to_dict()

            # Risk & compliance
            threshold = df['Shares'].mean() + 2 * df['Shares'].std()
            unusual_trades = df[df['Shares'] > threshold][['Insider', 'Shares', 'Trade Type']].to_dict(orient='records')

            concentration_risk = df.groupby(['Insider', 'Trade Type']).size().reset_index(name='Count')
            concentration_risk = concentration_risk[concentration_risk['Count'] > 1].to_dict(orient='records')

            # Build dictionary
            analysis_dict = {
                "Total Shares per Company": total_shares_company,
                "Total Shares per Insider": total_shares_insider,
                "Total Trade Value per Company": total_value_company,
                "Average Trade Size per Insider": avg_trade_size_insider,
                "Trade Frequency per Insider": trade_freq_insider,
                "Insider Activity Patterns": {
                    "Buy/Sell Ratio per Insider": buy_sell_ratio,
                    "Net Position Change per Insider": net_position_change
                },
                "Company-level Insights": {
                    "Top Active Insiders": top_active_insiders,
                    "Most Active Companies": most_active_companies,
                    "Net Buy/Sell per Company": net_buy_sell_company
                },
                "Risk & Compliance Signals": {
                    "Unusual Trades": unusual_trades,
                    "Concentration Risk": concentration_risk,
                    "Notes": [
                        "Unusual Trades: may indicate outsized transactions or potential insider activity spikes.",
                        "Concentration Risk: multiple trades of same type may indicate coordinated trading or compliance review needed."
                    ]
                }
            }

            # Save as JSON file instead of .py
            output_path = os.path.join(text_dir, csv_file.replace(".csv", "_analysis.json"))
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(analysis_dict, f, indent=4)

            logger.info(f"Analysis saved to {output_path}")

        except Exception as e:
            logger.error(f"Failed to process {csv_file}: {str(e)}")



# ------------------------
# 2. Merge all JSON files
# ------------------------
import os
import json

def merge_analysis_py_files(text_dir="output/text", merged_file="output/text/merged_analysis.json"):
    """
    Merge all analysis JSON files in `text_dir` into one consolidated JSON file.
    Handles nested dictionaries recursively.
    """
    def recursive_merge(d1, d2):
        """Merge two dicts recursively."""
        result = d1.copy()
        for k, v in d2.items():
            if k in result:
                if isinstance(result[k], dict) and isinstance(v, dict):
                    result[k] = recursive_merge(result[k], v)
                elif isinstance(result[k], (int, float)) and isinstance(v, (int, float)):
                    result[k] += v
                else:
                    # fallback: overwrite
                    result[k] = v
            else:
                result[k] = v
        return result

    if not os.path.exists(text_dir):
        print(f"[WARN] Text directory '{text_dir}' does not exist.")
        return

    json_files = [f for f in os.listdir(text_dir) if f.endswith(".json") and not f.startswith("merged")]
    if not json_files:
        print("[WARN] No JSON files to merge.")
        return

    merged = {}
    for file in sorted(json_files):
        file_path = os.path.join(text_dir, file)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = recursive_merge(merged, data)

    os.makedirs(os.path.dirname(merged_file), exist_ok=True)
    with open(merged_file, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=4)

    print(f"Merged analysis saved at: {merged_file}")


# ------------------------
# 3. Load JSON analysis file
# ------------------------
def load_analysis_file(file_path):
    """
    Load a JSON analysis file and return the dictionary.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ------------------------
# 4. Generate graphs & summary
# ------------------------
def clean_and_generate_graphs(text_dir="output/text", graph_dir="output/graph", data_file="output/graph/data.txt"):
    """
    Generate graphs and data summary from JSON analysis files.
    Also create a simple list of top 5 company names for RAG (no headers).
    """
    os.makedirs(graph_dir, exist_ok=True)

    # Get all JSON files (skip merged)
    json_files = [f for f in os.listdir(text_dir) if f.endswith(".json") and not f.startswith("merged")]
    if not json_files:
        print("No analysis JSON files found.")
        return

    json_files.sort()
    weekly_file = json_files[-1]  # Latest = weekly
    daily_file = json_files[-2] if len(json_files) > 1 else weekly_file  # Previous = daily

    # Load JSON data
    weekly_data = load_analysis_file(os.path.join(text_dir, weekly_file))
    daily_data = load_analysis_file(os.path.join(text_dir, daily_file))

    # Create DataFrames
    week_df = pd.DataFrame.from_dict(weekly_data.get("Total Trade Value per Company", {}), orient="index", columns=["TradeValue"])
    day_df = pd.DataFrame.from_dict(daily_data.get("Total Trade Value per Company", {}), orient="index", columns=["TradeValue"])

    # Save detailed summary in graph directory (optional)
    with open(data_file, "w", encoding="utf-8") as f:
        f.write(week_df.sort_values("TradeValue", ascending=False).head(10).to_string())
        f.write("\n\n")
        f.write(day_df.sort_values("TradeValue", ascending=False).head(10).to_string())

    # ✅ Save only top 5 company names (weekly) for RAG
    rag_file = "output/data.txt"
    os.makedirs(os.path.dirname(rag_file), exist_ok=True)
    top_companies = week_df.sort_values("TradeValue", ascending=False).head(5).index.tolist()
    with open(rag_file, "w", encoding="utf-8") as f:
        f.write("\n".join(top_companies))

    # Generate weekly graph
    plt.figure(figsize=(10, 6))
    week_df.sort_values("TradeValue", ascending=False).head(10).plot(kind="bar", legend=False)
    plt.title("Top 10 Companies by Weekly Trade Value")
    plt.tight_layout()
    plt.savefig(os.path.join(graph_dir, "weekly_tradevalue.png"))
    plt.close()

    # Generate daily graph
    plt.figure(figsize=(10, 6))
    day_df.sort_values("TradeValue", ascending=False).head(10).plot(kind="bar", legend=False)
    plt.title("Top 10 Companies by Daily Trade Value")
    plt.tight_layout()
    plt.savefig(os.path.join(graph_dir, "daily_tradevalue.png"))
    plt.close()

    print(f"✅ Graphs saved in: {graph_dir}")
    print(f"✅ Detailed summary: {data_file}")
    print(f"✅ RAG company list (top 5): {rag_file}")
