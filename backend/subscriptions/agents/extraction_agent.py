import csv
import io
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from statistics import median
from typing import Any, Dict, List, Optional, Tuple



MERCHANT_RULES = {
    "openai": ("OpenAI / ChatGPT", "software", True),
    "chatgpt": ("ChatGPT", "software", True),
    "netflix": ("Netflix", "streaming", True),
    "spotify": ("Spotify", "music", True),
    "adobe": ("Adobe", "software", True),
    "github": ("GitHub", "software", True),
    "youtube premium": ("YouTube Premium", "streaming", True),
    "youtube": ("YouTube", "streaming", True),
    "google one": ("Google One", "cloud", True),
    "google storage": ("Google Storage", "cloud", True),
    "icloud": ("iCloud", "cloud", True),
    "apple.com/bill": ("Apple", "digital", True),
    "apple": ("Apple", "digital", True),
    "microsoft": ("Microsoft", "software", True),
    "xbox": ("Xbox", "gaming", True),
    "amazon prime": ("Amazon Prime", "shopping", True),
    "prime video": ("Prime Video", "streaming", True),
    "discord": ("Discord", "software", True),
    "patreon": ("Patreon", "content", True),
    "dropbox": ("Dropbox", "cloud", True),
    "notion": ("Notion", "software", True),
    "figma": ("Figma", "software", True),
    "canva": ("Canva", "software", True),
    "nvidia": ("NVIDIA", "software", True),
    "tele2": ("Tele2", "telecom", True),
    "lmt": ("LMT", "telecom", True),
    "bite": ("Bite", "telecom", True),
    "tet": ("Tet", "telecom", True),
    "go3": ("Go3", "streaming", True),
    "shortcut": ("Shortcut", "streaming", True),
    "elektrum": ("Elektrum", "utilities", True),
    "balticom": ("Balticom", "internet", True),
    "baltcom": ("Baltcom", "internet", True),
    "steam": ("Steam", "gaming", False),
    "rimi": ("Rimi", "groceries", False),
    "maxima": ("Maxima", "groceries", False),
    "lidl": ("Lidl", "groceries", False),
    "narvesen": ("Narvesen", "groceries", False),
    "top!": ("Top", "groceries", False),
    "elvi": ("Elvi", "groceries", False),
    "prisma": ("Prisma", "groceries", False),
    "circle k": ("Circle K", "fuel", False),
    "viada": ("Viada", "fuel", False),
    "shell": ("Shell", "fuel", False),
    "mcdonald": ("McDonald's", "food", False),
    "hesburger": ("Hesburger", "food", False),
    "kfc": ("KFC", "food", False),
    "wolt": ("Wolt", "food", False),
    "bolt food": ("Bolt Food", "food", False),
    "bolt": ("Bolt", "transport", False),
    "drogas": ("Drogas", "retail", False),
    "aptieka": ("Pharmacy", "health", False),
    "pharmacy": ("Pharmacy", "health", False),
}

SUBSCRIPTION_WORDS = {
    "subscription", "recurring", "monthly", "yearly", "weekly", "renewal",
    "membership", "plan", "invoice", "billing", "autopay", "auto pay",
    "automatic payment", "standing order", "direct debit", "periodic payment",
    "abonements", "abonement", "abonēšana", "ikmēneša", "menesis", "mēnesis",
}

NON_SUBSCRIPTION_WORDS = {
    "grocery", "groceries", "supermarket", "market", "shop", "store", "kiosk",
    "restaurant", "cafe", "coffee", "burger", "pizza", "food", "snack",
    "fuel", "petrol", "gas station", "pharmacy", "aptieka", "parking",
    "atm", "cash withdrawal", "cash", "transfer", "salary", "refund",
    "card fee", "commission", "bank fee", "interest", "loan", "rent",
}

CURRENCY_SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP"}
TRANSACTION_NOISE = {
    "card payment", "payment card", "pos purchase", "purchase", "payment",
    "internet purchase", "online purchase", "authorization", "authorisation",
    "transaction", "reserved", "booked", "completed", "ref", "reference",
    "terminal", "merchant", "eur", "usd", "gbp", "debit card", "credit card",
}


