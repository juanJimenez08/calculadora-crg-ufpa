"""Dados curriculares oficiais dos cursos do ITEC/UFPA (schema v4) e helpers de disciplinas."""

import re
import unicodedata
import uuid

SCHEMA_VERSION = 4
DEFAULT_COURSE_KEY = "telecom"
COURSE_KEYS: tuple[str, ...] = ("telecom", "computacao", "eletrica", "biomedica")
COURSES: dict[str, str] = {
    "telecom": "Engenharia de Telecomunicações - UFPA",
    "computacao": "Engenharia da Computação - UFPA",
    "eletrica": "Engenharia Elétrica - UFPA",
    "biomedica": "Engenharia Biomédica - UFPA",
}
COURSE_TITLE = COURSES[DEFAULT_COURSE_KEY]
PET_SPECIES_KEYS: tuple[str, ...] = ("telecom", "eletrica", "computacao", "biomedica")


def get_default_pet() -> dict:
    """Retorna a configuração padrão do pet mascote."""
    return {"especie": "telecom", "nome": "", "configurado": False}


def normalize_discipline_name(name: str) -> str:
    """Normaliza nome de disciplina (sem acentos, maiúsculo, espaços simples)."""
    decomposed = unicodedata.normalize("NFKD", str(name))
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).upper()
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", ascii_text).split())


def is_calculo_nitae_name(name: str) -> bool:
    """Retorna True se o nome normalizado corresponder a Cálculo I ou Cálculo II."""
    return normalize_discipline_name(name) in {"CALCULO I", "CALCULO II"}


def _make_catalog_key(name: str) -> str:
    """Gera uma chave determinística e legível a partir do nome da disciplina."""
    return normalize_discipline_name(name).replace(" ", "_")


def _validate_course_key(curso_key: str) -> str:
    """Valida e normaliza a chave de curso."""
    key = str(curso_key or "").strip().lower()
    if key not in COURSES:
        raise ValueError(f"Curso desconhecido: {curso_key!r}")
    return key


def _catalog_entry(
    curso_key: str,
    semestre: str,
    nome: str,
    ch: int,
    legacy_code: str = "",
) -> dict:
    return {
        "catalogo_key": f"{curso_key.upper()}__{_make_catalog_key(nome)}",
        "nome": nome,
        "ch": int(ch),
        "semestre_recomendado": str(semestre),
        "is_calculo_nitae": is_calculo_nitae_name(nome),
        "_legacy_code": legacy_code.upper(),
    }


