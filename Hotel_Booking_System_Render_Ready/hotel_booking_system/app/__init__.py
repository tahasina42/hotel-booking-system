import os
from flask import Flask
from .db import init_app as init_db, init_db as create_tables, seed_data
from .auth import auth_bp
from .customer import customer_bp
from .admin import admin_bp

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key"),
        DATABASE=os.path.join(app.instance_path, "hotel_booking.db"),
        DATABASE_URL=os.environ.get("DATABASE_URL", "").replace("postgres://", "postgresql://", 1) or None,
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    init_db(app)
    with app.app_context():
        create_tables()
        seed_data()

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)

    from .security import install_security, csrf_token
    install_security(app)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": csrf_token}

    @app.errorhandler(403)
    def forbidden(error):
        from flask import render_template
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        from flask import render_template
        return render_template("404.html"), 404

    return app
