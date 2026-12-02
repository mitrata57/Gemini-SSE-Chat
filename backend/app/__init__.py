from flask import Flask
from config import Config
from .extensions import db, migrate , jwt
from .routes import main
from flask_cors import CORS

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

    from . import models
    
    migrate.init_app(app, db)
    app.register_blueprint(main)
    return app