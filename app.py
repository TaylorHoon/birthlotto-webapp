from flask import Flask, jsonify, render_template, request
from functools import lru_cache
from datetime import datetime
import os
import random
import requests

app = Flask(__name__)
LOTTO_API = "https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={}"
REQUEST_TIMEOUT = 10
MAX_ANALYSIS_ROUNDS = 180

STYLE_LABELS = {
    "balanced": "균형형",
    "birthday": "생일반영형",
    "cool": "최근회차회피형",
    "random": "랜덤강화형",
}


def parse_number_list(text: str):
    if not text:
        return []
    nums = []
    for part in text.split(','):
        part = part.strip()
        if not part:
            continue
        try:
            n = int(part)
        except ValueError:
            continue
        if 1 <= n <= 45 and n not in nums:
            nums.append(n)
    return nums


@lru_cache(maxsize=1)
def detect_latest_round():
    low, high = 1, 2500
    latest = 1
    while low <= high:
        mid = (low + high) // 2
        try:
            data = requests.get(LOTTO_API.format(mid), timeout=REQUEST_TIMEOUT).json()
            if data.get("returnValue") == "success":
                latest = mid
                low = mid + 1
            else:
                high = mid - 1
        except Exception:
            high = mid - 1
    return latest


@lru_cache(maxsize=256)
def fetch_round(round_no: int):
    data = requests.get(LOTTO_API.format(round_no), timeout=REQUEST_TIMEOUT).json()
    if data.get("returnValue") != "success":
        raise ValueError("invalid round")
    nums = sorted([data[f"drwtNo{i}"] for i in range(1, 7)])
    return {
        "round": data["drwNo"],
        "date": data["drwNoDate"],
        "nums": nums,
        "bonus": data["bnusNo"],
    }


@lru_cache(maxsize=4)
def get_recent_draws(limit: int = MAX_ANALYSIS_ROUNDS):
    latest = detect_latest_round()
    draws = []
    for r in range(latest, max(0, latest - limit), -1):
        try:
            draws.append(fetch_round(r))
        except Exception:
            continue
    return draws



def get_frequencies(draws):
    freq = [0] * 46
    for draw in draws:
        for n in draw["nums"]:
            freq[n] += 1
    return freq



def get_recent_hot_numbers(draws, window_size=5, count=8):
    freq = [0] * 46
    for draw in draws[:window_size]:
        for n in draw["nums"]:
            freq[n] += 1
    pairs = sorted([(freq[n], n) for n in range(1, 46)], reverse=True)
    return {n for _, n in pairs[:count]}



def birth_seeds(date_text: str):
    dt = datetime.strptime(date_text, "%Y-%m-%d")
    y, m, d = dt.year, dt.month, dt.day
    digits = [int(ch) for ch in f"{y:04d}{m:02d}{d:02d}"]
    digit_sum = sum(digits)
    raw = [
        y % 100,
        m,
        d,
        (m + d) % 45 or 45,
        (y + m + d) % 45 or 45,
        digit_sum % 45 or 45,
        int(f"{m}{d}") % 45 or 45,
        int(f"{str(y)[-2:]}{m}") % 45 or 45,
    ]
    seeds = []
    for n in raw:
        n = ((n - 1 + 45) % 45) + 1
        if n not in seeds:
            seeds.append(n)
    return seeds



def score_number(n, seeds, freq, hot_numbers, style, avoid_recent):
    score = 10 + random.random() * 4
    if n in seeds:
        score += 12 if style == "birthday" else 7
    score += freq[n] * (0.12 if style == "random" else 0.28)
    if style == "cool" and n in hot_numbers:
        score -= 4.5
    if style == "balanced" and 11 <= n <= 35:
        score += 1.3
    if style == "random":
        score += random.random() * 7
    if avoid_recent and n in hot_numbers:
        score -= 2.2
    return score



def balanced_check(nums):
    odd = sum(1 for n in nums if n % 2)
    low = sum(1 for n in nums if n <= 15)
    mid = sum(1 for n in nums if 16 <= n <= 30)
    high = sum(1 for n in nums if n >= 31)
    return 2 <= odd <= 4 and low >= 1 and mid >= 1 and high >= 1



