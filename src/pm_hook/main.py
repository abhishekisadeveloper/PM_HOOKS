from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from pm_hook.api.routes import chat
from pm_hook.api.exception_handlers import register_exception_handlers
from pm_hook.core.config import get_settings
from pm_hook.core.logging_config import configure_logging
from pm_hook.api.routes import projects, tasks


def create_app() -> FastAPI:
    settings = get_settings()

    configure_logging(settings.debug)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(chat.router)
    application.include_router(
    projects.router,
    prefix="/api",
)
    application.include_router(
    tasks.router,
    prefix="/api",
)


    register_exception_handlers(application)

    return application


app = create_app()