from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_jwt_extended import get_jwt_identity
# from flask_limiter.util import get_remote_address

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

limiter = Limiter(
  #  key_func=get_remote_address --> will block diff users under a same wifi as uses ip
    key_func=lambda: get_jwt_identity(),
    default_limits=[]
)
