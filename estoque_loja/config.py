import os

class Config:
    # Banco de Dados
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = '' # Coloque a senha do seu banco aqui
    MYSQL_DB = 'rita_totes'

    # E-mail (O sistema precisa desses nomes exatos)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'netaogogo@gmail.com' # Email que vai enviar
    MAIL_PASSWORD = 'ehguzpizkqcuhsgm'    # Senha de aplicativo do Google
    
    # Segurança (Resolve o erro da imagem cfa61d)
    SECRET_KEY = 'ceprom007'