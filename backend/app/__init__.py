from flask import Flask
from config import Config
from .extensions import db, migrate , jwt
from .routes import main
from flask_cors import CORS
from .models import TokenBlocklist


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)
    CORS(
        app,
        supports_credentials=True, # Allows browsers to include cookies in cross-origin requests.
        origins=["http://localhost:5173"]
    )
    db.init_app(app)
    jwt.init_app(app)
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload["jti"]

        token = TokenBlocklist.query.filter_by(
            jti=jti
        ).first()

        return token is not None

    from . import models
    
    migrate.init_app(app, db)
    app.register_blueprint(main)
    return app