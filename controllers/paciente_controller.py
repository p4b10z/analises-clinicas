from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
import flask_login
import os
from werkzeug.utils import secure_filename
from db import db
from main import app
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from datetime import datetime

from models.Usuario_model import Usuario
from models.Paciente_model import Paciente
from models.Funcionario_model import Funcionario


ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/paciente/listar')
@flask_login.login_required
def paciente_listar():
    pacientes = Paciente.query.all()
    return render_template('paciente/lista_pacientes.html',
                          user=flask_login.current_user,
                          pacientes=pacientes)


@app.route('/paciente/novo', methods=['GET', 'POST'])
@flask_login.login_required
def paciente_novo():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        senha = request.form.get('senha', '').strip()
        confirmar = request.form.get('confirmar_senha', '').strip()

        data_nascimento = request.form.get('data_nascimento', '')
        cpf = request.form.get('cpf', '')
        convenio = request.form.get('convenio', '')
        historico_medico = request.form.get('historico_medico', '')
        alergias = request.form.get('alergias', '')

        if not nome or not email or not senha or not data_nascimento or not cpf:
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('paciente_novo'))

        if senha != confirmar:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('paciente_novo'))

        if Usuario.query.filter_by(email=email).first():
            flash('Este e-mail já está cadastrado.', 'warning')
            return redirect(url_for('paciente_novo'))

        if Paciente.query.filter_by(cpf=cpf).first():
            flash('Já existe um paciente com este CPF.', 'warning')
            return redirect(url_for('paciente_novo'))

        foto_nome = None
        arquivo = request.files.get('foto')
        if arquivo and arquivo.filename:
            if allowed_file(arquivo.filename):
                ext = arquivo.filename.rsplit('.', 1)[1].lower()
                foto_nome = secure_filename(f"user_{email}_{os.urandom(4).hex()}.{ext}")
                caminho = os.path.join(app.config['UPLOAD_FOLDER'], foto_nome)
                arquivo.save(caminho)
            else:
                flash('Formato de imagem inválido.', 'warning')
                return redirect(url_for('paciente_novo'))

        try:
            novo_usuario = Usuario(
                nome=nome,
                email=email,
                senha=senha,
                tipo='paciente',
                foto=foto_nome
            )
            db.session.add(novo_usuario)
            db.session.flush()

            novo_paciente = Paciente(
                usuario_id=novo_usuario.id,
                data_nascimento=data_nascimento,
                cpf=cpf,
                convenio=convenio,
                historico_medico=historico_medico,
                alergias=alergias
            )
            db.session.add(novo_paciente)
            db.session.commit()

            flash('Paciente cadastrado com sucesso!', 'success')
            return redirect(url_for('gerar_credenciais_pdf', paciente_id=novo_paciente.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar paciente: {str(e)}', 'danger')

    return render_template('paciente/paciente_novo.html', user=flask_login.current_user)


@app.route('/paciente/credenciais/<int:paciente_id>')
@flask_login.login_required
def gerar_credenciais_pdf(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)
    usuario = paciente.usuario
    
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    p.setFont("Helvetica-Bold", 18)
    p.setFillColor(colors.HexColor("#2563eb"))
    p.drawString(2*cm, height - 3*cm, "Laboratório de Análises Clínicas")
    
    p.setFont("Helvetica", 12)
    p.setFillColor(colors.black)
    p.drawString(2*cm, height - 4*cm, "Comprovante de Acesso ao Portal do Paciente")
    
    p.line(2*cm, height - 4.5*cm, width - 2*cm, height - 4.5*cm)
    
    p.setFont("Helvetica-Bold", 12)
    p.drawString(2*cm, height - 6*cm, "Dados de Acesso:")
    
    p.setFont("Helvetica", 12)
    p.drawString(2*cm, height - 7*cm, f"Nome: {usuario.nome}")
    p.drawString(2*cm, height - 7.8*cm, f"Login (E-mail): {usuario.email}")
    p.drawString(2*cm, height - 8.6*cm, f"Senha: {usuario.senha}")
    
    p.setFont("Helvetica-Oblique", 10)
    p.drawString(2*cm, height - 10*cm, "Guarde este documento em local seguro.")
    p.drawString(2*cm, height - 10.8*cm, "Acesse o sistema e utilize seu e-mail e senha para visualizar seus resultados.")
    
    p.setFont("Helvetica", 9)
    p.drawString(2*cm, 2*cm, f"Emitido em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}")
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"credenciais_{usuario.nome.replace(' ', '_')}.pdf",
        mimetype='application/pdf'
    )


@app.route('/paciente/editar/<int:id>', methods=['GET', 'POST'])
@flask_login.login_required
def paciente_editar(id):
    paciente = Paciente.query.get_or_404(id)

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        nova_senha = request.form.get('senha', '').strip()
        confirmar = request.form.get('confirmar_senha', '').strip()

        data_nascimento = request.form.get('data_nascimento', '')
        cpf = request.form.get('cpf', '')
        convenio = request.form.get('convenio', '')
        historico_medico = request.form.get('historico_medico', '')
        alergias = request.form.get('alergias', '')

        if not nome or not email or not data_nascimento or not cpf:
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('paciente_editar', id=id))

        email_existente = Usuario.query.filter(
            Usuario.email == email,
            Usuario.id != paciente.usuario.id
        ).first()

        if email_existente:
            flash('Este email já está em uso.', 'warning')
            return redirect(url_for('paciente_editar', id=id))

        cpf_existente = Paciente.query.filter(
            Paciente.cpf == cpf,
            Paciente.id != id
        ).first()

        if cpf_existente:
            flash('Já existe outro paciente com este CPF.', 'warning')
            return redirect(url_for('paciente_editar', id=id))

        if nova_senha and nova_senha != confirmar:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('paciente_editar', id=id))

        arquivo = request.files.get('foto')

        if arquivo and arquivo.filename:
            if allowed_file(arquivo.filename):
                if paciente.usuario.foto:
                    caminho_antigo = os.path.join(app.config['UPLOAD_FOLDER'], paciente.usuario.foto)
                    if os.path.exists(caminho_antigo):
                        os.remove(caminho_antigo)

                ext = arquivo.filename.rsplit('.', 1)[1].lower()
                foto_nome = secure_filename(f"user_{email}_{os.urandom(4).hex()}.{ext}")
                caminho = os.path.join(app.config['UPLOAD_FOLDER'], foto_nome)
                arquivo.save(caminho)

                paciente.usuario.foto = foto_nome
            else:
                flash('Formato de imagem inválido.', 'warning')
                return redirect(url_for('paciente_editar', id=id))

        paciente.usuario.nome = nome
        paciente.usuario.email = email

        if nova_senha:
            paciente.usuario.senha = nova_senha

        paciente.data_nascimento = data_nascimento
        paciente.cpf = cpf
        paciente.convenio = convenio
        paciente.historico_medico = historico_medico
        paciente.alergias = alergias

        db.session.commit()
        flash('Paciente atualizado com sucesso!', 'success')
        return redirect(url_for('paciente_detalhes', id=paciente.id))

    return render_template('paciente/paciente_editar.html',
                          user=flask_login.current_user,
                          paciente=paciente)


