import os

class Config:
    DB_USER = os.environ.get('DB_USER', 'your_username')
    DB_PASS = os.environ.get('DB_PASS', 'your_password')
    DB_NAME = os.environ.get('DB_NAME', 'job_board')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    
    MYSQL_URI = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', MYSQL_URI)
    SQLALCHEMY_TRACK_MODIFICATIONS = False