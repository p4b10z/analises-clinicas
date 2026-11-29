from flask import Flask, render_template, request, redirect, url_for, flash, session
import flask_login
import os
from werkzeug.utils import secure_filename
from db import db
from sqlalchemy import func
from datetime import datetime, date

from models.Exame_model import Exame
from models.Usuario_model import Usuario
from models.Paciente_model import Paciente
from models.Funcionario_model import Funcionario
from models.Coletas_model import Coleta
from models.SolicitacaoExame_model import SolicitacaoExame, ItemSolicitacao, ResultadoExame

# 2. Criação do App e Configurações
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.secret_key = 'clinica_analises_segredo'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'usuarios')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

db.init_app(app)

# 3. Configuração do Login
login_manager = flask_login.LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'loguin'
login_manager.login_message = 'Por favor, faça login para acessar esta página.'

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def criar_usuario_padrao():
    if not Usuario.query.filter_by(email='admin@admin.com').first():
        usuario = Usuario(
            nome='Administrador',
            email='admin@admin.com',
            senha='admin123',
            tipo='admin',
            foto='avatar.jpg'
        )
        db.session.add(usuario)
        db.session.commit()
        print('✅ Usuário admin criado: admin@admin.com / admin123')

# 4. Rotas Base
@app.route('/', methods=["GET", "POST"])
def loguin():
    # Se já está logado, manda para a área certa
    if flask_login.current_user.is_authenticated:
        if flask_login.current_user.tipo == 'paciente':
            return redirect(url_for('paciente_area'))
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        usuario = request.form.get('nome')
        senha = request.form.get('senha')
        user = Usuario.query.filter(Usuario.nome == usuario, Usuario.senha == senha).first()
        
        if user and user.senha == senha:
            flask_login.login_user(user)
            
            # REDIRECIONAMENTO INTELIGENTE
            if user.tipo == 'paciente':
                return redirect(url_for('paciente_area'))
                
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            return render_template("login.html", error="Credenciais inválidas")
            
    return render_template('login.html')

@app.route('/logout')
@flask_login.login_required
def logout():
    flask_login.logout_user()
    flash('Você foi desconectado com sucesso.', 'success')
    return redirect(url_for('loguin'))

@app.route('/dashboard')
@flask_login.login_required
def dashboard():
    if flask_login.current_user.tipo == 'paciente':
        return redirect(url_for('paciente_area'))

    # 1. Métricas dos Cards
    # Total de exames cadastrados (ativos)
    total_exames = Exame.query.filter_by(ativo=True).count()
    
    # Total de solicitações (pedidos) feitas hoje
    hoje = date.today()
    solicitacoes_hoje = SolicitacaoExame.query.filter(
        func.date(SolicitacaoExame.data_solicitacao) == hoje
    ).count()

    # Itens (exames) pendentes de coleta
    exames_pendentes_coleta = ItemSolicitacao.query.filter_by(status='pendente').count()

    # Itens (exames) aguardando resultado/laudo
    exames_aguardando_resultado = ItemSolicitacao.query.filter_by(status='coletado').count()

    # 2. Dados para o Gráfico (Top 5 Exames mais solicitados)
    top_exames = db.session.query(
        Exame.nome,
        func.count(ItemSolicitacao.id).label('total')
    ).join(ItemSolicitacao, ItemSolicitacao.exame_id == Exame.id)\
     .group_by(Exame.id)\
     .order_by(func.count(ItemSolicitacao.id).desc())\
     .limit(5).all()

    # Formata para o Chart.js (Labels e Dados)
    grafico_labels = [exame[0] for exame in top_exames]
    grafico_dados = [exame[1] for exame in top_exames]

    # 3. Últimas solicitações (Atividades Recentes)
    atividades = SolicitacaoExame.query.order_by(SolicitacaoExame.data_solicitacao.desc()).limit(5).all()

    return render_template(
        'index.html', 
        user=flask_login.current_user,
        total_exames=total_exames,
        solicitacoes_hoje=solicitacoes_hoje,
        exames_pendentes_coleta=exames_pendentes_coleta,
        exames_aguardando_resultado=exames_aguardando_resultado,
        grafico_labels=grafico_labels,
        grafico_dados=grafico_dados,
        atividades=atividades
    )

