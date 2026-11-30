from flask import Flask

from db import db

import os
import random
import requests

from datetime import date, time, datetime, timedelta

# Importação dos modelos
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


# Configurações de volume de dados
QTD_PACIENTES = 50
QTD_EXAMES = 30
QTD_SOLICITACOES = 100
PASTA_FOTOS = os.path.join("static", "img", "avatar")


def baixar_foto(nome_arquivo):
    """Baixa uma foto de perfil aleatória e salva na pasta de avatares."""
    caminho = os.path.join(PASTA_FOTOS, nome_arquivo)

    if os.path.exists(caminho):
        return True

    try:
        # randomuser.me gera fotos ilustrativas para os registros de teste
        url = (
            "https://randomuser.me/api/portraits/lego/"
            f"{random.randint(1, 99)}.jpg"
        )
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            with open(caminho, "wb") as arquivo:
                arquivo.write(response.content)
            return True

    except Exception as e:
        print(f"⚠️ Erro ao baixar foto {nome_arquivo}: {e}")

    return False


def popular_banco():
    # O app.py usa Flask(__name__) e SQLALCHEMY_DATABASE_URI='sqlite:///database.db'.
    # No Flask-SQLAlchemy, esse caminho relativo aponta para a pasta instance.
    # Definimos explicitamente a mesma instance_path para garantir que o seed
    # alimente exatamente o banco utilizado pelo app.py (desde que ambos
    # estejam na mesma pasta do projeto).
    base_dir = os.path.abspath(os.path.dirname(__file__))
    pasta_instance = os.path.join(base_dir, "instance")
    os.makedirs(pasta_instance, exist_ok=True)

    app = Flask(__name__, instance_path=pasta_instance)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
    db.init_app(app)

    db_path = os.path.join(app.instance_path, "database.db")

    # ATENÇÃO: remove o banco anterior para gerar uma base limpa.
    # Isso também apaga os dados existentes nesse banco usado pelo app.py.
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"🗑️ Banco de dados removido: {db_path}")

    # Garante que a pasta de avatares exista
    os.makedirs(os.path.join(base_dir, PASTA_FOTOS), exist_ok=True)

    with app.app_context():
        db.create_all()
        print("🏗️ Tabelas criadas com sucesso.")

        # --- Admin ---
        admin = Usuario(
            nome="Administrador",
            email="admin@admin.com",
            senha="admin123",
            tipo="admin",
            foto="avatar.jpg",
        )
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin criado: admin@admin.com / admin123")

        # --- Nomes para sorteio ---
        nomes_masculinos = [
            "João", "Pedro", "Lucas", "Gabriel", "Matheus",
            "Rafael", "Bruno", "Felipe", "Diego", "Thiago",
        ]
        nomes_femininos = [
            "Maria", "Ana", "Juliana", "Fernanda", "Camila",
            "Letícia", "Beatriz", "Larissa", "Mariana", "Gabriela",
        ]
        sobrenomes = [
            "Silva", "Santos", "Oliveira", "Souza", "Lima",
            "Pereira", "Costa", "Rodrigues", "Almeida", "Nascimento",
        ]
        convenios = [
            "Unimed", "Bradesco Saúde", "SulAmérica", "Amil",
            "Particular", "Hapvida", "NotreDame",
        ]

        # --- Pacientes ---
        print(f"⏳ Criando {QTD_PACIENTES} pacientes...")

        for i in range(QTD_PACIENTES):
            nome = (
                f"{random.choice(nomes_masculinos + nomes_femininos)} "
                f"{random.choice(sobrenomes)}"
            )
            email = f"paciente{i}@test.com"
            cpf = (
                f"{random.randint(100, 999)}."
                f"{random.randint(100, 999)}."
                f"{random.randint(100, 999)}-"
                f"{random.randint(10, 99)}"
            )

            foto_nome = f"seed_paciente_{i}.jpg"
            baixar_foto(foto_nome)

            if not os.path.exists(os.path.join(base_dir, PASTA_FOTOS, foto_nome)):
                foto_nome = None

            usuario = Usuario(
                nome=nome,
                email=email,
                senha="123456",
                tipo="paciente",
                foto=foto_nome,
            )
            db.session.add(usuario)
            db.session.flush()

            paciente = Paciente(
                usuario_id=usuario.id,
                data_nascimento=(
                    f"{random.randint(1, 28)}/"
                    f"{random.randint(1, 12)}/"
                    f"{random.randint(1950, 2005)}"
                ),
                cpf=cpf,
                convenio=random.choice(convenios),
            )
            db.session.add(paciente)

        db.session.commit()
        print("✅ Pacientes criados!")

        # --- Funcionários ---
        print("⏳ Criando funcionários...")

        funcionarios_dados = [
            # Recepcionistas
            {
                "nome": "Juliana Recepção",
                "email": "juliana@lab.com",
                "tipo": "recepcionista",
                "cargo": "Recepcionista",
            },
            {
                "nome": "Amanda Recepção",
                "email": "amanda@lab.com",
                "tipo": "recepcionista",
                "cargo": "Recepcionista",
            },
            # Técnicos
            {
                "nome": "Carlos Técnico",
                "email": "carlos.tecnico@lab.com",
                "tipo": "tecnico",
                "cargo": "Técnico de Coleta",
            },
            {
                "nome": "Roberto Técnico",
                "email": "roberto.tecnico@lab.com",
                "tipo": "tecnico",
                "cargo": "Técnico de Coleta",
            },
            {
                "nome": "Luciana Técnica",
                "email": "luciana.tecnico@lab.com",
                "tipo": "tecnico",
                "cargo": "Técnico de Enfermagem",
            },
            # Analistas
            {
                "nome": "Dr. Roberto Almeida",
                "email": "roberto@lab.com",
                "tipo": "analista",
                "cargo": "Biomédico",
            },
            {
                "nome": "Dra. Fernanda Costa",
                "email": "fernanda@lab.com",
                "tipo": "analista",
                "cargo": "Farmacêutica",
            },
            {
                "nome": "Dr. Ricardo",
                "email": "ricardo@lab.com",
                "tipo": "analista",
                "cargo": "Bioquímico",
            },
            {
                "nome": "Dra. Patrícia",
                "email": "patricia@lab.com",
                "tipo": "analista",
                "cargo": "Biomédica",
            },
        ]

        for i, dados in enumerate(funcionarios_dados):
            foto_nome = f"seed_func_{i}.jpg"
            baixar_foto(foto_nome)

            if not os.path.exists(os.path.join(base_dir, PASTA_FOTOS, foto_nome)):
                foto_nome = None

            usuario = Usuario(
                nome=dados["nome"],
                email=dados["email"],
                senha="123456",
                tipo=dados["tipo"],
                foto=foto_nome,
            )
            db.session.add(usuario)
            db.session.flush()

            funcionario = Funcionario(
                usuario_id=usuario.id,
                cargo=dados["cargo"],
                salario=f"{random.randint(2500, 9000)}.00",
                data_contratacao=(
                    f"{random.randint(1, 28)}/"
                    f"{random.randint(1, 12)}/"
                    f"{random.randint(2015, 2023)}"
                ),
                registro_profissional=f"REG-{random.randint(10000, 99999)}",
            )
            db.session.add(funcionario)

        db.session.commit()
        print("✅ Funcionários criados!")

        # --- Exames ---
        print(f"⏳ Criando {QTD_EXAMES} exames...")

        categorias = [
            "Hematologia",
            "Bioquímica",
            "Endocrinologia",
            "Urinálise",
            "Microbiologia",
            "Imunologia",
        ]

        exames_base = [
            "Hemograma Completo",
            "Glicemia",
            "Colesterol",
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
        ]

        # Cria combinações únicas: 18 exames-base x 4 variações = 72 nomes.
        # random.sample seleciona 30 nomes diferentes, sem repetição.
        nomes_exames_disponiveis = [
            f"{nome_base} - {numero}"
            for nome_base in exames_base
            for numero in range(1, 5)
        ]

        if QTD_EXAMES > len(nomes_exames_disponiveis):
            raise ValueError(
                "A quantidade de exames solicitada excede a quantidade "
                "de nomes únicos disponíveis."
            )

        nomes_exames_sorteados = random.sample(
            nomes_exames_disponiveis,
            QTD_EXAMES,
        )

        for i, nome in enumerate(nomes_exames_sorteados):
            exame = Exame(
                categoria=random.choice(categorias),
                nome=nome,
                codigo=f"EXM-{i:03d}",
                descricao="Exame de rotina laboratorial",
                valor_referencia=(
                    f"{random.randint(10, 100)}-"
                    f"{random.randint(101, 200)}"
                ),
                unidade_medida=random.choice(
                    ["mg/dL", "g/dL", "U/L", "ng/mL", "-"]
                ),
                preco=round(random.uniform(20, 250), 2),
                tempo_resultado=f"{random.randint(1, 72)}h",
                preparo_necessario=random.choice(
                    ["Jejum de 8h", "Sem preparo", "Jejum de 4h"]
                ),
                ativo=True,
            )
            db.session.add(exame)

        db.session.commit()
        print("✅ Exames criados!")

        # --- Solicitações, Coletas e Resultados ---
        pacientes = Paciente.query.all()
        exames = Exame.query.all()

        recepcionistas = Usuario.query.filter_by(
            tipo="recepcionista"
        ).all()
        tecnicos = Usuario.query.filter_by(tipo="tecnico").all()
        analistas = Usuario.query.filter_by(tipo="analista").all()
        admin = Usuario.query.filter_by(tipo="admin").first()

        print(f"⏳ Criando {QTD_SOLICITACOES} solicitações...")

        status_possiveis = [
            "pendente",
            "coletado",
            "concluido",
            "cancelado",
        ]

        for i in range(QTD_SOLICITACOES):
            paciente = random.choice(pacientes)
            recepcionista = (
                random.choice(recepcionistas) if recepcionistas else admin
            )
            tecnico = random.choice(tecnicos) if tecnicos else admin
            analista = random.choice(analistas) if analistas else admin

            status = random.choice(status_possiveis)

            # Data de agendamento no passado recente (últimos 60 dias)
            dias_atras = random.randint(1, 60)
            data_agendada = date.today() - timedelta(days=dias_atras)

            solicitacao = SolicitacaoExame(
                paciente_id=paciente.id,
                recepcionista_id=recepcionista.id,
                data_agendada=data_agendada,
                hora_agendada=time(
                    random.randint(7, 17),
                    random.randint(0, 59),
                ),
                data_solicitacao=datetime.now() - timedelta(
                    days=dias_atras + 1
                ),
                prioridade=random.choice(["normal", "urgente"]),
                status=status,
                observacoes="",
            )
            db.session.add(solicitacao)
            db.session.flush()

            coleta_gerada = None

            # Gera coleta se o status for coletado ou concluído
            if status in ["coletado", "concluido"]:
                coleta_gerada = Coleta(
                    solicitacao_id=solicitacao.id,
                    tecnico_id=tecnico.id,
                    tipo_material=random.choice(["Sangue", "Urina", "Fezes"]),
                    status="realizada",
                    data_coleta=datetime.now() - timedelta(days=dias_atras),
                )
                db.session.add(coleta_gerada)
                db.session.flush()

            total = 0

            # De 1 a 4 exames por solicitação
            qtd_exames_sol = random.randint(1, 4)
            exames_sorteados = random.sample(exames, qtd_exames_sol)

            for exame in exames_sorteados:
                item_status = (
                    status if status in ["coletado", "concluido"] else "pendente"
                )

                item = ItemSolicitacao(
                    solicitacao_id=solicitacao.id,
                    exame_id=exame.id,
                    valor=exame.preco or 0,
                    status=item_status,
                    coleta_id=coleta_gerada.id if coleta_gerada else None,
                )
                db.session.add(item)
                db.session.flush()

                # Gera resultado se o status for concluído
                if status == "concluido":
                    resultado = ResultadoExame(
                        item_solicitacao_id=item.id,
                        analista_id=analista.id,
                        valor_obtido=str(round(random.uniform(10, 200), 1)),
                        parecer=random.choice(
                            ["normal", "normal", "normal", "alterado", "critico"]
                        ),
                        observacoes=(
                            "Resultado gerado automaticamente pelo seed."
                        ),
                    )
                    db.session.add(resultado)

                total += float(exame.preco or 0)

            solicitacao.valor_total = total

        db.session.commit()
        print("✅ Solicitações, Coletas e Resultados criados!")

        # --- Resumo ---
        print("\n" + "=" * 50)
        print("🎉 BANCO POPULADO COM SUCESSO (GIGANTE)!")
        print("=" * 50)
        print(f"👤 Usuários: {Usuario.query.count()}")
        print(f"👥 Pacientes: {Paciente.query.count()}")
        print(f"🧑‍💼 Funcionários: {Funcionario.query.count()}")
        print(f"🧪 Exames: {Exame.query.count()}")
        print(f"📋 Solicitações: {SolicitacaoExame.query.count()}")
        print(f"📝 Itens: {ItemSolicitacao.query.count()}")
        print(f"🩸 Coletas: {Coleta.query.count()}")
        print(f"📊 Resultados: {ResultadoExame.query.count()}")
        print("=" * 50)

        print("\n🔐 LOGINS PARA TESTE:")
        print("   Admin:       admin@admin.com / admin123")
        print("   Analista:    roberto@lab.com / 123456")
        print("   Técnico:     carlos.tecnico@lab.com / 123456")
        print("   Recepção:    juliana@lab.com / 123456")
        print("   Paciente:    paciente0@test.com / 123456")


if __name__ == "__main__":
    popular_banco()
