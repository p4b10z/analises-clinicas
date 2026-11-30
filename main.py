
import os
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

import flask_login
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import func
from werkzeug.utils import secure_filename

from db import db

from models.Exame_model import Exame
from models.Usuario_model import Usuario
from models.Paciente_model import Paciente
from models.Funcionario_model import Funcionario
from models.Coletas_model import Coleta
from models.SolicitacaoExame_model import (
    SolicitacaoExame,
    ItemSolicitacao,
    ResultadoExame,
)


# ============================================================
# 1. APLICAÇÃO E CONFIGURAÇÃO DO BANCO
# ============================================================

app = Flask(__name__)

# Chave secreta
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "chave-insegura-apenas-para-desenvolvimento"
)

# Detecta ambiente de produção na Vercel
EM_VERCEL = bool(os.environ.get("VERCEL"))

if EM_VERCEL:

    # --------------------------------------------------------
    # TURSO - PRODUÇÃO
    # --------------------------------------------------------

    TURSO_DATABASE_URL = os.environ.get("TURSO_DATABASE_URL")
    TURSO_AUTH_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")

    if not TURSO_DATABASE_URL:
        raise RuntimeError(
            "A variável TURSO_DATABASE_URL não foi configurada."
        )

    if not TURSO_AUTH_TOKEN:
        raise RuntimeError(
            "A variável TURSO_AUTH_TOKEN não foi configurada."
        )

    TURSO_HOST = TURSO_DATABASE_URL.strip()

    for prefix in ("libsql://", "https://", "http://"):
        if TURSO_HOST.startswith(prefix):
            TURSO_HOST = TURSO_HOST[len(prefix):]
            break

    TURSO_HOST = TURSO_HOST.rstrip("/")

    if not TURSO_HOST:
        raise RuntimeError(
            "TURSO_DATABASE_URL está vazia ou inválida."
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"sqlite+libsql://{TURSO_HOST}?secure=true"
    )

    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "connect_args": {
            "auth_token": TURSO_AUTH_TOKEN,
        },
        "pool_pre_ping": True,
    }

else:

    # --------------------------------------------------------
    # SQLITE - EXECUÇÃO LOCAL NO WINDOWS
    # --------------------------------------------------------

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///analises_clinicas.db"
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# ============================================================
# 2. CONFIGURAÇÃO DE ARQUIVOS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "static",
    "uploads",
    "usuarios"
)

if not EM_VERCEL:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "gif",
    "webp"
}

db.init_app(app)


# ============================================================
# 3. CONFIGURAÇÃO DO LOGIN
# ============================================================

login_manager = flask_login.LoginManager()
login_manager.init_app(app)

login_manager.login_view = "loguin"

login_manager.login_message = (
    "Por favor, faça login para acessar esta página."
)


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(Usuario, int(user_id))
    except (TypeError, ValueError):
        return None


# ============================================================
# 4. FUNÇÕES AUXILIARES
# ============================================================

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def criar_usuario_padrao():
    """Cria o administrador padrão caso ele ainda não exista."""

    usuario_existente = Usuario.query.filter_by(
        email="admin@admin.com"
    ).first()

    if not usuario_existente:
        usuario = Usuario(
            nome="01",
            email="admin@admin.com",
            senha="123456",
            tipo="admin",
            foto="avatar.jpg",
        )

        db.session.add(usuario)
        db.session.commit()

        print("Usuário admin criado: admin@admin.com")


# ============================================================
# 5. ROTAS BASE
# ============================================================

@app.route("/", methods=["GET", "POST"])
def loguin():

    if flask_login.current_user.is_authenticated:

        if flask_login.current_user.tipo == "paciente":
            return redirect(url_for("paciente_area"))

        return redirect(url_for("dashboard"))

    if request.method == "POST":

        usuario = request.form.get("nome")
        senha = request.form.get("senha")

        user = Usuario.query.filter(
            Usuario.nome == usuario,
            Usuario.senha == senha,
        ).first()

        if user and user.senha == senha:

            flask_login.login_user(user)

            if user.tipo == "paciente":
                return redirect(url_for("paciente_area"))

            next_page = request.args.get("next")

            return (
                redirect(next_page)
                if next_page
                else redirect(url_for("dashboard"))
            )

        return render_template(
            "login.html",
            error="Credenciais inválidas",
        )

    return render_template("login.html")


