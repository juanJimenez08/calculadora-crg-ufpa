"""Sistema de pet mascote (UFPA Engenharias), avaliação por CRG/horas e sprites 8-bit."""

from dataclasses import dataclass

from calculator import TIPOS_EXCLUIDOS, calcular_crg, formatar_crg

CONCEITOS_APROVADOS: frozenset[str] = frozenset({"EXC", "E", "BOM", "B", "REG", "R"})

PET_SPECIES: dict[str, dict] = {
    "telecom": {"formas": ("Sinalito", "Parabólix", "Antenox")},
    "eletrica": {"formas": ("Voltim", "Bobinax", "Teslavolt")},
    "computacao": {"formas": ("Bitling", "Chipcore", "Cyberbyte")},
    "biomedica": {"formas": ("Pulsinho", "Cardiohelix", "Biovita")},
}


@dataclass(frozen=True)
class PetStatus:
    """Estado consolidado do pet mascote derivado do histórico acadêmico."""

    especie: str
    nome_exibicao: str
    linhagem: tuple[str, str, str]
    estagio: int
    titulo_estagio: str
    forma_atual: str
    humor_key: str
    humor_label: str
    horas_aprovadas: int
    horas_proxima_evolucao: int | None
    faltam_horas_evolucao: int


def _calcular_horas_aprovadas(semestres: dict[str, list[dict]]) -> int:
    """Soma a carga horária das disciplinas efetivamente aprovadas."""
    if not isinstance(semestres, dict):
        return 0

    total = 0
    for disciplinas in semestres.values():
        if not isinstance(disciplinas, list):
            continue
        for disc in disciplinas:
            if not isinstance(disc, dict):
                continue

            raw_ch = disc.get("ch", 0)
            if isinstance(raw_ch, bool):
                continue
            try:
                ch = int(raw_ch)
            except (TypeError, ValueError):
                continue
            if ch <= 0:
                continue

            raw_tipo = disc.get("tipo", "obrigatoria")
            tipo = raw_tipo.strip().lower() if isinstance(raw_tipo, str) else "obrigatoria"
            if tipo in TIPOS_EXCLUIDOS:
                continue

            raw_conceito = disc.get("conceito")
            if not isinstance(raw_conceito, str):
                continue
            if raw_conceito.strip().upper() in CONCEITOS_APROVADOS:
                total += ch

    return total


def _determinar_humor(semestres: dict[str, list[dict]]) -> tuple[str, str]:
    """Determina chave e rótulo de humor a partir do CRG atual."""
    crg_res = calcular_crg(semestres)
    if crg_res.horas_contabilizadas == 0:
        return ("dormindo", "Dormindo")

    crg_val = float(formatar_crg(crg_res))
    if crg_val >= 8.50:
        return ("radiante", "Radiante")
    if crg_val >= 7.00:
        return ("saudavel", "Saudável")
    if crg_val >= 5.00:
        return ("cansado", "Cansado")
    return ("triste", "Triste")


def avaliar_pet(semestres: dict[str, list[dict]], pet_cfg: dict | None = None) -> PetStatus:
    """Avalia espécie, evolução por horas aprovadas e humor pelo CRG."""
    especie = "telecom"
    nome_custom = ""
    if isinstance(pet_cfg, dict):
        cand_especie = str(pet_cfg.get("especie") or "").strip().lower()
        if cand_especie in PET_SPECIES:
            especie = cand_especie
        nome_custom = str(pet_cfg.get("nome") or "").strip()

    horas_aprovadas = _calcular_horas_aprovadas(semestres)

    if horas_aprovadas < 1000:
        estagio = 1
        titulo_estagio = "Calouro"
        horas_proxima_evolucao: int | None = 1000
    elif horas_aprovadas < 2500:
        estagio = 2
        titulo_estagio = "Veterano"
        horas_proxima_evolucao = 2500
    else:
        estagio = 3
        titulo_estagio = "Formando"
        horas_proxima_evolucao = None

    faltam_horas_evolucao = (
        max(0, horas_proxima_evolucao - horas_aprovadas)
        if horas_proxima_evolucao is not None
        else 0
    )

    spec_info = PET_SPECIES[especie]
    forma_atual = spec_info["formas"][estagio - 1]
    nome_exibicao = nome_custom if nome_custom else forma_atual
    humor_key, humor_label = _determinar_humor(semestres)

    return PetStatus(
        especie=especie,
        nome_exibicao=nome_exibicao,
        linhagem=spec_info["formas"],
        estagio=estagio,
        titulo_estagio=titulo_estagio,
        forma_atual=forma_atual,
        humor_key=humor_key,
        humor_label=humor_label,
        horas_aprovadas=horas_aprovadas,
        horas_proxima_evolucao=horas_proxima_evolucao,
        faltam_horas_evolucao=faltam_horas_evolucao,
    )


