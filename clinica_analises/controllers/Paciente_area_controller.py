from flask import render_template, redirect, url_for, flash, send_file, make_response
import flask_login
from db import db
from main import app
from models.SolicitacaoExame_model import SolicitacaoExame, ItemSolicitacao
from models.Usuario_model import Usuario
from datetime import datetime
from io import BytesIO

# Decorator simples para verificar se o usuário é um paciente
def paciente_required(f):
    @flask_login.login_required
    def decorated_function(*args, **kwargs):
        if flask_login.current_user.tipo != 'paciente':
            flash('Acesso restrito a pacientes.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function


@app.route('/paciente/area')
@paciente_required
def paciente_area():
    paciente = flask_login.current_user.paciente
    if not paciente:
        flash('Perfil de paciente não encontrado.', 'danger')
        return redirect(url_for('logout'))
    
    # Pega as solicitações mais recentes
    solicitacoes = SolicitacaoExame.query.filter_by(paciente_id=paciente.id).order_by(SolicitacaoExame.data_solicitacao.desc()).limit(5).all()
    
    return render_template('paciente/area_paciente.html', user=flask_login.current_user, solicitacoes=solicitacoes)


@app.route('/paciente/meus-exames')
@paciente_required
def paciente_meus_exames():
    paciente = flask_login.current_user.paciente
    solicitacoes = SolicitacaoExame.query.filter_by(paciente_id=paciente.id).order_by(SolicitacaoExame.data_agendada.desc()).all()
    return render_template('paciente/meus_exames.html', user=flask_login.current_user, solicitacoes=solicitacoes)


@app.route('/paciente/meus-laudos')
@paciente_required
def paciente_meus_laudos():
    paciente = flask_login.current_user.paciente
    # Busca apenas as solicitações concluídas (que têm laudos prontos)
    solicitacoes = SolicitacaoExame.query.filter_by(paciente_id=paciente.id, status='concluido').order_by(SolicitacaoExame.data_agendada.desc()).all()
    return render_template('paciente/meus_laudos.html', user=flask_login.current_user, solicitacoes=solicitacoes)