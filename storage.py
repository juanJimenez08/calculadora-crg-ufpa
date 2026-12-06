"""Persistência JSON, migração v1/v2/v3->v4 multi-curso e importação/exportação."""

import json
from pathlib import Path
import sys
import uuid

from curriculum_data import (
    COURSE_KEYS,
    COURSES,
    DEFAULT_COURSE_KEY,
    PET_SPECIES_KEYS,
    SCHEMA_VERSION,
    create_catalog_discipline_instance,
    create_custom_discipline,
    get_default_curriculum,
    get_default_pet,
    get_default_state,
    is_calculo_nitae_name,
    normalize_discipline_name,
    resolve_catalog_key,
)

_LEGACY_TELECOM_OPTATIVAS = frozenset(
    {
        "TEORIA DA COMPUTACAO",
        "PROJETOS DE HARDWARE E INTERFACEAMENTO",
        "INTELIGENCIA COMPUTACIONAL",
    }
)
_LEGACY_TELECOM_SEM8_TO_SEM7 = frozenset(
    {
        "LEGISLACAO NA ENGENHARIA DE TELECOMUNICACOES",
        "EMPREENDEDORISMO E PLANO DE NEGOCIOS",
    }
)
_PENDING_CONCEITOS = frozenset({"PENDENTE", "—", ""})
_TITLE_TO_COURSE_KEY = {title.upper(): key for key, title in COURSES.items()}


