from db import db
from flask import url_for
from flask_login import UserMixin
import os


class Usuario(db.Model, UserMixin):
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    senha = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)
    foto = db.Column(db.String(100), nullable=True)
    
    paciente = db.relationship("Paciente", back_populates="usuario", uselist=False)
    funcionario = db.relationship("Funcionario", back_populates="usuario", uselist=False)

    def get_foto_url(self):
        if not self.foto:
            return url_for('static', filename='img/avatar/avatar-fallback.jpg')
        
        if self.foto.startswith('http'):
            return self.foto
            
        if os.path.exists(os.path.join('static', 'uploads', 'usuarios', self.foto)):
            return url_for('static', filename=f'uploads/usuarios/{self.foto}')
            
        return url_for('static', filename=f'img/avatar/{self.foto}')

    def __repr__(self):
        return f'<Usuario {self.email}>'