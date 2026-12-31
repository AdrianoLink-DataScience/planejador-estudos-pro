import io
import uuid
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from src.caderno_erros import (
    COLUNAS_ERROS,
    gerar_erros_demo,
    inicializar_erros,
    renderizar_caderno_erros,
)

# ==========================================
# CONFIGURAÇÃO DA PÁGINA E CONSTANTES
# ==========================================
st.set_page_config(
    page_title="Planejador & Gerenciador de Estudos Pro",
    page_icon="📚",
    layout="wide",
)

COLUNAS_SESSOES = [
    "ID_Sessao",
    "Data",
    "Dia_Semana",
    "Mes_Ano",
    "Disciplina",
    "Topico",
    "Tipo_Estudo",
    "Tempo_Minutos",
    "Tempo_Horas",
    "Questoes_Feitas",
    "Questoes_Certas",
    "Taxa_Acerto_Perc",
    "Nivel_Foco_1a5",
    "Link_Notebook",
    "Link_YouTube",
    "Data_Proxima_Revisao",
    "Status_Revisao",
    "Observacoes",
]

COLUNAS_METAS = [
    "Disciplina",
    "Meta_Horas_Semanal",
    "Prioridade",
    "Link_Notebook",
    "Link_YouTube",
    "Data_Cadastro",
]

DIAS_SEMANA_PT = [
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
    "Domingo",
]

MAPA_DIAS_REVISAO = {
    "Revisar em +1 dia (24h)": 1,
    "Revisar em +7 dias": 7,
    "Revisar em +15 dias": 15,
    "Revisar em +30 dias": 30,
}

MODALIDADES_ESTUDO = [
    "Teoria (PDF/Livro)",
    "Videoaula",
    "Resolução de Questões",
    "Revisão / Flashcards",
    "Simulado",
    "Resumo / Mapa Mental",
    "Estudo com IA / Notebook",
]


# ==========================================
# UTILITÁRIOS DE DATA, URL E VALIDAÇÃO
# ==========================================
def obter_fuso_br():
    """Retorna o fuso de Brasília com fallback seguro para ambientes sem tzdata."""
    try:
        return ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-3))


def obter_hoje_br() -> date:
    """Retorna a data atual no horário de Brasília (evita virada de dia às 21h UTC)."""
    return datetime.now(obter_fuso_br()).date()


def gerar_id_unico() -> str:
    """Gera um identificador curto e único para cada sessão."""
    return uuid.uuid4().hex[:8]


def normalizar_url(url: object) -> str:
    """Valida e normaliza URLs para evitar exceções em st.link_button e st.video."""
    if url is None or pd.isna(url):
        return ""
    texto = str(url).strip()
    if not texto or texto.lower() == "nan":
        return ""
    if not texto.startswith(("http://", "https://")):
        texto = f"https://{texto}"
    parsed = urlparse(texto)
    if parsed.scheme in ("http", "https") and "." in parsed.netloc:
        return texto
    return ""


def criar_df_sessoes_vazio() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUNAS_SESSOES)


def criar_df_metas_vazio() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUNAS_METAS)