@app.route('/paciente/detalhes/<int:id>')
@flask_login.login_required
def paciente_detalhes(id):
    paciente = Paciente.query.get_or_404(id)
    return render_template('paciente/detalhes_paciente.html',
                          user=flask_login.current_user,
                          paciente=paciente)


@app.route('/paciente/excluir/<int:id>')
@flask_login.login_required
def paciente_excluir(id):
    paciente = Paciente.query.get_or_404(id)
    usuario = paciente.usuario
    nome = usuario.nome if usuario else 'Paciente'

    if usuario and usuario.id == flask_login.current_user.id:
        flash('Você não pode excluir a si mesmo.', 'warning')
        return redirect(url_for('paciente_listar'))

    db.session.delete(paciente)

    if usuario:
        db.session.delete(usuario)

    db.session.commit()
    flash(f'"{nome}" excluído com sucesso.', 'info')
    return redirect(url_for('paciente_listar'))


@app.route('/relatorios/pacientes')
@flask_login.login_required
def relatorio_pacientes():
    from models.Paciente_model import Paciente
    from models.Usuario_model import Usuario
    
    pacientes = Paciente.query.join(Usuario).order_by(Usuario.nome).all()
    
    convenios = {}
    for p in pacientes:
        conv = p.convenio or 'Particular'
        convenios[conv] = convenios.get(conv, 0) + 1
        
    return render_template('relatorios/relatorio_pacientes.html', 
                           user=flask_login.current_user, 
                           pacientes=pacientes,
                           convenios=convenios)