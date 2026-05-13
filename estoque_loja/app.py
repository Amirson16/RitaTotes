import pymysql
pymysql.install_as_MySQLdb()

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_mysqldb import MySQL
import bcrypt
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
# Chave mestra para garantir a segurança das sessões
app.secret_key = 'rita_totes_2026_final_v1'

mysql = MySQL(app)

# --- NAVEGAÇÃO (ROTAS DE INTERFACE) ---

@app.route('/')
def index():
    """Renderiza a página principal de login."""
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Finaliza a sessão do usuário e limpa os dados."""
    session.clear()
    return redirect(url_for('index'))

@app.route('/esqueci_senha')
def esqueci_senha_page():
    """Renderiza a página de recuperação de senha."""
    return render_template('esqueci_senha.html')

@app.route('/estoque')
def estoque_page():
    """Acessa a página de gestão de estoque (Exige login)."""
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('estoque_produtos.html')

@app.route('/caixa')
def caixa_page():
    """Acessa a página do PDV/Caixa (Exige login)."""
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('caixa.html')

@app.route('/vendas')
def vendas_page():
    """Acessa o relatório de histórico de vendas (Exige login)."""
    if not session.get('user_id'): return redirect(url_for('index'))
    return render_template('relatorio_vendas.html')

# --- API E LÓGICA DE DADOS ---

@app.route('/login', methods=['POST'])
def login():
    """Autentica o usuário comparando o hash da senha no banco."""
    try:
        dados = request.get_json()
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, senha_hash FROM usuarios WHERE login = %s", (dados.get('username'),))
        user = cur.fetchone()
        cur.close()
        if user and bcrypt.checkpw(dados.get('password').encode('utf-8'), user[1].encode('utf-8')):
            session['user_id'] = user[0]
            return jsonify({"success": True})
        return jsonify({"success": False, "mensagem": "Usuário ou senha inválidos"}), 401
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/produtos', methods=['GET'])
def listar_produtos():
    """Retorna apenas produtos com status ativo = 1."""
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, nome, preco, quantidade FROM produtos WHERE ativo = 1")
    produtos = cur.fetchall()
    cur.close()
    return jsonify([{'id': p[0], 'nome': p[1], 'preco': float(p[2]), 'quantidade': p[3]} for p in produtos])

@app.route('/cadastrar_produto', methods=['POST'])
def cadastrar_produto():
    """Insere um novo produto no catálogo."""
    try:
        dados = request.get_json()
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO produtos (nome, preco, quantidade, ativo) VALUES (%s, %s, %s, 1)",
                   (dados['nome'], dados['preco'], dados['quantidade']))
        mysql.connection.commit()
        cur.close()
        return jsonify({"success": True, "mensagem": "Produto cadastrado!"})
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/atualizar_estoque', methods=['POST'])
def atualizar_estoque():
    """Aumenta ou diminui o estoque manualmente (+/-)."""
    try:
        dados = request.get_json()
        cur = mysql.connection.cursor()
        cur.execute("UPDATE produtos SET quantidade = quantidade + %s WHERE id = %s", 
                   (dados['quantidade'], dados['id']))
        mysql.connection.commit()
        cur.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/inativar_produto', methods=['POST'])
def inativar_produto():
    """Realiza a remoção lógica do produto (ajusta ativo para 0)."""
    try:
        dados = request.get_json()
        cur = mysql.connection.cursor()
        cur.execute("UPDATE produtos SET ativo = 0 WHERE id = %s", (dados['id'],))
        mysql.connection.commit()
        cur.close()
        return jsonify({"success": True, "mensagem": "Produto removido!"})
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/finalizar_venda', methods=['POST'])
def finalizar_venda():
    """Registra a venda e abate o estoque. Usa id_venda automático."""
    u_id = session.get('user_id')
    if not u_id: return jsonify({"success": False, "mensagem": "Sessão expirada"}), 401
    try:
        dados = request.get_json()
        carrinho = dados.get('carrinho', [])
        total_venda = dados.get('total', 0)
        cur = mysql.connection.cursor()
        
        # id_venda é gerado pelo AUTO_INCREMENT, id recebe o u_id (vendedor)
        cur.execute("INSERT INTO vendas (total, id) VALUES (%s, %s)", (total_venda, u_id))
        v_id_gerado = cur.lastrowid 
        
        for item in carrinho:
            cur.execute("INSERT INTO itens_venda (venda_id, produto_id, quantidade, preco_unitario) VALUES (%s, %s, %s, %s)",
                        (v_id_gerado, item['id'], item['quantidade'], item['preco']))
            cur.execute("UPDATE produtos SET quantidade = quantidade - %s WHERE id = %s", (item['quantidade'], item['id']))
            
        mysql.connection.commit()
        cur.close()
        return jsonify({"success": True, "mensagem": f"Venda #{v_id_gerado} concluída!"})
    except Exception as e:
        if mysql.connection: mysql.connection.rollback()
        return jsonify({"success": False, "mensagem": str(e)}), 500

@app.route('/historico_vendas', methods=['GET'])
def historico_vendas():
    """Gera relatório consolidado para a página de vendas."""
    try:
        cur = mysql.connection.cursor()
        query = """
            SELECT v.id_venda, v.data_venda, v.total, u.login,
            GROUP_CONCAT(CONCAT(iv.quantidade, 'x ', p.nome) SEPARATOR ', ')
            FROM vendas v
            JOIN usuarios u ON v.id = u.id 
            JOIN itens_venda iv ON v.id_venda = iv.venda_id
            JOIN produtos p ON iv.produto_id = p.id
            GROUP BY v.id_venda ORDER BY v.data_venda DESC
        """
        cur.execute(query)
        vendas = cur.fetchall()
        cur.close()
        return jsonify([{'id': v[0], 'data': v[1].strftime('%d/%m/%Y %H:%M'), 'total': float(v[2]), 'vendedor': v[3], 'itens': v[4]} for v in vendas])
    except Exception as e:
        return jsonify({"success": False, "mensagem": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)