def build_set(date_text, style, fixed, excluded, avoid_recent, enforce_balance, freq, hot_numbers):
    seeds = birth_seeds(date_text)
    scored = []
    for n in range(1, 46):
        if n in excluded:
            continue
        scored.append((score_number(n, seeds, freq, hot_numbers, style, avoid_recent), n))
    scored.sort(reverse=True)
    picked = list(fixed)
    for _, n in scored:
        if len(picked) >= 6:
            break
        if n not in picked:
            picked.append(n)
    picked = sorted(picked[:6])
    if enforce_balance and not balanced_check(picked):
        remain = [n for _, n in scored if n not in picked]
        tries = 0
        while not balanced_check(picked) and remain and tries < 50:
            picked.pop()
            picked.append(remain.pop(0))
            picked = sorted(list(dict.fromkeys(picked))[:6])
            tries += 1
    return picked, seeds



def build_reason(numbers, seeds, hot_numbers, style):
    seed_count = sum(1 for n in numbers if n in seeds)
    hot_count = sum(1 for n in numbers if n in hot_numbers)
    odd = sum(1 for n in numbers if n % 2)
    return f"{STYLE_LABELS.get(style, '균형형')} 추천, 생일 파생 숫자 {seed_count}개 반영, 최근 인기 번호 {hot_count}개 포함, 홀짝 비율 {odd}:{6-odd}"



def generate_recommendations(payload):
    date_text = payload.get("birthDate", "")
    style = payload.get("style", "balanced")
    fixed = parse_number_list(payload.get("fixedNumbers", ""))
    excluded = [n for n in parse_number_list(payload.get("excludedNumbers", "")) if n not in fixed]
    avoid_recent = bool(payload.get("avoidRecent", True))
    enforce_balance = bool(payload.get("enforceBalance", True))
    if not date_text:
        raise ValueError("birthDate is required")
    if len(fixed) > 6:
        raise ValueError("fixedNumbers can contain up to 6 numbers")

    draws = get_recent_draws()
    freq = get_frequencies(draws)
    hot_numbers = get_recent_hot_numbers(draws)

    results = []
    seen = set()
    attempts = 0
    while len(results) < 5 and attempts < 120:
        numbers, seeds = build_set(date_text, style, fixed, excluded, avoid_recent, enforce_balance, freq, hot_numbers)
        key = tuple(numbers)
        if len(numbers) == 6 and key not in seen:
            seen.add(key)
            results.append({
                "numbers": numbers,
                "style": style,
                "styleLabel": STYLE_LABELS.get(style, "균형형"),
                "reason": build_reason(numbers, seeds, hot_numbers, style),
            })
        attempts += 1

    latest = draws[0] if draws else None
    top_freq = sorted([(freq[n], n) for n in range(1, 46)], reverse=True)[:6]
    return {
        "input": {
            "birthDate": date_text,
            "style": style,
            "styleLabel": STYLE_LABELS.get(style, "균형형"),
        },
        "drawSummary": {
            "latestRound": latest["round"] if latest else None,
            "latestDate": latest["date"] if latest else None,
            "drawCount": len(draws),
            "topNumbers": [{"number": n, "count": count} for count, n in top_freq],
            "latestDraws": draws[:10],
        },
        "results": results,
        "disclaimer": "이 서비스는 과거 회차 데이터와 생년월일 규칙을 조합한 재미용 추천이며, 실제 당첨을 보장하지 않습니다.",
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"ok": True})


@app.route("/api/summary")
def api_summary():
    draws = get_recent_draws()
    latest = draws[0] if draws else None
    freq = get_frequencies(draws)
    top = sorted([(freq[n], n) for n in range(1, 46)], reverse=True)[:6]
    return jsonify({
        "latestRound": latest["round"] if latest else None,
        "latestDate": latest["date"] if latest else None,
        "drawCount": len(draws),
        "topNumbers": [{"number": n, "count": count} for count, n in top],
        "latestDraws": draws[:10],
    })


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    payload = request.get_json(silent=True) or {}
    try:
        data = generate_recommendations(payload)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
