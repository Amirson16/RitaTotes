from flask import Flask
from flask_mysqldb import MySQL
import bcrypt
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
mysql = MySQL(app)

def preparar_banco():
    with app.app_context():
        # Criptografa a senha '123'
        senha_hash = bcrypt.hashpw("123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        cur = mysql.connection.cursor()
        # Remove a rita antiga se existir
        cur.execute("DELETE FROM usuarios WHERE email = 'rita@loja.com'")
        # Insere a nova
        cur.execute("INSERT INTO usuarios (nome, email, senha, nivel_acesso_id) VALUES (%s, %s, %s, %s)", 
                    ('Rita', 'rita@loja.com', senha_hash, 1))
        mysql.connection.commit()
        cur.close()
        print("Sucesso! Usuário 'rita@loja.com' criado com senha '123'.")

if __name__ == '__main__':
    preparar_banco()