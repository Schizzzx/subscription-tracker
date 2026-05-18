import re
from datetime import date, timedelta
from decimal import Decimal

from subscriptions.category_rules import classify_subscription_name
from subscriptions.models import CandidateSubscription, ImportedDocument, Subscription


class SubscriptionAdvisorAgent:
    LANGUAGES = {"English", "Русский", "Latviešu"}

    def rule_based_insights(self, user, language="English"):
        lang = self._language(language)
        subs = list(Subscription.objects.filter(user=user, is_active=True))
        candidates = list(CandidateSubscription.objects.filter(user=user, status="pending"))
        insights = []

        monthly_total = self._monthly_total(subs)
        yearly_total = monthly_total * Decimal("12")
        insights.append({
            "type": "cost_summary",
            "title": self._text(lang, "estimated_cost_title"),
            "message": self._text(lang, "estimated_cost_message", monthly=f"{monthly_total:.2f}", yearly=f"{yearly_total:.2f}"),
        })

        if subs:
            most_expensive = sorted(subs, key=self._monthly_price, reverse=True)[:3]
            names = "; ".join(
                f"{s.name} ({self._monthly_price(s):.2f} EUR/{self._text(lang, 'month_short')})"
                for s in most_expensive
            )
            insights.append({
                "type": "expensive_services",
                "title": self._text(lang, "expensive_title"),
                "message": names,
            })

        soon = [
            s for s in subs
            if s.next_payment_date and date.today() <= s.next_payment_date <= date.today() + timedelta(days=7)
        ]
        if soon:
            names = "; ".join(f"{s.name}: {s.next_payment_date}" for s in soon)
            insights.append({
                "type": "upcoming_payments",
                "title": self._text(lang, "upcoming_title"),
                "message": names,
            })

        if subs:
            by_category = {}
            for sub in subs:
                category = classify_subscription_name(sub.name)
                by_category.setdefault(category, Decimal("0.00"))
                by_category[category] += self._monthly_price(sub)
            category_text = "; ".join(
                f"{category}: {amount:.2f} EUR/{self._text(lang, 'month_short')}"
                for category, amount in sorted(by_category.items(), key=lambda item: item[1], reverse=True)
            )
            insights.append({
                "type": "category_split",
                "title": self._text(lang, "category_title"),
                "message": category_text,
            })

        if candidates:
            names = ", ".join(c.service_name for c in candidates[:10])
            insights.append({
                "type": "pending_candidates",
                "title": self._text(lang, "pending_title"),
                "message": self._text(lang, "pending_message", count=len(candidates), names=names),
            })

        if not subs and not candidates:
            insights.append({
                "type": "empty_state",
                "title": self._text(lang, "empty_title"),
                "message": self._text(lang, "empty_message"),
            })

        return insights

    def answer_question(self, user, question: str, language="English") -> str:
        lang = self._language(language)
        q = question.lower()
        subs = list(Subscription.objects.filter(user=user, is_active=True))
        candidates = list(CandidateSubscription.objects.filter(user=user).order_by("-created_at")[:20])
        docs = list(ImportedDocument.objects.filter(user=user).order_by("-created_at")[:5])

        if self._is_outside_scope(q):
            return self._text(lang, "outside_scope")

        months = self._extract_month_count(q)
        years = self._extract_year_count(q)
        if months:
            monthly = self._monthly_total(subs)
            total = monthly * Decimal(months)
            return self._text(lang, "months_cost", months=months, total=f"{total:.2f}", monthly=f"{monthly:.2f}")
        if years:
            monthly = self._monthly_total(subs)
            total = monthly * Decimal("12") * Decimal(years)
            return self._text(lang, "years_cost", years=years, total=f"{total:.2f}", monthly=f"{monthly:.2f}")

        if self._contains(q, ["monthly", "month", "cost", "total", "price", "сколько", "месяц", "цена", "стоим", "mēnes", "cena", "kopā", "izmaks"]):
            total = self._monthly_total(subs)
            return self._text(lang, "monthly_cost", total=f"{total:.2f}")

        if self._contains(q, ["year", "yearly", "annual", "год", "gad", "year"]):
            total = self._monthly_total(subs) * Decimal("12")
            return self._text(lang, "yearly_cost", total=f"{total:.2f}")

        if self._contains(q, ["expensive", "highest", "biggest", "дорог", "dārg", "lielāk"]):
            if not subs:
                return self._text(lang, "no_active")
            ordered = sorted(subs, key=self._monthly_price, reverse=True)[:5]
            body = "; ".join(f"{s.name}: {self._monthly_price(s):.2f} EUR/{self._text(lang, 'month_short')}" for s in ordered)
            return self._text(lang, "expensive_answer", body=body)

        if self._contains(q, ["candidate", "detected", "document", "found", "statement", "найден", "документ", "выписк", "atrast", "dokum", "izrakst"]):
            if not candidates:
                return self._text(lang, "no_candidates")
            body = "; ".join(f"{c.service_name} ({c.price or 'unknown'} {c.currency}, {self._candidate_status(lang, c.status)})" for c in candidates)
            return self._text(lang, "detected_answer", body=body)

        if self._contains(q, ["category", "categories", "категор", "kategor"]):
            if not subs:
                return self._text(lang, "no_categories")
            by_category = {}
            for sub in subs:
                category = classify_subscription_name(sub.name)
                by_category.setdefault(category, Decimal("0.00"))
                by_category[category] += self._monthly_price(sub)
            body = "; ".join(
                f"{category}: {amount:.2f} EUR/{self._text(lang, 'month_short')}"
                for category, amount in sorted(by_category.items(), key=lambda item: item[1], reverse=True)
            )
            return self._text(lang, "category_answer", body=body)

        if self._contains(q, ["next", "upcoming", "payment", "renew", "след", "платеж", "maksāj", "nākam", "atjaun"]):
            upcoming = [s for s in subs if s.next_payment_date]
            if not upcoming:
                return self._text(lang, "no_upcoming")
            ordered = sorted(upcoming, key=lambda s: s.next_payment_date)[:5]
            body = "; ".join(f"{s.name}: {s.next_payment_date} ({self._monthly_price(s):.2f} EUR/{self._text(lang, 'month_short')})" for s in ordered)
            return self._text(lang, "upcoming_answer", body=body)

        if self._contains(q, ["cancel", "save", "reduce", "saving", "эконом", "отмен", "ietaup", "samazin", "atcelt"]):
            if not subs:
                return self._text(lang, "no_reduce")
            ordered = sorted(subs, key=self._monthly_price, reverse=True)[:3]
            body = "; ".join(f"{s.name} ({self._monthly_price(s):.2f} EUR/{self._text(lang, 'month_short')})" for s in ordered)
            return self._text(lang, "saving_answer", body=body)

        return self._text(lang, "fallback", subs=len(subs), candidates=len(candidates), docs=len(docs))

    def _language(self, language):
        return language if language in self.LANGUAGES else "English"

    def _candidate_status(self, language, status):
        labels = {
            "English": {"pending": "pending", "accepted": "saved", "rejected": "rejected"},
            "Русский": {"pending": "ожидает", "accepted": "сохранено", "rejected": "отклонено"},
            "Latviešu": {"pending": "gaida", "accepted": "saglabāts", "rejected": "noraidīts"},
        }
        return labels.get(language, labels["English"]).get(status, status or "unknown")

    def _text(self, language, key, **kwargs):
        texts = {
            "English": {
                "month_short": "month",
                "estimated_cost_title": "Estimated cost",
                "estimated_cost_message": "Active subscriptions cost about {monthly} EUR per month and {yearly} EUR per year.",
                "expensive_title": "Most expensive subscriptions",
                "upcoming_title": "Upcoming payments",
                "category_title": "Category split",
                "pending_title": "Candidates waiting for review",
                "pending_message": "{count} candidate(s): {names}",
                "empty_title": "No subscription data yet",
                "empty_message": "Upload a bank statement or create subscriptions manually.",
                "outside_scope": "This assistant is limited to subscription tracking and imported financial documents. It can answer questions about costs, detected subscriptions, uploaded statements, next payments and possible savings.",
                "months_cost": "For {months} month(s), your active subscriptions cost about {total} EUR. Monthly cost is {monthly} EUR.",
                "years_cost": "For {years} year(s), your active subscriptions cost about {total} EUR. Monthly cost is {monthly} EUR.",
                "monthly_cost": "Your active subscriptions cost about {total} EUR per month.",
                "yearly_cost": "Your active subscriptions cost about {total} EUR per year.",
                "no_active": "There are no active subscriptions yet.",
                "expensive_answer": "Most expensive subscriptions: {body}.",
                "no_candidates": "No detected subscription candidates yet.",
                "detected_answer": "Detected candidates: {body}.",
                "no_categories": "There are no active subscriptions to categorize yet.",
                "category_answer": "Category breakdown: {body}.",
                "no_upcoming": "There are no upcoming payment dates saved yet.",
                "upcoming_answer": "Upcoming payments: {body}.",
                "no_reduce": "There are no active subscriptions to reduce yet.",
                "saving_answer": "Start checking these services first: {body}. Look for student plans, family plans, free tiers or annual billing discounts.",
                "fallback": "I can answer questions about subscription cost, expensive services, detected candidates, uploaded documents, next payments and possible savings. Active subscriptions: {subs}. Detected candidates: {candidates}. Uploaded documents: {docs}.",
            },
            "Русский": {
                "month_short": "мес.",
                "estimated_cost_title": "Примерная стоимость",
                "estimated_cost_message": "Активные подписки стоят примерно {monthly} EUR в месяц и {yearly} EUR в год.",
                "expensive_title": "Самые дорогие подписки",
                "upcoming_title": "Ближайшие списания",
                "category_title": "Разбивка по категориям",
                "pending_title": "Кандидаты ждут проверки",
                "pending_message": "{count} кандидат(ов): {names}",
                "empty_title": "Данных о подписках пока нет",
                "empty_message": "Загрузи банковскую выписку или создай подписки вручную.",
                "outside_scope": "Этот помощник работает только с подписками и загруженными финансовыми документами. Он отвечает про стоимость, найденные подписки, выписки, следующие списания и возможную экономию.",
                "months_cost": "За {months} месяц(ев) активные подписки будут стоить примерно {total} EUR. Стоимость в месяц: {monthly} EUR.",
                "years_cost": "За {years} год(а/лет) активные подписки будут стоить примерно {total} EUR. Стоимость в месяц: {monthly} EUR.",
                "monthly_cost": "Активные подписки стоят примерно {total} EUR в месяц.",
                "yearly_cost": "Активные подписки стоят примерно {total} EUR в год.",
                "no_active": "Активных подписок пока нет.",
                "expensive_answer": "Самые дорогие подписки: {body}.",
                "no_candidates": "Найденных кандидатов в подписки пока нет.",
                "detected_answer": "Найденные кандидаты: {body}.",
                "no_categories": "Пока нет активных подписок для распределения по категориям.",
                "category_answer": "Расходы по категориям: {body}.",
                "no_upcoming": "Даты ближайших списаний пока не сохранены.",
                "upcoming_answer": "Ближайшие списания: {body}.",
                "no_reduce": "Активных подписок для сокращения расходов пока нет.",
                "saving_answer": "Сначала проверь эти сервисы: {body}. Имеет смысл поискать студенческий тариф, семейный тариф, бесплатный план или скидку при оплате за год.",
                "fallback": "Я отвечаю на вопросы о стоимости подписок, дорогих сервисах, найденных кандидатах, документах, следующих списаниях и экономии. Активные подписки: {subs}. Кандидаты: {candidates}. Загруженные документы: {docs}.",
            },
            "Latviešu": {
                "month_short": "mēn.",
                "estimated_cost_title": "Aptuvenās izmaksas",
                "estimated_cost_message": "Aktīvie abonementi maksā apmēram {monthly} EUR mēnesī un {yearly} EUR gadā.",
                "expensive_title": "Dārgākie abonementi",
                "upcoming_title": "Tuvākie maksājumi",
                "category_title": "Sadalījums pa kategorijām",
                "pending_title": "Kandidāti pārskatīšanai",
                "pending_message": "{count} kandidāts(-i): {names}",
                "empty_title": "Abonementu dati vēl nav pievienoti",
                "empty_message": "Augšupielādē bankas izrakstu vai pievieno abonementus manuāli.",
                "outside_scope": "Šis asistents ir paredzēts tikai abonementu un importēto finanšu dokumentu pārvaldībai. Tas atbild par izmaksām, atrastajiem abonementiem, izrakstiem, nākamajiem maksājumiem un iespējamu ietaupījumu.",
                "months_cost": "Par {months} mēnesi(-šiem) aktīvie abonementi maksās apmēram {total} EUR. Mēneša izmaksas: {monthly} EUR.",
                "years_cost": "Par {years} gadu(-iem) aktīvie abonementi maksās apmēram {total} EUR. Mēneša izmaksas: {monthly} EUR.",
                "monthly_cost": "Aktīvie abonementi maksā apmēram {total} EUR mēnesī.",
                "yearly_cost": "Aktīvie abonementi maksā apmēram {total} EUR gadā.",
                "no_active": "Aktīvu abonementu vēl nav.",
                "expensive_answer": "Dārgākie abonementi: {body}.",
                "no_candidates": "Atrastu abonementu kandidātu vēl nav.",
                "detected_answer": "Atrasti kandidāti: {body}.",
                "no_categories": "Nav aktīvu abonementu, ko sadalīt kategorijās.",
                "category_answer": "Sadalījums pa kategorijām: {body}.",
                "no_upcoming": "Nākamo maksājumu datumi vēl nav saglabāti.",
                "upcoming_answer": "Tuvākie maksājumi: {body}.",
                "no_reduce": "Nav aktīvu abonementu izmaksu samazināšanai.",
                "saving_answer": "Vispirms pārbaudi šos servisus: {body}. Var meklēt studentu plānu, ģimenes plānu, bezmaksas līmeni vai gada maksājuma atlaidi.",
                "fallback": "Es atbildu par abonementu izmaksām, dārgākajiem servisiem, atrastajiem kandidātiem, dokumentiem, nākamajiem maksājumiem un ietaupījumu. Aktīvie abonementi: {subs}. Kandidāti: {candidates}. Augšupielādētie dokumenti: {docs}.",
            },
        }
        return texts[language][key].format(**kwargs)

    def _contains(self, text, words):
        return any(word in text for word in words)

    def _is_outside_scope(self, q: str) -> bool:
        outside_patterns = [
            r"\bhello\s+world\b",
            r"\bpython\b",
            r"\bjavascript\b",
            r"\bjava\b",
            r"\bc\+\+\b",
            r"\bhtml\b",
            r"\bcss\b",
            r"\bwrite\s+(a\s+)?code\b",
            r"\bmake\s+(a\s+)?program\b",
            r"\bнапиши\b.*\bкод\b",
            r"\bкод\b.*\bпитон",
        ]
        return any(re.search(pattern, q) for pattern in outside_patterns)

    def _extract_month_count(self, q: str):
        patterns = [
            r"\b(\d+)\s*months?\b",
            r"\bfor\s+(\d+)\s*months?\b",
            r"\b(\d+)\s*месяц",
            r"\bза\s+(\d+)\s*месяц",
            r"\b(\d+)\s*mēne",
            r"\bpar\s+(\d+)\s*mēne",
        ]
        for pattern in patterns:
            match = re.search(pattern, q)
            if match:
                return int(match.group(1))
        return None

    def _extract_year_count(self, q: str):
        patterns = [
            r"\b(\d+)\s*years?\b",
            r"\bfor\s+(\d+)\s*years?\b",
            r"\b(\d+)\s*год",
            r"\bза\s+(\d+)\s*год",
            r"\b(\d+)\s*gad",
            r"\bpar\s+(\d+)\s*gad",
        ]
        for pattern in patterns:
            match = re.search(pattern, q)
            if match:
                return int(match.group(1))
        return None

    def _monthly_total(self, subscriptions):
        return sum((self._monthly_price(s) for s in subscriptions), Decimal("0.00"))

    def _monthly_price(self, subscription):
        price = Decimal(subscription.price)
        if subscription.billing_period == "yearly":
            return price / Decimal("12")
        if subscription.billing_period == "weekly":
            return price * Decimal("52") / Decimal("12")
        return price