_SPECIES_PALETTES: dict[str, dict[str, str]] = {
    "telecom": {
        "K": "#121826",
        "B": "#0EA5E9",
        "S": "#0369A1",
        "H": "#7DD3FC",
        "A": "#F97316",
        "G": "#22D3EE",
        "W": "#F8FAFC",
    },
    "eletrica": {
        "K": "#181425",
        "B": "#FACC15",
        "S": "#CA8A04",
        "H": "#FEF08A",
        "A": "#EA580C",
        "G": "#38BDF8",
        "W": "#FFFFFF",
    },
    "computacao": {
        "K": "#0F172A",
        "B": "#10B981",
        "S": "#047857",
        "H": "#6EE7B7",
        "A": "#8B5CF6",
        "G": "#34D399",
        "W": "#F1F5F9",
    },
    "biomedica": {
        "K": "#1F1624",
        "B": "#F43F5E",
        "S": "#BE123C",
        "H": "#FDA4AF",
        "A": "#14B8A6",
        "G": "#2DD4BF",
        "W": "#FFF1F2",
    },
}

_EFFECT_COLORS: dict[str, str] = {
    "Y": "#FACC15",  # Brilho dourado (radiante)
    "Z": "#FEF08A",  # Brilho suave (radiante)
    "P": "#93C5FD",  # Zzz sono (dormindo)
    "D": "#38BDF8",  # Gota de suor azul (cansado)
    "T": "#60A5FA",  # Lágrima / chuva (triste)
    "C": "#94A3B8",  # Nuvenzinha clara (triste)
    "U": "#64748B",  # Nuvenzinha escura (triste)
}

