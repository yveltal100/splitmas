"""Splitmas: deterministic group-expense splitting with live FX lookup."""
from __future__ import annotations
import json, re, time, urllib.parse, urllib.request
from decimal import Decimal, ROUND_HALF_UP

_CURRENCIES = {"IDR","USD","EUR","GBP","SGD","MYR","JPY","AUD","THB","PHP","VND","KRW","CNY","HKD","INR"}
_SYMBOLS = {"$":"USD","€":"EUR","£":"GBP","¥":"JPY","Rp":"IDR"}
_cache: dict[tuple[str,str], tuple[float, Decimal]] = {}

def _amount(raw: str) -> Decimal:
    s = raw.strip().lower().replace(" ", "")
    mult = Decimal(1)
    if s.endswith(("k","rb","ribu")):
        mult = Decimal(1000); s = re.sub(r"(k|rb|ribu)$","",s)
    elif s.endswith(("jt","juta","m")):
        mult = Decimal(1000000); s = re.sub(r"(jt|juta|m)$","",s)
    # 300.000 / 300,000 thousands; 12.50 decimal
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        s = s.replace(".","").replace(",","")
    elif "," in s and "." not in s:
        s = s.replace(",",".")
    return Decimal(s) * mult

def parse_expenses(text: str):
    text = re.sub(r"@agent1[a-z0-9]+", " ", text)
    text = text.replace("`", " ")
    entries = []
    # Split on commas/semicolons/newlines but keep thousands separators intact-ish
    parts = re.split(r"[;\n]+|,\s+(?=[A-Za-z])", text)
    for part in parts:
        part = part.strip()
        # Zero payers stated in words: "Citra tidak bayar", "Citra didn't pay"
        z = re.search(r"([A-Za-z][A-Za-z .'-]{0,24}?)\s+(?:(?:tidak|belum|nggak|gak)\s+(?:bayar|membayar)|didn'?t\s+pay|did\s+not\s+pay|paid\s+nothing|hasn'?t\s+paid)\b", part, re.I)
        wm = re.search(r"\((\d+(?:[.,]\d+)?)\s*(?:shares?|bagian)\)", part, re.I)
        weight = Decimal(wm.group(1).replace(",", ".")) if wm else Decimal(1)
        if wm:
            part = (part[:wm.start()] + " " + part[wm.end():]).strip()
        if z:
            zname = z.group(1).strip(" :")
            zname = re.sub(r"\([^)]*\)", "", zname).strip(" :")
            if zname and zname.lower() not in {"split","expense","expenses"}:
                entries.append((zname.title(), Decimal(0), "", weight))
            continue
        m = re.search(r"([A-Za-z][A-Za-z .'-]{0,24}?)\s+(?:paid|pay|bayar|membayar|talangin|nalangin)?\s*(Rp|\$|€|£|¥)?\s*([0-9][0-9.,]*\s*(?:k|rb|ribu|jt|juta)?)\s*([A-Za-z]{3})?", part, re.I)
        if not m:
            continue
        name = re.sub(r"^(split|expenses?|dinner|lunch|trip|bill)\s*:?\s*","",m.group(1).strip(),flags=re.I).strip(" :")
        if not name or name.lower() in {"split","expense","expenses","plus","tip","tax","service","pajak","total"}:
            continue
        amount = _amount(m.group(3))
        cur = (m.group(4) or "").upper()
        if cur not in _CURRENCIES:
            # A zero with no stated currency inherits the group's base
            # currency instead of forcing a conversion into IDR.
            cur = _SYMBOLS.get(m.group(2) or "", "" if amount == 0 else "IDR")
        name = re.sub(r"\([^)]*\)", "", name).strip(" :")
        entries.append((name.title(), amount, cur, weight))
    # De-dupe by (name, currency), summing. The same person paying in two
    # currencies keeps both payments; they merge later, after conversion.
    merged: dict[tuple[str, str], list] = {}
    for name, amt, cur, weight in entries:
        key = (name, cur)
        if key in merged:
            merged[key][0] += amt
            merged[key][1] = max(merged[key][1], weight)
        else:
            merged[key] = [amt, weight]
    return [(n, v[0], c, v[1]) for (n, c), v in merged.items()]

