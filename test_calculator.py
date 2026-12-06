"""Testes unitários e de integração para calculator, storage (v4) e pet_system."""

import json
from pathlib import Path
import re
import tempfile
import unittest

from calculator import (
    PESOS_CONCEITO,
    TIPOS_EXCLUIDOS,
    MetricsResult,
    calcular_cr_semestre,
    calcular_crg,
    disciplina_entra_no_calculo,
    formatar_cr,
    formatar_crg,
    obter_peso_conceito,
)
from curriculum_data import (
    COURSE_KEYS,
    COURSE_TITLE,
    COURSES,
    DEFAULT_COURSE_KEY,
    SCHEMA_VERSION,
    get_curriculum_catalog,
    normalize_discipline_name,
)
from pet_system import PET_SPECIES, PetStatus, avaliar_pet, obter_sprite_pet
from storage import StateManager, is_extra_semester


def _disc_v2(
    disc_id: str,
    ch: int,
    conceito: str,
    tipo: str = "obrigatoria",
    nome: str = "Disciplina Teste",
    catalogo_key: str = "DISCIPLINA_TESTE",
) -> dict:
    return {
        "id": disc_id,
        "catalogo_key": catalogo_key,
        "nome": nome,
        "ch": ch,
        "conceito": conceito,
        "tipo": tipo,
        "removivel": True,
    }


def _find_by_name(manager: StateManager, semestre: str, nome: str) -> dict:
    target = normalize_discipline_name(nome)
    for disc in manager.active_state["semestres"].get(str(semestre), []):
        if normalize_discipline_name(disc.get("nome", "")) == target:
            return disc
    raise AssertionError(f"Disciplina {nome!r} não encontrada no semestre {semestre!r}.")


def _set_conceito_by_name(
    manager: StateManager,
    semestre: str,
    nome: str,
    conceito: str,
) -> dict:
    disc = _find_by_name(manager, semestre, nome)
    manager.set_conceito(semestre, disc["id"], conceito)
    return disc


