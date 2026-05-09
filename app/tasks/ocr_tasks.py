from app.core.celery_app import celery_app
from app.services.ocr_service import OCRService
from app.models.contribution import Contribution
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Create a synchronous engine for Celery tasks
# Celery workers usually work better with synchronous DB connections
sync_db_url = settings.DATABASE_URL.replace("aiomysql", "mysqlconnector")
engine = create_engine(sync_db_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@celery_app.task(name="process_receipt_ocr")
def process_receipt_ocr(contribution_id: str, receipt_url: str):
    logger.info(f"Starting OCR for contribution {contribution_id}")
    
    # 1. Run OCR
    results = OCRService.extract_data_from_image(receipt_url)
    if not results:
        logger.warning(f"OCR failed for {contribution_id}")
        return
    
    # 2. Update DB
    db = SessionLocal()
    try:
        contribution = db.query(Contribution).filter(Contribution.id == contribution_id).first()
        if contribution:
            contribution.extracted_amount = results.get("amount")
            contribution.extracted_date = results.get("date")
            db.commit()
            logger.info(f"OCR complete for {contribution_id}: {results}")
    except Exception as e:
        logger.error(f"Error updating DB in OCR task: {e}")
        db.rollback()
    finally:
        db.close()
