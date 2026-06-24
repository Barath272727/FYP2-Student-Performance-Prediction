from flask import Flask
from config import Config
from extension import db, login_manager
from models import User


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from routes.auth    import auth
    from routes.teacher import teacher
    from routes.admin   import admin
    from routes.parent  import parent

    app.register_blueprint(auth)
    app.register_blueprint(teacher, url_prefix='/teacher')
    app.register_blueprint(admin,   url_prefix='/admin')
    app.register_blueprint(parent,  url_prefix='/parent')

    with app.app_context():
        db.create_all()
        seed_admin()

    return app


def seed_admin():
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(
            username  = 'admin',
            full_name = 'System Administrator',
            role      = 'admin',
            is_active = True
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.commit()
        print('Default admin account created — username: admin, password: admin123')


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)