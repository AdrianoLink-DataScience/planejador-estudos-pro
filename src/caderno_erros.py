import uuid
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

COLUNAS_ERROS = [
    "ID",
    "Data",
    "Disciplina",
    "Assunto",
    "Tipo_Erro",
    "O_Que_Errei",
    "Resolucao_Correta",
    "Status",
    "Proxima_Revisao",
]

TIPOS_ERRO = [
    "Falta de Base Teórica",
    "Desatenção / Leitura",
    "Interpretação de Texto",
    "Fórmula / Decoreba",
    "Pegadinha da Banca",
]


def inicializar_erros():
    """Garante que o DataFrame do Caderno de Erros exista no estado da sessão."""
    if "df_erros" not in st.session_state:
        st.session_state["df_erros"] = pd.DataFrame(columns=COLUNAS_ERROS)


def gerar_erros_demo(hoje: datetime) -> pd.DataFrame:
    """Gera registros de exemplo alinhados às disciplinas dos Dados Demo."""
    return pd.DataFrame(
        [
            {
                "ID": uuid.uuid4().hex[:8],
                "Data": (hoje - timedelta(days=2)).strftime("%Y-%m-%d"),
                "Disciplina": "Direito Administrativo",
                "Assunto": "Atributos dos Atos Administrativos (PATI)",
                "Tipo_Erro": "Pegadinha da Banca",
                "O_Que_Errei": "Marquei que a autoexecutoriedade está presente em todos os atos administrativos.",
                "Resolucao_Correta": "Autoexecutoriedade só existe quando prevista em lei ou em casos de urgência (ex.: multa de trânsito não é autoexecutória na cobrança).",
                "Status": "Pendente",
                "Proxima_Revisao": hoje.strftime("%Y-%m-%d"),
            },
            {
                "ID": uuid.uuid4().hex[:8],
                "Data": (hoje - timedelta(days=1)).strftime("%Y-%m-%d"),
                "Disciplina": "Língua Portuguesa",
                "Assunto": "Crase antes de pronomes possessivos femininos",
                "Tipo_Erro": "Desatenção / Leitura",
                "O_Que_Errei": "Considerei a crase obrigatória antes de 'minha amiga' no singular.",
                "Resolucao_Correta": "Antes de pronome possessivo feminino no singular (minha, tua, sua, nossa), a crase é facultativa.",
                "Status": "Pendente",
                "Proxima_Revisao": (hoje + timedelta(days=7)).strftime("%Y-%m-%d"),
            },
            {
                "ID": uuid.uuid4().hex[:8],
                "Data": (hoje - timedelta(days=4)).strftime("%Y-%m-%d"),
                "Disciplina": "Estatística e Dados",
                "Assunto": "Média vs Mediana com outliers",
                "Tipo_Erro": "Falta de Base Teórica",
                "O_Que_Errei": "Escolhi a média para representar salários com forte assimetria à direita.",
                "Resolucao_Correta": "Em distribuições assimétricas com valores extremos (outliers), a mediana representa melhor a tendência central.",
                "Status": "Dominado",
                "Proxima_Revisao": (hoje + timedelta(days=15)).strftime("%Y-%m-%d"),
            },
        ]
    )


