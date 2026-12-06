# Calculadora de CRG — Engenharias ITEC/UFPA

Aplicação desktop em Python (`CustomTkinter`) desenvolvida para estudantes das Engenharias do Instituto de Tecnologia (**ITEC/UFPA**) acompanharem e simularem em tempo real seu **CRG** (Coeficiente de Rendimento Geral) e **CR Semestral** seguindo rigorosamente as regras oficiais do **SIGAA/UFPA**.

---

## Cursos Suportados (Currículos Oficiais 2022.2 — ITEC/UFPA)

- **Engenharia de Telecomunicações** *(padrão inicial)*
- **Engenharia da Computação**
- **Engenharia Elétrica**
- **Engenharia Biomédica**

---

## Funcionalidades Principais

- **Cálculo Oficial SIGAA/UFPA em Tempo Real:**
  - Pesos oficiais por conceito: `EXC = 10,0`, `BOM = 7,5`, `REG = 5,0`, `INS = 2,5` (`— / Pendente` é ignorado no cálculo).
  - Arredondamento padrão `ROUND_HALF_UP`: **4 casas decimais** no CRG e **2 casas decimais** no CR Semestral.
  - Exclusão automática de atividades que não entram no índice (extensão, estágio e atividades complementares), preservando apenas disciplinas contabilizáveis com carga horária válida.
- **Equivalência de Cálculo I e II:**
  - Alternância prática entre `90h` (NITAE/Newton) e `60h` (outra faculdade) diretamente na grade.
- **Flexibilidade Total por Período:**
  - Remova disciplinas não cursadas em um semestre.
  - Readicione disciplinas reprovadas ou adiadas da matriz curricular oficial em qualquer período.
  - Inclua disciplinas **optativas** personalizadas.
  - Adicione e remova **semestres extras** (`11º`, `12º`, ...) conforme sua trajetória acadêmica.
- **Pets 8-Bit Evolutivos:**
  - 4 linhagens exclusivas em pixel art inspiradas nas engenharias do ITEC/UFPA:
    - **Telecomunicações:** `Sinalito ▸ Parabólix ▸ Antenox`
    - **Elétrica:** `Voltim ▸ Bobinax ▸ Teslavolt`
    - **Computação:** `Bitling ▸ Chipcore ▸ Cyberbyte`
    - **Biomédica:** `Pulsinho ▸ Cardiohelix ▸ Biovita`
  - O pet reage dinamicamente ao seu CRG com diferentes estados de humor (**Dormindo**, **Radiante**, **Saudável**, **Cansado**, **Triste**), evolui conforme a carga horária aprovada acumulada e pode ser batizado livremente com nome personalizado.
- **Persistência, Portabilidade e Aparência:**
  - Salvamento automático por curso em `notas_crg.json` (schema v4 com suporte a migração de versões anteriores).
  - Importação e exportação de backups em JSON.
  - Alternância entre temas **Claro** e **Escuro**.

---

## Estrutura do Projeto

| Arquivo | Responsabilidade |
| :--- | :--- |
| `main.py` | Interface gráfica desktop em `CustomTkinter`, abas de semestres, controles de edição, painel do pet e modo `--self-test`. |
| `calculator.py` | Motor de cálculo puro do CR Semestral e CRG com pesos SIGAA/UFPA e arredondamento `ROUND_HALF_UP`. |
| `curriculum_data.py` | Matrizes curriculares oficiais 2022.2 dos 4 cursos do ITEC/UFPA e utilitários de criação/normalização de disciplinas. |
| `pet_system.py` | Lógica de evolução por horas aprovadas, estados de humor baseados no CRG e sprites pixel art 8-bit. |
| `storage.py` | Gerenciador de persistência em `notas_crg.json`, migração de schemas (`v1`/`v2`/`v3` → `v4`) e importação/exportação JSON. |
| `test_calculator.py` | Suíte de testes unitários com `unittest` cobrindo cálculos, currículos, persistência e sistema de pets. |
| `build_exe.bat` | Script Windows para empacotamento standalone via PyInstaller em `dist\Calculadora_de_CRG.exe`. |
| `requirements.txt` | Dependências Python fixadas do projeto (`customtkinter`, `pyinstaller`, etc.). |

---

## Como Executar, Testar e Compilar

### 1. Preparar o ambiente virtual (`.venv`)

No Windows (PowerShell ou Prompt de Comando), a partir da raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Executar a aplicação

```powershell
.\.venv\Scripts\python.exe main.py
```

### 3. Executar os testes automatizados

```powershell
.\.venv\Scripts\python.exe -m unittest test_calculator.py -v
```

### 4. Compilar o executável Windows (`.exe`)

Execute o script de build na raiz do projeto:

```bat
build_exe.bat
```

O executável standalone será gerado em `dist\Calculadora_de_CRG.exe`.

---

## Desenvolvimento e IA (`Google Antigravity`)

Este projeto foi desenvolvido utilizando o **Google Antigravity** em arquitetura de **orquestração multiagente**, combinando planejamento arquitetural centralizado com delegação paralela e especializada:

- **Gemini 4 Carbon (High) — Arquiteto de Software e Orquestrador:** definição dos contratos entre módulos, planejamento das etapas de implementação, auditoria matemática das regras oficiais do SIGAA/UFPA e revisão rigorosa das entregas.
- **Gemini Flash — Subagentes Executores Especializados:** extração e estruturação das matrizes curriculares oficiais no SIGAA/UFPA, implementação do motor de cálculo, persistência e migração JSON, criação dos sprites pixel art 8-bit, construção da interface `CustomTkinter`, escrita dos testes unitários e empacotamento com `PyInstaller`.

---

## Privacidade e Dados Locais

O arquivo `.gitignore` do repositório bloqueia o versionamento de arquivos locais gerados durante o uso ou compilação — incluindo `notas_crg.json`, `notas_crg*.json`, documentos `*.pdf` (como históricos escolares), `.venv/`, `build/`, `dist/` e `*.spec` — evitando o envio acidental de dados pessoais para o GitHub.