_RAW_CATALOGS: dict[str, tuple[dict, ...]] = {
    "telecom": (
        # 1º período
        _catalog_entry("telecom", "1", "Física I", 60, "EC01001"),
        _catalog_entry("telecom", "1", "Cálculo I", 90, "EC01002"),
        _catalog_entry("telecom", "1", "Eletrônica Digital", 90, "EC01003"),
        _catalog_entry("telecom", "1", "Programação", 90, "EC01004"),
        _catalog_entry("telecom", "1", "Projetos de Engenharia I", 60, "EC01005"),
        # 2º período
        _catalog_entry("telecom", "2", "Cálculo II", 90, "EC01006"),
        _catalog_entry("telecom", "2", "Estrutura de Dados", 90, "EC01007"),
        _catalog_entry("telecom", "2", "Arquitetura e Organização de Computadores", 60, "EC01008"),
        _catalog_entry("telecom", "2", "Álgebra Linear", 30, "EC01009"),
        _catalog_entry("telecom", "2", "Variáveis Complexas", 30, "EC01010"),
        _catalog_entry("telecom", "2", "Projeto de Engenharia II", 30, "EC01011"),
        _catalog_entry("telecom", "2", "Física II", 60, "EC01012"),
        # 3º período
        _catalog_entry("telecom", "3", "Cálculo III", 60, "EC01013"),
        _catalog_entry("telecom", "3", "Sistemas Operacionais", 60, "EC01016"),
        _catalog_entry("telecom", "3", "Funções Especiais em Telecomunicações", 60, "TC01001"),
        _catalog_entry("telecom", "3", "Cálculo Vetorial", 60, "TC01002"),
        _catalog_entry("telecom", "3", "Redes de Computadores", 60, "TC01003"),
        _catalog_entry("telecom", "3", "Circuitos Elétricos I", 90, "TC01004"),
        # 4º período
        _catalog_entry("telecom", "4", "Eletrônica Analógica", 90, "EC01018"),
        _catalog_entry("telecom", "4", "Probabilidade e Estatística", 60, "EC01019"),
        _catalog_entry("telecom", "4", "Sinais e Sistemas", 60, "EC01020"),
        _catalog_entry("telecom", "4", "Circuitos Elétricos II", 60, "TC01005"),
        _catalog_entry("telecom", "4", "Ciência e Tecnologia de Materiais", 60, "TC01006"),
        # 5º período
        _catalog_entry("telecom", "5", "Processos Estocásticos", 30, "EC01023"),
        _catalog_entry("telecom", "5", "Microprocessadores e Microcontroladores", 90, "EC01026"),
        _catalog_entry("telecom", "5", "Projetos de Engenharia III", 90, "EC01027"),
        _catalog_entry("telecom", "5", "Processamento Digital de Sinais", 60, "EC01045"),
        _catalog_entry("telecom", "5", "Comunicação e Sociedade", 30, "TC01007"),
        _catalog_entry("telecom", "5", "Teoria das Comunicações", 60, "TC01009"),
        # 6º período
        _catalog_entry("telecom", "6", "Teoria Eletromagnética", 60, "TC01026"),
        _catalog_entry("telecom", "6", "Técnicas de Otimização", 60, "TC01027"),
        _catalog_entry("telecom", "6", "Métodos Numéricos para Engenharia", 60, "TC01028"),
        # 7º período
        _catalog_entry("telecom", "7", "Legislação na Engenharia de Telecomunicações", 30, "TC01010"),
        _catalog_entry("telecom", "7", "Metodologia Científica", 30, "TC01011"),
        _catalog_entry("telecom", "7", "Teoria de Ondas Guiadas", 60, "TC01012"),
        _catalog_entry("telecom", "7", "Comunicação Digital", 60, "TC01013"),
        _catalog_entry("telecom", "7", "Empreendedorismo e Plano de Negócios", 30, "TC01014"),
        # 8º período
        _catalog_entry("telecom", "8", "Comunicações Digitais II", 60, "TC01015"),
        _catalog_entry("telecom", "8", "Dispositivos e Circuitos de RF", 60, "TC01016"),
        _catalog_entry("telecom", "8", "Comunicações Ópticas", 60, "TC01017"),
        _catalog_entry("telecom", "8", "Antenas e Propagação", 60, "TC01018"),
        _catalog_entry("telecom", "8", "Sistemas de Telecomunicações", 60, "TC01019"),
        # 9º período
        _catalog_entry("telecom", "9", "Redes Móveis", 60, "TC01022"),
        # 10º período
        _catalog_entry("telecom", "10", "Trabalho de Conclusão de Curso - TCC", 240, "TC01024"),
    ),
    "computacao": (
        # 1º período
        _catalog_entry("computacao", "1", "Física I", 60),
        _catalog_entry("computacao", "1", "Cálculo I", 90),
        _catalog_entry("computacao", "1", "Eletrônica Digital", 90),
        _catalog_entry("computacao", "1", "Programação", 90),
        _catalog_entry("computacao", "1", "Projetos de Engenharia I", 60),
        # 2º período
        _catalog_entry("computacao", "2", "Cálculo II", 90),
        _catalog_entry("computacao", "2", "Estrutura de Dados", 90),
        _catalog_entry("computacao", "2", "Arquitetura e Organização de Computadores", 60),
        _catalog_entry("computacao", "2", "Álgebra Linear", 30),
        _catalog_entry("computacao", "2", "Variáveis Complexas", 30),
        _catalog_entry("computacao", "2", "Projeto de Engenharia II", 30),
        _catalog_entry("computacao", "2", "Física II", 60),
        # 3º período
        _catalog_entry("computacao", "3", "Cálculo III", 60),
        _catalog_entry("computacao", "3", "Circuitos Elétricos", 90),
        _catalog_entry("computacao", "3", "Redes de Computadores I", 60),
        _catalog_entry("computacao", "3", "Sistemas Operacionais", 60),
        # 4º período
        _catalog_entry("computacao", "4", "Eletrônica Analógica", 90),
        _catalog_entry("computacao", "4", "Probabilidade e Estatística", 60),
        _catalog_entry("computacao", "4", "Sinais e Sistemas", 60),
        _catalog_entry("computacao", "4", "Redes de Computadores II", 60),
        # 5º período
        _catalog_entry("computacao", "5", "Processos Estocásticos", 30),
        _catalog_entry("computacao", "5", "Teoria da Computação", 30),
        _catalog_entry("computacao", "5", "Engenharia de Software", 60),
        _catalog_entry("computacao", "5", "Microprocessadores e Microcontroladores", 90),
        _catalog_entry("computacao", "5", "Projetos de Engenharia III", 90),
        _catalog_entry("computacao", "5", "Processamento Digital de Sinais", 60),
        # 6º período
        _catalog_entry("computacao", "6", "Projetos de Hardware e Interfaceamento", 60),
        _catalog_entry("computacao", "6", "Banco de Dados", 90),
        _catalog_entry("computacao", "6", "Automação Industrial e Controle de Processos", 60),
        _catalog_entry("computacao", "6", "Teoria Eletromagnética", 60),
        # 7º período
        _catalog_entry("computacao", "7", "Empreendedorismo e Planos de Negócios", 30),
        _catalog_entry("computacao", "7", "Metodologia Científica", 30),
        _catalog_entry("computacao", "7", "Comunicações Digitais I", 60),
        _catalog_entry("computacao", "7", "Inteligência Computacional", 60),
        # 8º período
        _catalog_entry("computacao", "8", "Computação Gráfica e Processamento de Imagem", 90),
        _catalog_entry("computacao", "8", "Teoria da Computação II", 60),
        _catalog_entry("computacao", "8", "Métodos Numéricos para Engenharia", 60),
        # 10º período
        _catalog_entry("computacao", "10", "Trabalho de Conclusão de Curso - TCC", 240),
    ),
    "eletrica": (
        # 1º período
        _catalog_entry("eletrica", "1", "Cálculo I", 90),
        _catalog_entry("eletrica", "1", "Álgebra Linear", 90),
        _catalog_entry("eletrica", "1", "Química Geral Teórica I", 60),
        _catalog_entry("eletrica", "1", "Programação Estruturada de Computadores", 60),
        _catalog_entry("eletrica", "1", "Eletrônica Digital", 60),
        _catalog_entry("eletrica", "1", "Laboratório de Eletrônica Digital", 30),
        _catalog_entry("eletrica", "1", "Desenho Técnico para Engenharia", 60),
        # 2º período
        _catalog_entry("eletrica", "2", "Cálculo II", 90),
        _catalog_entry("eletrica", "2", "Física Fundamental I", 60),
        _catalog_entry("eletrica", "2", "Química Geral e Experimental I", 45),
        _catalog_entry("eletrica", "2", "Técnicas e Linguagens de Programação", 60),
        _catalog_entry("eletrica", "2", "Introdução à Ciência do Ambiente", 30),
        _catalog_entry("eletrica", "2", "Microprocessadores", 90),
        _catalog_entry("eletrica", "2", "Metodologia Científica e Tecnológica", 30),
        # 3º período
        _catalog_entry("eletrica", "3", "Cálculo III", 60),
        _catalog_entry("eletrica", "3", "Cálculo IV", 60),
        _catalog_entry("eletrica", "3", "Cálculo Numérico", 60),
        _catalog_entry("eletrica", "3", "Funções Especiais para Engenharia", 60),
        _catalog_entry("eletrica", "3", "Funções de Uma Variável Complexa", 60),
        _catalog_entry("eletrica", "3", "Física Fundamental III", 60),
        _catalog_entry("eletrica", "3", "Laboratório de Física", 60),
        # 4º período
        _catalog_entry("eletrica", "4", "Probabilidade e Estatística", 60),
        _catalog_entry("eletrica", "4", "Circuitos Elétricos I", 75),
        _catalog_entry("eletrica", "4", "Laboratório de Circuitos Elétricos I", 30),
        _catalog_entry("eletrica", "4", "Teoria Eletromagnética I", 75),
        _catalog_entry("eletrica", "4", "Materiais Elétricos I", 60),
        _catalog_entry("eletrica", "4", "Análise de Sistemas Lineares", 90),
        # 5º período
        _catalog_entry("eletrica", "5", "Circuitos Elétricos II", 60),
        _catalog_entry("eletrica", "5", "Laboratório de Circuitos Elétricos II", 30),
        _catalog_entry("eletrica", "5", "Teoria Eletromagnética II", 60),
        _catalog_entry("eletrica", "5", "Eletrônica Analógica I", 60),
        _catalog_entry("eletrica", "5", "Laboratório de Eletrônica Analógica I", 30),
        _catalog_entry("eletrica", "5", "Sistemas de Controle I", 60),
        _catalog_entry("eletrica", "5", "Processos Estocásticos", 45),
        _catalog_entry("eletrica", "5", "Fenômenos de Transporte I", 60),
        # 6º período
        _catalog_entry("eletrica", "6", "Fundamentos de Mecânica dos Sólidos", 60),
        _catalog_entry("eletrica", "6", "Laboratório de Eletromagnetismo", 30),
        _catalog_entry("eletrica", "6", "Eletrônica Analógica II", 60),
        _catalog_entry("eletrica", "6", "Laboratório de Eletrônica Analógica II", 30),
        _catalog_entry("eletrica", "6", "Conversão de Energia I", 60),
        _catalog_entry("eletrica", "6", "Sistemas de Controle II", 60),
        _catalog_entry("eletrica", "6", "Teoria de Comunicações", 90),
        # 7º período
        _catalog_entry("eletrica", "7", "Laboratório de Comunicações", 30),
        _catalog_entry("eletrica", "7", "Conversão de Energia II", 60),
        _catalog_entry("eletrica", "7", "Laboratório de Conversão de Energia", 30),
        _catalog_entry("eletrica", "7", "Sistemas de Energia Elétrica", 60),
        _catalog_entry("eletrica", "7", "Laboratório de Sistemas de Controle", 30),
        _catalog_entry("eletrica", "7", "Processamento Digital de Sinais", 60),
        _catalog_entry("eletrica", "7", "Eletrônica de Potência", 90),
        # 8º período
        _catalog_entry("eletrica", "8", "Direito e Legislação", 30),
        _catalog_entry("eletrica", "8", "Noções de Administração para Engenheiros", 30),
        _catalog_entry("eletrica", "8", "Noções de Economia para Engenheiros", 30),
        _catalog_entry("eletrica", "8", "Instalações Elétricas", 60),
        _catalog_entry("eletrica", "8", "Automação Industrial", 60),
        _catalog_entry("eletrica", "8", "Laboratório de Automação Industrial", 30),
        # 10º período
        _catalog_entry("eletrica", "10", "Trabalho de Conclusão de Curso - TCC", 180),
    ),
    "biomedica": (
        # 1º período
        _catalog_entry("biomedica", "1", "Eletrônica Digital", 60),
        _catalog_entry("biomedica", "1", "Laboratório de Eletrônica Digital", 30),
        _catalog_entry("biomedica", "1", "Cálculo I", 90),
        _catalog_entry("biomedica", "1", "Álgebra Linear", 90),
        _catalog_entry("biomedica", "1", "Química Geral Teórica I", 60),
        _catalog_entry("biomedica", "1", "Programação Estruturada de Computadores", 60),
        # 2º período
        _catalog_entry("biomedica", "2", "Microprocessadores", 90),
        _catalog_entry("biomedica", "2", "Cálculo II", 90),
        _catalog_entry("biomedica", "2", "Física Fundamental I", 60),
        _catalog_entry("biomedica", "2", "Química Geral Experimental I", 45),
        _catalog_entry("biomedica", "2", "Técnicas e Linguagens de Programação", 60),
        _catalog_entry("biomedica", "2", "Metodologia Científica e Tecnológica", 30),
        # 3º período
        _catalog_entry("biomedica", "3", "Biologia Celular - Citologia", 90),
        _catalog_entry("biomedica", "3", "Cálculo III", 60),
        _catalog_entry("biomedica", "3", "Cálculo Numérico", 60),
        _catalog_entry("biomedica", "3", "Física Fundamental II", 60),
        _catalog_entry("biomedica", "3", "Física Fundamental III", 60),
        _catalog_entry("biomedica", "3", "Funções Especiais para Engenharia", 60),
        _catalog_entry("biomedica", "3", "Laboratório de Física", 60),
        # 4º período
        _catalog_entry("biomedica", "4", "Circuitos Elétricos I", 75),
        _catalog_entry("biomedica", "4", "Laboratório de Circuitos Elétricos I", 30),
        _catalog_entry("biomedica", "4", "Materiais Elétricos I", 60),
        _catalog_entry("biomedica", "4", "Análise de Sistemas Lineares", 90),
        _catalog_entry("biomedica", "4", "Anatomia Humana", 90),
        _catalog_entry("biomedica", "4", "Probabilidade e Estatística", 60),
        # 5º período
        _catalog_entry("biomedica", "5", "Teoria Eletromagnética", 60),
        _catalog_entry("biomedica", "5", "Sistemas de Controle I", 60),
        _catalog_entry("biomedica", "5", "Bioética, Biossegurança e Cidadania", 60),
        _catalog_entry("biomedica", "5", "Fisiologia Humana", 90),
        _catalog_entry("biomedica", "5", "Eletrônica Analógica", 90),
        _catalog_entry("biomedica", "5", "Fenômenos de Transporte I", 60),
        # 6º período
        _catalog_entry("biomedica", "6", "Fundamentos de Mecânica dos Sólidos", 60),
        _catalog_entry("biomedica", "6", "Sistemas de Controle II", 60),
        _catalog_entry("biomedica", "6", "Processamento Digital de Sinais", 60),
        _catalog_entry("biomedica", "6", "Física Médica", 75),
        _catalog_entry("biomedica", "6", "Instrumentação Biomédica", 90),
        # 7º período
        _catalog_entry("biomedica", "7", "Laboratório de Sistemas de Controle", 30),
        _catalog_entry("biomedica", "7", "Biomecânica", 60),
        _catalog_entry("biomedica", "7", "Noções de Instalações Médico-Hospitalares", 60),
        _catalog_entry("biomedica", "7", "Processamento e Análise de Sinais Biomédicos", 60),
        # 8º período
        _catalog_entry("biomedica", "8", "Direito e Legislação", 30),
        _catalog_entry("biomedica", "8", "Engenharia de Reabilitação", 60),
        _catalog_entry("biomedica", "8", "Noções de Administração para Engenheiros", 30),
        _catalog_entry("biomedica", "8", "Noções de Economia para Engenheiros", 30),
        _catalog_entry("biomedica", "8", "Processamento e Análise de Imagens Biomédicas", 60),
        # 10º período
        _catalog_entry("biomedica", "10", "Trabalho de Conclusão de Curso - TCC", 180),
    ),
}