class TestCalculator(unittest.TestCase):
    """Casos de teste para pesos, formatação SIGAA, CR, CRG e StateManager v4."""

    def test_pesos_conceitos_aprovados_ins_e_nao_contabilizaveis(self) -> None:
        self.assertEqual(
            PESOS_CONCEITO,
            {"EXC": 10.0, "BOM": 7.5, "REG": 5.0, "INS": 2.5},
        )
        self.assertEqual(TIPOS_EXCLUIDOS, {"extensao", "estagio", "complementar"})

        self.assertEqual(obter_peso_conceito("EXC"), 10.0)
        self.assertEqual(obter_peso_conceito("BOM"), 7.5)
        self.assertEqual(obter_peso_conceito("REG"), 5.0)
        self.assertEqual(obter_peso_conceito("INS"), 2.5)
        self.assertEqual(obter_peso_conceito("E"), 10.0)
        self.assertEqual(obter_peso_conceito("B"), 7.5)
        self.assertEqual(obter_peso_conceito("R"), 5.0)
        self.assertEqual(obter_peso_conceito("I"), 2.5)
        self.assertEqual(obter_peso_conceito("INSUFICIENTE"), 2.5)
        self.assertEqual(obter_peso_conceito("SR"), 0.0)
        self.assertEqual(obter_peso_conceito("  exc "), 10.0)
        self.assertEqual(obter_peso_conceito(" ins "), 2.5)
        self.assertEqual(obter_peso_conceito(" sr "), 0.0)

        nao_contabilizaveis = [
            "PENDENTE",
            "—",
            "CURSANDO",
            "MATRICULADO",
            "TRANCADO",
            "SEM CONCEITO",
            "REPROVADO",
            "",
            None,
        ]
        for conceito in nao_contabilizaveis:
            with self.subTest(conceito=conceito):
                self.assertIsNone(obter_peso_conceito(conceito))

    def test_historico_real_discente_ufpa(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "estado_padrao.json",
                auto_persist=False,
            )

            notas_por_semestre: dict[str, list[tuple[str, str]]] = {
                "1": [
                    ("Física I", "EXC"),
                    ("Eletrônica Digital", "BOM"),
                    ("Programação", "EXC"),
                    ("Projetos de Engenharia I", "BOM"),
                    ("Cálculo I", "EXC"),
                ],
                "2": [
                    ("Estrutura de Dados", "EXC"),
                    ("Arquitetura e Organização de Computadores", "BOM"),
                    ("Álgebra Linear", "EXC"),
                    ("Variáveis Complexas", "BOM"),
                    ("Projeto de Engenharia II", "EXC"),
                    ("Física II", "REG"),
                    ("Cálculo II", "BOM"),
                ],
                "3": [
                    ("Cálculo III", "BOM"),
                    ("Circuitos Elétricos I", "BOM"),
                    ("Redes de Computadores", "BOM"),
                    ("Sistemas Operacionais", "REG"),
                    ("Funções Especiais em Telecomunicações", "EXC"),
                    ("Cálculo Vetorial", "EXC"),
                ],
                "4": [
                    ("Eletrônica Analógica", "EXC"),
                    ("Probabilidade e Estatística", "BOM"),
                    ("Sinais e Sistemas", "BOM"),
                    ("Ciência e Tecnologia de Materiais", "BOM"),
                    ("Circuitos Elétricos II", "BOM"),
                ],
                "5": [
                    ("Processos Estocásticos", "BOM"),
                    ("Microprocessadores e Microcontroladores", "EXC"),
                    ("Projetos de Engenharia III", "EXC"),
                    ("Processamento Digital de Sinais", "EXC"),
                    ("Comunicação e Sociedade", "EXC"),
                    ("Teoria das Comunicações", "BOM"),
                ],
                "6": [
                    ("Teoria Eletromagnética", "BOM"),
                    ("Métodos Numéricos para Engenharia", "BOM"),
                    ("Técnicas de Otimização", "BOM"),
                ],
                "7": [
                    ("Metodologia Científica", "EXC"),
                    ("Comunicação Digital", "EXC"),
                    ("Teoria de Ondas Guiadas", "EXC"),
                ],
            }

            for sem, pares in notas_por_semestre.items():
                for nome, conceito in pares:
                    _set_conceito_by_name(manager, sem, nome, conceito)

            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["ch"], 90)
            self.assertEqual(_find_by_name(manager, "2", "Cálculo II")["ch"], 90)

            manager.add_optativa("3", "Teoria da Computação", 30, "REG")
            manager.add_optativa("6", "Projetos de Hardware e Interfaceamento", 60, "BOM")
            manager.add_optativa(
                "6",
                "Tópicos Especiais em Sistemas de Telecomunicações I",
                60,
                "EXC",
            )
            manager.add_optativa("7", "Inteligência Computacional", 60, "EXC")

            esperados_cr = {
                "1": "9.04",
                "2": "8.08",
                "3": "7.68",
                "4": "8.18",
                "5": "9.38",
                "6": "8.00",
                "7": "10.00",
                "8": "—",
            }
            for sem, esperado in esperados_cr.items():
                with self.subTest(semestre=sem):
                    res_sem = calcular_cr_semestre(manager.active_state["semestres"][sem])
                    self.assertEqual(formatar_cr(res_sem), esperado)

            crg = calcular_crg(manager.active_state["semestres"])
            self.assertEqual(crg.horas_contabilizadas, 2400)
            self.assertAlmostEqual(crg.pontos_acumulados, 20475.0, places=6)
            self.assertAlmostEqual(crg.indice, 8.53125, places=6)
            self.assertEqual(formatar_crg(crg), "8.5313")

    def test_reprovacao_ins_e_readicao_disciplina(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "estado_padrao.json",
                auto_persist=False,
            )

            fisica = _set_conceito_by_name(manager, "1", "Física I", "INS")
            re_added = manager.add_catalog_discipline("2", fisica["catalogo_key"], "EXC")
            self.assertNotEqual(re_added["id"], fisica["id"])
            self.assertEqual(re_added["catalogo_key"], fisica["catalogo_key"])

            res_sem1 = calcular_cr_semestre(manager.active_state["semestres"]["1"])
            res_sem2 = calcular_cr_semestre(manager.active_state["semestres"]["2"])
            self.assertEqual(res_sem1.horas_contabilizadas, 60)
            self.assertAlmostEqual(res_sem1.pontos_acumulados, 150.0, places=6)
            self.assertEqual(formatar_cr(res_sem1), "2.50")

            self.assertEqual(res_sem2.horas_contabilizadas, 60)
            self.assertAlmostEqual(res_sem2.pontos_acumulados, 600.0, places=6)
            self.assertEqual(formatar_cr(res_sem2), "10.00")

            crg = calcular_crg(manager.active_state["semestres"])
            self.assertEqual(crg.horas_contabilizadas, 120)
            self.assertAlmostEqual(crg.pontos_acumulados, 750.0, places=6)
            self.assertEqual(crg.disciplinas_concluidas, 2)
            self.assertEqual(formatar_crg(crg), "6.2500")

    def test_remocao_flexivel_qualquer_disciplina(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "estado_padrao.json",
                auto_persist=False,
            )

            fisica = _set_conceito_by_name(manager, "1", "Física I", "EXC")
            _set_conceito_by_name(manager, "1", "Cálculo I", "BOM")

            antes = calcular_cr_semestre(manager.active_state["semestres"]["1"])
            self.assertEqual(antes.horas_contabilizadas, 150)

            removed = manager.remove_discipline("1", fisica["id"])
            self.assertTrue(removed)

            sem_fisica = calcular_cr_semestre(manager.active_state["semestres"]["1"])
            self.assertEqual(sem_fisica.horas_contabilizadas, 90)
            self.assertAlmostEqual(sem_fisica.pontos_acumulados, 675.0, places=6)
            self.assertEqual(formatar_cr(sem_fisica), "7.50")

            readicionada = manager.add_catalog_discipline("1", fisica["catalogo_key"], "EXC")
            self.assertEqual(readicionada["catalogo_key"], fisica["catalogo_key"])

            depois = calcular_cr_semestre(manager.active_state["semestres"]["1"])
            self.assertEqual(depois.horas_contabilizadas, 150)
            self.assertAlmostEqual(depois.pontos_acumulados, 1275.0, places=6)
            self.assertEqual(formatar_cr(depois), "8.50")

    def test_tcc_sempre_incluido(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "estado_padrao.json",
                auto_persist=False,
            )

            tcc = _set_conceito_by_name(
                manager,
                "10",
                "Trabalho de Conclusão de Curso - TCC",
                "EXC",
            )
            self.assertEqual(tcc["ch"], 240)

            res_sem10 = calcular_cr_semestre(manager.active_state["semestres"]["10"])
            self.assertEqual(res_sem10.horas_contabilizadas, 240)
            self.assertAlmostEqual(res_sem10.pontos_acumulados, 2400.0, places=6)
            self.assertEqual(res_sem10.disciplinas_concluidas, 1)
            self.assertEqual(formatar_cr(res_sem10), "10.00")

            crg = calcular_crg(manager.active_state["semestres"])
            self.assertEqual(crg.horas_contabilizadas, 240)
            self.assertAlmostEqual(crg.pontos_acumulados, 2400.0, places=6)
            self.assertEqual(formatar_crg(crg), "10.0000")

        legado_tcc = _disc_v2(
            "TC01024",
            240,
            "BOM",
            tipo="tcc",
            nome="Trabalho de Conclusão de Curso - TCC",
            catalogo_key="TRABALHO_DE_CONCLUSAO_DE_CURSO_TCC",
        )
        self.assertTrue(disciplina_entra_no_calculo(legado_tcc))
        res_legado = calcular_crg({"10": [legado_tcc]})
        self.assertEqual(res_legado.horas_contabilizadas, 240)
        self.assertEqual(formatar_crg(res_legado), "7.5000")

    def test_exclusao_tipos_extensao_estagio_complementar(self) -> None:
        disciplinas = [
            _disc_v2("OB1", 60, "REG", tipo="obrigatoria"),
            _disc_v2("OP1", 60, "EXC", tipo="optativa", catalogo_key=""),
            _disc_v2("EXT1", 60, "EXC", tipo="extensao", catalogo_key=""),
            _disc_v2("EST1", 120, "EXC", tipo="estagio", catalogo_key=""),
            _disc_v2("CMP1", 60, "EXC", tipo="complementar", catalogo_key=""),
        ]
        for tipo in ("extensao", "estagio", "complementar"):
            self.assertFalse(
                disciplina_entra_no_calculo(_disc_v2("X", 60, "EXC", tipo=tipo))
            )

        res = calcular_cr_semestre(disciplinas)
        self.assertEqual(res.horas_contabilizadas, 120)
        self.assertAlmostEqual(res.pontos_acumulados, 900.0, places=6)
        self.assertEqual(res.disciplinas_concluidas, 2)
        self.assertEqual(formatar_cr(res), "7.50")

    def test_semestre_vazio_e_estado_sem_concluidas(self) -> None:
        vazio_sem = calcular_cr_semestre([])
        vazio_crg = calcular_crg({})
        self.assertEqual(vazio_sem, MetricsResult(0.0, 0, 0.0, 0))
        self.assertEqual(vazio_crg, MetricsResult(0.0, 0, 0.0, 0))
        self.assertEqual(formatar_cr(vazio_sem), "—")
        self.assertEqual(formatar_crg(vazio_crg), "0.0000")

        semestres_pendentes = {
            "1": [_disc_v2("D1", 60, "PENDENTE")],
            "2": [_disc_v2("D2", 90, "CURSANDO")],
            "3": [_disc_v2("D3", 60, "MATRICULADO")],
            "4": [_disc_v2("D4", 60, "TRANCADO")],
            "5": [],
        }
        res_pendente = calcular_crg(semestres_pendentes)
        self.assertEqual(res_pendente, MetricsResult(0.0, 0, 0.0, 0))
        self.assertEqual(formatar_crg(res_pendente), "0.0000")

    def test_migracao_json_v1_calculo_60h_para_90h(self) -> None:
        v1_payload = {
            "curso": "Engenharia de Telecomunicações - UFPA",
            "versao_schema": 1,
            "incluir_tcc": False,
            "tema": "dark",
            "semestres": {
                "1": [
                    {
                        "id": "EC01001",
                        "codigo": "EC01001",
                        "nome": "Física I",
                        "ch": 60,
                        "ch_padrao": 60,
                        "conceito": "EXC",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    },
                    {
                        "id": "EC01003",
                        "codigo": "EC01003",
                        "nome": "Eletrônica Digital",
                        "ch": 90,
                        "ch_padrao": 90,
                        "conceito": "BOM",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    },
                    {
                        "id": "EC01004",
                        "codigo": "EC01004",
                        "nome": "Programação",
                        "ch": 90,
                        "ch_padrao": 90,
                        "conceito": "EXC",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    },
                    {
                        "id": "EC01005",
                        "codigo": "EC01005",
                        "nome": "Projetos de Engenharia I",
                        "ch": 60,
                        "ch_padrao": 60,
                        "conceito": "BOM",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    },
                    {
                        "id": "EC01002",
                        "codigo": "EC01002",
                        "nome": "Cálculo I",
                        "ch": 60,
                        "ch_padrao": 60,
                        "conceito": "EXC",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    },
                ],
                "2": [
                    {
                        "id": "EC01006",
                        "codigo": "EC01006",
                        "nome": "Cálculo II",
                        "ch": 60,
                        "ch_padrao": 60,
                        "conceito": "PENDENTE",
                        "tipo": "obrigatoria",
                        "removivel": False,
                    }
                ],
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "v1_state.json"
            json_path.write_text(json.dumps(v1_payload, ensure_ascii=False), encoding="utf-8")

            manager = StateManager(save_path=json_path, auto_persist=False)
            state = manager.active_state

            self.assertEqual(state["versao_schema"], SCHEMA_VERSION)
            self.assertNotIn("incluir_tcc", state)
            self.assertEqual(
                state["pet"],
                {"especie": "telecom", "nome": "", "configurado": False},
            )

            calculo_1 = _find_by_name(manager, "1", "Cálculo I")
            calculo_2 = _find_by_name(manager, "2", "Cálculo II")
            self.assertEqual(calculo_1["ch"], 90)
            self.assertTrue(calculo_1["removivel"])
            self.assertEqual(calculo_2["ch"], 90)
            self.assertTrue(calculo_2["removivel"])

            for sem_courses in state["semestres"].values():
                for disc in sem_courses:
                    self.assertTrue(disc["removivel"])

            res_sem1 = calcular_cr_semestre(state["semestres"]["1"])
            self.assertEqual(res_sem1.horas_contabilizadas, 390)
            self.assertEqual(formatar_cr(res_sem1), "9.04")

    def test_migracao_v2_para_v4_curso_e_pet(self) -> None:
        v2_payload = {
            "curso": "Engenharia de Telecomunicações - UFPA (Currículo 2022.2)",
            "versao_schema": 2,
            "tema": "light",
            "pet": {"especie": "INVALIDA", "nome": "  Sparky  "},
            "semestres": {
                "1": [
                    _disc_v2("D1", 60, "EXC", nome="Física I", catalogo_key="FISICA_I"),
                ],
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "v2_state.json"
            json_path.write_text(json.dumps(v2_payload, ensure_ascii=False), encoding="utf-8")

            manager = StateManager(save_path=json_path, auto_persist=False)
            state = manager.active_state

            self.assertEqual(SCHEMA_VERSION, 4)
            self.assertEqual(state["versao_schema"], SCHEMA_VERSION)
            self.assertEqual(state["curso_ativo"], DEFAULT_COURSE_KEY)
            self.assertEqual(state["curso"], COURSE_TITLE)
            self.assertNotIn("Currículo 2022.2", state["curso"])
            self.assertEqual(set(state["cursos_dados"].keys()), set(COURSE_KEYS))
            self.assertEqual(
                state["pet"],
                {"especie": "telecom", "nome": "Sparky", "configurado": True},
            )

    def test_quatro_cursos_oficiais_e_isolamento(self) -> None:
        esperado_qtd = {
            "telecom": 44,
            "computacao": 38,
            "eletrica": 56,
            "biomedica": 46,
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "multi_curso.json",
                auto_persist=False,
            )
            self.assertEqual(manager.active_course_key, "telecom")
            self.assertEqual(manager.active_course_title, COURSES["telecom"])

            for curso_key, total_esperado in esperado_qtd.items():
                with self.subTest(curso=curso_key):
                    catalog = get_curriculum_catalog(curso_key)
                    self.assertEqual(len(catalog), total_esperado)

                    manager.set_active_course(curso_key)
                    self.assertEqual(manager.active_course_key, curso_key)
                    self.assertEqual(manager.active_course_title, COURSES[curso_key])

                    semestres = manager.active_semestres
                    todas = [d for lista in semestres.values() for d in lista]
                    self.assertEqual(len(todas), total_esperado)

                    sem1 = semestres["1"]
                    self.assertGreaterEqual(len(sem1), 5)
                    self.assertLessEqual(len(sem1), 7)
                    for disc in sem1:
                        self.assertEqual(disc["tipo"], "obrigatoria")
                        self.assertTrue(disc["catalogo_key"])

                    por_nome = {normalize_discipline_name(d["nome"]): d for d in todas}
                    self.assertIn("CALCULO I", por_nome)
                    self.assertIn("CALCULO II", por_nome)
                    self.assertEqual(por_nome["CALCULO I"]["ch"], 90)
                    self.assertTrue(por_nome["CALCULO I"]["is_calculo_nitae"])
                    self.assertEqual(por_nome["CALCULO II"]["ch"], 90)
                    self.assertTrue(por_nome["CALCULO II"]["is_calculo_nitae"])

            # Isolamento de notas ao alternar entre cursos
            manager.set_active_course("telecom")
            _set_conceito_by_name(manager, "1", "Cálculo I", "EXC")
            _set_conceito_by_name(manager, "1", "Física I", "BOM")

            manager.set_active_course("computacao")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "PENDENTE")
            _set_conceito_by_name(manager, "1", "Cálculo I", "REG")

            manager.set_active_course("eletrica")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "PENDENTE")
            _set_conceito_by_name(manager, "1", "Cálculo I", "INS")

            manager.set_active_course("biomedica")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "PENDENTE")

            manager.set_active_course("telecom")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "EXC")
            self.assertEqual(_find_by_name(manager, "1", "Física I")["conceito"], "BOM")

            manager.set_active_course("computacao")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "REG")

            manager.set_active_course("eletrica")
            self.assertEqual(_find_by_name(manager, "1", "Cálculo I")["conceito"], "INS")

    def test_toggle_calculo_ch_nitae(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "nitae.json",
                auto_persist=False,
            )
            for nome, conceito in (
                ("Física I", "EXC"),
                ("Eletrônica Digital", "BOM"),
                ("Programação", "EXC"),
                ("Projetos de Engenharia I", "BOM"),
                ("Cálculo I", "EXC"),
            ):
                _set_conceito_by_name(manager, "1", nome, conceito)

            calc1 = _find_by_name(manager, "1", "Cálculo I")
            self.assertEqual(calc1["ch"], 90)
            self.assertEqual(formatar_cr(calcular_cr_semestre(manager.active_semestres["1"])), "9.04")

            nova_ch = manager.toggle_calculo_ch("1", calc1["id"])
            self.assertEqual(nova_ch, 60)
            self.assertEqual(calc1["ch"], 60)
            self.assertEqual(formatar_cr(calcular_cr_semestre(manager.active_semestres["1"])), "8.96")

            nova_ch_volta = manager.toggle_calculo_ch("1", calc1["id"])
            self.assertEqual(nova_ch_volta, 90)
            self.assertEqual(calc1["ch"], 90)
            self.assertEqual(formatar_cr(calcular_cr_semestre(manager.active_semestres["1"])), "9.04")

            fisica1 = _find_by_name(manager, "1", "Física I")
            self.assertIsNone(manager.toggle_calculo_ch("1", fisica1["id"]))
            self.assertEqual(fisica1["ch"], 60)
            self.assertIsNone(manager.toggle_calculo_ch("1", "ID_INEXISTENTE"))

    def test_migracao_v3_para_v4_limpeza_telecom(self) -> None:
        v3_payload = {
            "versao_schema": 3,
            "curso": "Engenharia de Telecomunicações - UFPA",
            "tema": "dark",
            "pet": {"especie": "telecom", "nome": "", "configurado": False},
            "semestres": {
                "3": [
                    _disc_v2(
                        "DISC_CALC3",
                        60,
                        "BOM",
                        nome="Cálculo III",
                        catalogo_key="CALCULO_III",
                    ),
                    _disc_v2(
                        "DISC_TC",
                        30,
                        "PENDENTE",
                        nome="Teoria da Computação",
                        catalogo_key="TEORIA_DA_COMPUTACAO",
                    ),
                ],
                "6": [
                    _disc_v2(
                        "DISC_TE",
                        60,
                        "BOM",
                        nome="Teoria Eletromagnética",
                        catalogo_key="TEORIA_ELETROMAGNETICA",
                    ),
                    _disc_v2(
                        "DISC_PHI",
                        60,
                        "PENDENTE",
                        nome="Projetos de Hardware e Interfaceamento",
                        catalogo_key="PROJETOS_DE_HARDWARE_E_INTERFACEAMENTO",
                    ),
                ],
                "7": [
                    _disc_v2(
                        "DISC_MC",
                        30,
                        "EXC",
                        nome="Metodologia Científica",
                        catalogo_key="METODOLOGIA_CIENTIFICA",
                    ),
                    _disc_v2(
                        "DISC_IC",
                        60,
                        "EXC",
                        nome="Inteligência Computacional",
                        catalogo_key="INTELIGENCIA_COMPUTACIONAL",
                    ),
                ],
                "8": [
                    _disc_v2(
                        "DISC_LEG",
                        30,
                        "PENDENTE",
                        nome="Legislação na Engenharia de Telecomunicações",
                        catalogo_key="LEGISLACAO_NA_ENGENHARIA_DE_TELECOMUNICACOES",
                    ),
                    _disc_v2(
                        "DISC_EMP",
                        30,
                        "PENDENTE",
                        nome="Empreendedorismo e Plano de Negócios",
                        catalogo_key="EMPREENDEDORISMO_E_PLANO_DE_NEGOCIOS",
                    ),
                    _disc_v2(
                        "DISC_ANT",
                        60,
                        "PENDENTE",
                        nome="Antenas e Propagação",
                        catalogo_key="ANTENAS_E_PROPAGACAO",
                    ),
                ],
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "v3_state.json"
            json_path.write_text(json.dumps(v3_payload, ensure_ascii=False), encoding="utf-8")

            manager = StateManager(save_path=json_path, auto_persist=False)
            state = manager.active_state

            self.assertEqual(state["versao_schema"], 4)
            self.assertEqual(state["curso_ativo"], "telecom")

            nomes_sem3 = [d["nome"] for d in state["semestres"]["3"]]
            self.assertEqual(nomes_sem3, ["Cálculo III"])

            nomes_sem6 = [d["nome"] for d in state["semestres"]["6"]]
            self.assertEqual(nomes_sem6, ["Teoria Eletromagnética"])

            sem7_by_name = {d["nome"]: d for d in state["semestres"]["7"]}
            self.assertIn("Inteligência Computacional", sem7_by_name)
            ic_disc = sem7_by_name["Inteligência Computacional"]
            self.assertEqual(ic_disc["tipo"], "optativa")
            self.assertEqual(ic_disc["catalogo_key"], "")
            self.assertEqual(ic_disc["conceito"], "EXC")

            self.assertIn("Legislação na Engenharia de Telecomunicações", sem7_by_name)
            self.assertIn("Empreendedorismo e Plano de Negócios", sem7_by_name)

            nomes_sem8 = [d["nome"] for d in state["semestres"]["8"]]
            self.assertEqual(nomes_sem8, ["Antenas e Propagação"])

    def test_set_pet_validacao_e_persistencia(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = Path(tmpdir) / "notas_crg.json"
            manager = StateManager(save_path=save_path, auto_persist=True)

            with self.assertRaises(ValueError):
                manager.set_pet("inexistente", "Rex")
            with self.assertRaises(ValueError):
                manager.set_pet("eletrica", "   ")

            pet = manager.set_pet("COMPUTACAO", "  Bytezinho  ")
            self.assertEqual(
                pet,
                {"especie": "computacao", "nome": "Bytezinho", "configurado": True},
            )
            persisted = json.loads(save_path.read_text(encoding="utf-8"))
            self.assertEqual(persisted["pet"], pet)

    def test_avaliar_pet_estagios_e_ins_nao_soma_evolucao(self) -> None:
        # Estágio 1 (< 1000h): 900h aprovadas + 300h INS + 120h SR + 60h extensao EXC
        sem_estagio1 = {
            "1": [
                _disc_v2("A1", 900, "EXC"),
                _disc_v2("I1", 300, "INS"),
                _disc_v2("S1", 120, "SR"),
                _disc_v2("E1", 60, "EXC", tipo="extensao", catalogo_key=""),
            ]
        }
        status1 = avaliar_pet(sem_estagio1, {"especie": "eletrica", "nome": ""})
        self.assertIsInstance(status1, PetStatus)
        self.assertFalse(hasattr(status1, "curso_inspiracao"))
        self.assertEqual(status1.especie, "eletrica")
        self.assertEqual(status1.linhagem, ("Voltim", "Bobinax", "Teslavolt"))
        self.assertEqual(status1.estagio, 1)
        self.assertEqual(status1.titulo_estagio, "Calouro")
        self.assertEqual(status1.forma_atual, "Voltim")
        self.assertEqual(status1.nome_exibicao, "Voltim")
        self.assertEqual(status1.horas_aprovadas, 900)
        self.assertEqual(status1.horas_proxima_evolucao, 1000)
        self.assertEqual(status1.faltam_horas_evolucao, 100)
        # CRG = (900*10 + 300*2.5 + 120*0) / 1320 = 9750 / 1320 = 7.3864 -> saudavel
        self.assertEqual(status1.humor_key, "saudavel")

        # Estágio 2 (1000-2499h) mesmo com INS suficiente para ultrapassar 2500h se contasse
        sem_estagio2 = {
            "1": [
                _disc_v2("A1", 1000, "BOM"),
                _disc_v2("I1", 1600, "INS"),
                _disc_v2("I2", 60, "I"),
                _disc_v2("I3", 60, "INSUFICIENTE"),
            ]
        }
        status2 = avaliar_pet(sem_estagio2, {"especie": "computacao", "nome": "Turing"})
        self.assertEqual(status2.linhagem, ("Bitling", "Chipcore", "Cyberbyte"))
        self.assertEqual(status2.estagio, 2)
        self.assertEqual(status2.titulo_estagio, "Veterano")
        self.assertEqual(status2.forma_atual, "Chipcore")
        self.assertEqual(status2.nome_exibicao, "Turing")
        self.assertEqual(status2.horas_aprovadas, 1000)
        self.assertEqual(status2.horas_proxima_evolucao, 2500)
        self.assertEqual(status2.faltam_horas_evolucao, 1500)
        # CRG < 5.00 devido ao peso das reprovações INS -> triste
        self.assertEqual(status2.humor_key, "triste")

        # Estágio 3 (>= 2500h) usando aliases E, B, R
        sem_estagio3 = {
            "1": [
                _disc_v2("A1", 1000, "E"),
                _disc_v2("A2", 1000, "B"),
                _disc_v2("A3", 500, "R"),
            ]
        }
        status3 = avaliar_pet(sem_estagio3, {"especie": "biomedica", "nome": ""})
        self.assertEqual(status3.linhagem, ("Pulsinho", "Cardiohelix", "Biovita"))
        self.assertEqual(status3.estagio, 3)
        self.assertEqual(status3.titulo_estagio, "Formando")
        self.assertEqual(status3.forma_atual, "Biovita")
        self.assertEqual(status3.horas_aprovadas, 2500)
        self.assertIsNone(status3.horas_proxima_evolucao)
        self.assertEqual(status3.faltam_horas_evolucao, 0)

    def test_avaliar_pet_todos_os_cinco_humores(self) -> None:
        casos = [
            ("dormindo", "Dormindo", {"1": [_disc_v2("P1", 60, "PENDENTE")]}),
            ("radiante", "Radiante", {"1": [_disc_v2("R1", 60, "EXC")]}),
            ("saudavel", "Saudável", {"1": [_disc_v2("S1", 60, "BOM")]}),
            ("cansado", "Cansado", {"1": [_disc_v2("C1", 60, "REG")]}),
            ("triste", "Triste", {"1": [_disc_v2("T1", 60, "INS")]}),
        ]
        for expected_key, expected_label, semestres in casos:
            with self.subTest(humor=expected_key):
                status = avaliar_pet(semestres, None)
                self.assertEqual(status.especie, "telecom")
                self.assertEqual(status.linhagem, ("Sinalito", "Parabólix", "Antenox"))
                self.assertEqual(status.forma_atual, "Sinalito")
                self.assertEqual(status.humor_key, expected_key)
                self.assertEqual(status.humor_label, expected_label)

    def test_obter_sprite_pet_120_combinacoes_e_distincao(self) -> None:
        hex_re = re.compile(r"^#[0-9A-Fa-f]{6}$")
        humores = ("dormindo", "radiante", "saudavel", "cansado", "triste")
        combinacoes = 0

        for especie in PET_SPECIES:
            stage_grids: dict[int, list[str]] = {}
            for estagio in (1, 2, 3):
                for humor in humores:
                    frames: list[tuple[list[str], dict[str, str]]] = []
                    for frame in (0, 1):
                        combinacoes += 1
                        grid, palette = obter_sprite_pet(especie, estagio, humor, frame)
                        self.assertEqual(len(grid), 16)
                        self.assertTrue(all(len(row) == 16 for row in grid))
                        used_chars = {ch for row in grid for ch in row if ch != "."}
                        self.assertTrue(used_chars)
                        for ch in used_chars:
                            self.assertIn(ch, palette)
                        for color in palette.values():
                            self.assertRegex(color, hex_re)
                        frames.append((grid, palette))
                    self.assertNotEqual(frames[0][0], frames[1][0])
                stage_grids[estagio] = obter_sprite_pet(especie, estagio, "saudavel", 0)[0]

            # 3 estágios distintos na mesma espécie
            self.assertEqual(len({tuple(g) for g in stage_grids.values()}), 3)

        self.assertEqual(combinacoes, 120)

        # 4 espécies distintas em cada estágio
        for estagio in (1, 2, 3):
            species_grids = {
                tuple(obter_sprite_pet(especie, estagio, "saudavel", 0)[0])
                for especie in PET_SPECIES
            }
            self.assertEqual(len(species_grids), 4)

    def test_pet_species_sem_curso_e_sprites_telecom_antena(self) -> None:
        self.assertEqual(
            set(PET_SPECIES.keys()),
            {"telecom", "eletrica", "computacao", "biomedica"},
        )
        for especie, info in PET_SPECIES.items():
            with self.subTest(especie=especie):
                self.assertEqual(set(info.keys()), {"formas"})
                self.assertNotIn("curso", info)
                self.assertNotIn("descricao", info)
                self.assertEqual(len(info["formas"]), 3)
                for forma in info["formas"]:
                    self.assertNotIn("Eng.", forma)
                    self.assertNotIn("curso", forma.lower())

        hex_re = re.compile(r"^#[0-9A-Fa-f]{6}$")
        humores = ("dormindo", "radiante", "saudavel", "cansado", "triste")
        combinacoes = 0
        for especie in PET_SPECIES:
            for estagio in (1, 2, 3):
                for humor in humores:
                    for frame in (0, 1):
                        combinacoes += 1
                        grid, palette = obter_sprite_pet(especie, estagio, humor, frame)
                        self.assertEqual(len(grid), 16)
                        self.assertTrue(all(len(row) == 16 for row in grid))
                        for color in palette.values():
                            self.assertRegex(color, hex_re)
        self.assertEqual(combinacoes, 120)

        # Antenox (telecom estágio 3): torre/antena com altura total (linhas 0 a 15)
        for humor in humores:
            f0, _ = obter_sprite_pet("telecom", 3, humor, 0)
            f1, _ = obter_sprite_pet("telecom", 3, humor, 1)
            self.assertNotEqual(f0, f1)
            for frame_idx, grid in ((0, f0), (1, f1)):
                with self.subTest(humor=humor, frame=frame_idx):
                    self.assertTrue(any(ch != "." for ch in grid[0]))
                    self.assertTrue(any(ch != "." for ch in grid[15]))

    def test_remover_semestre_extra_protege_padrao_e_renumera(self) -> None:
        self.assertFalse(is_extra_semester("10"))
        self.assertTrue(is_extra_semester("11"))

        with tempfile.TemporaryDirectory() as tmpdir:
            manager = StateManager(
                save_path=Path(tmpdir) / "semestres_extras.json",
                auto_persist=False,
            )

            for sem in range(1, 11):
                self.assertFalse(manager.remove_semestre(str(sem)))

            sem11 = manager.add_semestre()
            sem12 = manager.add_semestre()
            self.assertEqual(sem11, "11")
            self.assertEqual(sem12, "12")

            manager.add_optativa("12", "Optativa Extra", 60, "EXC")

            self.assertTrue(manager.remove_semestre("11"))
            self.assertIn("11", manager.active_semestres)
            self.assertNotIn("12", manager.active_semestres)
            self.assertEqual(
                manager.state["semestres"],
                manager.state["cursos_dados"][manager.active_course_key]["semestres"],
            )
            self.assertEqual(len(manager.active_semestres["11"]), 1)
            self.assertEqual(manager.active_semestres["11"][0]["nome"], "Optativa Extra")
            self.assertEqual(
                formatar_cr(calcular_cr_semestre(manager.active_semestres["11"])),
                "10.00",
            )
            self.assertEqual(
                formatar_crg(calcular_crg(manager.active_semestres)),
                "10.0000",
            )


if __name__ == "__main__":
    unittest.main()