class FinanceExtractionAgent:
    def extract(self, text: str) -> Dict[str, Any]:
        return self._rule_based_extract(text)


    def _rule_based_extract(self, text: str) -> Dict[str, Any]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        transactions = []

        for line in lines:
            transaction = self._parse_transaction_line(line)
            if transaction:
                transactions.append(transaction)

        candidates = []
        for transaction in transactions:
            candidate = self._candidate_from_transaction(transaction)
            if candidate:
                candidates.append(candidate)

        candidates.extend(self._recurring_candidates(transactions))
        candidates = self._deduplicate_candidates(candidates)
        summary = self._make_summary(transactions, candidates)

        return {
            "source": "rule_based",
            "summary": summary,
            "transactions": transactions,
            "candidate_subscriptions": candidates,
        }

    def _parse_transaction_line(self, line: str) -> Optional[Dict[str, Any]]:
        amount_info = self._extract_amount(line)
        if not amount_info:
            return None

        merchant_rule = self._detect_merchant_rule(line)
        merchant = merchant_rule[0] if merchant_rule else self._guess_merchant(line)
        transaction_date = self._extract_date(line)
        category = self._transaction_category(line, merchant_rule)
        confidence = 0.55
        if merchant_rule:
            confidence += 0.20
        if transaction_date:
            confidence += 0.10
        if category == "subscription_candidate":
            confidence += 0.10

        return {
            "merchant": merchant,
            "description": line[:255],
            "amount": float(amount_info["amount"]),
            "currency": amount_info["currency"],
            "date": transaction_date.isoformat() if transaction_date else None,
            "category": category,
            "confidence": min(confidence, 0.95),
            "raw_line": line,
        }

    def _candidate_from_transaction(self, transaction: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        line = transaction.get("raw_line") or transaction.get("description") or ""
        merchant_rule = self._detect_merchant_rule(line)
        service_name = transaction.get("merchant") or self._guess_merchant(line)
        score = self._subscription_score(line, merchant_rule)

        if score < 0.55:
            return None

        paid_date = self._parse_date_value(transaction.get("date"))
        billing_period = self._detect_billing_period(line)
        next_payment_date = self._estimate_next_payment_date(paid_date, billing_period)

        return {
            "service_name": service_name,
            "price": transaction.get("amount"),
            "currency": transaction.get("currency", "EUR"),
            "billing_period": billing_period,
            "next_payment_date": next_payment_date.isoformat() if next_payment_date else None,
            "evidence": line,
            "confidence": round(min(score, 0.95), 2),
        }

    def _subscription_score(self, text: str, merchant_rule: Optional[Tuple[str, str, bool]]) -> float:
        lowered = text.lower()
        score = 0.0
        if merchant_rule and merchant_rule[2]:
            score += 0.60
        if self._contains_subscription_word(lowered):
            score += 0.35
        if self._extract_amount(text):
            score += 0.05
        if self._extract_date(text):
            score += 0.05
        if merchant_rule and not merchant_rule[2]:
            score -= 0.55
        if self._contains_non_subscription_word(lowered):
            score -= 0.45
        return score

    def _recurring_candidates(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        groups = defaultdict(list)
        for transaction in transactions:
            merchant = transaction.get("merchant") or ""
            if not merchant or transaction.get("amount") is None:
                continue
            if transaction.get("category") in {"retail_purchase", "food", "transport", "cash", "transfer", "income", "bank_fee"}:
                continue
            groups[self._normalise_key(merchant)].append(transaction)

        candidates = []
        for _, group in groups.items():
            if len(group) < 2:
                continue

            amounts = [Decimal(str(g["amount"])) for g in group if g.get("amount") is not None]
            dates = [self._parse_date_value(g.get("date")) for g in group]
            dates = sorted(d for d in dates if d)
            if not amounts or len(dates) < 2:
                continue

            common_amount = self._most_common_amount(amounts)
            similar = [a for a in amounts if abs(a - common_amount) <= Decimal("1.00")]
            if len(similar) < 2:
                continue

            period = self._period_from_dates(dates)
            if period == "unknown":
                continue

            first = group[0]
            next_date = self._estimate_next_payment_date(dates[-1], period)
            candidates.append({
                "service_name": first.get("merchant"),
                "price": float(common_amount),
                "currency": first.get("currency", "EUR"),
                "billing_period": period,
                "next_payment_date": next_date.isoformat() if next_date else None,
                "evidence": "Recurring payment pattern: " + " | ".join(g.get("raw_line", "") for g in group[:3]),
                "confidence": 0.82,
            })
        return candidates

    def _detect_merchant_rule(self, text: str) -> Optional[Tuple[str, str, bool]]:
        lowered = text.lower()
        for key, value in sorted(MERCHANT_RULES.items(), key=lambda item: len(item[0]), reverse=True):
            if key in lowered:
                return value
        return None

    def _transaction_category(self, text: str, merchant_rule: Optional[Tuple[str, str, bool]]) -> str:
        lowered = text.lower()
        if any(word in lowered for word in ["salary", "incoming", "refund", "cashback"]):
            return "income"
        if any(word in lowered for word in ["atm", "cash withdrawal"]):
            return "cash"
        if any(word in lowered for word in ["transfer", "bank transfer"]):
            return "transfer"
        if any(word in lowered for word in ["fee", "commission", "interest"]):
            return "bank_fee"
        if merchant_rule:
            if merchant_rule[2] or self._contains_subscription_word(lowered):
                return "subscription_candidate"
            return merchant_rule[1] if merchant_rule[1] else "retail_purchase"
        if self._contains_subscription_word(lowered):
            return "subscription_candidate"
        if self._contains_non_subscription_word(lowered):
            return "retail_purchase"
        return "transaction"

    def _contains_subscription_word(self, lowered: str) -> bool:
        return any(word in lowered for word in SUBSCRIPTION_WORDS)

    def _contains_non_subscription_word(self, lowered: str) -> bool:
        return any(word in lowered for word in NON_SUBSCRIPTION_WORDS)

    def _detect_billing_period(self, text: str) -> str:
        lowered = text.lower()
        if any(w in lowered for w in ["yearly", "annual", "annually", "per year", "year", "год"]):
            return "yearly"
        if any(w in lowered for w in ["weekly", "per week", "week", "недел"]):
            return "weekly"
        return "monthly"

    def _extract_amount(self, text: str) -> Optional[Dict[str, Any]]:
        patterns = [
            r"(?P<symbol>[€$£])\s*(?P<amount>[-+]?\d+(?:[\s.]\d{3})*[\.,]\d{2})",
            r"(?P<amount>[-+]?\d+(?:[\s.]\d{3})*[\.,]\d{2})\s*(?P<symbol>[€$£])",
            r"(?P<currency>EUR|USD|GBP)\s*(?P<amount>[-+]?\d+(?:[\s.]\d{3})*[\.,]\d{2})",
            r"(?P<amount>[-+]?\d+(?:[\s.]\d{3})*[\.,]\d{2})\s*(?P<currency>EUR|USD|GBP)",
        ]
        for pattern in patterns:
            matches = list(re.finditer(pattern, text, flags=re.IGNORECASE))
            if not matches:
                continue
            match = self._choose_amount_match(matches)
            parsed = self._amount_from_match(match)
            if parsed:
                return parsed

        decimal_matches = list(re.finditer(r"(?<!\d)([-+]?\d+[\.,]\d{2})(?!\d)", text))
        if not decimal_matches or not self._extract_date(text):
            return None
        signed = [m for m in decimal_matches if m.group(1).startswith(("-", "+"))]
        match = signed[0] if signed else decimal_matches[-1]
        try:
            amount = abs(Decimal(match.group(1).replace(",", ".")))
        except InvalidOperation:
            return None
        return {"amount": amount, "currency": "EUR"}

    def _choose_amount_match(self, matches):
        signed = [m for m in matches if m.groupdict().get("amount", "").strip().startswith(("-", "+"))]
        if signed:
            return signed[0]
        return matches[-1]

    def _amount_from_match(self, match) -> Optional[Dict[str, Any]]:
        raw_amount = self._normalise_decimal_string(match.group("amount"))
        try:
            amount = abs(Decimal(raw_amount))
        except InvalidOperation:
            return None
        symbol = match.groupdict().get("symbol")
        currency = match.groupdict().get("currency")
        if symbol:
            currency = CURRENCY_SYMBOLS.get(symbol, "EUR")
        return {"amount": amount, "currency": (currency or "EUR").upper()}

    def _normalise_decimal_string(self, value: str) -> str:
        value = value.strip().replace(" ", "")
        sign = ""
        if value.startswith(("-", "+")):
            sign = "-" if value[0] == "-" else ""
            value = value[1:]
        if "," in value and "." in value:
            if value.rfind(",") > value.rfind("."):
                value = value.replace(".", "").replace(",", ".")
            else:
                value = value.replace(",", "")
        elif "," in value:
            value = value.replace(".", "").replace(",", ".")
        return sign + value

    def _extract_date(self, text: str) -> Optional[date]:
        patterns = [
            (r"\b(20\d{2})-(\d{2})-(\d{2})\b", "%Y-%m-%d"),
            (r"\b(\d{2})\.(\d{2})\.(20\d{2})\b", "%d.%m.%Y"),
            (r"\b(\d{2})/(\d{2})/(20\d{2})\b", "%d/%m/%Y"),
            (r"\b(\d{2})-(\d{2})-(20\d{2})\b", "%d-%m-%Y"),
        ]
        for pattern, fmt in patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            try:
                return datetime.strptime(match.group(0), fmt).date()
            except ValueError:
                continue
        return None

    def _parse_date_value(self, value) -> Optional[date]:
        if isinstance(value, date):
            return value
        if not value:
            return None
        try:
            return datetime.strptime(str(value), "%Y-%m-%d").date()
        except ValueError:
            return None

    def _estimate_next_payment_date(self, paid_date: Optional[date], billing_period: str) -> Optional[date]:
        base = paid_date or date.today()
        if billing_period == "yearly":
            return base + timedelta(days=365)
        if billing_period == "weekly":
            return base + timedelta(days=7)
        if billing_period == "monthly":
            return base + timedelta(days=30)
        return None

    def _period_from_dates(self, dates: List[date]) -> str:
        gaps = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
        if not gaps:
            return "unknown"
        gap = median(gaps)
        if 5 <= gap <= 9:
            return "weekly"
        if 25 <= gap <= 35:
            return "monthly"
        if 350 <= gap <= 380:
            return "yearly"
        return "unknown"

    def _guess_merchant(self, line: str) -> str:
        merchant_from_csv = self._guess_merchant_from_csv(line)
        if merchant_from_csv:
            return merchant_from_csv

        cleaned = line.lower()
        cleaned = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", cleaned)
        cleaned = re.sub(r"\b\d{2}[./-]\d{2}[./-]\d{4}\b", " ", cleaned)
        cleaned = re.sub(r"\*{2,}\d+|x{2,}\d+|\d{4}\*+", " ", cleaned)
        cleaned = re.sub(r"[-+]?\d+(?:[\s.]\d{3})*[\.,]\d{2}\s*(eur|usd|gbp|€|\$|£)?", " ", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b(eur|usd|gbp)\b", " ", cleaned, flags=re.IGNORECASE)
        for word in TRANSACTION_NOISE:
            cleaned = cleaned.replace(word, " ")
        cleaned = re.sub(r"[^a-zA-Z0-9āčēģīķļņšūžĀČĒĢĪĶĻŅŠŪŽ '&.!-]+", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" -|;,.!")
        if not cleaned:
            return "Unknown merchant"
        return cleaned[:80].title()

    def _guess_merchant_from_csv(self, line: str) -> str:
        if ";" not in line:
            return ""
        try:
            row = next(csv.reader(io.StringIO(line), delimiter=";"))
        except Exception:
            return ""
        row = [cell.strip() for cell in row if cell and cell.strip()]
        if len(row) < 4:
            return ""
        candidates = []
        for index in [3, 4, 2, 1]:
            if index < len(row):
                candidates.append(row[index])
        for cell in candidates:
            lower = cell.lower()
            if not any(char.isalpha() for char in cell):
                continue
            if self._looks_sensitive_value(cell):
                continue
            if any(word in lower for word in ["card payment", "pirkums", "payment "]):
                continue
            if re.fullmatch(r"[-+]?\d+[,.]\d{2}", cell):
                continue
            if cell.upper() in {"EUR", "USD", "GBP", "D", "C", "CTX"}:
                continue
            return cell[:80].title()
        return ""

    def _looks_sensitive_value(self, value: str) -> bool:
        upper = value.upper()
        return bool(
            re.search(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b", upper)
            or re.search(r"\d{4,6}\*{3,}\d{2,6}", value)
            or re.fullmatch(r"\d{8,}", value)
        )

    def _deduplicate_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        best = {}
        for candidate in candidates:
            key = self._normalise_key(candidate.get("service_name", ""))
            if not key:
                continue
            current = best.get(key)
            if current is None or candidate.get("confidence", 0) > current.get("confidence", 0):
                best[key] = candidate
        return sorted(best.values(), key=lambda item: item.get("confidence", 0), reverse=True)

    def _normalise_key(self, value: str) -> str:
        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9āčēģīķļņšūž]+", "", value)
        return value

    def _most_common_amount(self, amounts: List[Decimal]) -> Decimal:
        rounded = [a.quantize(Decimal("0.01")) for a in amounts]
        counts = defaultdict(int)
        for amount in rounded:
            counts[amount] += 1
        return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]

    def _make_summary(self, transactions: List[Dict[str, Any]], candidates: List[Dict[str, Any]]) -> str:
        ordinary = len([t for t in transactions if t.get("category") not in {"subscription_candidate"}])
        return (
            f"Detected {len(transactions)} financial transactions, "
            f"{ordinary} ordinary payments and {len(candidates)} possible subscriptions."
        )
