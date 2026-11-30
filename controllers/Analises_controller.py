from flask import render_template, request, redirect, url_for, flash
import flask_login
import calendar
from datetime import datetime
from datetime import datetime
from db import db
from main import app

from models.SolicitacaoExame_model import SolicitacaoExame, ItemSolicitacao, ResultadoExame

@app.route('/analises/pendentes')
@flask_login.login_required
def analises_pendentes():
    hoje = datetime.now()
    ano = int(request.args.get('ano', hoje.year))
    mes = int(request.args.get('mes', hoje.month))

    itens = ItemSolicitacao.query.filter_by(status='coletado').all()
    itens = [i for i in itens if not i.resultado] # Sem resultado

    # Agrupa por dia da coleta
    tarefas_por_dia = {}
    for item in itens:
        if item.coleta and item.coleta.data_coleta:
            dia_str = item.coleta.data_coleta.strftime('%Y-%m-%d')
            if dia_str not in tarefas_por_dia:
                tarefas_por_dia[dia_str] = []
            tarefas_por_dia[dia_str].append(item)

    cal = calendar.monthcalendar(ano, mes)
    meses_pt = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']

    return render_template('analises/listar_pendentes.html', 
                           user=flask_login.current_user, 
                           itens=itens,
                           calendario=cal,
                           mes_nome=meses_pt[mes],
                           ano=ano,
                           mes=mes,
                           tarefas_por_dia=tarefas_por_dia,
                           hoje_str=hoje.strftime('%Y-%m-%d'))

@app.route('/analises/registrar/<int:item_id>', methods=['GET', 'POST'])
@flask_login.login_required
def registrar_resultado(item_id):
    item = ItemSolicitacao.query.get_or_404(item_id)
    if item.resultado:
        flash('Este exame já possui um resultado registrado.', 'warning')
        return redirect(url_for('analises_pendentes'))

    if request.method == 'POST':
        valor = request.form.get('valor_obtido', '').strip()
        obs = request.form.get('observacoes', '').strip()
        parecer = request.form.get('parecer', 'normal')

        if not valor:
            flash('O valor obtido é obrigatório.', 'danger')
            return redirect(url_for('registrar_resultado', item_id=item_id))

        try:
            res = ResultadoExame(
                item_solicitacao_id=item.id,
                analista_id=flask_login.current_user.id,
                valor_obtido=valor,
                observacoes=obs,
                parecer=parecer
            )
            db.session.add(res)
            item.status = 'concluido'
            
            restantes = ItemSolicitacao.query.filter_by(solicitacao_id=item.solicitacao_id).filter(ItemSolicitacao.status != 'concluido').count()
            if restantes == 0:
                item.solicitacao.status = 'concluido'

            db.session.commit()
            flash('Resultado registrado com sucesso!', 'success')
            return redirect(url_for('analises_pendentes'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro: {str(e)}', 'danger')

    return render_template('analises/registrar_resultado.html', user=flask_login.current_user, item=item)

@app.route('/analises/historico')
@flask_login.login_required
def analises_historico():
    itens = ItemSolicitacao.query.filter_by(status='concluido').all()
    itens.sort(key=lambda x: x.resultado.data_resultado if x.resultado else datetime.min, reverse=True)
    return render_template('analises/historico.html', user=flask_login.current_user, itens=itens)

@app.route('/analises/laudo/<int:solicitacao_id>')
@flask_login.login_required
def visualizar_laudo(solicitacao_id):
    solicitacao = SolicitacaoExame.query.get_or_404(solicitacao_id)
    if solicitacao.status != 'concluido':
        flash('Este laudo ainda não pode ser emitido, pois há exames pendentes.', 'warning')
        return redirect(url_for('analises_pendentes'))
    return render_template('analises/laudo.html', user=flask_login.current_user, solicitacao=solicitacao)