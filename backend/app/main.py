from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.pipeline import router as pipeline_router
from .api.projects import router as projects_router
from .config import settings
from .database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title='ClipMind AI', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])
app.include_router(projects_router)
app.include_router(pipeline_router)
app.mount('/storage', StaticFiles(directory=settings.storage_root), name='storage')


@app.get('/api/health')
def health():
    return {'ok': True, 'service': 'clipmind-ai'}
