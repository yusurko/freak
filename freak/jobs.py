

from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler

from . import app_config
from .models import Base

apscheduler = BackgroundScheduler(
    jobstores = {
        "default": SQLAlchemyJobStore(url = app_config.database_url, metadata=Base.metadata)
    }
)