def renderizar_caderno_erros(disciplinas_disponiveis: list[str], hoje: datetime):
    """Renderiza a aba completa do Caderno de Erros com formulário, filtros e revisão ativa."""
    inicializar_erros()
    st.subheader("❌ Caderno de Erros & Revisão Ativa")

    opcoes_disciplinas = sorted(set(disciplinas_disponiveis)) if disciplinas_disponiveis else ["Geral"]

    # 1. Formulário de registro
    with st.expander("➕ Registrar novo erro", expanded=False):
        with st.form("form_novo_erro", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            disciplina = col1.selectbox("Disciplina", opcoes_disciplinas)
            assunto = col2.text_input("Assunto / Tópico", placeholder="Ex: Regência Verbal")
            tipo_erro = col3.selectbox("Causa do Erro", TIPOS_ERRO)

            o_que_errei = st.text_area(
                "O que eu errei / Qual foi a pegadinha?",
                placeholder="Descreva o erro ou o trecho da questão que induziu ao equívoco.",
            )
            resolucao = st.text_area(
                "Resolução correta / Regra para não esquecer",
                placeholder="Anote o conceito correto, fórmula ou macete.",
            )
            dias_revisao = st.selectbox(
                "Agendar revisão para:",
                [1, 7, 15, 30],
                format_func=lambda d: f"+{d} dias",
            )

            if st.form_submit_button("💾 Salvar no Caderno", width="stretch"):
                if assunto.strip() and o_que_errei.strip():
                    novo = pd.DataFrame(
                        [
                            {
                                "ID": uuid.uuid4().hex[:8],
                                "Data": hoje.strftime("%Y-%m-%d"),
                                "Disciplina": disciplina,
                                "Assunto": assunto.strip(),
                                "Tipo_Erro": tipo_erro,
                                "O_Que_Errei": o_que_errei.strip(),
                                "Resolucao_Correta": resolucao.strip(),
                                "Status": "Pendente",
                                "Proxima_Revisao": (hoje + timedelta(days=dias_revisao)).strftime("%Y-%m-%d"),
                            }
                        ]
                    )
                    st.session_state["df_erros"] = pd.concat(
                        [st.session_state["df_erros"], novo], ignore_index=True
                    )
                    st.toast("✅ Erro registrado no caderno!")
                    st.rerun()
                else:
                    st.warning("Preencha pelo menos o **Assunto** e **O que você errou**.")

    df = st.session_state["df_erros"]
    if df.empty:
        st.info("Nenhum erro registrado ainda. Use o botão acima ou carregue os **Dados Demo** na barra lateral.")
        return

    # 2. Métricas rápidas do caderno
    total_erros = len(df)
    pendentes = int((df["Status"] == "Pendente").sum())
    dominados = int((df["Status"] == "Dominado").sum())

    m1, m2, m3 = st.columns(3)
    m1.metric("📌 Total de Erros", total_erros)
    m2.metric("⏳ Pendentes de Revisão", pendentes)
    m3.metric("✅ Dominados", dominados)

    st.divider()

    # 3. Filtros rápidos
    f1, f2, f3 = st.columns(3)
    filtro_disc = f1.multiselect("Filtrar por Disciplina", sorted(df["Disciplina"].dropna().unique()))
    filtro_tipo = f2.multiselect("Filtrar por Causa", sorted(df["Tipo_Erro"].dropna().unique()))
    filtro_status = f3.selectbox("Status", ["Todos", "Pendente", "Dominado"], index=1)

    df_view = df.copy()
    if filtro_disc:
        df_view = df_view[df_view["Disciplina"].isin(filtro_disc)]
    if filtro_tipo:
        df_view = df_view[df_view["Tipo_Erro"].isin(filtro_tipo)]
    if filtro_status != "Todos":
        df_view = df_view[df_view["Status"] == filtro_status]

    # 4. Modo Revisão Ativa (cards expansíveis estilo Flashcard)
    st.markdown(f"**{len(df_view)} erro(s) encontrado(s)**")
    if df_view.empty:
        st.caption("Nenhum registro corresponde aos filtros selecionados.")
        return

    for _, row in df_view.iterrows():
        icone_status = "⏳" if row["Status"] == "Pendente" else "✅"
        titulo = f"{icone_status} [{row['Disciplina']}] {row['Assunto']} — {row['Tipo_Erro']}"

        with st.expander(titulo):
            st.caption(f"Registrado em: {row['Data']} | Próxima revisão: **{row['Proxima_Revisao']}**")
            st.markdown(f"**Erro / Pegadinha:**\n\n{row['O_Que_Errei']}")

            if str(row["Resolucao_Correta"]).strip():
                st.info(f"**Resolução / Macete:**\n\n{row['Resolucao_Correta']}")

            c_btn1, c_btn2, _ = st.columns([2, 1.5, 4])
            novo_status = "Dominado" if row["Status"] == "Pendente" else "Pendente"
            rotulo = "✅ Marcar como Dominado" if novo_status == "Dominado" else "🔄 Reabrir Erro"

            if c_btn1.button(rotulo, key=f"status_{row['ID']}", width="stretch"):
                st.session_state["df_erros"].loc[
                    st.session_state["df_erros"]["ID"] == row["ID"], "Status"
                ] = novo_status
                st.toast(f"Status atualizado para: {novo_status}")
                st.rerun()

            if c_btn2.button("🗑️ Excluir", key=f"del_{row['ID']}", width="stretch"):
                st.session_state["df_erros"] = (
                    st.session_state["df_erros"]
                    .loc[st.session_state["df_erros"]["ID"] != row["ID"]]
                    .reset_index(drop=True)
                )
                st.toast("Registro excluído.")
                st.rerun()