_CATALOGS_BY_KEY: dict[str, dict[str, dict]] = {
    curso_key: {entry["catalogo_key"]: entry for entry in entries}
    for curso_key, entries in _RAW_CATALOGS.items()
}
_ALL_ENTRIES_BY_KEY: dict[str, dict] = {
    entry["catalogo_key"]: entry
    for entries in _RAW_CATALOGS.values()
    for entry in entries
}
_LEGACY_CODE_TO_KEY_BY_COURSE: dict[str, dict[str, str]] = {
    curso_key: {
        entry["_legacy_code"]: entry["catalogo_key"]
        for entry in entries
        if entry["_legacy_code"]
    }
    for curso_key, entries in _RAW_CATALOGS.items()
}
_NORMALIZED_NAME_TO_KEY_BY_COURSE: dict[str, dict[str, str]] = {
    curso_key: {
        normalize_discipline_name(entry["nome"]): entry["catalogo_key"]
        for entry in entries
    }
    for curso_key, entries in _RAW_CATALOGS.items()
}


def resolve_catalog_key(
    codigo: str = "",
    nome: str = "",
    catalogo_key: str = "",
    curso_key: str = DEFAULT_COURSE_KEY,
) -> str:
    """Resolve uma chave do catálogo a partir de catalogo_key, código antigo ou nome no curso."""
    c_key = _validate_course_key(curso_key)
    catalog_map = _CATALOGS_BY_KEY[c_key]
    legacy_map = _LEGACY_CODE_TO_KEY_BY_COURSE[c_key]
    name_map = _NORMALIZED_NAME_TO_KEY_BY_COURSE[c_key]

    key_candidate = str(catalogo_key or "").strip().upper()
    if key_candidate:
        if key_candidate in catalog_map:
            return key_candidate
        if "__" not in key_candidate:
            prefixed = f"{c_key.upper()}__{key_candidate}"
            if prefixed in catalog_map:
                return prefixed
        if key_candidate in legacy_map:
            return legacy_map[key_candidate]

    code_candidate = str(codigo or "").strip().upper()
    if code_candidate in legacy_map:
        return legacy_map[code_candidate]

    norm_name = normalize_discipline_name(nome)
    if norm_name in name_map:
        return name_map[norm_name]

    return ""


