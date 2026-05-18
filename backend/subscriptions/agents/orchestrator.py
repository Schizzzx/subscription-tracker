from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional

from subscriptions.models import AgentRun, CandidateSubscription, ExtractedTransaction
from .extraction_agent import FinanceExtractionAgent
from .ocr_agent import OCRAgent


class DocumentProcessingPipeline:
    def __init__(self):
        self.ocr_agent = OCRAgent()
        self.extraction_agent = FinanceExtractionAgent()

    def process_document(self, document):
        try:
            text = self.ocr_agent.extract_text(document.file.path)
            self._log(document.user, "text_extraction", document.original_filename, f"Extracted {len(text)} characters")

            extraction = self.extraction_agent.extract(text)
            self._log(
                document.user,
                "transaction_extraction",
                f"Text length: {len(text)}",
                extraction.get("summary", "Extraction finished"),
            )

            document.extracted_text = text
            document.ai_summary = extraction.get("summary", "")
            document.extraction_json = extraction
            document.mark_processed()

            self._save_transactions(document, extraction)
            self._save_candidates(document, extraction)

            self._log(
                document.user,
                "document_pipeline",
                document.original_filename,
                "Document processed and saved",
            )
            return document
        except Exception as exc:
            document.mark_failed(str(exc))
            self._log(document.user, "document_pipeline", document.original_filename, str(exc), status="failed")
            raise

    def _save_transactions(self, document, extraction: Dict[str, Any]):
        for item in extraction.get("transactions", []):
            ExtractedTransaction.objects.create(
                user=document.user,
                document=document,
                merchant=(item.get("merchant") or "")[:200],
                description=(item.get("description") or item.get("raw_line") or "")[:255],
                amount=self._to_decimal(item.get("amount")),
                currency=(item.get("currency") or "EUR")[:10],
                transaction_date=self._parse_date(item.get("date")),
                category=(item.get("category") or "")[:100],
                confidence=float(item.get("confidence") or 0.0),
                raw_data=item,
            )

    def _save_candidates(self, document, extraction: Dict[str, Any]):
        for item in extraction.get("candidate_subscriptions", []):
            service_name = (item.get("service_name") or "").strip()
            if not service_name:
                continue

            existing = CandidateSubscription.objects.filter(
                user=document.user,
                service_name__iexact=service_name,
                status="pending",
            ).first()

            values = {
                "document": document,
                "price": self._to_decimal(item.get("price")),
                "currency": (item.get("currency") or "EUR")[:10],
                "billing_period": item.get("billing_period") or "monthly",
                "next_payment_date": self._parse_date(item.get("next_payment_date")),
                "evidence": item.get("evidence") or "",
                "confidence": float(item.get("confidence") or 0.0),
            }

            if existing:
                for key, value in values.items():
                    setattr(existing, key, value)
                existing.save()
            else:
                CandidateSubscription.objects.create(
                    user=document.user,
                    service_name=service_name[:150],
                    **values,
                )

    def _to_decimal(self, value) -> Optional[Decimal]:
        if value in (None, ""):
            return None
        try:
            return Decimal(str(value)).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None

    def _parse_date(self, value):
        if not value:
            return None
        if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
            return value
        try:
            return datetime.strptime(str(value), "%Y-%m-%d").date()
        except ValueError:
            return None

    def _log(self, user, agent_name: str, input_summary: str, output_summary: str, status: str = "ok"):
        AgentRun.objects.create(
            user=user,
            agent_name=agent_name,
            input_summary=str(input_summary)[:2000],
            output_summary=str(output_summary)[:2000],
            status=status,
        )
