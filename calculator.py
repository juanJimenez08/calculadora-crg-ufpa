"""Cálculo puro de CR semestral e CRG (UFPA - conceitos EXC/BOM/REG/INS/SR)."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

PESOS_CONCEITO: dict[str, float] = {
    "EXC": 10.0,
    "BOM": 7.5,
    "REG": 5.0,
    "INS": 2.5,
}

_ALIASES_CONCEITO: dict[str, float] = {
    **PESOS_CONCEITO,
    "E": 10.0,
    "B": 7.5,
    "R": 5.0,
    "I": 2.5,
    "INSUFICIENTE": 2.5,
    "SR": 0.0,
}

TIPOS_EXCLUIDOS: set[str] = {"extensao", "estagio", "complementar"}


@dataclass(frozen=True)
class MetricsResult:
    """Resultado imutável dos índices acadêmicos calculados."""

    indice: float
    horas_contabilizadas: int
    pontos_acumulados: float
    disciplinas_concluidas: int


def obter_peso_conceito(conceito: str | None) -> float | None:
    """Retorna o peso numérico do conceito contabilizável ou None se ignorado."""
    if not isinstance(conceito, str):
        return None
    normalizado = conceito.strip().upper()
    return _ALIASES_CONCEITO.get(normalizado)


def disciplina_entra_no_calculo(disc: dict) -> bool:
    """Indica se uma disciplina entra no numerador e denominador do CR/CRG."""
    if not isinstance(disc, dict):
        return False

    raw_ch = disc.get("ch", 0)
    if isinstance(raw_ch, bool):
        return False
    try:
        ch = int(raw_ch)
    except (TypeError, ValueError):
        return False
    if ch <= 0:
        return False

    raw_tipo = disc.get("tipo", "obrigatoria")
    tipo = raw_tipo.strip().lower() if isinstance(raw_tipo, str) else "obrigatoria"
    if tipo in TIPOS_EXCLUIDOS:
        return False

    return obter_peso_conceito(disc.get("conceito")) is not None


def _calcular_metricas(disciplinas: Iterable[dict]) -> MetricsResult:
    """Agrega carga horária, pontos ponderados e índice para um conjunto de disciplinas."""
    horas_contabilizadas = 0
    pontos_acumulados = 0.0
    disciplinas_concluidas = 0

    for disc in disciplinas:
        if not disciplina_entra_no_calculo(disc):
            continue
        peso = obter_peso_conceito(disc.get("conceito"))
        if peso is None:
            continue
        ch = int(disc["ch"])
        horas_contabilizadas += ch
        pontos_acumulados += peso * ch
        disciplinas_concluidas += 1

    if horas_contabilizadas == 0:
        return MetricsResult(0.0, 0, 0.0, 0)

    indice = pontos_acumulados / horas_contabilizadas
    return MetricsResult(
        indice=indice,
        horas_contabilizadas=horas_contabilizadas,
        pontos_acumulados=pontos_acumulados,
        disciplinas_concluidas=disciplinas_concluidas,
    )


def calcular_cr_semestre(disciplinas: list[dict]) -> MetricsResult:
    """Calcula o Coeficiente de Rendimento (CR) de um semestre."""
    return _calcular_metricas(disciplinas)


def calcular_crg(semestres: dict[str, list[dict]]) -> MetricsResult:
    """Calcula o Coeficiente de Rendimento Geral (CRG) considerando todos os semestres."""
    todas_disciplinas = (
        disc for lista_semestre in semestres.values() for disc in lista_semestre
    )
    return _calcular_metricas(todas_disciplinas)


def formatar_cr(res: MetricsResult) -> str:
    """Formata o CR semestral no padrão SIGAA (2 casas decimais, ROUND_HALF_UP)."""
    if res.horas_contabilizadas == 0:
        return "—"
    valor = (
        Decimal(str(res.pontos_acumulados)) / Decimal(res.horas_contabilizadas)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return str(valor)


def formatar_crg(res: MetricsResult) -> str:
    """Formata o CRG geral no padrão SIGAA (4 casas decimais, ROUND_HALF_UP)."""
    if res.horas_contabilizadas == 0:
        return "0.0000"
    valor = (
        Decimal(str(res.pontos_acumulados)) / Decimal(res.horas_contabilizadas)
    ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return str(valor)
