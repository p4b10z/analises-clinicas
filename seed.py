
import os
import random
import hashlib
import requests

from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, datetime, timedelta

from flask import Flask
from db import db

# Modelos
from models.Usuario_model import Usuario
from models.Paciente_model import Paciente
from models.Funcionario_model import Funcionario
from models.Exame_model import Exame
from models.SolicitacaoExame_model import (
    SolicitacaoExame,
    ItemSolicitacao,
    ResultadoExame,
)
from models.Coletas_model import Coleta


# ==========================================================
# CONFIGURAÇÕES
# ==========================================================

QTD_PACIENTES = 50
QTD_EXAMES = 30
QTD_SOLICITACOES = 100

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

PASTA_FOTOS = os.path.join(
    BASE_DIR,
    "static",
    "uploads",
    "usuarios"
)

# Não apaga o banco existente.
# Só habilite se realmente quiser reconstruir toda a base.
RESETAR_BANCO = False

URL_RANDOM_USER = "https://randomuser.me/api/"

random.seed()


# ==========================================================
# CONFIGURAÇÃO DO FLASK E BANCO
# ==========================================================

def criar_aplicacao():

    pasta_instance = os.path.join(BASE_DIR, "instance")

    os.makedirs(pasta_instance, exist_ok=True)
    os.makedirs(PASTA_FOTOS, exist_ok=True)

    app = Flask(
        __name__,
        instance_path=pasta_instance,
        instance_relative_config=True
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    return app


# ==========================================================
# FOTOGRAFIAS REAIS
# ==========================================================

def nome_arquivo_foto(identificador):

    codigo = hashlib.md5(
        identificador.encode("utf-8")
    ).hexdigest()[:16]

    return f"perfil_{codigo}.jpg"


def baixar_imagem(url, destino):

    try:

        if os.path.exists(destino):
            return True

        resposta = requests.get(
            url,
            timeout=20,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        resposta.raise_for_status()

        if not resposta.headers.get(
            "Content-Type", ""
        ).startswith("image/"):
            return False

        temporario = destino + ".tmp"

        with open(temporario, "wb") as arquivo:
            arquivo.write(resposta.content)

        os.replace(temporario, destino)

        return True

    except Exception as erro:

        print(f"⚠️ Erro ao baixar imagem: {erro}")

        return False


def baixar_fotos_usuarios(emails):

    """
    Busca fotografias reais no Random User Generator.

    As fotos são baixadas para o computador e utilizadas
    localmente pelo sistema.
    """

    usuarios_sem_foto = []

    for email in emails:

        usuario = Usuario.query.filter_by(
            email=email
        ).first()

        if not usuario:
            continue

        if usuario.foto:
            caminho_atual = os.path.join(
                PASTA_FOTOS,
                usuario.foto
            )

            if os.path.exists(caminho_atual):
                continue

        arquivo = nome_arquivo_foto(email)

        caminho = os.path.join(
            PASTA_FOTOS,
            arquivo
        )

        if os.path.exists(caminho):
            usuario.foto = arquivo
            continue

        usuarios_sem_foto.append(
            (usuario, arquivo, caminho)
        )

    if not usuarios_sem_foto:
        print("📸 Todos os perfis já possuem fotografias.")
        return

    print(
        f"📸 Buscando {len(usuarios_sem_foto)} fotografias reais..."
    )

    try:

        resposta = requests.get(
            URL_RANDOM_USER,
            params={
                "results": len(usuarios_sem_foto),
                "inc": "picture"
            },
            timeout=30
        )

        resposta.raise_for_status()

        dados = resposta.json().get("results", [])

    except Exception as erro:

        print(f"⚠️ Não foi possível consultar as fotos: {erro}")
        return

    tarefas = []

    for usuario, arquivo, caminho in usuarios_sem_foto:

        if not dados:
            break

        pessoa = dados.pop(0)

        foto_url = pessoa.get(
            "picture", {}
        ).get("large")

        if foto_url:

            tarefas.append(
                (usuario, arquivo, caminho, foto_url)
            )

    def processar_foto(tarefa):

        usuario, arquivo, caminho, url = tarefa

        sucesso = baixar_imagem(
            url,
            caminho
        )

        if sucesso:

            usuario.foto = arquivo

            return True

        return False

    sucessos = 0

    with ThreadPoolExecutor(max_workers=8) as executor:

        resultados = executor.map(
            processar_foto,
            tarefas
        )

        for resultado in resultados:

            if resultado:
                sucessos += 1

    db.session.commit()

    print(
        f"✅ {sucessos} fotografias baixadas e armazenadas."
    )

    if sucessos < len(usuarios_sem_foto):

        print(
            "⚠️ Alguns perfis ficaram sem foto. "
            "Você poderá executar o seed novamente."
        )


# ==========================================================
# DADOS AUXILIARES
# ==========================================================

NOMES_MASCULINOS = [
    "João", "Pedro", "Lucas", "Gabriel",
    "Matheus", "Rafael", "Bruno", "Felipe",
    "Diego", "Thiago", "André", "Gustavo",
    "Leonardo", "Henrique", "Vinícius",
    "Eduardo", "Daniel", "Caio", "Arthur"
]

NOMES_FEMININOS = [
    "Maria", "Ana", "Juliana", "Fernanda",
    "Camila", "Letícia", "Beatriz", "Larissa",
    "Mariana", "Gabriela", "Amanda", "Isabela",
    "Carolina", "Bianca", "Natália",
    "Vitória", "Laura", "Sofia", "Clara"
]

SOBRENOMES = [
    "Silva", "Santos", "Oliveira", "Souza",
    "Lima", "Pereira", "Costa", "Rodrigues",
    "Almeida", "Nascimento", "Ferreira",
    "Carvalho", "Gomes", "Ribeiro", "Martins",
    "Araújo", "Barbosa", "Mendes"
]

CONVENIOS = [
    "Unimed",
    "Bradesco Saúde",
    "SulAmérica",
    "Amil",
    "Particular",
    "Hapvida",
    "NotreDame"
]


def gerar_nome():

    nome = random.choice(
        NOMES_MASCULINOS + NOMES_FEMININOS
    )

    sobrenome = random.choice(SOBRENOMES)
    sobrenome2 = random.choice(SOBRENOMES)

    return f"{nome} {sobrenome} {sobrenome2}"


def gerar_cpf():

    numeros = "".join(
        str(random.randint(0, 9))
        for _ in range(11)
    )

    return (
        f"{numeros[:3]}."
        f"{numeros[3:6]}."
        f"{numeros[6:9]}-"
        f"{numeros[9:]}"
    )


def gerar_data_nascimento():

    inicio = date(1950, 1, 1)
    fim = date(2005, 12, 31)

    dias = (fim - inicio).days

    nascimento = inicio + timedelta(
        days=random.randint(0, dias)
    )

    return nascimento.strftime("%d/%m/%Y")


def gerar_data_contratacao():

    inicio = date(2015, 1, 1)
    fim = date.today()

    dias = (fim - inicio).days

    contratacao = inicio + timedelta(
        days=random.randint(0, dias)
    )

    return contratacao.strftime("%d/%m/%Y")


# ==========================================================
# CRIAÇÃO DO ADMINISTRADOR
# ==========================================================

def criar_admin():

    admin = Usuario.query.filter_by(
        email="admin@admin.com"
    ).first()

    if admin:

        print("ℹ️ Administrador já existe.")

        return admin

    admin = Usuario(
        nome="Administrador",
        email="admin@admin.com",
        senha="admin123",
        tipo="admin",
        foto=None
    )

    db.session.add(admin)
    db.session.commit()

    print("✅ Administrador criado.")

    return admin


# ==========================================================
# CRIAÇÃO DOS PACIENTES
# ==========================================================

def criar_pacientes():

    print("\n👥 Criando pacientes...")

    criados = 0

    for i in range(QTD_PACIENTES):

        email = f"paciente{i}@test.com"

        usuario = Usuario.query.filter_by(
            email=email
        ).first()

        if not usuario:

            usuario = Usuario(
                nome=gerar_nome(),
                email=email,
                senha="123456",
                tipo="paciente",
                foto=None
            )

            db.session.add(usuario)
            db.session.flush()

            criados += 1

        paciente = Paciente.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not paciente:

            paciente = Paciente(
                usuario_id=usuario.id,
                data_nascimento=gerar_data_nascimento(),
                cpf=gerar_cpf(),
                convenio=random.choice(CONVENIOS)
            )

            db.session.add(paciente)

    db.session.commit()

    print(f"✅ {criados} usuários de pacientes criados.")


# ==========================================================
# CRIAÇÃO DOS FUNCIONÁRIOS
# ==========================================================

FUNCIONARIOS = [

    {
        "nome": "Juliana Recepção",
        "email": "juliana@lab.com",
        "tipo": "recepcionista",
        "cargo": "Recepcionista"
    },

    {
        "nome": "Amanda Recepção",
        "email": "amanda@lab.com",
        "tipo": "recepcionista",
        "cargo": "Recepcionista"
    },

    {
        "nome": "Carlos Técnico",
        "email": "carlos.tecnico@lab.com",
        "tipo": "tecnico",
        "cargo": "Técnico de Coleta"
    },

    {
        "nome": "Roberto Técnico",
        "email": "roberto.tecnico@lab.com",
        "tipo": "tecnico",
        "cargo": "Técnico de Coleta"
    },

    {
        "nome": "Luciana Técnica",
        "email": "luciana.tecnico@lab.com",
        "tipo": "tecnico",
        "cargo": "Técnico de Enfermagem"
    },

    {
        "nome": "Dr. Roberto Almeida",
        "email": "roberto@lab.com",
        "tipo": "analista",
        "cargo": "Biomédico"
    },

    {
        "nome": "Dra. Fernanda Costa",
        "email": "fernanda@lab.com",
        "tipo": "analista",
        "cargo": "Farmacêutica"
    },

    {
        "nome": "Dr. Ricardo",
        "email": "ricardo@lab.com",
        "tipo": "analista",
        "cargo": "Bioquímico"
    },

    {
        "nome": "Dra. Patrícia",
        "email": "patricia@lab.com",
        "tipo": "analista",
        "cargo": "Biomédica"
    }
]


def criar_funcionarios():

    print("\n🧑‍💼 Criando funcionários...")

    criados = 0

    for dados in FUNCIONARIOS:

        usuario = Usuario.query.filter_by(
            email=dados["email"]
        ).first()

        if not usuario:

            usuario = Usuario(
                nome=dados["nome"],
                email=dados["email"],
                senha="123456",
                tipo=dados["tipo"],
                foto=None
            )

            db.session.add(usuario)
            db.session.flush()

            criados += 1

        funcionario = Funcionario.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not funcionario:

            funcionario = Funcionario(
                usuario_id=usuario.id,
                cargo=dados["cargo"],
                salario=f"{random.randint(2500, 9000)}.00",
                data_contratacao=gerar_data_contratacao(),
                registro_profissional=(
                    f"REG-{random.randint(10000, 99999)}"
                )
            )

            db.session.add(funcionario)

    db.session.commit()

    print(f"✅ {criados} funcionários criados.")


# ==========================================================
# CRIAÇÃO DOS EXAMES
# ==========================================================

EXAMES_BASE = [
    "Hemograma Completo",
    "Glicemia",
    "Colesterol Total",
    "Triglicerídeos",
    "Vitamina D",
    "TSH",
    "EAS",
    "Urocultura",
    "PCR",
    "Coagulograma",
    "Ferritina",
    "Ácido Úrico",
    "Ureia",
    "Creatinina",
    "TGO",
    "TGP",
    "HDL",
    "LDL",
    "Hemoglobina Glicada",
    "T4 Livre",
    "Vitamina B12",
    "Bilirrubina",
    "Sódio",
    "Potássio",
    "Cálcio",
    "Magnésio",
    "Fosfatase Alcalina",
    "Gama GT",
    "VDRL",
    "Beta HCG"
]

CATEGORIAS = [
    "Hematologia",
    "Bioquímica",
    "Endocrinologia",
    "Urinálise",
    "Microbiologia",
    "Imunologia"
]


def criar_exames():

    print("\n🧪 Criando exames...")

    criados = 0

    nomes_existentes = {
        exame.nome
        for exame in Exame.query.all()
    }

    codigos_existentes = {
        exame.codigo
        for exame in Exame.query.all()
    }

    for i, nome in enumerate(EXAMES_BASE[:QTD_EXAMES]):

        codigo = f"EXM-{i:03d}"

        if nome in nomes_existentes or codigo in codigos_existentes:
            continue

        exame = Exame(
            categoria=random.choice(CATEGORIAS),
            nome=nome,
            codigo=codigo,
            descricao=f"Exame laboratorial de {nome.lower()}.",
            valor_referencia=(
                f"{random.randint(10, 100)}-"
                f"{random.randint(101, 200)}"
            ),
            unidade_medida=random.choice([
                "mg/dL",
                "g/dL",
                "U/L",
                "ng/mL",
                "mUI/L",
                "-"
            ]),
            preco=round(
                random.uniform(20, 250),
                2
            ),
            tempo_resultado=f"{random.randint(1, 72)}h",
            preparo_necessario=random.choice([
                "Jejum de 8h",
                "Sem preparo",
                "Jejum de 4h"
            ]),
            ativo=True
        )

        db.session.add(exame)

        nomes_existentes.add(nome)
        codigos_existentes.add(codigo)

        criados += 1

    db.session.commit()

    print(f"✅ {criados} exames criados.")


# ==========================================================
# SOLICITAÇÕES, COLETAS E RESULTADOS
# ==========================================================

def criar_solicitacoes():

    print("\n📋 Criando solicitações...")

    pacientes = Paciente.query.all()
    exames = Exame.query.all()

    recepcionistas = Usuario.query.filter_by(
        tipo="recepcionista"
    ).all()

    tecnicos = Usuario.query.filter_by(
        tipo="tecnico"
    ).all()

    analistas = Usuario.query.filter_by(
        tipo="analista"
    ).all()

    admin = Usuario.query.filter_by(
        tipo="admin"
    ).first()

    if not pacientes or not exames:
        print("⚠️ Não existem pacientes ou exames suficientes.")
        return

    if not admin:
        print("⚠️ Administrador não encontrado.")
        return

    if not recepcionistas:
        recepcionistas = [admin]

    if not tecnicos:
        tecnicos = [admin]

    if not analistas:
        analistas = [admin]

    existentes = SolicitacaoExame.query.count()

    faltantes = max(
        0,
        QTD_SOLICITACOES - existentes
    )

    print(f"⏳ Solicitações que serão criadas: {faltantes}")

    if faltantes == 0:
        print("ℹ️ A quantidade de solicitações já foi atingida.")
        return

    status_possiveis = [
        "pendente",
        "coletado",
        "concluido",
        "cancelado"
    ]

    for i in range(faltantes):

        paciente = random.choice(pacientes)

        recepcionista = random.choice(recepcionistas)
        tecnico = random.choice(tecnicos)
        analista = random.choice(analistas)

        status = random.choices(
            status_possiveis,
            weights=[25, 20, 45, 10],
            k=1
        )[0]

        dias_atras = random.randint(1, 60)

        data_agendada = (
            date.today() - timedelta(days=dias_atras)
        )

        solicitacao = SolicitacaoExame(
            paciente_id=paciente.id,
            recepcionista_id=recepcionista.id,
            data_agendada=data_agendada,
            hora_agendada=time(
                random.randint(7, 17),
                random.choice([0, 15, 30, 45])
            ),
            data_solicitacao=(
                datetime.now() - timedelta(days=dias_atras + 1)
            ),
            prioridade=random.choices(
                ["normal", "urgente"],
                weights=[85, 15],
                k=1
            )[0],
            status=status,
            observacoes=""
        )

        db.session.add(solicitacao)
        db.session.flush()

        coleta = None

        if status in ["coletado", "concluido"]:

            coleta = Coleta(
                solicitacao_id=solicitacao.id,
                tecnico_id=tecnico.id,
                tipo_material=random.choice([
                    "Sangue",
                    "Urina",
                    "Fezes"
                ]),
                status="realizada",
                data_coleta=(
                    datetime.now() - timedelta(days=dias_atras)
                )
            )

            db.session.add(coleta)
            db.session.flush()

        total = 0

        qtd_exames = random.randint(
            1,
            min(4, len(exames))
        )

        exames_sorteados = random.sample(
            exames,
            qtd_exames
        )

        for exame in exames_sorteados:

            item_status = (
                status
                if status in ["coletado", "concluido"]
                else "pendente"
            )

            item = ItemSolicitacao(
                solicitacao_id=solicitacao.id,
                exame_id=exame.id,
                valor=exame.preco or 0,
                status=item_status,
                coleta_id=coleta.id if coleta else None
            )

            db.session.add(item)
            db.session.flush()

            if status == "concluido":

                resultado = ResultadoExame(
                    item_solicitacao_id=item.id,
                    analista_id=analista.id,
                    valor_obtido=str(
                        round(random.uniform(10, 200), 1)
                    ),
                    parecer=random.choices(
                        [
                            "normal",
                            "alterado",
                            "critico"
                        ],
                        weights=[80, 17, 3],
                        k=1
                    )[0],
                    observacoes=(
                        "Resultado fictício gerado automaticamente "
                        "para fins de demonstração."
                    )
                )

                db.session.add(resultado)

            total += float(exame.preco or 0)

        solicitacao.valor_total = round(total, 2)

    db.session.commit()

    print(f"✅ {faltantes} solicitações criadas.")


# ==========================================================
# RESUMO FINAL
# ==========================================================

def mostrar_resumo():

    print("\n")
    print("=" * 55)
    print("       BANCO DE DADOS - LABORATÓRIO")
    print("=" * 55)

    print(f"👤 Usuários: {Usuario.query.count()}")
    print(f"👥 Pacientes: {Paciente.query.count()}")
    print(f"🧑‍💼 Funcionários: {Funcionario.query.count()}")
    print(f"🧪 Exames: {Exame.query.count()}")
    print(f"📋 Solicitações: {SolicitacaoExame.query.count()}")
    print(f"📝 Itens: {ItemSolicitacao.query.count()}")
    print(f"🩸 Coletas: {Coleta.query.count()}")
    print(f"📊 Resultados: {ResultadoExame.query.count()}")

    total_fotos = sum(
        1
        for usuario in Usuario.query.all()
        if usuario.foto and os.path.exists(
            os.path.join(PASTA_FOTOS, usuario.foto)
        )
    )

    print(f"📸 Perfis com foto local: {total_fotos}")

    print("=" * 55)

    print("\n🔐 LOGINS DE TESTE")

    print("Administrador: admin@admin.com / admin123")
    print("Analista:      roberto@lab.com / 123456")
    print("Técnico:       carlos.tecnico@lab.com / 123456")
    print("Recepção:      juliana@lab.com / 123456")
    print("Paciente:      paciente0@test.com / 123456")

    print("\n✅ POPULAÇÃO FINALIZADA!")


# ==========================================================
# EXECUÇÃO PRINCIPAL
# ==========================================================

def popular_banco():

    app = criar_aplicacao()

    with app.app_context():

        try:

            db.create_all()

            print("\n🏗️ Estrutura do banco verificada.")

            db_path = os.path.join(
                app.instance_path,
                "database.db"
            )

            print(f"📁 Banco utilizado: {db_path}")

            if RESETAR_BANCO:

                print(
                    "\n⚠️ RESETAR_BANCO está ativado. "
                    "A execução foi interrompida por segurança."
                )

                print(
                    "A exclusão do banco deve ser feita "
                    "manualmente após um backup."
                )

                return

            criar_admin()

            criar_pacientes()

            criar_funcionarios()

            criar_exames()

            # Primeiro salva os usuários para depois associar as fotos.
            emails = [
                "admin@admin.com"
            ]

            emails.extend(
                f"paciente{i}@test.com"
                for i in range(QTD_PACIENTES)
            )

            emails.extend(
                dados["email"]
                for dados in FUNCIONARIOS
            )

            baixar_fotos_usuarios(emails)

            criar_solicitacoes()

            mostrar_resumo()

        except Exception as erro:

            db.session.rollback()

            print("\n❌ ERRO DURANTE A POPULAÇÃO DO BANCO:")
            print(erro)

            raise

        finally:

            db.session.remove()


if __name__ == "__main__":

    popular_banco()
