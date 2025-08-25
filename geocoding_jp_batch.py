#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
geocoding_jp_batch.py
- Read addresses from a text file (one per line)
- Query geocoding.jp API: https://www.geocoding.jp/api/?q=<address>
- Write CSV with address, lon, lat, status, message
"""

import argparse
import csv
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Dict, Tuple, Optional

import requests
import xml.etree.ElementTree as ET

API_URL = "https://www.geocoding.jp/api/"
USER_AGENT = "BatchGeocoder/1.0 (+script for personal use)"
REQUEST_INTERVAL_SEC = 1.2 # 1秒以上の間隔でリクエスト
MAX_RETRIES = 3
TIMEOUT = 15  # seconds

def query_geocoding_jp(address: str) -> Tuple[Optional[float], Optional[float], str, str]:
    """
    Returns: (lon, lat, status, message)
      - lon/lat: None if not found or error
      - status: 'ok' or 'error'
      - message: additional info (e.g., error text)
    """
    params = {"q": address}
    url = f"{API_URL}?{urllib.parse.urlencode(params)}"
    headers = {"User-Agent": USER_AGENT}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=TIMEOUT)
            if resp.status_code != 200:
                msg = f"http {resp.status_code}"
                if attempt == MAX_RETRIES:
                    return None, None, "error", msg
            else:
                # XML を解析
                # 期待する構造例:
                # <result>
                #   <coordinate>
                #     <lat>35.681236</lat>
                #     <lng>139.767125</lng>
                #   </coordinate>
                #   <address>…</address>
                # </result>
                try:
                    root = ET.fromstring(resp.content)
                except ET.ParseError as e:
                    msg = f"xml-parse-error: {e}"
                    if attempt == MAX_RETRIES:
                        return None, None, "error", msg
                else:
                    # エラーメッセージは <error> や <message> に入ることがある想定
                    err_node = root.find(".//error")
                    msg_node = root.find(".//message")

                    lat_node = root.find(".//lat")
                    lng_node = root.find(".//lng")

                    if lat_node is not None and lng_node is not None:
                        try:
                            lat = float(lat_node.text.strip())
                            lon = float(lng_node.text.strip())
                            return lon, lat, "ok", "ok"
                        except (TypeError, ValueError):
                            pass  # fallthrough to error parsing

                    # 見つからない／あいまいなど
                    msg = (err_node.text.strip() if err_node is not None and err_node.text
                           else (msg_node.text.strip() if msg_node is not None and msg_node.text
                                 else "not-found"))
                    return None, None, "error", msg
        except requests.RequestException as e:
            if attempt == MAX_RETRIES:
                return None, None, "error", f"request-error: {e}"

        # リトライの待機（指数バックオフ）
        sleep_sec = REQUEST_INTERVAL_SEC * (1.5 ** (attempt - 1))
        time.sleep(sleep_sec)

    # 到達しないはず
    return None, None, "error", "unknown"

def read_addresses(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            addr = line.strip()
            if addr and not addr.startswith("#"):
                yield addr

def main():
    parser = argparse.ArgumentParser(description="Batch geocode addresses via geocoding.jp")
    parser.add_argument("-i", "--input", default="address_list.txt",
                        help="Input text file (one address per line). Default: address_list.txt")
    parser.add_argument("-o", "--output", default="geocoded.csv",
                        help="Output CSV file. Default: geocoded.csv")
    parser.add_argument("--no-header", action="store_true", help="Do not write CSV header row")
    parser.add_argument("--sleep", type=float, default=REQUEST_INTERVAL_SEC,
                        help=f"Seconds to sleep between requests (>=1.0 recommended). Default: {REQUEST_INTERVAL_SEC}")
    args = parser.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)

    if not in_path.exists():
        print(f"Input file not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    # 簡易キャッシュ（同じ住所を繰り返し問い合わせない）
    cache: Dict[str, Tuple[Optional[float], Optional[float], str, str]] = {}

    with out_path.open("w", encoding="utf-8", newline="") as csvfile:
        writer = csv.writer(csvfile)
        if not args.no_header:
            writer.writerow(["address", "lon", "lat", "status", "message"])

        for idx, address in enumerate(read_addresses(in_path), start=1):
            if address in cache:
                lon, lat, status, message = cache[address]
            else:
                lon, lat, status, message = query_geocoding_jp(address)
                cache[address] = (lon, lat, status, message)
                time.sleep(max(args.sleep, 0))

            writer.writerow([
                address,
                f"{lon:.9f}" if lon is not None else "",
                f"{lat:.9f}" if lat is not None else "",
                status,
                message
            ])
            print(f"[{idx}] {address} -> status={status} lon={lon} lat={lat} msg={message}")

    print(f"Done. Wrote: {out_path}")

if __name__ == "__main__":
    main()
