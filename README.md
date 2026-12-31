# 📚 Planejador & Gerenciador de Estudos Pro

![Banner Planejador de Estudos Pro](docs/banner.jpg)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Charts-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![Cloudflare Pages](https://img.shields.io/badge/Cloudflare%20Pages-Portfolio-F38020?style=for-the-badge&logo=cloudflare&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)

Aplicação web em Python e Streamlit para organizar rotinas de estudo, acompanhar metas semanais, gerenciar revisões espaçadas, manter um **Caderno de Erros** para revisão ativa e gerar bases estruturadas prontas para análise no **Power BI**, **Excel** e **Python**.

🌐 **Página do Projeto (Portfólio):** [planejador-estudos-pro.pages.dev](https://planejador-estudos-pro.pages.dev)  
🚀 **Aplicativo em Tela Cheia:** [planejador-estudos-pro.streamlit.app](https://planejador-estudos-pro.streamlit.app/)

---

## ✨ Funcionalidades

* **⏱️ Cronômetro & Pomodoro Persistente:** modos Livre, Pomodoro 25m, Bloco 50m e Pausa 5m com estado salvo no `localStorage` do navegador (o relógio não zera ao trocar de aba ou registrar sessões).
* **🧠 Revisão Espaçada (Curva do Esquecimento):** agendamento automático (+1, +7, +15 ou +30 dias) com painel de alertas para revisões do dia ou em atraso.
* **❌ Caderno de Erros & Revisão Ativa:** registro de erros por disciplina, assunto e causa (falta de base, desatenção, pegadinha da banca etc.), com filtros rápidos, cartões expansíveis estilo flashcard e controle de status (`Pendente` / `Dominado`).
* **🔥 Gamificação e Métricas em Tempo Real:** cálculo de ofensiva (*streak* de dias consecutivos), horas estudadas hoje e progresso semanal ajustado para o fuso horário de Brasília (`America/Sao_Paulo`).
* **✨ Central de Mídia & IA:** atalhos por disciplina para **NotebookLM**, **Google Colab** e **YouTube**, player de videoaula integrado na tela e gerador rápido de prompts para estudo ativo.
* **🎯 Planejamento e Metas Semanais:** cadastro de disciplinas por prioridade, links padrão e barras de progresso comparando o planejado com o realizado na semana atual.
* **📊 Painel de Indicadores (KPIs):** gráficos interativos em Plotly mostrando distribuição de horas por disciplina, proporção por modalidade de estudo, consistência diária e ranking de causas de erro.
* **🗂️ Editor de Dados & Exportação para BI:** edição direta da tabela de sessões com recálculo automático de horas, taxa de acerto e calendário, além de exportação em `.csv` e `.xlsx` consolidado (Sessões, Metas e Caderno de Erros).

---

## 🧪 Como testar sem configurar nada

Na versão online, cada visitante recebe uma **sessão isolada e privada** em memória (`st.session_state`).

1. Abra a barra lateral (**⚙️ Workspace & Backup**).
2. Clique em **🧪 Carregar Dados Demo** para preencher o app com metas, sessões, revisões, caderno de erros e gráficos de exemplo.
3. Para guardar seu histórico real e continuar em outro dia, baixe o **Backup Consolidado (`.xlsx`)** na aba **🗂️ Editor de Dados & Exportação** e importe-o novamente pela barra lateral.

---

## 🛠️ Tecnologias Utilizadas

* **Python 3.10+**
* **Streamlit** (interface web, gestão de estado e editor interativo)
* **Pandas** (tratamento, validação e agregação de dados)
* **Plotly Express** (visualização interativa de KPIs)
* **OpenPyXL** (exportação e importação de planilhas `.xlsx`)
* **HTML / CSS / JavaScript** (cronômetro com `localStorage` e página de portfólio no Cloudflare Pages)

---

## 📁 Estrutura do Projeto

```text
planejador-estudos-pro/
├── app.py                  # Código principal da aplicação Streamlit
├── src/
│   ├── __init__.py         # Inicialização do pacote de módulos
│   └── caderno_erros.py    # Módulo do Caderno de Erros e revisão ativa
├── docs/
│   ├── index.html          # Página de portfólio estática (Cloudflare Pages)
│   ├── banner.gif          # Banner animado exibido no portfólio
│   └── banner.jpg          # Banner estático para o README e prévia Open Graph
├── requirements.txt        # Dependências do projeto
├── LICENSE                 # Licença MIT
├── .gitignore              # Arquivos ignorados pelo Git (.venv, CSVs locais, cache)
└── README.md               # Documentação do projeto
```

---

## 💻 Como rodar localmente

### 1. Clone o repositório
```bash
git clone [https://github.com/AdrianoLink-DataScience/planejador-estudos-pro.git](https://github.com/AdrianoLink-DataScience/planejador-estudos-pro.git)
cd planejador-estudos-pro
```

### 2. Crie e ative o ambiente virtual

**Windows (Prompt de Comando / CMD):**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Windows (PowerShell / Terminal do VS Code):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
> *Se o PowerShell bloquear a execução do script, rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` uma única vez e tente ativar novamente.*

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instale as dependências e execute o app
```bash
pip install -r requirements.txt
streamlit run app.py
```

O aplicativo abrirá automaticamente em `http://localhost:8501`.

---

## 🔒 Privacidade e Comportamento Local

Ao rodar o aplicativo na sua máquina, ele opera de forma isolada e sem deixar rastros no sistema:

* **Sem instalação permanente:** não altera configurações do sistema operacional nem cria processos em segundo plano. O servidor local (`localhost:8501`) só funciona enquanto o terminal estiver aberto.
* **Armazenamento em memória:** sessões, metas e registros de erro ficam apenas na memória RAM durante a execução. O app não grava arquivos `.csv` ou `.xlsx` automaticamente no disco; isso só ocorre quando você clica para exportar um backup.
* **Cronômetro no navegador:** o estado do cronômetro é salvo no `localStorage` do seu navegador para manter a contagem ativa ao alternar entre abas.
* **Sem envio de dados:** nenhuma informação de estudo é enviada para servidores externos. O único tráfego externo acontece para carregar as fontes do cronômetro (Google Fonts) ou reproduzir vídeos caso você cole um link do YouTube.
* **Desinstalação limpa:** para remover completamente o projeto e as dependências isoladas, basta apagar a pasta clonada.

---

## 📄 Licença

Este projeto está sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **Adriano Link**  
[![GitHub](https://img.shields.io/badge/GitHub-AdrianoLink--DataScience-181717?style=flat&logo=github)](https://github.com/AdrianoLink-DataScience)