def sanitizar_e_recalcular_sessoes(df: pd.DataFrame) -> pd.DataFrame:
    """Garante schema, tipos, IDs únicos e consistência de colunas derivadas."""
    if df is None or df.empty:
        return criar_df_sessoes_vazio()

    df_limpo = df.copy()

    valores_padrao = {
        "ID_Sessao": "",
        "Data": obter_hoje_br().strftime("%Y-%m-%d"),
        "Dia_Semana": "",
        "Mes_Ano": "",
        "Disciplina": "Geral",
        "Topico": "Geral",
        "Tipo_Estudo": MODALIDADES_ESTUDO[0],
        "Tempo_Minutos": 0,
        "Tempo_Horas": 0.0,
        "Questoes_Feitas": 0,
        "Questoes_Certas": 0,
        "Taxa_Acerto_Perc": 0.0,
        "Nivel_Foco_1a5": 3,
        "Link_Notebook": "",
        "Link_YouTube": "",
        "Data_Proxima_Revisao": "",
        "Status_Revisao": "Sem Revisão",
        "Observacoes": "",
    }
    for col, padrao in valores_padrao.items():
        if col not in df_limpo.columns:
            df_limpo[col] = padrao

    # Remove linhas completamente vazias criadas no editor
    df_limpo = df_limpo.dropna(how="all").reset_index(drop=True)
    if df_limpo.empty:
        return criar_df_sessoes_vazio()

    # IDs únicos
    ids_vistos = set()
    novos_ids = []
    for raw_id in df_limpo["ID_Sessao"]:
        id_str = "" if pd.isna(raw_id) else str(raw_id).strip()
        if not id_str or id_str.lower() == "nan" or id_str in ids_vistos:
            id_str = gerar_id_unico()
        ids_vistos.add(id_str)
        novos_ids.append(id_str)
    df_limpo["ID_Sessao"] = novos_ids

    # Datas e colunas derivadas de calendário
    datas_parseadas = pd.to_datetime(df_limpo["Data"], errors="coerce")
    hoje_ts = pd.Timestamp(obter_hoje_br())
    datas_parseadas = datas_parseadas.fillna(hoje_ts)
    df_limpo["Data"] = datas_parseadas.dt.strftime("%Y-%m-%d")
    df_limpo["Dia_Semana"] = datas_parseadas.dt.weekday.map(lambda i: DIAS_SEMANA_PT[i])
    df_limpo["Mes_Ano"] = datas_parseadas.dt.strftime("%Y-%m")

    # Textos básicos
    df_limpo["Disciplina"] = (
        df_limpo["Disciplina"].fillna("Geral").astype(str).str.strip().replace("", "Geral")
    )
    df_limpo["Topico"] = (
        df_limpo["Topico"].fillna("Geral").astype(str).str.strip().replace("", "Geral")
    )
    df_limpo["Tipo_Estudo"] = (
        df_limpo["Tipo_Estudo"].fillna(MODALIDADES_ESTUDO[0]).astype(str).str.strip()
    )
    df_limpo["Observacoes"] = df_limpo["Observacoes"].fillna("").astype(str)

    # Números e recálculos consistentes
    df_limpo["Tempo_Minutos"] = (
        pd.to_numeric(df_limpo["Tempo_Minutos"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    )
    df_limpo["Tempo_Horas"] = (df_limpo["Tempo_Minutos"] / 60.0).round(2)

    df_limpo["Questoes_Feitas"] = (
        pd.to_numeric(df_limpo["Questoes_Feitas"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    )
    df_limpo["Questoes_Certas"] = (
        pd.to_numeric(df_limpo["Questoes_Certas"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    )
    df_limpo["Questoes_Certas"] = df_limpo[["Questoes_Certas", "Questoes_Feitas"]].min(axis=1)

    df_limpo["Taxa_Acerto_Perc"] = (
        (df_limpo["Questoes_Certas"] / df_limpo["Questoes_Feitas"].replace(0, pd.NA)) * 100
    ).fillna(0.0).astype(float).round(2)

    df_limpo["Nivel_Foco_1a5"] = (
        pd.to_numeric(df_limpo["Nivel_Foco_1a5"], errors="coerce")
        .fillna(3)
        .clip(lower=1, upper=5)
        .astype(int)
    )

    # Links e revisão
    df_limpo["Link_Notebook"] = df_limpo["Link_Notebook"].apply(normalizar_url)
    df_limpo["Link_YouTube"] = df_limpo["Link_YouTube"].apply(normalizar_url)
    df_limpo["Data_Proxima_Revisao"] = (
        df_limpo["Data_Proxima_Revisao"].fillna("").astype(str).str.strip().replace("nan", "")
    )
    df_limpo["Status_Revisao"] = (
        df_limpo["Status_Revisao"]
        .fillna("Sem Revisão")
        .astype(str)
        .str.strip()
        .replace({"": "Sem Revisão", "nan": "Sem Revisão"})
    )

    return df_limpo[COLUNAS_SESSOES]


def sanitizar_metas(df: pd.DataFrame) -> pd.DataFrame:
    """Garante schema, tipos e links válidos na tabela de metas."""
    if df is None or df.empty:
        return criar_df_metas_vazio()

    df_limpo = df.copy()
    padroes = {
        "Disciplina": "",
        "Meta_Horas_Semanal": 1.0,
        "Prioridade": "Média",
        "Link_Notebook": "",
        "Link_YouTube": "",
        "Data_Cadastro": obter_hoje_br().strftime("%Y-%m-%d"),
    }
    for col, padrao in padroes.items():
        if col not in df_limpo.columns:
            df_limpo[col] = padrao

    df_limpo["Disciplina"] = df_limpo["Disciplina"].fillna("").astype(str).str.strip()
    df_limpo = df_limpo[df_limpo["Disciplina"] != ""].reset_index(drop=True)
    if df_limpo.empty:
        return criar_df_metas_vazio()

    df_limpo["Meta_Horas_Semanal"] = (
        pd.to_numeric(df_limpo["Meta_Horas_Semanal"], errors="coerce")
        .fillna(1.0)
        .clip(lower=0.5)
        .round(2)
    )
    df_limpo["Prioridade"] = df_limpo["Prioridade"].fillna("Média").astype(str).str.strip()
    df_limpo["Link_Notebook"] = df_limpo["Link_Notebook"].apply(normalizar_url)
    df_limpo["Link_YouTube"] = df_limpo["Link_YouTube"].apply(normalizar_url)
    df_limpo["Data_Cadastro"] = (
        df_limpo["Data_Cadastro"]
        .fillna(obter_hoje_br().strftime("%Y-%m-%d"))
        .astype(str)
        .str.strip()
    )

    # Remove duplicatas ignorando maiúsculas/minúsculas (mantém a mais recente)
    df_limpo["_chave"] = df_limpo["Disciplina"].str.lower()
    df_limpo = df_limpo.drop_duplicates(subset=["_chave"], keep="last").drop(columns=["_chave"])
    return df_limpo[COLUNAS_METAS].reset_index(drop=True)


# ==========================================
# GESTÃO DE ESTADO (ISOLADO POR VISITANTE)
# ==========================================
def inicializar_estado_sessao():
    if "df_sessoes" not in st.session_state:
        st.session_state["df_sessoes"] = criar_df_sessoes_vazio()
    if "df_metas" not in st.session_state:
        st.session_state["df_metas"] = criar_df_metas_vazio()
    inicializar_erros()


def gerar_dados_exemplo():
    """Popula dados realistas para que novos visitantes testem o app em segundos."""
    hoje = obter_hoje_br()
    metas_demo = pd.DataFrame(
        [
            {
                "Disciplina": "Língua Portuguesa",
                "Meta_Horas_Semanal": 5.0,
                "Prioridade": "Alta",
                "Link_Notebook": "https://notebooklm.google.com/",
                "Link_YouTube": "https://www.youtube.com/",
                "Data_Cadastro": (hoje - timedelta(days=10)).strftime("%Y-%m-%d"),
            },
            {
                "Disciplina": "Direito Administrativo",
                "Meta_Horas_Semanal": 4.0,
                "Prioridade": "Alta",
                "Link_Notebook": "https://notebooklm.google.com/",
                "Link_YouTube": "",
                "Data_Cadastro": (hoje - timedelta(days=10)).strftime("%Y-%m-%d"),
            },
            {
                "Disciplina": "Estatística e Dados",
                "Meta_Horas_Semanal": 3.5,
                "Prioridade": "Média",
                "Link_Notebook": "https://colab.research.google.com/",
                "Link_YouTube": "https://www.youtube.com/",
                "Data_Cadastro": (hoje - timedelta(days=7)).strftime("%Y-%m-%d"),
            },
        ]
    )

    sessoes_demo = pd.DataFrame(
        [
            {
                "ID_Sessao": gerar_id_unico(),
                "Data": (hoje - timedelta(days=2)).strftime("%Y-%m-%d"),
                "Disciplina": "Direito Administrativo",
                "Topico": "Atos Administrativos",
                "Tipo_Estudo": "Teoria (PDF/Livro)",
                "Tempo_Minutos": 90,
                "Questoes_Feitas": 20,
                "Questoes_Certas": 16,
                "Nivel_Foco_1a5": 4,
                "Link_Notebook": "https://notebooklm.google.com/",
                "Link_YouTube": "",
                "Data_Proxima_Revisao": hoje.strftime("%Y-%m-%d"),
                "Status_Revisao": "Pendente",
                "Observacoes": "Revisar atributos (PATI) e extinção dos atos.",
            },
            {
                "ID_Sessao": gerar_id_unico(),
                "Data": (hoje - timedelta(days=1)).strftime("%Y-%m-%d"),
                "Disciplina": "Língua Portuguesa",
                "Topico": "Crase e Regência Verbal",
                "Tipo_Estudo": "Resolução de Questões",
                "Tempo_Minutos": 75,
                "Questoes_Feitas": 30,
                "Questoes_Certas": 26,
                "Nivel_Foco_1a5": 5,
                "Link_Notebook": "https://notebooklm.google.com/",
                "Link_YouTube": "https://www.youtube.com/",
                "Data_Proxima_Revisao": (hoje + timedelta(days=6)).strftime("%Y-%m-%d"),
                "Status_Revisao": "Pendente",
                "Observacoes": "Bom rendimento; atenção a verbos transitivos indiretos.",
            },
            {
                "ID_Sessao": gerar_id_unico(),
                "Data": hoje.strftime("%Y-%m-%d"),
                "Disciplina": "Estatística e Dados",
                "Topico": "Distribuição Normal e Probabilidade",
                "Tipo_Estudo": "Estudo com IA / Notebook",
                "Tempo_Minutos": 60,
                "Questoes_Feitas": 15,
                "Questoes_Certas": 13,
                "Nivel_Foco_1a5": 5,
                "Link_Notebook": "https://colab.research.google.com/",
                "Link_YouTube": "",
                "Data_Proxima_Revisao": (hoje + timedelta(days=7)).strftime("%Y-%m-%d"),
                "Status_Revisao": "Pendente",
                "Observacoes": "Praticar exercícios de desvio padrão.",
            },
        ]
    )

    st.session_state["df_metas"] = sanitizar_metas(metas_demo)
    st.session_state["df_sessoes"] = sanitizar_e_recalcular_sessoes(sessoes_demo)
    st.session_state["df_erros"] = gerar_erros_demo(datetime.now(obter_fuso_br()))


# ==========================================
# EXPORTAÇÃO E MÉTRICAS
# ==========================================
def gerar_excel_em_memoria(
    df_sessoes: pd.DataFrame, df_metas: pd.DataFrame, df_erros: pd.DataFrame
) -> bytes:
    """Gera arquivo Excel (.xlsx) em memória com três abas."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_sessoes.to_excel(writer, sheet_name="Historico_Sessoes", index=False)
        df_metas.to_excel(writer, sheet_name="Planejamento_Metas", index=False)
        df_erros.to_excel(writer, sheet_name="Caderno_Erros", index=False)
    return buffer.getvalue()


def calcular_ofensiva_e_metricas_atuais(df_sessoes: pd.DataFrame):
    """Calcula streak de dias consecutivos, horas hoje e horas na semana atual (horário de Brasília)."""
    hoje = obter_hoje_br()
    inicio_semana = hoje - timedelta(days=hoje.weekday())

    if df_sessoes.empty or "Data" not in df_sessoes.columns:
        return 0, 0.0, 0.0, inicio_semana

    df_temp = df_sessoes.copy()
    df_temp["Data_Obj"] = pd.to_datetime(df_temp["Data"], errors="coerce").dt.date
    datas_validas = df_temp["Data_Obj"].dropna()
    if datas_validas.empty:
        return 0, 0.0, 0.0, inicio_semana

    horas_hoje = df_temp.loc[df_temp["Data_Obj"] == hoje, "Tempo_Horas"].sum()
    horas_semana = df_temp.loc[
        (df_temp["Data_Obj"] >= inicio_semana) & (df_temp["Data_Obj"] <= hoje),
        "Tempo_Horas",
    ].sum()

    datas_unicas = set(datas_validas)
    streak = 0
    data_verificacao = hoje
    if data_verificacao not in datas_unicas and (hoje - timedelta(days=1)) in datas_unicas:
        data_verificacao = hoje - timedelta(days=1)

    while data_verificacao in datas_unicas:
        streak += 1
        data_verificacao -= timedelta(days=1)

    return streak, round(float(horas_hoje), 1), round(float(horas_semana), 1), inicio_semana


# ==========================================
# CRONÔMETRO PERSISTENTE (LOCALSTORAGE)
# ==========================================
def renderizar_cronometro_estilizado():
    """Cronômetro/Pomodoro com estado persistido no localStorage do navegador."""
    html_code = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@600;800&family=Inter:wght@400;600;700&display=swap');

        * { box-sizing: border-box; }
        body {
            margin: 0;
            padding: 4px;
            background: transparent;
            font-family: 'Inter', sans-serif;
            color: #f8fafc;
            user-select: none;
        }
        .timer-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
            border: 1px solid rgba(99, 102, 241, 0.3);
            border-radius: 16px;
            padding: 18px 24px;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            box-shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.45);
            position: relative;
            overflow: hidden;
        }
        .timer-left { display: flex; flex-direction: column; gap: 8px; }
        .mode-pills { display: flex; gap: 8px; flex-wrap: wrap; }
        .pill {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.12);
            color: #cbd5e1;
            padding: 6px 12px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        .pill:hover { background: rgba(255, 255, 255, 0.15); color: #ffffff; }
        .pill.active {
            background: #6366f1;
            border-color: #818cf8;
            color: #ffffff;
            box-shadow: 0 0 12px rgba(99, 102, 241, 0.5);
        }
        .status-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            color: #94a3b8;
            font-weight: 600;
        }
        .dot { width: 8px; height: 8px; border-radius: 50%; background: #64748b; }
        .dot.running {
            background: #10b981;
            box-shadow: 0 0 8px #10b981;
            animation: pulse 1.5s infinite;
        }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }
        .timer-center { text-align: center; }
        .time-display {
            font-family: 'JetBrains Mono', monospace;
            font-size: 48px;
            font-weight: 800;
            letter-spacing: 2px;
            background: linear-gradient(90deg, #ffffff, #a5b4fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1;
        }
        .elapsed-info { font-size: 12px; color: #94a3b8; margin-top: 6px; font-weight: 500; }
        .elapsed-highlight { color: #38bdf8; font-weight: 700; }
        .timer-controls { display: flex; gap: 10px; align-items: center; }
        .btn {
            border: none;
            border-radius: 12px;
            padding: 11px 18px;
            font-size: 14px;
            font-weight: 700;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s ease;
            font-family: 'Inter', sans-serif;
        }
        .btn-start { background: linear-gradient(135deg, #10b981, #059669); color: white; }
        .btn-pause { background: linear-gradient(135deg, #f59e0b, #d97706); color: white; }
        .btn-reset {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.15);
            color: #e2e8f0;
        }
        .btn-reset:hover { background: rgba(239, 68, 68, 0.2); color: #fca5a5; }
        .progress-bar-bg {
            position: absolute; bottom: 0; left: 0; width: 100%; height: 4px;
            background: rgba(255, 255, 255, 0.05);
        }
        .progress-bar-fill {
            height: 100%; width: 0%;
            background: linear-gradient(90deg, #6366f1, #10b981);
            transition: width 0.3s ease;
        }
    </style>
    </head>
    <body>
        <div class="timer-card">
            <div class="timer-left">
                <div class="mode-pills">
                    <button id="pill-0" class="pill active" onclick="setMode('stopwatch', 0)">⏱️ Livre</button>
                    <button id="pill-25" class="pill" onclick="setMode('countdown', 25)">🍅 Pomodoro 25m</button>
                    <button id="pill-50" class="pill" onclick="setMode('countdown', 50)">🔥 Bloco 50m</button>
                    <button id="pill-5" class="pill" onclick="setMode('countdown', 5)">☕ Pausa 5m</button>
                </div>
                <div class="status-badge">
                    <span id="statusDot" class="dot"></span>
                    <span id="statusText">Pronto para iniciar</span>
                </div>
            </div>

            <div class="timer-center">
                <div id="display" class="time-display">00:00:00</div>
                <div class="elapsed-info">
                    Tempo líquido acumulado: <span id="elapsedMin" class="elapsed-highlight">0 min</span>
                </div>
            </div>

            <div class="timer-controls">
                <button id="mainBtn" class="btn btn-start" onclick="toggleTimer()">▶️ Iniciar</button>
                <button class="btn btn-reset" onclick="resetTimer()">🔄 Zerar</button>
            </div>

            <div class="progress-bar-bg">
                <div id="progressFill" class="progress-bar-fill"></div>
            </div>
        </div>

        <script>
            const STORAGE_KEY = 'planejador_estudos_timer_v2';
            let state = {
                mode: 'stopwatch',
                minutes: 0,
                targetSeconds: 0,
                currentSeconds: 0,
                totalStudiedSeconds: 0,
                isRunning: false,
                lastTimestamp: null
            };
            let timerInterval = null;

            function saveState() {
                try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) {}
            }

            function loadState() {
                try {
                    const raw = localStorage.getItem(STORAGE_KEY);
                    if (!raw) return;
                    const saved = JSON.parse(raw);
                    state = Object.assign(state, saved);

                    if (state.isRunning && state.lastTimestamp) {
                        const delta = Math.max(0, Math.floor((Date.now() - state.lastTimestamp) / 1000));
                        state.lastTimestamp = Date.now();
                        aplicarDelta(delta, false);
                    }
                } catch (e) {}
            }

            function formatTime(sec) {
                const hrs = Math.floor(sec / 3600);
                const mins = Math.floor((sec % 3600) / 60);
                const secs = sec % 60;
                return [hrs, mins, secs].map(v => v < 10 ? "0" + v : v).join(":");
            }

            function playBeep() {
                try {
                    const ctx = new (window.AudioContext || window.webkitAudioContext)();
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(587.33, ctx.currentTime);
                    osc.frequency.setValueAtTime(880, ctx.currentTime + 0.18);
                    gain.gain.setValueAtTime(0.25, ctx.currentTime);
                    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.7);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start();
                    osc.stop(ctx.currentTime + 0.7);
                } catch (e) {}
            }

            function aplicarDelta(delta, tocarSom) {
                if (delta <= 0) return;
                if (state.mode === 'stopwatch') {
                    state.currentSeconds += delta;
                    state.totalStudiedSeconds += delta;
                } else {
                    const step = Math.min(state.currentSeconds, delta);
                    state.currentSeconds -= step;
                    state.totalStudiedSeconds += step;
                    if (state.currentSeconds <= 0) {
                        state.isRunning = false;
                        if (timerInterval) clearInterval(timerInterval);
                        if (tocarSom) playBeep();
                        document.getElementById('statusText').innerText = "🎉 Bloco finalizado! Registre abaixo.";
                    }
                }
            }

            function updateUI() {
                document.getElementById('display').innerText = formatTime(state.currentSeconds);
                const minsStudied = Math.max(0, Math.round(state.totalStudiedSeconds / 60));
                document.getElementById('elapsedMin').innerText =
                    minsStudied + " min (" + Math.floor(state.totalStudiedSeconds / 60) + "m " + (state.totalStudiedSeconds % 60) + "s)";

                document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
                const activePill = document.getElementById('pill-' + state.minutes);
                if (activePill) activePill.classList.add('active');

                const mainBtn = document.getElementById('mainBtn');
                const dot = document.getElementById('statusDot');
                if (state.isRunning) {
                    mainBtn.innerHTML = "⏸️ Pausar";
                    mainBtn.className = "btn btn-pause";
                    dot.className = "dot running";
                    document.getElementById('statusText').innerText = "Foco em andamento...";
                } else {
                    mainBtn.innerHTML = state.totalStudiedSeconds > 0 ? "▶️ Continuar" : "▶️ Iniciar";
                    mainBtn.className = "btn btn-start";
                    dot.className = "dot";
                }

                const progressFill = document.getElementById('progressFill');
                if (state.mode === 'countdown' && state.targetSeconds > 0) {
                    const perc = ((state.targetSeconds - state.currentSeconds) / state.targetSeconds) * 100;
                    progressFill.style.width = Math.min(100, Math.max(0, perc)) + "%";
                } else {
                    progressFill.style.width = ((state.currentSeconds % 3600) / 3600) * 100 + "%";
                }
            }

            function startInterval() {
                if (timerInterval) clearInterval(timerInterval);
                timerInterval = setInterval(() => {
                    if (!state.isRunning) return;
                    const now = Date.now();
                    const delta = Math.floor((now - state.lastTimestamp) / 1000);
                    if (delta >= 1) {
                        state.lastTimestamp += delta * 1000;
                        aplicarDelta(delta, true);
                        saveState();
                        updateUI();
                    }
                }, 250);
            }

            function setMode(newMode, minutes) {
                state.isRunning = false;
                if (timerInterval) clearInterval(timerInterval);
                state.mode = newMode;
                state.minutes = minutes;
                state.targetSeconds = minutes * 60;
                state.currentSeconds = (newMode === 'countdown') ? state.targetSeconds : 0;
                document.getElementById('statusText').innerText = newMode === 'stopwatch'
                    ? "Modo Cronômetro Livre"
                    : "Modo Contagem Regressiva (" + minutes + " min)";
                saveState();
                updateUI();
            }

            function toggleTimer() {
                if (state.isRunning) {
                    state.isRunning = false;
                    if (timerInterval) clearInterval(timerInterval);
                    document.getElementById('statusText').innerText = "Pausado";
                } else {
                    if (state.mode === 'countdown' && state.currentSeconds <= 0) {
                        state.currentSeconds = state.targetSeconds;
                    }
                    state.isRunning = true;
                    state.lastTimestamp = Date.now();
                    startInterval();
                }
                saveState();
                updateUI();
            }

            function resetTimer() {
                state.isRunning = false;
                if (timerInterval) clearInterval(timerInterval);
                state.currentSeconds = (state.mode === 'countdown') ? state.targetSeconds : 0;
                state.totalStudiedSeconds = 0;
                document.getElementById('statusText').innerText = "Pronto para iniciar";
                saveState();
                updateUI();
            }

            loadState();
            updateUI();
            if (state.isRunning) startInterval();
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=175)


# ==========================================
# INICIALIZAÇÃO E BARRA LATERAL (BACKUP/DEMO)
# ==========================================
inicializar_estado_sessao()

with st.sidebar:
    st.header("⚙️ Workspace & Backup")
    st.caption(
        "Seus dados ficam isolados na sua sessão atual. "
        "Para continuar outro dia, exporte o arquivo `.xlsx` na Aba 4 e importe aqui."
    )

    if st.button(
        "🧪 Carregar Dados Demo",
        width="stretch",
        help="Carrega sessões, metas e erros de exemplo para testar o app",
    ):
        gerar_dados_exemplo()
        st.toast("Dados de exemplo carregados!")
        st.rerun()

    if st.button(
        "🗑️ Limpar Sessão",
        width="stretch",
        help="Zera metas, sessões e caderno de erros da sessão atual",
    ):
        st.session_state["df_sessoes"] = criar_df_sessoes_vazio()
        st.session_state["df_metas"] = criar_df_metas_vazio()
        st.session_state["df_erros"] = pd.DataFrame(columns=COLUNAS_ERROS)
        st.toast("Sessão limpa!")
        st.rerun()

    st.divider()
    st.markdown("##### 📤 Restaurar Backup")
    arquivo_excel = st.file_uploader("Importar Consolidado (.xlsx)", type=["xlsx"], key="up_xlsx")
    if arquivo_excel is not None and st.button("Aplicar Backup Excel", width="stretch"):
        try:
            xls = pd.ExcelFile(arquivo_excel)
            if "Historico_Sessoes" in xls.sheet_names:
                st.session_state["df_sessoes"] = sanitizar_e_recalcular_sessoes(
                    pd.read_excel(xls, sheet_name="Historico_Sessoes")
                )
            if "Planejamento_Metas" in xls.sheet_names:
                st.session_state["df_metas"] = sanitizar_metas(
                    pd.read_excel(xls, sheet_name="Planejamento_Metas")
                )
            if "Caderno_Erros" in xls.sheet_names:
                df_erros_imp = pd.read_excel(xls, sheet_name="Caderno_Erros")
                for col in COLUNAS_ERROS:
                    if col not in df_erros_imp.columns:
                        df_erros_imp[col] = ""
                st.session_state["df_erros"] = df_erros_imp[COLUNAS_ERROS].fillna("")
            st.success("Backup restaurado com sucesso!")
            st.rerun()
        except Exception as e:
            st.error(f"Erro ao ler o Excel: {e}")

    with st.expander("Ou importar CSVs separados"):
        csv_s = st.file_uploader("historico_sessoes.csv", type=["csv"], key="up_csv_s")
        csv_m = st.file_uploader("planejamento_metas.csv", type=["csv"], key="up_csv_m")
        if st.button("Aplicar CSVs", width="stretch"):
            try:
                if csv_s is not None:
                    st.session_state["df_sessoes"] = sanitizar_e_recalcular_sessoes(
                        pd.read_csv(csv_s, encoding="utf-8-sig")
                    )
                if csv_m is not None:
                    st.session_state["df_metas"] = sanitizar_metas(
                        pd.read_csv(csv_m, encoding="utf-8-sig")
                    )
                if csv_s is not None or csv_m is not None:
                    st.success("CSVs importados!")
                    st.rerun()
                else:
                    st.warning("Selecione ao menos um arquivo CSV.")
            except Exception as e:
                st.error(f"Erro ao ler CSV: {e}")


# ==========================================
# CARREGAMENTO DO ESTADO E CABEÇALHO
# ==========================================
df_sessoes = st.session_state["df_sessoes"]
df_metas = st.session_state["df_metas"]
df_erros = st.session_state["df_erros"]

streak_dias, horas_hoje, horas_semana_atual, data_inicio_semana = calcular_ofensiva_e_metricas_atuais(df_sessoes)
meta_total_semanal = float(df_metas["Meta_Horas_Semanal"].sum()) if not df_metas.empty else 0.0

col_titulo, col_s1, col_s2, col_s3 = st.columns([3, 1, 1, 1])
with col_titulo:
    st.title("📚 Planejador & Gerenciador de Estudos Pro")
    st.caption("Sessão isolada em nuvem com exportação pronta para **Power BI**, **Excel** e **Python**.")
with col_s1:
    st.metric("🔥 Ofensiva (Streak)", f"{streak_dias} dias", help="Dias consecutivos estudando (horário de Brasília)")
with col_s2:
    st.metric("⚡ Estudado Hoje", f"{horas_hoje:.1f} h")
with col_s3:
    delta_meta = f"Meta: {meta_total_semanal:.1f}h" if meta_total_semanal > 0 else None
    st.metric("📅 Nesta Semana", f"{horas_semana_atual:.1f} h", delta=delta_meta, delta_color="off")

tab_registro, tab_planejamento, tab_dashboard, tab_dados, tab_erros = st.tabs(
    [
        "⏱️ Estudar & Revisar",
        "🎯 Planejamento & Metas da Semana",
        "📊 Painel de Indicadores (KPIs)",
        "🗂️ Editor de Dados & Exportação",
        "❌ Caderno de Erros",
    ]
)

# ------------------------------------------
# ABA 1: REGISTRAR SESSÃO E REVISÕES
# ------------------------------------------
with tab_registro:
    hoje_str = obter_hoje_br().strftime("%Y-%m-%d")
    if not df_sessoes.empty:
        revisoes_pendentes = df_sessoes[
            (df_sessoes["Status_Revisao"] == "Pendente")
            & (df_sessoes["Data_Proxima_Revisao"].str.strip() != "")
            & (df_sessoes["Data_Proxima_Revisao"] <= hoje_str)
        ]
        if not revisoes_pendentes.empty:
            with st.expander(
                f"🔔 Você tem {len(revisoes_pendentes)} revisão(ões) programada(s) para hoje ou em atraso!",
                expanded=True,
            ):
                for idx, rev_row in revisoes_pendentes.iterrows():
                    c_rev1, c_rev2, c_rev3, c_rev4 = st.columns([3, 2, 2, 2])
                    c_rev1.markdown(f"**{rev_row['Disciplina']}** — *{rev_row['Topico']}*")
                    c_rev2.caption(
                        f"Estudado em: {rev_row['Data']} | Agendado: **{rev_row['Data_Proxima_Revisao']}**"
                    )

                    lnk_nb_rev = normalizar_url(rev_row.get("Link_Notebook", ""))
                    if lnk_nb_rev:
                        c_rev3.link_button("📓 Abrir Caderno", lnk_nb_rev, width="stretch")
                    else:
                        c_rev3.caption("Sem link")

                    if c_rev4.button(
                        "✅ Marcar Revisado",
                        key=f"rev_btn_{idx}_{rev_row['ID_Sessao']}",
                        width="stretch",
                    ):
                        st.session_state["df_sessoes"].loc[
                            st.session_state["df_sessoes"]["ID_Sessao"] == rev_row["ID_Sessao"],
                            "Status_Revisao",
                        ] = "Concluída"
                        st.toast("🎉 Revisão marcada como concluída!")
                        st.rerun()

    st.subheader("⏱️ Cronômetro & Pomodoro de Foco")
    renderizar_cronometro_estilizado()

    with st.expander("✨ Central de Mídia & IA: Notebooks, Videoaulas e Gerador de Prompts", expanded=False):
        col_atalhos, col_player, col_prompt = st.columns([2.2, 2, 2.2])

        with col_atalhos:
            st.markdown("##### 📓 Atalhos das Disciplinas")
            if not df_metas.empty:
                tem_link = False
                for _, row_meta in df_metas.iterrows():
                    lnk_nb = normalizar_url(row_meta.get("Link_Notebook", ""))
                    lnk_yt = normalizar_url(row_meta.get("Link_YouTube", ""))
                    if lnk_nb or lnk_yt:
                        tem_link = True
                        c_disc, c_nb, c_yt = st.columns([2, 2, 2])
                        c_disc.markdown(f"**{row_meta['Disciplina']}**")
                        if lnk_nb:
                            c_nb.link_button("📓 Notebook", lnk_nb, width="stretch")
                        else:
                            c_nb.caption("—")
                        if lnk_yt:
                            c_yt.link_button("▶️ YouTube", lnk_yt, width="stretch")
                        else:
                            c_yt.caption("—")
                if not tem_link:
                    st.info("Cadastre links na aba **🎯 Planejamento** para ver botões rápidos aqui.")
            else:
                st.info("Cadastre suas matérias na aba **🎯 Planejamento** ou clique em **🧪 Carregar Dados Demo** na barra lateral.")

            st.divider()
            p1, p2, p3 = st.columns(3)
            p1.link_button("🧠 NotebookLM", "https://notebooklm.google.com/", width="stretch")
            p2.link_button("✨ Colab", "https://colab.research.google.com/", width="stretch")
            p3.link_button("▶️ YouTube", "https://www.youtube.com/", width="stretch")

        with col_player:
            st.markdown("##### 📺 Videoaula na Tela")
            url_video_player = st.text_input(
                "Cole o link do vídeo do YouTube:",
                placeholder="https://www.youtube.com/watch?v=...",
                key="player_yt_input",
            )
            url_valida = normalizar_url(url_video_player)
            if url_video_player.strip():
                if url_valida:
                    try:
                        st.video(url_valida)
                    except Exception:
                        st.warning("Não foi possível incorporar esse link de vídeo.")
                else:
                    st.warning("URL inválida. Verifique o endereço colado.")
            else:
                st.caption("Assista à videoaula sem sair do app enquanto o cronômetro roda acima.")

        with col_prompt:
            st.markdown("##### 🤖 Gerador de Prompt (Gemini / NotebookLM)")
            p_disc = st.text_input("Matéria / Assunto do Prompt:", placeholder="Ex: Direito Administrativo - Licitações")
            p_objetivo = st.selectbox(
                "Objetivo no NotebookLM / Gemini:",
                [
                    "Criar 5 Questões Inéditas com Gabarito Comentado",
                    "Explicar os Pontos Mais Cobrados (Pareto 80/20)",
                    "Gerar Flashcards de Pergunta e Resposta",
                    "Criar Resumo em Tópicos para Revisão Rápida",
                ],
            )
            assunto_fmt = p_disc.strip() if p_disc.strip() else "[Inserir Matéria e Tópico]"
            prompt_gerado = (
                f"Atue como um professor especialista em {assunto_fmt}. "
                f"Com base nas fontes do meu caderno, meu objetivo agora é: {p_objetivo}. "
                f"Destaque as principais pegadinhas de prova, fundamente cada ponto de forma didática "
                f"e organize a resposta em blocos claros para revisão ativa."
            )
            st.code(prompt_gerado, language="markdown")

    st.subheader("📝 Registrar Nova Sessão de Estudo")

    disciplinas_cadastradas = df_metas["Disciplina"].unique().tolist() if not df_metas.empty else []
    opcoes_disciplinas = disciplinas_cadastradas + ["+ Cadastrar Outra Disciplina Avulsa"]

    with st.form("form_sessao", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            data_estudo = st.date_input("Data do Estudo", value=obter_hoje_br())
            escolha_disc = st.selectbox("Disciplina", options=opcoes_disciplinas)
            disc_avulsa = st.text_input(
                "Se escolheu 'Outra', digite o nome aqui:",
                placeholder="Ex: Direito Constitucional",
            )

        with col2:
            topico = st.text_input("Tópico / Assunto Estudado", placeholder="Ex: Controle de Constitucionalidade")
            tipo_estudo = st.selectbox("Modalidade de Estudo", MODALIDADES_ESTUDO)
            tempo_minutos = st.number_input(
                "Tempo Líquido Estudado (em Minutos)",
                min_value=1,
                max_value=720,
                value=60,
                step=5,
            )

        with col3:
            questoes_feitas = st.number_input("Quantidade de Questões Realizadas", min_value=0, value=0, step=1)
            questoes_certas = st.number_input("Quantidade de Acertos", min_value=0, value=0, step=1)
            nivel_foco = st.slider("Nível de Foco / Produtividade (1 a 5)", min_value=1, max_value=5, value=4)

        col_link1, col_link2, col_rev = st.columns(3)
        with col_link1:
            link_notebook_sessao = st.text_input(
                "🔗 Link do Gemini Notebook / NotebookLM (Opcional)",
                placeholder="Se vazio, usa o padrão da disciplina",
            )
        with col_link2:
            link_youtube_sessao = st.text_input(
                "▶️ Link da Videoaula / YouTube (Opcional)",
                placeholder="Se vazio, usa o padrão da disciplina",
            )
        with col_rev:
            agendar_revisao = st.selectbox(
                "🧠 Agendar Revisão Espaçada?",
                ["Não agendar"] + list(MAPA_DIAS_REVISAO.keys()),
            )

        observacoes = st.text_area(
            "Observações / Pontos de Dúvida para Revisar",
            placeholder="Anote páginas pendentes, dificuldades, minutagem do vídeo, etc.",
        )

        btn_salvar_sessao = st.form_submit_button("💾 Registrar Sessão", width="stretch")

        if btn_salvar_sessao:
            disciplina_final = (
                disc_avulsa.strip()
                if escolha_disc == "+ Cadastrar Outra Disciplina Avulsa"
                else escolha_disc.strip()
            )

            if not disciplina_final:
                st.warning("⚠️ Informe o nome da disciplina.")
            elif questoes_certas > questoes_feitas:
                st.warning("⚠️ O número de acertos não pode ser maior que o total de questões feitas.")
            else:
                link_nb_final = normalizar_url(link_notebook_sessao)
                link_yt_final = normalizar_url(link_youtube_sessao)

                if not df_metas.empty:
                    match_meta = df_metas[df_metas["Disciplina"].str.lower() == disciplina_final.lower()]
                    if not match_meta.empty:
                        disciplina_final = match_meta.iloc[0]["Disciplina"]
                        if not link_nb_final:
                            link_nb_final = normalizar_url(match_meta.iloc[0]["Link_Notebook"])
                        if not link_yt_final:
                            link_yt_final = normalizar_url(match_meta.iloc[0]["Link_YouTube"])

                if agendar_revisao in MAPA_DIAS_REVISAO:
                    dt_prox_rev = (data_estudo + timedelta(days=MAPA_DIAS_REVISAO[agendar_revisao])).strftime("%Y-%m-%d")
                    status_rev = "Pendente"
                else:
                    dt_prox_rev = ""
                    status_rev = "Sem Revisão"

                nova_linha = pd.DataFrame(
                    [
                        {
                            "ID_Sessao": gerar_id_unico(),
                            "Data": data_estudo.strftime("%Y-%m-%d"),
                            "Disciplina": disciplina_final,
                            "Topico": topico.strip() if topico.strip() else "Geral",
                            "Tipo_Estudo": tipo_estudo,
                            "Tempo_Minutos": int(tempo_minutos),
                            "Questoes_Feitas": int(questoes_feitas),
                            "Questoes_Certas": int(questoes_certas),
                            "Nivel_Foco_1a5": int(nivel_foco),
                            "Link_Notebook": link_nb_final,
                            "Link_YouTube": link_yt_final,
                            "Data_Proxima_Revisao": dt_prox_rev,
                            "Status_Revisao": status_rev,
                            "Observacoes": observacoes.strip(),
                        }
                    ]
                )

                df_atualizado = pd.concat([df_sessoes, nova_linha], ignore_index=True)
                st.session_state["df_sessoes"] = sanitizar_e_recalcular_sessoes(df_atualizado)
                st.toast(f"✅ Sessão de {disciplina_final} ({tempo_minutos} min) registrada!")
                st.rerun()

# ------------------------------------------
# ABA 2: PLANEJAMENTO & METAS DA SEMANA ATUAL
# ------------------------------------------
with tab_planejamento:
    col_cad, col_lista = st.columns([1, 2.2])

    with col_cad:
        st.subheader("Cadastrar Disciplina e Meta")
        with st.form("form_meta", clear_on_submit=True):
            nome_disc = st.text_input("Nome da Disciplina / Matéria", placeholder="Ex: Estatística")
            meta_horas = st.number_input(
                "Meta de Horas por Semana",
                min_value=0.5,
                max_value=60.0,
                value=4.0,
                step=0.5,
            )
            prioridade = st.selectbox("Nível de Prioridade / Peso", ["Alta", "Média", "Baixa"])
            link_notebook_meta = st.text_input(
                "🔗 Link do Gemini Notebook / NotebookLM",
                placeholder="https://notebooklm.google.com/...",
            )
            link_youtube_meta = st.text_input(
                "▶️ Link da Playlist / Canal do YouTube",
                placeholder="https://www.youtube.com/playlist?list=...",
            )

            btn_salvar_meta = st.form_submit_button("🎯 Salvar Meta", width="stretch")

            if btn_salvar_meta:
                if not nome_disc.strip():
                    st.warning("Informe o nome da disciplina.")
                else:
                    nova_meta = pd.DataFrame(
                        [
                            {
                                "Disciplina": nome_disc.strip(),
                                "Meta_Horas_Semanal": meta_horas,
                                "Prioridade": prioridade,
                                "Link_Notebook": normalizar_url(link_notebook_meta),
                                "Link_YouTube": normalizar_url(link_youtube_meta),
                                "Data_Cadastro": obter_hoje_br().strftime("%Y-%m-%d"),
                            }
                        ]
                    )
                    df_metas_atualizado = pd.concat([df_metas, nova_meta], ignore_index=True)
                    st.session_state["df_metas"] = sanitizar_metas(df_metas_atualizado)
                    st.toast(f"🎯 Meta para {nome_disc.strip()} salva!")
                    st.rerun()

    with col_lista:
        st.subheader(f"📊 Acompanhamento da Semana Atual (Desde {data_inicio_semana.strftime('%d/%m')})")
        if df_metas.empty:
            st.info("Nenhuma disciplina planejada ainda. Cadastre ao lado ou carregue os Dados Demo na barra lateral.")
        else:
            df_comp = df_metas.copy()
            df_comp["_disc_key"] = df_comp["Disciplina"].str.strip().str.lower()

            if not df_sessoes.empty:
                df_s_temp = df_sessoes.copy()
                df_s_temp["Data_Obj"] = pd.to_datetime(df_s_temp["Data"], errors="coerce").dt.date
                df_s_temp["_disc_key"] = df_s_temp["Disciplina"].str.strip().str.lower()

                horas_semana_disc = (
                    df_s_temp[df_s_temp["Data_Obj"] >= data_inicio_semana]
                    .groupby("_disc_key")["Tempo_Horas"]
                    .sum()
                    .reset_index()
                    .rename(columns={"Tempo_Horas": "Horas_Semana_Atual"})
                )
                horas_totais_disc = (
                    df_s_temp.groupby("_disc_key")["Tempo_Horas"]
                    .sum()
                    .reset_index()
                    .rename(columns={"Tempo_Horas": "Total_Acumulado_h"})
                )
            else:
                horas_semana_disc = pd.DataFrame(columns=["_disc_key", "Horas_Semana_Atual"])
                horas_totais_disc = pd.DataFrame(columns=["_disc_key", "Total_Acumulado_h"])

            df_comp = pd.merge(df_comp, horas_semana_disc, on="_disc_key", how="left")
            df_comp = pd.merge(df_comp, horas_totais_disc, on="_disc_key", how="left")
            df_comp["Horas_Semana_Atual"] = df_comp["Horas_Semana_Atual"].fillna(0.0).round(2)
            df_comp["Total_Acumulado_h"] = df_comp["Total_Acumulado_h"].fillna(0.0).round(2)

            denominador = df_comp["Meta_Horas_Semanal"].replace(0, pd.NA)
            df_comp["Progresso_Semana_Perc"] = (
                ((df_comp["Horas_Semana_Atual"] / denominador) * 100)
                .fillna(0.0)
                .astype(float)
                .clip(upper=100.0)
                .round(1)
            )

            colunas_exibicao = [
                "Disciplina",
                "Prioridade",
                "Meta_Horas_Semanal",
                "Horas_Semana_Atual",
                "Progresso_Semana_Perc",
                "Total_Acumulado_h",
                "Link_Notebook",
                "Link_YouTube",
            ]
            st.dataframe(
                df_comp[colunas_exibicao],
                width="stretch",
                hide_index=True,
                column_config={
                    "Meta_Horas_Semanal": st.column_config.NumberColumn("Meta Semanal (h)", format="%.1f h"),
                    "Horas_Semana_Atual": st.column_config.NumberColumn("Estudado na Semana", format="%.1f h"),
                    "Progresso_Semana_Perc": st.column_config.ProgressColumn(
                        "Cumprimento da Semana",
                        help="Progresso em relação à meta semanal desta matéria",
                        format="%.0f%%",
                        min_value=0,
                        max_value=100,
                    ),
                    "Total_Acumulado_h": st.column_config.NumberColumn("Total Histórico", format="%.1f h"),
                    "Link_Notebook": st.column_config.LinkColumn("NotebookLM", display_text="✨ Abrir"),
                    "Link_YouTube": st.column_config.LinkColumn("YouTube", display_text="▶️ Aula"),
                },
            )

# ------------------------------------------
# ABA 3: PAINEL DE INDICADORES (KPIs)
# ------------------------------------------
with tab_dashboard:
    st.subheader("📊 Painel de Indicadores de Desempenho")

    if df_sessoes.empty:
        st.info("Registre uma sessão na Aba 1 ou clique em **🧪 Carregar Dados Demo** na barra lateral para ver os gráficos.")
    else:
        total_horas = float(df_sessoes["Tempo_Horas"].sum())
        total_questoes = int(df_sessoes["Questoes_Feitas"].sum())
        total_acertos = int(df_sessoes["Questoes_Certas"].sum())
        aproveitamento_geral = (total_acertos / total_questoes * 100) if total_questoes > 0 else 0.0
        foco_medio = float(df_sessoes["Nivel_Foco_1a5"].mean())

        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        kpi1.metric("⏳ Horas Totais Estudadas", f"{total_horas:.1f} h")
        kpi2.metric("📝 Total de Questões", f"{total_questoes}")
        kpi3.metric("🎯 Taxa de Acerto Global", f"{aproveitamento_geral:.1f}%")
        kpi4.metric("⚡ Foco Médio (1-5)", f"{foco_medio:.2f} ⭐")

        st.divider()

        graf1, graf2 = st.columns(2)
        with graf1:
            df_horas_disc = (
                df_sessoes.groupby("Disciplina", as_index=False)["Tempo_Horas"]
                .sum()
                .sort_values("Tempo_Horas", ascending=True)
            )
            fig_disc = px.bar(
                df_horas_disc,
                x="Tempo_Horas",
                y="Disciplina",
                orientation="h",
                title="Distribuição de Horas por Disciplina",
                labels={"Tempo_Horas": "Horas Estudadas", "Disciplina": "Disciplina"},
                text_auto=".1f",
            )
            st.plotly_chart(fig_disc, width="stretch")

        with graf2:
            df_tipo = df_sessoes.groupby("Tipo_Estudo", as_index=False)["Tempo_Horas"].sum()
            fig_tipo = px.pie(
                df_tipo,
                names="Tipo_Estudo",
                values="Tempo_Horas",
                title="Proporção de Tempo por Modalidade de Estudo",
                hole=0.4,
            )
            st.plotly_chart(fig_tipo, width="stretch")

        st.divider()
        df_evolucao = df_sessoes.groupby("Data", as_index=False)["Tempo_Horas"].sum().sort_values("Data")
        fig_evol = px.bar(
            df_evolucao,
            x="Data",
            y="Tempo_Horas",
            title="📅 Evolução e Consistência Diária de Estudos (Horas por Dia)",
            labels={"Data": "Data do Estudo", "Tempo_Horas": "Horas Líquidas"},
            text_auto=".1f",
        )
        st.plotly_chart(fig_evol, width="stretch")

    if not df_erros.empty:
        st.divider()
        df_causas = (
            df_erros.groupby("Tipo_Erro", as_index=False)
            .size()
            .rename(columns={"size": "Quantidade"})
            .sort_values("Quantidade", ascending=True)
        )
        fig_erros = px.bar(
            df_causas,
            x="Quantidade",
            y="Tipo_Erro",
            orientation="h",
            title="❌ Principais Causas de Erro (Caderno de Erros)",
            labels={"Quantidade": "Ocorrências", "Tipo_Erro": "Causa do Erro"},
            text_auto=True,
        )
        st.plotly_chart(fig_erros, width="stretch")

# ------------------------------------------
# ABA 4: EDITOR DE DADOS & EXPORTAÇÃO
# ------------------------------------------
with tab_dados:
    st.subheader("🗂️ Editor Interativo de Dados & Exportação")

    col_exp1, col_exp2, col_exp3 = st.columns(3)
    with col_exp1:
        st.download_button(
            label="📥 Baixar Histórico (.csv)",
            data=df_sessoes.to_csv(index=False).encode("utf-8-sig"),
            file_name="historico_sessoes.csv",
            mime="text/csv",
            width="stretch",
        )
    with col_exp2:
        st.download_button(
            label="📥 Baixar Metas (.csv)",
            data=df_metas.to_csv(index=False).encode("utf-8-sig"),
            file_name="planejamento_metas.csv",
            mime="text/csv",
            width="stretch",
        )
    with col_exp3:
        try:
            excel_bytes = gerar_excel_em_memoria(df_sessoes, df_metas, df_erros)
            st.download_button(
                label="📊 Baixar Backup Consolidado (.xlsx)",
                data=excel_bytes,
                file_name="base_dados_estudos_consolidada.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
        except Exception as e:
            st.warning(f"Exportação Excel indisponível: {e}")

    st.divider()
    st.markdown("#### ✏️ Editor da Tabela de Sessões")
    st.caption(
        "Edite qualquer célula ou exclua linhas selecionando à esquerda e pressionando `Delete`. "
        "Ao salvar, horas, taxa de acerto e dias da semana são recalculados automaticamente."
    )

    df_editado = st.data_editor(
        df_sessoes,
        width="stretch",
        hide_index=True,
        num_rows="dynamic",
        disabled=["ID_Sessao", "Dia_Semana", "Mes_Ano", "Tempo_Horas", "Taxa_Acerto_Perc"],
        column_config={
            "Link_Notebook": st.column_config.LinkColumn("Gemini Notebook", display_text="✨ Abrir"),
            "Link_YouTube": st.column_config.LinkColumn("YouTube", display_text="▶️ Aula"),
            "Nivel_Foco_1a5": st.column_config.NumberColumn("Foco (1-5)", min_value=1, max_value=5, step=1),
        },
        key="editor_sessoes",
    )

    if st.button("💾 Salvar Alterações da Tabela", width="stretch"):
        st.session_state["df_sessoes"] = sanitizar_e_recalcular_sessoes(df_editado)
        st.toast("✅ Tabela atualizada e recalculada!")
        st.rerun()

# ------------------------------------------
# ABA 5: CADERNO DE ERROS
# ------------------------------------------
with tab_erros:
    disciplinas_erros = (
        sorted(df_metas["Disciplina"].dropna().unique().tolist())
        if not df_metas.empty
        else []
    )
    renderizar_caderno_erros(disciplinas_erros, datetime.now(obter_fuso_br()))