# Silhuetas base 16x16 ('.' = transparente, 'e'/'f' = blocos oculares 2x2)
_BASE_SPRITES: dict[tuple[str, int], tuple[str, ...]] = {
    ("telecom", 1): (
        "................",
        ".......AA.......",
        ".....KKHHKK.....",
        ".......KK.......",
        "....KKBBBBKK....",
        "...KHHBBBBHHK...",
        "...KBeeBBeeBK...",
        "...KBffBBffBK...",
        "...KBBGGGGBBK...",
        "...KBSGGGGSBK...",
        "....KSSSSSSK....",
        "....KGGKKGGK....",
        ".....KKKKKK.....",
        ".....KK..KK.....",
        "................",
        "................",
    ),
    ("telecom", 2): (
        "................",
        ".......AA.......",
        ".......KK.......",
        "......KHHK......",
        "..K..KBBBBK..K..",
        ".KGKKHHHHHHKKGK.",
        "KAGKBeeBBeeBKGAK",
        "KAGKBffBBffBKGAK",
        ".KGKBBGGGGBBKGK.",
        "..K.KBSGGSBK.K..",
        "....KSSSSSSK....",
        "....KAAKKAAK....",
        "....KBBKKBBK....",
        "....KSSKKSSK....",
        "....KKK..KKK....",
        "................",
    ),
    ("telecom", 3): (
        ".......AA.......",
        ".......KK.......",
        "......KHHK......",
        "......KBBK......",
        "..KKKBBBBBBKKK..",
        ".KHHKHHHHHHKHHK.",
        ".AGHKeeBBeeKHGA.",
        ".AGHKffBBffKHGA.",
        ".KGGKBBGGBBKGGK.",
        "..KKKSSSSSSKKK..",
        ".....KSSSSK.....",
        "....KBBKKBBK....",
        "...KSSK..KSSK...",
        "..KBBKKKKKKBBK..",
        "..KSSK....KSSK..",
        ".KKKK......KKKK.",
    ),
    ("eletrica", 1): (
        "................",
        "................",
        "....KK....KK....",
        "...KAAK..KAAK...",
        "...KHHKKKKHHK...",
        "...KBBBBBBBBK...",
        "..KBBeeBBeeBBK..",
        "..KBBffBBffBBK..",
        "..KBABBBBBBABK..",
        "..KBBBBBBBBBBK..",
        "...KSSSSSSSSK...",
        "....KGGKKGGK....",
        ".....KKKKKK.....",
        ".....KK..KK.....",
        "................",
        "................",
    ),
    ("eletrica", 2): (
        "................",
        "..AA........AA..",
        "..KAK......KAK..",
        "..KKAKKKKKKAKK..",
        "...KHHHHHHHHK...",
        "..KBBBBBBBBBBK..",
        ".KABBeeBBeeBBAK.",
        ".KABBffBBffBBAK.",
        ".KAKBBGGGGBBKAK.",
        ".KAKBSGGGGSBKAK.",
        "..K.KSSSSSSK.K..",
        "...KSSKKKKSSK...",
        "...KBBK..KBBK...",
        "...KAAK..KAAK...",
        "...KKK....KKK...",
        "................",
    ),
    ("eletrica", 3): (
        "................",
        ".G....KHHK....G.",
        ".KG..KAAAAK..GK.",
        ".KGGKHHHHHHKGGK.",
        "..KBBBBBBBBBBK..",
        ".KABBeeBBeeBBAK.",
        ".KABBffBBffBBAK.",
        "KGGKBBBBBBBBKGGK",
        "KG.KBBGGGGBBK.GK",
        "K..KBSGGGGSBK..K",
        "...KSSSSSSSSK...",
        "..KBBKKGGKKBBK..",
        "..KSSK.KK.KSSK..",
        "..KAAK....KAAK..",
        "..KKK......KKK..",
        "................",
    ),
    ("computacao", 1): (
        "................",
        ".....K....K.....",
        ".....A....A.....",
        "...KKKKKKKKKK...",
        "..KHHHHHHHHHHK..",
        "..KHBBBBBBBBHK..",
        "..KBBeeBBeeBBK..",
        "..KBBffBBffBBK..",
        "..KBGGGGGGGGBK..",
        "..KBSSSSSSSSBK..",
        "...KKKKKKKKKK...",
        "....KAAKKAAK....",
        "....KKKKKKKK....",
        "....KK....KK....",
        "................",
        "................",
    ),
    ("computacao", 2): (
        "................",
        "...AA......AA...",
        "...KK.KKKK.KK...",
        "....KHHHHHHK....",
        "...KBBBBBBBBK...",
        ".KKBHHHHHHHHBKK.",
        ".KAKBeeBBeeBKAK.",
        ".KAKBffBBffBKAK.",
        ".KKKGGGGGGGGKKK.",
        "..KBBSSSSSSBBK..",
        "..KBBKAAAAKBBK..",
        "...KKKSSSSKKK...",
        "....KBBKKBBK....",
        "....KSSKKSSK....",
        "...KKK....KKK...",
        "................",
    ),
    ("computacao", 3): (
        "................",
        "..A...AAAA...A..",
        "..KK.KHHHHK.KK..",
        "...KKBBBBBBKK...",
        ".KAKBBBBBBBBKAK.",
        "KAAKBeeBBeeBKAAK",
        "KGGKBffBBffBKGGK",
        "KAKBGGGGGGGGBKAK",
        ".K.KBBAAAABBK.K.",
        "...KBBAGGABBK...",
        "...KSSSSSSSSK...",
        "..KBBK.KK.KBBK..",
        "..KAAK....KAAK..",
        "..KSSK....KSSK..",
        "..KKK......KKK..",
        "................",
    ),
    ("biomedica", 1): (
        "................",
        "......A..G......",
        ".......KK.......",
        "....KKKHHKKK....",
        "...KHHBBBBHHK...",
        "..KBBBBBBBBBBK..",
        "..KBBeeBBeeBBK..",
        "..KBBffBBffBBK..",
        "..KBBAGGGGABBK..",
        "...KBBBBBBBBK...",
        "....KSSSSSSK....",
        ".....KSSSSK.....",
        "......KKKK......",
        ".....KK..KK.....",
        "................",
        "................",
    ),
    ("biomedica", 2): (
        "................",
        "..A..G....G..A..",
        "..G..A....A..G..",
        "...KK.KKKK.KK...",
        "...KHHHHHHHHK...",
        "..KBBBBBBBBBBK..",
        ".KGBBeeBBeeBBGK.",
        ".KGBBffBBffBBGK.",
        ".KAKBGGGGGGBKAK.",
        "..K.KBSGGSBK.K..",
        "....KSSSSSSK....",
        "...KAAKKKKAAK...",
        "...KBBK..KBBK...",
        "...KSSK..KSSK...",
        "...KKK....KKK...",
        "................",
    ),
    ("biomedica", 3): (
        "................",
        "..A..G.AA.G..A..",
        "..G..AKHHKA..G..",
        "...KKBBBBBBKK...",
        ".KGGKBBBBBBKGGK.",
        "KAAKBeeBBeeBKAAK",
        "KGGKBffBBffBKGGK",
        "KHKBGGGGGGGGBKHK",
        ".K.KBSWWWWBSK.K.",
        "...KBSGGGGSBK...",
        "...KSSSSSSSSK...",
        "..KAAKKGGKKAAK..",
        "..KBBK.KK.KBBK..",
        "..KSSK....KSSK..",
        "..KKK......KKK..",
        "................",
    ),
}

