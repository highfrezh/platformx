import pytesseract
from PIL import Image
import io
import requests
import re
import os
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class OCRService:
    @staticmethod
    def extract_data_from_image(image_path_or_url: str):
        try:
            # Handle local vs remote
            if image_path_or_url.startswith("http"):
                response = requests.get(image_path_or_url)
                img = Image.open(io.BytesIO(response.content))
            else:
                # Convert URL-like path back to local path if needed
                # For local dev, BASE_URL/uploads/file.png -> uploads/file.png
                if "localhost" in image_path_or_url:
                    path = image_path_or_url.split("/")[-1]
                    image_path_or_url = os.path.join("uploads", path)
                img = Image.open(image_path_or_url)

            text = pytesseract.image_to_string(img)
            logger.info(f"OCR Raw Text: {text[:100]}...")

            amount = OCRService._parse_amount(text)
            date = OCRService._parse_date(text)

            return {
                "amount": amount,
                "date": date,
                "raw_text": text
            }
        except Exception as e:
            logger.error(f"OCR Processing Error: {e}")
            return None

    @staticmethod
    def _parse_amount(text: str):
        # Simple regex for amount (e.g., 5000, 5,000.00, NGN 5000)
        # Matches patterns like 1,000.00 or 500
        patterns = [
            r"Total[:\s]*[^\d]*([\d,]+\.\d{2})",
            r"Amount[:\s]*[^\d]*([\d,]+\.\d{2})",
            r"([\d,]+\.\d{2})",
            r"([\d,]+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(",", "")
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        return None

    @staticmethod
    def _parse_date(text: str):
        # Simple date regex (DD/MM/YYYY, YYYY-MM-DD, etc.)
        date_patterns = [
            r"(\d{2}/\d{2}/\d{4})",
            r"(\d{4}-\d{2}-\d{2})",
            r"(\d{2}-\d{2}-\d{4})"
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1)
                for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%d"):
                    try:
                        return datetime.strptime(date_str, fmt)
                    except ValueError:
                        continue
        return None
