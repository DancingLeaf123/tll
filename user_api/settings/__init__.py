from datetime import datetime, timedelta

JWT_SECRET_KEY = "yeahz_secret_key_abcdef_12345678_xyz_2024"
JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=10)
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=15)

SERVER_HOST = '0.0.0.0'
SERVER_PORT = 8000