_EYE_PATTERNS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "saudavel": (("W", "K"), ("K", "K")),
    "radiante": (("W", "Y"), ("K", "K")),
    "dormindo": (("B", "B"), ("K", "K")),
    "cansado": (("S", "S"), ("K", "K")),
    "triste": (("S", "S"), ("W", "K")),
}


def _desaturate_cool_hex(hex_color: str) -> str:
    """Mistura uma cor hex com cinza-azulado frio para o humor triste."""
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    lum = int(0.299 * r + 0.587 * g + 0.114 * b)
    # Reduz saturação e puxa levemente para tom frio
    nr = max(0, min(255, int(r * 0.45 + lum * 0.40 + 82 * 0.15)))
    ng = max(0, min(255, int(g * 0.45 + lum * 0.40 + 102 * 0.15)))
    nb = max(0, min(255, int(b * 0.45 + lum * 0.35 + 132 * 0.20)))
    return f"#{nr:02X}{ng:02X}{nb:02X}"


def _apply_eyes(rows: list[list[str]], humor_key: str) -> tuple[int, int, int]:
    """Substitui marcadores 'e'/'f' pelos olhos do humor e retorna âncora ocular."""
    top_pair, bot_pair = _EYE_PATTERNS[humor_key]
    bot_eye_row = 7
    right_eye_col = 10
    left_eye_col = 5

    for r_idx, row in enumerate(rows):
        c_idx = 0
        while c_idx < len(row):
            ch = row[c_idx]
            if ch in ("e", "f") and c_idx + 1 < len(row) and row[c_idx + 1] == ch:
                pair = top_pair if ch == "e" else bot_pair
                row[c_idx] = pair[0]
                row[c_idx + 1] = pair[1]
                if ch == "f":
                    bot_eye_row = r_idx
                    if c_idx < 8:
                        left_eye_col = c_idx
                    else:
                        right_eye_col = c_idx + 1
                c_idx += 2
                continue
            c_idx += 1

    return left_eye_col, right_eye_col, bot_eye_row


def _paint_pixels(rows: list[list[str]], pixels: list[tuple[int, int, str]]) -> None:
    """Desenha pixels auxiliares dentro da grade 16x16."""
    for r, c, ch in pixels:
        if 0 <= r < 16 and 0 <= c < 16:
            rows[r][c] = ch


