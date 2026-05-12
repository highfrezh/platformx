from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        if 'ctx' in error and 'error' in error['ctx'] and isinstance(error['ctx']['error'], dict):
            errors.append(error['ctx']['error'])
        else:
            field = ".".join(str(loc) for loc in error['loc'] if loc != 'body')
            errors.append({
                'error': 'validation_error',
                'field': field,
                'message': error['msg'],
                'detail': f"{error['msg']} at {field}" if field else error['msg']
            })
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            'status': 'error',
            'message': 'Validation error',
            'errors': errors
        }
    )

app = FastAPI(
    lifespan=lifespan,
    title=" PlatformX API",
    description="API for PlatformX with Bearer token authentication",
    exception_handlers={
        RequestValidationError: validation_exception_handler,
        ValidationError: validation_exception_handler
    },
    version="1.0.0",
    swagger_ui_parameters={"persistAuthorization": True}
)

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
from app.api.v1.auth import router as auth_router
from app.api.v1.organizations import router as org_router
from app.api.v1.plans import router as plan_router
from app.api.v1.contributions import router as contrib_router
from app.api.v1.stats import router as stats_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.ocr import router as ocr_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.reports import router as reports_router
from app.api.v1.uploads import router as uploads_router
from app.api.v1.users import router as users_router
from app.api.v1.superadmin import router as superadmin_router

app.include_router(auth_router, prefix="/api/v1")
app.include_router(org_router, prefix="/api/v1")
app.include_router(plan_router, prefix="/api/v1")
app.include_router(contrib_router, prefix="/api/v1")
app.include_router(stats_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(ocr_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(uploads_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(superadmin_router, prefix="/api/v1")

# Mount local storage if enabled
if settings.STORAGE_TYPE == "local":
    if not os.path.exists(settings.LOCAL_STORAGE_PATH):
        os.makedirs(settings.LOCAL_STORAGE_PATH)
    app.mount(f"/{settings.LOCAL_STORAGE_PATH}", StaticFiles(directory=settings.LOCAL_STORAGE_PATH), name="storage")

@app.get("/")
def root():
    return {"message": "Welcome to PlatformX API"}
