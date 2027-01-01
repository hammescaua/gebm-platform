from sqlmodel import Session, select

from app.models.role import Role

DEFAULT_ROLES: list[tuple[str, str]] = [
    ("Presidente", "Representa o Grêmio e coordena a diretoria."),
    (
        "Vice-Presidente",
        "Auxilia a presidência e substitui o presidente quando necessário.",
    ),
    ("Tesoureiro", "Gerencia as finanças e prestações de contas do Grêmio."),
    ("Vice-Tesoureiro", "Auxilia na gestão financeira e substitui o tesoureiro."),
    ("Secretário", "Organiza reuniões, atas e documentação oficial."),
    ("Vice-Secretário", "Auxilia na documentação e substitui o secretário."),
    ("Diretor de Marketing", "Coordena comunicação, redes sociais e divulgação."),
    ("Vice-Diretor de Marketing", "Auxilia nas ações de comunicação e divulgação."),
    ("Diretor de Esportes", "Organiza campeonatos e atividades esportivas."),
    ("Vice-Diretor de Esportes", "Auxilia na organização de atividades esportivas."),
    ("Diretor de Cultura", "Coordena eventos culturais, artísticos e sociais."),
    ("Vice-Diretor de Cultura", "Auxilia nos eventos culturais e sociais."),
    ("Ajudante", "Apoia as diretorias nas atividades e eventos do Grêmio."),
]


def seed_default_roles(session: Session) -> None:
    existing_names = set(session.exec(select(Role.name)).all())
    new_roles = [
        Role(name=name, description=description)
        for name, description in DEFAULT_ROLES
        if name not in existing_names
    ]
    if new_roles:
        session.add_all(new_roles)
        session.commit()