def obter_sprite_pet(
    especie: str,
    estagio: int,
    humor_key: str,
    frame: int = 0,
) -> tuple[list[str], dict[str, str]]:
    """Retorna grade 16x16 pixel-art e paleta #RRGGBB para o pet e humor dados."""
    especie_norm = str(especie or "").strip().lower()
    if especie_norm not in _SPECIES_PALETTES:
        especie_norm = "telecom"

    try:
        estagio_norm = max(1, min(3, int(estagio)))
    except (TypeError, ValueError):
        estagio_norm = 1

    humor_norm = str(humor_key or "").strip().lower()
    if humor_norm not in _EYE_PATTERNS:
        humor_norm = "saudavel"

    phase = int(frame) % 2
    base_rows = _BASE_SPRITES[(especie_norm, estagio_norm)]
    rows: list[list[str]] = [list(r) for r in base_rows]

    # Antenox (telecom estágio 3) ocupa toda a altura 0..15: pulsa arcos de ondas de rádio nos cantos superiores
    if especie_norm == "telecom" and estagio_norm == 3:
        if phase == 0:
            _paint_pixels(
                rows,
                [
                    (0, 5, "G"), (1, 4, "G"), (2, 4, "G"), (3, 5, "G"),
                    (0, 10, "G"), (1, 11, "G"), (2, 11, "G"), (3, 10, "G"),
                ],
            )
        else:
            _paint_pixels(
                rows,
                [
                    (0, 3, "G"), (1, 2, "G"), (2, 2, "G"), (3, 3, "G"),
                    (0, 7, "W"), (0, 8, "W"),
                    (0, 12, "G"), (1, 13, "G"), (2, 13, "G"), (3, 12, "G"),
                ],
            )
    # Movimento idle sutil no frame 1 para saudável/radiante (sobe 1px sem cortar bordas)
    elif humor_norm in ("saudavel", "radiante") and phase == 1:
        rows = rows[1:] + [list("." * 16)]

    left_eye_col, right_eye_col, bot_eye_row = _apply_eyes(rows, humor_norm)

    if humor_norm == "dormindo":
        if phase == 0:
            _paint_pixels(
                rows,
                [
                    (1, 12, "P"), (1, 13, "P"), (1, 14, "P"),
                    (2, 13, "P"),
                    (3, 12, "P"), (3, 13, "P"), (3, 14, "P"),
                ],
            )
        else:
            _paint_pixels(
                rows,
                [
                    (0, 13, "P"), (0, 14, "P"), (0, 15, "P"),
                    (1, 14, "P"),
                    (2, 13, "P"), (2, 14, "P"), (2, 15, "P"),
                    (3, 11, "P"),
                ],
            )
    elif humor_norm == "radiante":
        if phase == 0:
            _paint_pixels(
                rows,
                [
                    (0, 1, "Y"), (1, 0, "Y"), (1, 1, "Z"), (1, 2, "Y"), (2, 1, "Y"),
                    (0, 14, "Z"), (1, 14, "Y"),
                ],
            )
        else:
            _paint_pixels(
                rows,
                [
                    (1, 1, "Z"), (2, 0, "Y"),
                    (0, 14, "Y"), (1, 13, "Y"), (1, 14, "Z"), (1, 15, "Y"), (2, 14, "Y"),
                ],
            )
    elif humor_norm == "cansado":
        drop_row = 1 + phase
        drop_col = min(14, right_eye_col + 3)
        _paint_pixels(
            rows,
            [
                (drop_row, drop_col, "D"),
                (drop_row + 1, drop_col, "W"),
                (drop_row + 1, drop_col + 1, "D"),
                (drop_row + 2, drop_col, "D"),
                (drop_row + 2, drop_col + 1, "D"),
            ],
        )
    elif humor_norm == "triste":
        tear_row = min(14, bot_eye_row + 1 + phase)
        _paint_pixels(
            rows,
            [
                (tear_row, left_eye_col, "T"),
                (0, 12, "C"), (0, 13, "C"),
                (1, 11, "C"), (1, 12, "U"), (1, 13, "C"), (1, 14, "C"),
                (2 + phase, 12, "T"),
                (3 - phase, 14, "T"),
            ],
        )

    palette_src = dict(_SPECIES_PALETTES[especie_norm])
    if humor_norm == "triste":
        palette_src = {k: _desaturate_cool_hex(v) for k, v in palette_src.items()}
    palette_src.update(_EFFECT_COLORS)

    grid = ["".join(r) for r in rows]
    used_chars = {ch for r in grid for ch in r if ch != "."}
    palette = {ch: palette_src[ch] for ch in sorted(used_chars)}
    return grid, palette
