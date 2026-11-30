from flask import render_template, request, redirect, url_for, flash
import flask_login
import calendar
from datetime import datetime
from db import db
from main import app
from models.SolicitacaoExame_model import SolicitacaoExame, ItemSolicitacao
from models.Coletas_model import Coleta
from models.Usuario_model import Usuario

@app.route('/coletas/pendentes')
@flask_login.login_required
def coletas_pendentes():
    # Pega o mês e ano atual (ou via request.args para navegar entre meses)
    hoje = datetime.now()
    ano = int(request.args.get('ano', hoje.year))
    mes = int(request.args.get('mes', hoje.month))

    # Busca todas as solicitações pendentes
    solicitacoes = SolicitacaoExame.query.filter(
        SolicitacaoExame.itens.any(ItemSolicitacao.status == 'pendente')
    ).all()
    
    # Agrupa as solicitações por dia (formato YYYY-MM-DD)
    tarefas_por_dia = {}
    for sol in solicitacoes:
        if sol.data_agendada:
            dia_str = sol.data_agendada.strftime('%Y-%m-%d')
            if dia_str not in tarefas_por_dia:
                tarefas_por_dia[dia_str] = []
            tarefas_por_dia[dia_str].append(sol)

    # Cria a matriz do calendário (semanas e dias)
    cal = calendar.monthcalendar(ano, mes)
    meses_pt = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']

    return render_template('coletas/listar_coletas.html', 
                           user=flask_login.current_user, 
                           solicitacoes=solicitacoes,
                           calendario=cal,
                           mes_nome=meses_pt[mes],
                           ano=ano,
                           mes=mes,
                           tarefas_por_dia=tarefas_por_dia,
                           hoje_str=hoje.strftime('%Y-%m-%d'))

@app.route('/coletas/registrar/<int:solicitacao_id>', methods=['GET', 'POST'])
@flask_login.login_required
def registrar_coleta(solicitacao_id):
    solicitacao = SolicitacaoExame.query.get_or_404(solicitacao_id)
    
    # Pega apenas os itens dessa solicitação que ainda estão pendentes
    itens_pendentes = [item for item in solicitacao.itens if item.status == 'pendente']

    if request.method == 'POST':
        tipo_material = request.form.get('tipo_material', '').strip()
        observacoes = request.form.get('observacoes', '').strip()
        itens_selecionados = request.form.getlist('itens_ids') # Lista de IDs dos checkboxes marcados

        if not tipo_material or not itens_selecionados:
            flash('Selecione o tipo de material e pelo menos um exame.', 'danger')
            return redirect(url_for('registrar_coleta', solicitacao_id=solicitacao_id))

        try:
            # 1. Cria a Coleta
            nova_coleta = Coleta(
                solicitacao_id=solicitacao.id,
                tecnico_id=flask_login.current_user.id,
                tipo_material=tipo_material,
                observacoes=observacoes,
                status='realizada'
            )
            db.session.add(nova_coleta)
            db.session.flush() # Gera o ID da coleta para usarmos abaixo

            # 2. Atualiza os itens selecionados
            for item_id in itens_selecionados:
                item = ItemSolicitacao.query.get(item_id)
                if item and item in itens_pendentes:
                    item.coleta_id = nova_coleta.id
                    item.status = 'coletado'

            # 3. Opcional: Se todos os itens da solicitação foram coletados, atualiza o status geral
            itens_restantes = ItemSolicitacao.query.filter_by(solicitacao_id=solicitacao.id, status='pendente').count()
            if itens_restantes == 0:
                solicitacao.status = 'coletado'

            db.session.commit()
            flash('Coleta registrada com sucesso!', 'success')
            return redirect(url_for('coletas_pendentes'))

        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao registrar coleta: {str(e)}', 'danger')

    return render_template('coletas/registrar_coleta.html', 
                           user=flask_login.current_user, 
                           solicitacao=solicitacao, 
                           itens_pendentes=itens_pendentes)

@app.route('/coletas/realizadas')
@flask_login.login_required
def coletas_realizadas():
    # Busca todas as coletas, ordenando pela mais recente
    coletas = Coleta.query.order_by(Coleta.data_coleta.desc()).all()
    
    return render_template('coletas/listar_realizadas.html', 
                           user=flask_login.current_user, 
                           coletas=coletas)