def fx_rate(src: str, dst: str) -> Decimal:
    if src == dst:
        return Decimal(1)
    key = (src, dst); now = time.time()
    if key in _cache and now - _cache[key][0] < 3600:
        return _cache[key][1]
    url = f"https://api.frankfurter.dev/v1/latest?from={src}&to={dst}"
    req = urllib.request.Request(url, headers={"User-Agent":"Splitmas/1.0"})
    with urllib.request.urlopen(req, timeout=5) as r:
        data = json.loads(r.read().decode())
    rate = Decimal(str(data["rates"][dst]))
    _cache[key] = (now, rate)
    return rate

def _fmt(amount: Decimal, cur: str) -> str:
    q = Decimal("1") if cur in {"IDR","JPY","KRW","VND"} else Decimal("0.01")
    v = amount.quantize(q, rounding=ROUND_HALF_UP)
    return f"{cur} {v:,.0f}" if q == 1 else f"{cur} {v:,.2f}"

def _fmt_rate(rate: Decimal, cur: str) -> str:
    if rate >= Decimal("0.01"):
        return _fmt(rate, cur)
    return f"{cur} {rate:.6f}".rstrip("0").rstrip(".")

SHARE_BASE = "https://yveltal100.github.io/splitmas/"

def share_link(text: str) -> str:
    """Stateless shareable link: the split itself travels in the URL,
    so anyone opening it sees the same input and result. No server,
    no account, nothing stored."""
    return SHARE_BASE + "?s=" + urllib.parse.quote(text.strip(), safe="")