def get_curriculum_catalog(curso_key: str = DEFAULT_COURSE_KEY) -> list[dict]:
    """Retorna a lista oficial das disciplinas obrigatórias do catálogo de um curso."""
    c_key = _validate_course_key(curso_key)
    return [
        {
            "catalogo_key": entry["catalogo_key"],
            "nome": entry["nome"],
            "ch": entry["ch"],
            "semestre_recomendado": entry["semestre_recomendado"],
            "is_calculo_nitae": entry["is_calculo_nitae"],
        }
        for entry in _RAW_CATALOGS[c_key]
    ]


def create_catalog_discipline_instance(
    catalogo_key: str,
    conceito: str = "PENDENTE",
    curso_key: str | None = None,
) -> dict:
    """Instancia uma disciplina oficial do catálogo com ID único."""
    key_norm = str(catalogo_key or "").strip().upper()
    entry: dict | None = None

    if curso_key is not None:
        c_key = _validate_course_key(curso_key)
        catalog_map = _CATALOGS_BY_KEY[c_key]
        entry = catalog_map.get(key_norm)
        if entry is None and "__" not in key_norm:
            entry = catalog_map.get(f"{c_key.upper()}__{key_norm}")
    else:
        entry = _ALL_ENTRIES_BY_KEY.get(key_norm)
        if entry is None and "__" not in key_norm:
            entry = _CATALOGS_BY_KEY[DEFAULT_COURSE_KEY].get(
                f"{DEFAULT_COURSE_KEY.upper()}__{key_norm}"
            )

    if entry is None:
        raise ValueError(f"Chave de catálogo desconhecida: {catalogo_key!r}")

    return {
        "id": f"DISC_{uuid.uuid4().hex[:8]}",
        "catalogo_key": entry["catalogo_key"],
        "nome": entry["nome"],
        "ch": entry["ch"],
        "conceito": str(conceito),
        "tipo": "obrigatoria",
        "removivel": True,
        "is_calculo_nitae": bool(entry["is_calculo_nitae"]),
    }


