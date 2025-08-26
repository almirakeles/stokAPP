import os

DB_USER = "hastane_stok_user"       # MySQL kullanıcı adı
DB_PASSWORD = "Parola123!"   # MySQL şifresi!
DB_HOST = "localhost"
DB_NAME = "hastane_stok"

SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
SQLALCHEMY_TRACK_MODIFICATIONS = False
SECRET_KEY = os.getenv("SECRET_KEY", "change_this_key")
