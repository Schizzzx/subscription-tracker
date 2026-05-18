from pathlib import Path


class OCRAgent:
    TEXT_EXTENSIONS = {".txt", ".csv", ".tsv", ".md", ".json", ".log"}
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}

    def extract_text(self, file_path: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in self.TEXT_EXTENSIONS:
            return self._read_text(path)
        if suffix == ".pdf":
            return self._read_pdf(path)
        if suffix in self.IMAGE_EXTENSIONS:
            return self._read_image(path)
        return self._read_text(path)

    def _read_text(self, path: Path) -> str:
        data = path.read_bytes()
        for encoding in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        return data.decode("utf-8", errors="ignore")

    def _read_pdf(self, path: Path) -> str:
        try:
            import fitz
        except Exception as exc:
            raise RuntimeError("PDF support requires PyMuPDF.") from exc

        text_parts = []
        with fitz.open(path) as document:
            for page in document:
                text_parts.append(page.get_text())
        return "\n".join(text_parts).strip()

    def _read_image(self, path: Path) -> str:
        try:
            from PIL import Image
            import pytesseract
        except Exception as exc:
            raise RuntimeError("Image OCR requires Pillow and pytesseract.") from exc

        image = Image.open(path)
        return pytesseract.image_to_string(image)