@app.route("/logout")
@flask_login.login_required
def logout():

    flask_login.logout_user()

    flash(
        "Você foi desconectado com sucesso.",
        "success"
    )

    return redirect(url_for("loguin"))


# ============================================================
# 6. DASHBOARD
# ============================================================

@app.route("/dashboard")
@flask_login.login_required
def dashboard():

    user = flask_login.current_user

    if user.tipo == "paciente":
        return redirect(url_for("paciente_area"))

    visao = request.args.get("visao", user.tipo)

    if user.tipo != "admin":
        visao = user.tipo

    hoje = date.today()

    # Cards
    total_pacientes = Paciente.query.count()

    total_exames = Exame.query.filter_by(
        ativo=True
    ).count()

    solicitacoes_hoje = SolicitacaoExame.query.filter(
        func.date(
            SolicitacaoExame.data_solicitacao
        ) == hoje
    ).count()

    exames_pendentes_coleta = ItemSolicitacao.query.filter_by(
        status="pendente"
    ).count()

    exames_aguardando_resultado = ItemSolicitacao.query.filter_by(
        status="coletado"
    ).count()

    exames_concluidos = ItemSolicitacao.query.filter_by(
        status="concluido"
    ).count()

    # Gráfico Top Exames
    top_exames = (
        db.session.query(
            Exame.nome,
            func.count(ItemSolicitacao.id).label("total"),
        )
        .join(ItemSolicitacao)
        .group_by(Exame.id)
        .order_by(
            func.count(ItemSolicitacao.id).desc()
        )
        .limit(5)
        .all()
    )

    grafico_labels = [
        exame[0] for exame in top_exames
    ]

    grafico_dados = [
        exame[1] for exame in top_exames
    ]

    # Gráfico Status
    status_counts = (
        db.session.query(
            ItemSolicitacao.status,
            func.count(ItemSolicitacao.id),
        )
        .group_by(ItemSolicitacao.status)
        .all()
    )

    status_labels = [
        status[0].capitalize() if status[0] else "Pendente"
        for status in status_counts
    ]

    status_dados = [
        status[1] for status in status_counts
    ]

    # Gráfico Receita - Últimos 6 meses
    receita_meses = []
    labels_meses = []

    for i in range(5, -1, -1):

        d = hoje.replace(day=1) - timedelta(days=i * 30)

        mes_ano = d.strftime("%b/%y")

        total = (
            db.session.query(
                func.sum(SolicitacaoExame.valor_total)
            )
            .filter(
                SolicitacaoExame.status == "concluido",
                func.strftime(
                    "%Y-%m",
                    SolicitacaoExame.data_solicitacao,
                ) == d.strftime("%Y-%m"),
            )
            .scalar()
            or 0.0
        )

        labels_meses.append(mes_ano)
        receita_meses.append(float(total))

    # Atividades
    atividades = (
        SolicitacaoExame.query
        .order_by(
            SolicitacaoExame.data_solicitacao.desc()
        )
        .limit(6)
        .all()
    )

    # Coletas urgentes
    coletas_urgentes = (
        ItemSolicitacao.query
        .join(SolicitacaoExame)
        .filter(
            ItemSolicitacao.status == "pendente",
            SolicitacaoExame.prioridade == "urgente",
        )
        .limit(5)
        .all()
    )

    return render_template(
        "index.html",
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
        coletas_urgentes=coletas_urgentes,
    )


# ============================================================
# 7. PERFIL DO USUÁRIO
# ============================================================

