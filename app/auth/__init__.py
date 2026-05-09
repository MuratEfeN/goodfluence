from flask import Blueprint

bp = Blueprint('auth', __name__)

# Routes dosyasını Blueprint tanımlandıktan SONRA import ediyoruz
# Bu, dögüsel import hatasını (circular import) önler.
from app.auth import routes