def get_app_dir() -> Path:
    """Retorna o diretório base da aplicação (compatível com execução PyInstaller)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_default_save_path() -> Path:
    """Retorna o caminho padrão do arquivo de persistência notas_crg.json."""
    return get_app_dir() / "notas_crg.json"


def is_extra_semester(semestre: str) -> bool:
    """Retorna True se o semestre não for um dos períodos padrão ('1' a '10')."""
    sem_key = str(semestre)
    return not (sem_key.isdigit() and 1 <= int(sem_key) <= 10)


def _generate_unique_id(prefix: str, seen_ids: set[str]) -> str:
    """Gera um identificador único no formato <PREFIX>_<8hex>."""
    while True:
        candidate = f"{prefix}_{uuid.uuid4().hex[:8]}"
        if candidate not in seen_ids:
            return candidate


def _normalize_discipline(
    raw: dict,
    *,
    versao_raw: int,
    seen_ids: set[str],
    curso_key: str,
) -> dict:
    """Normaliza um registro de disciplina para o schema v4."""
    if not isinstance(raw, dict):
        raise ValueError("Cada disciplina deve ser um dicionário JSON válido.")

    raw_ch = raw.get("ch", raw.get("ch_padrao", 60))
    if isinstance(raw_ch, bool):
        raise ValueError(f"Carga horária inválida: {raw_ch!r}")
    try:
        ch_int = int(raw_ch)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Carga horária inválida: {raw_ch!r}") from exc
    if ch_int <= 0:
        raise ValueError("Carga horária deve ser maior que zero.")

    nome = str(raw.get("nome", ""))
    raw_id = str(raw.get("id") or "").strip()
    legacy_code = str(raw.get("codigo") or "").strip().upper()

    is_legacy_nitae_code = (
        versao_raw < 2
        and (legacy_code in {"EC01002", "EC01006"} or raw_id.upper() in {"EC01002", "EC01006"})
    )
    inferred_nitae = is_calculo_nitae_name(nome) or is_legacy_nitae_code
    is_calculo_nitae = bool(raw.get("is_calculo_nitae", inferred_nitae))

    if versao_raw < 2 and is_calculo_nitae and ch_int == 60:
        ch_int = 90

    raw_tipo = str(raw.get("tipo", "obrigatoria"))
    tipo = "obrigatoria" if raw_tipo == "tcc" else raw_tipo

    raw_catalog_key = raw.get("catalogo_key")
    if raw_catalog_key:
        catalogo_key = resolve_catalog_key(
            codigo=legacy_code or raw_id,
            nome=nome,
            catalogo_key=str(raw_catalog_key),
            curso_key=curso_key,
        )
    elif versao_raw >= 2 and raw_catalog_key == "" and tipo == "optativa":
        catalogo_key = ""
    else:
        catalogo_key = resolve_catalog_key(
            codigo=legacy_code or raw_id,
            nome=nome,
            curso_key=curso_key,
        )

    course_id = raw_id
    if not course_id or course_id in seen_ids:
        prefix = "DISC" if catalogo_key else "OPT"
        course_id = _generate_unique_id(prefix, seen_ids)
    seen_ids.add(course_id)

    return {
        "id": course_id,
        "catalogo_key": catalogo_key,
        "nome": nome,
        "ch": ch_int,
        "conceito": str(raw.get("conceito", "PENDENTE")),
        "tipo": tipo,
        "removivel": True,
        "is_calculo_nitae": is_calculo_nitae,
    }


def _semester_sort_key(key: str) -> tuple[int, int | str]:
    """Ordena chaves de semestre numericamente quando possível."""
    return (0, int(key)) if key.isdigit() else (1, key)


def _normalize_semestres_dict(
    raw_semestres: dict,
    *,
    versao_raw: int,
    seen_ids: set[str],
    curso_key: str,
) -> dict[str, list[dict]]:
    """Normaliza um dicionário de semestres para um curso específico."""
    semestres: dict[str, list[dict]] = {}
    for sem_key, courses in sorted(
        raw_semestres.items(),
        key=lambda item: _semester_sort_key(str(item[0])),
    ):
        str_key = str(sem_key)
        if not isinstance(courses, list):
            raise ValueError(f"O semestre '{str_key}' deve conter uma lista de disciplinas.")
        semestres[str_key] = [
            _normalize_discipline(
                c,
                versao_raw=versao_raw,
                seen_ids=seen_ids,
                curso_key=curso_key,
            )
            for c in courses
        ]
    return semestres


def _apply_telecom_v4_cleanup(semestres: dict[str, list[dict]]) -> None:
    """Aplica limpeza cirúrgica na grade migrada (< v4) de Telecomunicações."""
    for sem_key, courses in semestres.items():
        cleaned: list[dict] = []
        for disc in courses:
            norm_name = normalize_discipline_name(disc.get("nome", ""))
            if norm_name in _LEGACY_TELECOM_OPTATIVAS:
                conceito_norm = str(disc.get("conceito", "PENDENTE")).strip().upper()
                if conceito_norm in _PENDING_CONCEITOS:
                    continue
                disc["tipo"] = "optativa"
                disc["catalogo_key"] = ""
            cleaned.append(disc)
        semestres[sem_key] = cleaned

    if "8" in semestres:
        moved_to_sem7: list[dict] = []
        remaining_sem8: list[dict] = []
        for disc in semestres["8"]:
            norm_name = normalize_discipline_name(disc.get("nome", ""))
            conceito_norm = str(disc.get("conceito", "PENDENTE")).strip().upper()
            if norm_name in _LEGACY_TELECOM_SEM8_TO_SEM7 and conceito_norm in _PENDING_CONCEITOS:
                moved_to_sem7.append(disc)
            else:
                remaining_sem8.append(disc)

        if moved_to_sem7:
            semestres["8"] = remaining_sem8
            semestres.setdefault("7", []).extend(moved_to_sem7)


def _normalize_pet(raw_pet: object) -> dict:
    """Normaliza a estrutura do pet mascote."""
    if not isinstance(raw_pet, dict):
        return get_default_pet()
    especie = str(raw_pet.get("especie") or "telecom").strip().lower()
    if especie not in PET_SPECIES_KEYS:
        especie = "telecom"
    nome = str(raw_pet.get("nome") or "").strip()[:24]
    configurado = bool(raw_pet.get("configurado", False)) or bool(nome)
    return {"especie": especie, "nome": nome, "configurado": configurado}


def _resolve_course_key_from_data(data: dict) -> str:
    """Determina a chave de curso ativa a partir de 'curso_ativo' ou 'curso'."""
    raw_key = str(data.get("curso_ativo") or "").strip().lower()
    if raw_key in COURSE_KEYS:
        return raw_key

    raw_curso = str(data.get("curso") or "").strip().upper()
    if raw_curso in _TITLE_TO_COURSE_KEY:
        return _TITLE_TO_COURSE_KEY[raw_curso]

    return DEFAULT_COURSE_KEY


def _normalize_state(data: dict) -> dict:
    """Valida, migra (v1/v2/v3 -> v4) e normaliza o estado persistido."""
    if not isinstance(data, dict):
        raise ValueError("O arquivo JSON deve conter um objeto na raiz.")

    raw_cursos_dados = data.get("cursos_dados")
    has_v4_courses = isinstance(raw_cursos_dados, dict)

    default_ver = SCHEMA_VERSION if has_v4_courses else 1
    versao_raw_val = data.get("versao_schema", default_ver)
    try:
        versao_raw = int(versao_raw_val)
    except (TypeError, ValueError):
        versao_raw = default_ver

    curso_ativo = _resolve_course_key_from_data(data)
    seen_ids: set[str] = set()
    cursos_dados: dict[str, dict] = {}

    if has_v4_courses:
        for k in COURSE_KEYS:
            course_payload = raw_cursos_dados.get(k)
            if course_payload is None:
                cursos_dados[k] = {"semestres": get_default_curriculum(k)}
                continue
            if not isinstance(course_payload, dict) or not isinstance(
                course_payload.get("semestres"), dict
            ):
                raise ValueError(
                    f"O curso '{k}' em 'cursos_dados' deve conter um objeto 'semestres'."
                )
            cursos_dados[k] = {
                "semestres": _normalize_semestres_dict(
                    course_payload["semestres"],
                    versao_raw=versao_raw,
                    seen_ids=seen_ids,
                    curso_key=k,
                )
            }
    else:
        raw_semestres = data.get("semestres")
        if not isinstance(raw_semestres, dict):
            raise ValueError("O campo 'semestres' é obrigatório e deve ser um objeto.")

        migrated_semestres = _normalize_semestres_dict(
            raw_semestres,
            versao_raw=versao_raw,
            seen_ids=seen_ids,
            curso_key=curso_ativo,
        )
        if versao_raw < SCHEMA_VERSION and curso_ativo == "telecom":
            _apply_telecom_v4_cleanup(migrated_semestres)

        for k in COURSE_KEYS:
            if k == curso_ativo:
                cursos_dados[k] = {"semestres": migrated_semestres}
            else:
                cursos_dados[k] = {"semestres": get_default_curriculum(k)}

    return {
        "versao_schema": SCHEMA_VERSION,
        "curso_ativo": curso_ativo,
        "curso": COURSES[curso_ativo],
        "tema": str(data.get("tema") or "dark"),
        "pet": _normalize_pet(data.get("pet")),
        "cursos_dados": cursos_dados,
        "semestres": cursos_dados[curso_ativo]["semestres"],
    }


class StateManager:
    """Gerencia estado da grade curricular multi-curso e persistência em JSON."""

    def __init__(self, save_path: Path | None = None, auto_persist: bool = True) -> None:
        self.save_path = Path(save_path) if save_path is not None else get_default_save_path()
        self.auto_persist = bool(auto_persist)

        if self.save_path.exists():
            with self.save_path.open("r", encoding="utf-8") as fp:
                loaded = json.load(fp)
            self.state: dict = _normalize_state(loaded)
        else:
            self.state = get_default_state()

    @property
    def active_state(self) -> dict:
        """Retorna o estado principal."""
        return self.state

    @property
    def active_course_key(self) -> str:
        """Retorna a chave do curso ativo no estado atual."""
        return str(self.state["curso_ativo"])

    @property
    def active_course_title(self) -> str:
        """Retorna o título oficial do curso ativo."""
        return COURSES[self.active_course_key]

    @property
    def active_semestres(self) -> dict[str, list[dict]]:
        """Retorna o dicionário de semestres do curso ativo."""
        return self.state["semestres"]

    def _maybe_persist(self) -> None:
        if self.auto_persist:
            self.save_real()

    def _serialize_state(self) -> dict:
        """Cria cópia serializável do estado sem duplicar 'semestres' na raiz."""
        return {k: v for k, v in self.state.items() if k != "semestres"}

    def _find_course_index(self, semestre: str, course_id: str) -> tuple[list[dict], int] | None:
        courses = self.active_semestres.get(str(semestre))
        if courses is None:
            return None
        for idx, course in enumerate(courses):
            if course.get("id") == course_id:
                return courses, idx
        return None

    def set_active_course(self, curso_key: str) -> None:
        """Altera o curso ativo, sincroniza 'semestres' e persiste se habilitado."""
        key = str(curso_key or "").strip().lower()
        if key not in COURSE_KEYS:
            raise ValueError(f"Curso inválido: {curso_key!r}")
        self.state["curso_ativo"] = key
        self.state["curso"] = COURSES[key]
        self.state["semestres"] = self.state["cursos_dados"][key]["semestres"]
        self._maybe_persist()

    def toggle_calculo_ch(self, semestre: str, course_id: str) -> int | None:
        """Alterna entre 90h e 60h para Cálculo I/II (NITAE) e retorna a nova CH."""
        found = self._find_course_index(semestre, course_id)
        if found is None:
            return None
        courses, idx = found
        disc = courses[idx]
        if disc.get("is_calculo_nitae") is True:
            new_ch = 60 if int(disc["ch"]) == 90 else 90
            disc["ch"] = new_ch
            self._maybe_persist()
            return new_ch
        return None

    def save_real(self) -> None:
        """Persiste o estado principal no caminho configurado em UTF-8."""
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        with self.save_path.open("w", encoding="utf-8") as fp:
            json.dump(self._serialize_state(), fp, indent=2, ensure_ascii=False)

    def export_json(self, target_path: str | Path) -> None:
        """Exporta o estado atual para um arquivo JSON em UTF-8."""
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fp:
            json.dump(self._serialize_state(), fp, indent=2, ensure_ascii=False)

    def import_json(self, source_path: str | Path) -> dict:
        """Importa um JSON válido para o estado principal e retorna o estado carregado."""
        source = Path(source_path)
        with source.open("r", encoding="utf-8") as fp:
            raw = json.load(fp)
        self.state = _normalize_state(raw)
        self._maybe_persist()
        return self.active_state

    def set_conceito(self, semestre: str, course_id: str, conceito: str) -> None:
        """Atualiza o conceito de uma disciplina no curso ativo."""
        found = self._find_course_index(semestre, course_id)
        if found is None:
            return
        courses, idx = found
        courses[idx]["conceito"] = str(conceito)
        self._maybe_persist()

    def move_discipline(self, origem_sem: str, destino_sem: str, course_id: str) -> bool:
        """Move uma disciplina de um semestre para outro no curso ativo."""
        origem_key = str(origem_sem)
        destino_key = str(destino_sem)
        if origem_key == destino_key:
            return False

        semestres = self.active_semestres
        if origem_key not in semestres or destino_key not in semestres:
            return False

        found = self._find_course_index(origem_key, course_id)
        if found is None:
            return False

        origem_list, idx = found
        course = origem_list.pop(idx)
        semestres[destino_key].append(course)
        self._maybe_persist()
        return True

    def add_catalog_discipline(
        self,
        semestre: str,
        catalogo_key: str,
        conceito: str = "PENDENTE",
    ) -> dict:
        """Adiciona uma disciplina do catálogo oficial do curso ativo ao semestre informado."""
        disc = create_catalog_discipline_instance(
            catalogo_key=catalogo_key,
            conceito=conceito,
            curso_key=self.active_course_key,
        )
        sem_key = str(semestre)
        self.active_semestres.setdefault(sem_key, []).append(disc)
        self._maybe_persist()
        return disc

    def add_optativa(
        self,
        semestre: str,
        nome: str,
        ch: int,
        conceito: str = "PENDENTE",
    ) -> dict:
        """Adiciona uma disciplina optativa removível ao semestre informado."""
        disc = create_custom_discipline(nome=nome, ch=ch, conceito=conceito)
        sem_key = str(semestre)
        self.active_semestres.setdefault(sem_key, []).append(disc)
        self._maybe_persist()
        return disc

    def remove_discipline(self, semestre: str, course_id: str) -> bool:
        """Remove qualquer disciplina do semestre informado pelo ID."""
        found = self._find_course_index(semestre, course_id)
        if found is None:
            return False
        courses, idx = found
        courses.pop(idx)
        self._maybe_persist()
        return True

    remove_optativa = remove_discipline

    def add_semestre(self) -> str:
        """Adiciona um novo semestre vazio sequencial no curso ativo e retorna sua chave."""
        semestres = self.active_semestres
        next_num = max((int(k) for k in semestres if str(k).isdigit()), default=0) + 1
        new_key = str(next_num)
        semestres[new_key] = []
        self._maybe_persist()
        return new_key

    def remove_semestre(self, semestre: str) -> bool:
        """Remove um semestre extra (> 10º) e renumera os extras restantes a partir de '11'."""
        sem_key = str(semestre)
        semestres = self.active_semestres
        if not is_extra_semester(sem_key) or sem_key not in semestres:
            return False

        semestres.pop(sem_key)

        standard_items: list[tuple[str, list[dict]]] = []
        extra_numeric: list[tuple[int, list[dict]]] = []
        non_numeric: list[tuple[str, list[dict]]] = []

        for key, disciplinas in semestres.items():
            key_str = str(key)
            if key_str.isdigit():
                num = int(key_str)
                if num > 10:
                    extra_numeric.append((num, disciplinas))
                else:
                    standard_items.append((key_str, disciplinas))
            else:
                non_numeric.append((key_str, disciplinas))

        standard_items.sort(key=lambda item: int(item[0]))
        extra_numeric.sort(key=lambda item: item[0])

        rebuilt: dict[str, list[dict]] = {}
        for key_str, disciplinas in standard_items:
            rebuilt[key_str] = disciplinas
        for offset, (_old_num, disciplinas) in enumerate(extra_numeric, start=11):
            rebuilt[str(offset)] = disciplinas
        for key_str, disciplinas in non_numeric:
            rebuilt[key_str] = disciplinas

        self.state["cursos_dados"][self.active_course_key]["semestres"] = rebuilt
        self.state["semestres"] = self.state["cursos_dados"][self.active_course_key]["semestres"]
        self._maybe_persist()
        return True

    def set_tema(self, tema: str) -> None:
        """Define o tema visual no estado principal."""
        self.active_state["tema"] = str(tema)
        self._maybe_persist()

    def set_pet(self, especie: str, nome: str) -> dict:
        """Configura espécie e nome do pet mascote no estado principal."""
        especie_norm = str(especie or "").strip().lower()
        if especie_norm not in PET_SPECIES_KEYS:
            raise ValueError(f"Espécie de pet inválida: {especie!r}")
        nome_clean = str(nome or "").strip()[:24]
        if not nome_clean:
            raise ValueError("Informe um nome para o pet.")
        self.state["pet"] = {
            "especie": especie_norm,
            "nome": nome_clean,
            "configurado": True,
        }
        self._maybe_persist()
        return self.state["pet"]

    def reset_all(self) -> None:
        """Restaura os semestres do curso ativo para o padrão oficial, preservando outros cursos, pet e tema."""
        new_semestres = get_default_curriculum(self.active_course_key)
        self.state["cursos_dados"][self.active_course_key]["semestres"] = new_semestres
        self.state["semestres"] = new_semestres
        self._maybe_persist()