@app.route("/user_profile", methods=["GET", "POST"])
@flask_login.login_required
def user_profile():

    user = flask_login.current_user

    if request.method == "POST":

        form_type = request.form.get("form_type")

        if form_type == "dados_pessoais":

            nome = request.form.get(
                "nome", ""
            ).strip()

            email = request.form.get(
                "email", ""
            ).strip()

            if not nome or not email:

                flash(
                    "Nome e e-mail são obrigatórios.",
                    "warning"
                )

                return redirect(url_for("user_profile"))

            email_existente = Usuario.query.filter(
                Usuario.email == email,
                Usuario.id != user.id,
            ).first()

            if email_existente:

                flash(
                    "Este e-mail já está sendo usado por outra conta.",
                    "warning"
                )

                return redirect(url_for("user_profile"))

            user.nome = nome
            user.email = email

            if user.tipo == "funcionario" and user.funcionario:

                user.funcionario.cargo = request.form.get(
                    "cargo", ""
                ).strip()

                user.funcionario.registro_profissional = request.form.get(
                    "registro_profissional", ""
                ).strip()

            elif user.tipo == "paciente" and user.paciente:

                user.paciente.cpf = request.form.get(
                    "cpf", ""
                ).strip()

                user.paciente.convenio = request.form.get(
                    "convenio", ""
                ).strip()

                user.paciente.alergias = request.form.get(
                    "alergias", ""
                ).strip()

            arquivo = request.files.get("foto")

            if arquivo and arquivo.filename:

                if not allowed_file(arquivo.filename):

                    flash(
                        "Formato de imagem inválido. "
                        "Use PNG, JPG, JPEG, GIF ou WEBP.",
                        "warning"
                    )

                    return redirect(url_for("user_profile"))

                if EM_VERCEL:

                    flash(
                        "O upload de fotos precisa ser conectado "
                        "a um serviço de armazenamento externo "
                        "para funcionar no Vercel. "
                        "Os demais dados podem ser atualizados.",
                        "warning"
                    )

                else:

                    ext = arquivo.filename.rsplit(
                        ".", 1
                    )[1].lower()

                    foto_nome = secure_filename(
                        f"user_{user.id}_{os.urandom(4).hex()}.{ext}"
                    )

                    caminho = os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        foto_nome
                    )

                    arquivo.save(caminho)
                    user.foto = foto_nome

            db.session.commit()

            flash(
                "Dados atualizados com sucesso.",
                "success"
            )

            return redirect(url_for("user_profile"))

        elif form_type == "alterar_senha":

            senha_atual = request.form.get(
                "senha_atual", ""
            )

            nova_senha = request.form.get(
                "nova_senha", ""
            )

            confirmar_senha = request.form.get(
                "confirmar_senha", ""
            )

            if senha_atual != user.senha:

                flash(
                    "Senha atual incorreta.",
                    "danger"
                )

                return redirect(url_for("user_profile"))

            if nova_senha != confirmar_senha:

                flash(
                    "A nova senha e a confirmação não coincidem.",
                    "warning"
                )

                return redirect(url_for("user_profile"))

            if not (6 <= len(nova_senha) <= 25):

                flash(
                    "A nova senha deve ter entre 6 e 25 caracteres.",
                    "warning"
                )

                return redirect(url_for("user_profile"))

            user.senha = nova_senha
            db.session.commit()

            flash(
                "Senha atualizada com sucesso.",
                "success"
            )

            return redirect(url_for("user_profile"))

    return render_template(
        "user_profile.html",
        user=user
    )


# ============================================================
# 8. IMPORTAÇÃO DOS CONTROLLERS
# ============================================================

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


# ============================================================
# 9. EXECUÇÃO LOCAL
# ============================================================

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

        criar_usuario_padrao()

        itens_desatualizados = (
            ItemSolicitacao.query
            .join(SolicitacaoExame)
            .filter(
                SolicitacaoExame.status == "concluido",
                ItemSolicitacao.status != "concluido",
            )
            .all()
        )

        if itens_desatualizados:

            for item in itens_desatualizados:
                item.status = "concluido"

            db.session.commit()

            print(
                f"{len(itens_desatualizados)} item(ns) "
                "sincronizado(s) com a solicitação"
            )

    app.run(debug=True)
