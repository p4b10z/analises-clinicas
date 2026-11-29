from db import db
from datetime import datetime


class SolicitacaoExame(db.Model):
    __tablename__ = 'solicitacoes_exames'
    
    id = db.Column(db.Integer, primary_key=True)
    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    recepcionista_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    data_agendada = db.Column(db.Date, nullable=True)
    hora_agendada = db.Column(db.Time, nullable=True)
    data_solicitacao = db.Column(db.DateTime, default=datetime.utcnow)
    prioridade = db.Column(db.String(20), nullable=False, default='baixa')
    observacoes = db.Column(db.Text)
    status = db.Column(db.String(20), default='pendente')
    valor_total = db.Column(db.Numeric(10, 2), default=0)

    paciente = db.relationship("Paciente", backref="solicitacoes")
    recepcionista = db.relationship("Usuario", foreign_keys=[recepcionista_id])
    itens = db.relationship("ItemSolicitacao", back_populates="solicitacao", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<SolicitacaoExame {self.id}>'


class ItemSolicitacao(db.Model):
    __tablename__ = 'itens_solicitacao'
    
    id = db.Column(db.Integer, primary_key=True)
    solicitacao_id = db.Column(db.Integer, db.ForeignKey('solicitacoes_exames.id'), nullable=False)
    exame_id = db.Column(db.Integer, db.ForeignKey('exames.id'), nullable=False)
    
    # Campo para vincular a coleta (como conversamos antes)
    coleta_id = db.Column(db.Integer, db.ForeignKey('coletas.id'), nullable=True)
    
    status = db.Column(db.String(20), default='pendente')
    valor = db.Column(db.Numeric(10, 2))
    
    solicitacao = db.relationship("SolicitacaoExame", back_populates="itens")
    exame = db.relationship("Exame")
    coleta = db.relationship("Coleta", backref="itens_coletados")


class ResultadoExame(db.Model):
    __tablename__ = 'resultados_exames'
    
    id = db.Column(db.Integer, primary_key=True)
    item_solicitacao_id = db.Column(db.Integer, db.ForeignKey('itens_solicitacao.id'), nullable=False, unique=True)
    analista_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    
    valor_obtido = db.Column(db.String(100), nullable=False)
    observacoes = db.Column(db.Text)
    parecer = db.Column(db.String(20), default='normal')
    
    data_resultado = db.Column(db.DateTime, default=datetime.utcnow)
    
    item_solicitacao = db.relationship("ItemSolicitacao", backref=db.backref("resultado", uselist=False))
    analista = db.relationship("Usuario", foreign_keys=[analista_id])
    
    def __repr__(self):
        return f'<ResultadoExame {self.id} - Item: {self.item_solicitacao_id}>'