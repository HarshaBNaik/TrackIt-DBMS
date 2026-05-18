from flask import Flask
from mysql.connector import pooling
from app.config import Config

db_pool = None

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize MySQL connection pool
    global db_pool
    try:
        db_pool = pooling.MySQLConnectionPool(
            pool_name=app.config.get('MYSQL_POOL_NAME', 'trackit_pool'),
            pool_size=app.config.get('MYSQL_POOL_SIZE', 5),
            pool_reset_session=True,
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB']
        )
    except Exception as e:
        print(f"Error initializing DB pool: {e}")

    # Import and register blueprints
    from app.blueprints.auth import auth
    from app.blueprints.student import student
    from app.blueprints.admin import admin
    from app.blueprints.superadmin import superadmin

    app.register_blueprint(auth)
    app.register_blueprint(student)
    app.register_blueprint(admin)
    app.register_blueprint(superadmin)

    return app

def get_db_connection():
    global db_pool
    if db_pool:
        return db_pool.get_connection()
    return None
