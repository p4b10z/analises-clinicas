# Sistema de análises clínicas

Aplicação web em **Python e Flask** para acompanhar um exame desde o cadastro do paciente até o registro do resultado. O sistema reúne pacientes, funcionários, exames e coletas em um único fluxo, com autenticação e controle de acesso.

[Ver aplicação na Vercel](https://analises-clinicas-tan.vercel.app)

## Como funciona

1. **Cadastro** — organize os dados de pacientes e funcionários e gerencie as contas de usuário.
2. **Exames e coletas** — registre os exames e acompanhe as coletas associadas.
3. **Resultados** — consulte os registros e informe os resultados dos exames.

## Como o código está organizado

| Componente | Onde explorar |
| --- | --- |
| Aplicação Flask | [main.py](main.py) |
| Tratamento das requisições | [controllers/](controllers/) |
| Modelos de dados | [models/](models/) |
| Integração com o banco de dados | [db.py](db.py) |
| Páginas HTML | [templates/](templates/) |
| Dependências do projeto | [requirements.txt](requirements.txt) |

## Decisões de implementação

Usei **Flask-Login** para gerenciar as sessões dos usuários e **Flask-SQLAlchemy** para integrar os modelos da aplicação ao banco de dados. A separação entre controladores, modelos e páginas permite acompanhar o caminho de uma requisição desde a interface até a persistência dos dados.
