from flask_migrate import Migrate
from flask_limiter import Limiter
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


def _anonymous_rate_limit_key():
    return "public-helplines"


db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()
limiter = Limiter(
    key_func=_anonymous_rate_limit_key,
    storage_uri="memory://",
    default_limits=[],
)
