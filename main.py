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
            nome='01',
            email='admin@admin.com',
            senha='123456',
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

from datetime import datetime, date, time, timedelta
from sqlalchemy import func

@app.route('/dashboard')
@flask_login.login_required
def dashboard():
    from datetime import date, timedelta
    from sqlalchemy import func
    from models.Paciente_model import Paciente
    from models.Coletas_model import Coleta

    user = flask_login.current_user

    if user.tipo == 'paciente':
        return redirect(url_for('paciente_area'))

    visao = request.args.get('visao', user.tipo)
    if user.tipo != 'admin':
        visao = user.tipo

    hoje = date.today()

    # 1. Cards
    total_pacientes = Paciente.query.count()
    total_exames = Exame.query.filter_by(ativo=True).count()
    solicitacoes_hoje = SolicitacaoExame.query.filter(
        func.date(SolicitacaoExame.data_solicitacao) == hoje
    ).count()
    
    exames_pendentes_coleta = ItemSolicitacao.query.filter_by(status='pendente').count()
    exames_aguardando_resultado = ItemSolicitacao.query.filter_by(status='coletado').count()
    exames_concluidos = ItemSolicitacao.query.filter_by(status='concluido').count()

    # 2. Gráfico Top Exames
    top_exames = db.session.query(
        Exame.nome,
        func.count(ItemSolicitacao.id).label('total')
    ).join(ItemSolicitacao).group_by(Exame.id).order_by(func.count(ItemSolicitacao.id).desc()).limit(5).all()
    
    grafico_labels = [exame[0] for exame in top_exames]
    grafico_dados = [exame[1] for exame in top_exames]

    # 3. Gráfico Status (Donut)
    status_counts = db.session.query(
        ItemSolicitacao.status, 
        func.count(ItemSolicitacao.id)
    ).group_by(ItemSolicitacao.status).all()
    
    status_labels = [s[0].capitalize() if s[0] else 'Pendente' for s in status_counts]
    status_dados = [s[1] for s in status_counts]

    # 4. Gráfico Receita (Últimos 6 meses)
    receita_meses = []
    labels_meses = []
    for i in range(5, -1, -1):
        d = hoje.replace(day=1) - timedelta(days=i*30)
        mes_ano = d.strftime('%b/%y')
        total = db.session.query(func.sum(SolicitacaoExame.valor_total)).filter(
            SolicitacaoExame.status == 'concluido',
            func.strftime('%Y-%m', SolicitacaoExame.data_solicitacao) == d.strftime('%Y-%m')
        ).scalar() or 0.0
        labels_meses.append(mes_ano)
        receita_meses.append(float(total))

    # 5. Listas
    atividades = SolicitacaoExame.query.order_by(SolicitacaoExame.data_solicitacao.desc()).limit(6).all()
    
    coletas_urgentes = ItemSolicitacao.query.join(SolicitacaoExame).filter(
        ItemSolicitacao.status == 'pendente',
        SolicitacaoExame.prioridade == 'urgente'
    ).limit(5).all()

    return render_template(
        'index.html', 
        user=user, 
        visao=visao,
        total_pacientes=total_pacientes,
        total_exames=total_exames,
        solicitacoes_hoje=solicitacoes_hoje,
        exames_pendentes_coleta=exames_pendentes_coleta,
        exames_aguardando_resultado=exames_aguardando_resultado,
        exames_concluidos=exames_concluidos,
        grafico_labels=grafico_labels,
        grafico_dados=grafico_dados,
        status_labels=status_labels,
        status_dados=status_dados,
        labels_meses=labels_meses,
        receita_meses=receita_meses,
        atividades=atividades,
        coletas_urgentes=coletas_urgentes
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