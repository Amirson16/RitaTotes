import pymysql
pymysql.install_as_MySQLdb()

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_mysqldb import MySQL
import bcrypt
import random
import string
from flask_mail import Mail, Message
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Secret Key para funcionamento das sessões
app.secret_key = 'rita_totes_final_mestra_2026'

mysql = MySQL(app)
mail = Mail(app)

# --- NAVEGAÇÃO ---
@app.route('/')
def index():
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/esqueci_senha')
def esqueci_senha_page():
    return render_template('esqueci_senha.html')

@app.route('/estoque')
def estoque_page():
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('estoque_produtos.html')

@app.route('/caixa')
def caixa_page():
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('caixa.html')

@app.route('/vendas')
def vendas_page():
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('relatorio_vendas.html')

# --- AUTENTICAÇÃO ---
@app.route('/login', methods=['POST'])
def login():
    try:
        dados = request.get_json()
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, senha_hash FROM usuarios WHERE login = %s", (dados.get('username'),))
        user = cur.fetchone()
        cur.close()
        if user and bcrypt.checkpw(dados.get('password').encode('utf-8'), user[1].encode('utf-8')):
            session['user_id'] = user[0]
            return jsonify({"success": True})
        return jsonify({"success": False, "mensagem": "Login inválido"}), 401
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

# --- HISTÓRICO DE VENDAS (Ajustado para coluna 'id' do usuário) ---
@app.route('/historico_vendas', methods=['GET'])
def historico_vendas():
    if not session.get('user_id'): return jsonify([]), 401
    cur = mysql.connection.cursor()
    # Query unindo vendas com o login do usuário baseado na coluna 'id' de vendas
    query = """
        SELECT 
            v.id AS venda_id, v.data_venda, v.total, u.login AS vendedor,
            GROUP_CONCAT(CONCAT(iv.quantidade, 'x ', p.nome) SEPARATOR ', ') AS produtos
        FROM vendas v
        JOIN usuarios u ON v.id = u.id 
        JOIN itens_venda iv ON v.id = iv.venda_id
        JOIN produtos p ON iv.produto_id = p.id
        GROUP BY v.id ORDER BY v.data_venda DESC
    """
    cur.execute(query)
    vendas = cur.fetchall()
    cur.close()
    return jsonify([{
        'id': v[0], 'data': v[1].strftime('%d/%m/%Y %H:%M'),
        'total': float(v[2]), 'vendedor': v[3], 'itens': v[4]
    } for v in vendas])

# --- FINALIZAR VENDA (Coluna 'id' do usuário) ---
@app.route('/finalizar_venda', methods=['POST'])
def finalizar_venda():
    u_id = session.get('user_id')
    if not u_id: return jsonify({"success": False}), 401
    try:
        dados = request.get_json()
        carrinho = dados.get('carrinho', [])
        total_venda = dados.get('total', 0)
        cur = mysql.connection.cursor()
        
        # INSERT usando colunas 'total' e 'id' (vendedor)
        cur.execute("INSERT INTO vendas (total, id) VALUES (%s, %s)", (total_venda, u_id))
        v_id = cur.lastrowid
        
        for i in carrinho:
            cur.execute("INSERT INTO itens_venda (venda_id, produto_id, quantidade, preco_unitario) VALUES (%s, %s, %s, %s)",
                        (v_id, i['id'], i['quantidade'], i['preco']))
            cur.execute("UPDATE produtos SET quantidade = quantidade - %s WHERE id = %s", (i['quantidade'], i['id']))
            
        mysql.connection.commit()
        cur.close()
        return jsonify({"success": True, "mensagem": f"Venda #{v_id} concluída!"})
    except Exception as e:
        if mysql.connection: mysql.connection.rollback()
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/produtos', methods=['GET'])
def listar_produtos():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, nome, preco, quantidade FROM produtos WHERE ativo = 1")
    produtos = cur.fetchall()
    cur.close()
    return jsonify([{'codigo': p[0], 'nome': p[1], 'preco': float(p[2]), 'quantidade': p[3]} for p in produtos])

if __name__ == '__main__':
    app.run(debug=True)