def split_expenses(text: str) -> str:
    among = re.search(r"(?:split|divide|bagi)\s+(?:Rp|\$|€|£|¥)?\s*([0-9][0-9.,]*\s*(?:k|rb|ribu|jt|juta)?)\s*([A-Za-z]{3})?\s+(?:among|between|for|ke|untuk)\s+(.+)", text, re.I)
    if among:
        names = [n.strip(" .") for n in re.split(r",|\band\b|\bdan\b", among.group(3)) if n.strip(" .")]
        cur = (among.group(2) or "IDR").upper()
        if cur not in _CURRENCIES: cur = "IDR"
        if len(names) >= 2:
            total = _amount(among.group(1))
            share = total / len(names)
            return (f"**Splitmas** split {_fmt(total, cur)} across {len(names)} people "
                    f"({_fmt(share, cur)} each): " + ", ".join(n.title() for n in names) + ".\n\n"
                    f"**Copy for WhatsApp:**\n```\nSplitmas: everyone owes {_fmt(share, cur)}\n```\n\n"
                    f"**Share this split:** {share_link(text)}")
    entries = parse_expenses(text)
    if len(entries) < 2:
        return ("Send me who paid what, one line is enough. Example:\n"
                "`Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR`\n"
                "Mixed currencies work too: `Ana paid $40, Budi paid 300k IDR, Citra paid 0`.")
    stated = [c for _, a, c, _ in entries if c and a != 0] or [c for _, _, c, _ in entries if c] or ["IDR"]
    base = "IDR" if "IDR" in stated else stated[0]
    settle_m = re.search(r"(?:settle|settled|settlement)\s+(?:in|using)\s+([A-Za-z]{3})\b|(?:dalam|pakai)\s+([A-Za-z]{3})\b", text, re.I)
    if settle_m:
        want = (settle_m.group(1) or settle_m.group(2)).upper()
        if want in _CURRENCIES:
            base = want
    payments, fx_notes, breakdown = [], [], []
    for name, amt, cur, weight in entries:
        wtag = f" ({format(weight.normalize(), 'f')} shares)" if weight != 1 else ""
        if cur in ("", base) or amt == 0:
            payments.append((name, amt if cur in ("", base) else Decimal(0), weight))
            breakdown.append(f"- {name}{wtag}: {_fmt(amt if cur in ('', base) else Decimal(0), base)}")
        else:
            rate = fx_rate(cur, base)
            payments.append((name, amt * rate, weight))
            fx_notes.append(f"live FX: 1 {cur} = {_fmt_rate(rate, base)}")
            breakdown.append(f"- {name}{wtag}: {_fmt(amt, cur)} → {_fmt(amt * rate, base)} (1 {cur} = {_fmt_rate(rate, base)})")
    # One balance per person, even if they paid in several currencies.
    merged_people: dict[str, list] = {}
    for name, amt, weight in payments:
        if name in merged_people:
            merged_people[name][0] += amt
            merged_people[name][1] = max(merged_people[name][1], weight)
        else:
            merged_people[name] = [amt, weight]
    converted = [(n, v[0], v[1]) for n, v in merged_people.items()]
    tip_m = re.search(r"(?:(\d+(?:[.,]\d+)?)\s*%\s*(?:tip|tax|service|pajak)|(?:tip|tax|service|pajak)\s*(\d+(?:[.,]\d+)?)\s*%)", text, re.I)
    tip_pct = Decimal((tip_m.group(1) or tip_m.group(2)).replace(",", ".")) if tip_m else Decimal(0)
    if tip_pct:
        # Breakdown lines are pre-tip, so add the tip as its own line:
        # breakdown lines + tip line = total.
        tip_amt = sum(a for _, a, _ in converted) * tip_pct / 100
        breakdown.append(f"- Tip/tax ({format(tip_pct.normalize(), 'f')}%): {_fmt(tip_amt, base)}")
        converted = [(n, a * (1 + tip_pct / 100), w) for n, a, w in converted]
    total = sum(a for _, a, _ in converted)
    wsum = sum(w for _, _, w in converted)
    share = total / wsum
    weighted = any(w != 1 for _, _, w in converted)
    balances = [(n, a - share * w) for n, a, w in converted]
    debtors = sorted([[n, -b] for n, b in balances if b < Decimal("-0.005")], key=lambda x: -x[1])
    creditors = sorted([[n, b] for n, b in balances if b > Decimal("0.005")], key=lambda x: -x[1])
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        pay = min(debtors[i][1], creditors[j][1])
        if pay > Decimal("0.005"):
            transfers.append(f"{debtors[i][0]} → {creditors[j][0]}: {_fmt(pay, base)}")
        debtors[i][1] -= pay; creditors[j][1] -= pay
        if debtors[i][1] <= Decimal("0.005"): i += 1
        if creditors[j][1] <= Decimal("0.005"): j += 1
    per = f"{_fmt(share, base)} per share, weighted" if weighted else f"{_fmt(share, base)} each"
    lines = [f"**Splitmas** split {_fmt(total, base)} across {len(converted)} people "
             f"({per}).", "", "**Breakdown:**"] + breakdown + ["", "**Fewest repayments:**"]
    lines += [f"- {t}" for t in transfers] or ["- Everyone is already even. 🎉"]
    if tip_pct:
        lines += ["", f"_Includes {tip_pct}% tip/tax, split equally._"]
    if fx_notes:
        lines += ["", "_" + "; ".join(sorted(set(fx_notes))) + " (frankfurter.dev)_"]
    copy_lines = [f"Splitmas split {_fmt(total, base)} ({per})"]
    copy_lines += [b[2:] for b in breakdown]
    copy_lines += transfers or ["All even 🎉"]
    lines += ["", "**Copy for WhatsApp:**", "```"] + copy_lines + ["```"]
    lines += ["", f"**Share this split:** {share_link(text)}"]
    return "\n".join(lines)