@app.route('/user_profile', methods=['GET', 'POST'])
@flask_login.login_required
def user_profile():
    user = flask_login.current_user
    if request.method == 'POST':
        form_type = request.form.get('form_type')
        if form_type == 'dados_pessoais':
            nome = request.form.get('nome', '').strip()
            email = request.form.get('email', '').strip()
            if not nome or not email:
                flash('Nome e e-mail são obrigatórios.', 'warning')
                return redirect(url_for('user_profile'))
            email_existente = Usuario.query.filter(Usuario.email == email, Usuario.id != user.id).first()
            if email_existente:
                flash('Este e-mail já está sendo usado por outra conta.', 'warning')
                return redirect(url_for('user_profile'))
            user.nome = nome
            user.email = email
            if user.tipo == 'funcionario' and user.funcionario:
                user.funcionario.cargo = request.form.get('cargo', '').strip()
                user.funcionario.registro_profissional = request.form.get('registro_profissional', '').strip()
            elif user.tipo == 'paciente' and user.paciente:
                user.paciente.cpf = request.form.get('cpf', '').strip()
                user.paciente.convenio = request.form.get('convenio', '').strip()
                user.paciente.alergias = request.form.get('alergias', '').strip()
            arquivo = request.files.get('foto')
            if arquivo and arquivo.filename:
                if allowed_file(arquivo.filename):
                    ext = arquivo.filename.rsplit('.', 1)[1].lower()
                    foto_nome = secure_filename(f"user_{user.id}_{os.urandom(4).hex()}.{ext}")
                    caminho = os.path.join(app.config['UPLOAD_FOLDER'], foto_nome)
                    arquivo.save(caminho)
                    user.foto = foto_nome
                else:
                    flash('Formato de imagem inválido. Use PNG, JPG, JPEG, GIF ou WEBP.', 'warning')
                    return redirect(url_for('user_profile'))
            db.session.commit()
            flash('Dados atualizados com sucesso.', 'success')
            return redirect(url_for('user_profile'))
        elif form_type == 'alterar_senha':
            senha_atual = request.form.get('senha_atual', '')
            nova_senha = request.form.get('nova_senha', '')
            confirmar_senha = request.form.get('confirmar_senha', '')
            if senha_atual != user.senha:
                flash('Senha atual incorreta.', 'danger')
                return redirect(url_for('user_profile'))
            if nova_senha != confirmar_senha:
                flash('A nova senha e a confirmação não coincidem.', 'warning')
                return redirect(url_for('user_profile'))
            if not (6 <= len(nova_senha) <= 25):
                flash('A nova senha deve ter entre 6 e 25 caracteres.', 'warning')
                return redirect(url_for('user_profile'))
            user.senha = nova_senha
            db.session.commit()
            flash('Senha atualizada com sucesso.', 'success')
            return redirect(url_for('user_profile'))
    return render_template('user_profile.html', user=user)


# 5. IMPORTAÇÃO DOS CONTROLLERS (SEMPRE NO FINAL)
from controllers.Exames_controller import *
from controllers.Solicitacoes_controller import *
from controllers.usuarios_controller import *
from controllers.paciente_controller import *
from controllers.Funcionarios_controller import * 
from controllers.Relatorios_controller import *
from controllers.relatorio_exames_controller import *
from controllers.Coletas_controller import *
from controllers.Analises_controller import *
from controllers.Paciente_area_controller import *


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        criar_usuario_padrao()

        itens_desatualizados = (
            ItemSolicitacao.query
            .join(SolicitacaoExame)
            .filter(
                SolicitacaoExame.status == 'concluido',
                ItemSolicitacao.status != 'concluido'
            )
            .all()
        )
        if itens_desatualizados:
            for item in itens_desatualizados:
                item.status = 'concluido'
            db.session.commit()
            print(f"✅ {len(itens_desatualizados)} item(ns) sincronizado(s) com a solicitação")

    app.run(debug=True)