def create_custom_discipline(
    nome: str,
    ch: int,
    conceito: str = "PENDENTE",
    tipo: str = "optativa",
) -> dict:
    """Instancia uma disciplina optativa/personalizada sem código de catálogo."""
    if isinstance(ch, bool):
        raise ValueError("Carga horária deve ser um inteiro positivo.")
    try:
        ch_int = int(ch)
    except (TypeError, ValueError) as exc:
        raise ValueError("Carga horária deve ser um inteiro positivo.") from exc
    if ch_int <= 0:
        raise ValueError("Carga horária deve ser maior que zero.")

    return {
        "id": f"OPT_{uuid.uuid4().hex[:8]}",
        "catalogo_key": "",
        "nome": str(nome),
        "ch": ch_int,
        "conceito": str(conceito),
        "tipo": str(tipo),
        "removivel": True,
        "is_calculo_nitae": False,
    }


def get_default_curriculum(curso_key: str = DEFAULT_COURSE_KEY) -> dict[str, list[dict]]:
    """Retorna os 10 períodos padrão do curso informado instanciados a partir do catálogo."""
    c_key = _validate_course_key(curso_key)
    curriculum: dict[str, list[dict]] = {str(i): [] for i in range(1, 11)}
    for entry in _RAW_CATALOGS[c_key]:
        sem = entry["semestre_recomendado"]
        curriculum[sem].append(
            create_catalog_discipline_instance(entry["catalogo_key"], curso_key=c_key)
        )
    return curriculum


def get_default_state() -> dict:
    """Retorna o estado raiz padrão no schema v4."""
    default_courses = {
        k: {"semestres": get_default_curriculum(k)} for k in COURSE_KEYS
    }
    return {
        "versao_schema": SCHEMA_VERSION,
        "curso_ativo": DEFAULT_COURSE_KEY,
        "curso": COURSES[DEFAULT_COURSE_KEY],
        "tema": "dark",
        "pet": get_default_pet(),
        "cursos_dados": default_courses,
        "semestres": default_courses[DEFAULT_COURSE_KEY]["semestres"],
    }
