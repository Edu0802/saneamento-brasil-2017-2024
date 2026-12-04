"""
Dashboard · Evolução do Saneamento Básico no Brasil, 2017–2024
Projeto Integrador IV (P2) · IESB · Eduardo Alves de Araújo
Publicado em: https://saneamento-brasil.streamlit.app/

Execução local:
    pip install -r requirements.txt
    streamlit run app.py

Os dados ficam na pasta `dados/` e são gerados pela Seção 10 do notebook `notebook/saneamento_2017_2024.ipynb`.
O painel mostra os mesmos números, nomes e figuras do artigo científico (a numeração das figuras e tabelas
do artigo aparece na linha de fonte abaixo de cada gráfico).
Fontes: SNIS (Sistema Nacional de Informações sobre Saneamento, 2017–2022) e
        SINISA (Sistema Nacional de Informações em Saneamento Básico, 2023–2024).

Abas (organizadas pelos componentes do saneamento):
    1. Visão Geral          · mensagem principal, situação do ano, evolução, achados, perfis de municípios,
                              consulta de um município e detalhes da qualidade dos dados
    2. Água                 · Atendimento | Perdas: regiões, mapa dos municípios, ranking das UFs e evolução
    3. Esgoto               · Atendimento | Tratamento: o mesmo, mais pessoas × municípios e tamanho do município
    4. Resíduos e Drenagem  · coleta de resíduos, disposição inadequada e rede pluvial
    5. Metas                · ritmo observado × necessário, janela da tendência, caso de Roraima e simulador

Filtros (barra no topo de cada aba, sincronizada entre as abas):
    · Região › UF e botões de Ano ("Todos" é a configuração inicial; o botão escolhido fica destacado).
    · Com "Todos", os gráficos de série mostram 2017–2024 e os gráficos de um ano só usam o último ano (2024).
    · Perfis e metas são fixos em 2024 (ano-base do agrupamento e da projeção).
    · Cartões de cobertura mostram, para o recorte e o ano, quantos municípios existem, quantos informaram
      e quanto da população eles representam. Alertas aparecem só quando há problema na informação.

Textos: escritos para quem não conhece o assunto (sem jargão; termos técnicos explicados onde aparecem).
Identidade visual: as mesmas cores das figuras do artigo (azul ardósia, laranja queimado, cereja e verde).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DADOS = Path(__file__).parent / "dados"
st.set_page_config(page_title="Saneamento Básico no Brasil, 2017–2024", page_icon="💧", layout="wide")

# ==============================================================================================
# 1. Identidade visual (as mesmas cores das figuras do artigo)
# ==============================================================================================
FUNDO, CARTAO, BORDA = "#f4f6fa", "#ffffff", "#dfe3ea"
TEXTO, TEXTO2 = "#1f2937", "#4b5563"
CINZA, CINZA_ESC, CINZA_MAPA = "#b8bec8", "#6b7280", "#e6e6e6"
AZUL, AZUL_MEDIO, AZUL_CLARO = "#3a5a78", "#7f9bb8", "#dbe4ee"
LARANJA, LARANJA_FUNDO = "#c2540a", "#fdf0e7"
CEREJA, VERDE, AMARELO = "#b3123a", "#2e7d4f", "#a86b00"
COR_GRUPO = {1: AZUL, 2: "#9aa3ae", 3: CEREJA}
COR_REGIAO = {"Norte": "#1b9e77", "Nordeste": "#d95f02", "Centro-Oeste": "#7570b3", "Sudeste": "#e7298a", "Sul": "#66a61e"}
ESCALA_AZUL = ["#eef2f7", "#c9d6e3", "#97afc8", "#6a89a9", "#3a5a78", "#23384d"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, [data-testid="stMetric"] {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {FUNDO}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
h1 {{ font-weight: 700 !important; color: {TEXTO}; letter-spacing: -.5px; font-size: 1.95rem !important; }}
h2, h3 {{ font-weight: 600 !important; color: {TEXTO}; }}
[data-testid="stMetricValue"], .num, table {{ font-variant-numeric: tabular-nums; }}
[data-testid="stMetric"] {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.05); }}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {{ color: {TEXTO2} !important; font-size: .85rem; }}
[data-testid="stMetricValue"] {{ color: {TEXTO}; font-weight: 700; font-size: 2rem; }}
[data-testid="stCaptionContainer"], .stCaption, small {{ color: {TEXTO2} !important; }}
[data-testid="stPlotlyChart"] {{ background: {CARTAO}; border-radius: 16px; padding: 8px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.04); }}
[data-testid="stExpander"] {{ background: {CARTAO}; border-radius: 12px; border: 1px solid {BORDA}; }}
.stTabs [role="tablist"] {{ gap: 6px; background: {CARTAO}; padding: 6px; border-radius: 14px; border: 1px solid {BORDA};
    flex-wrap: wrap; }}
.stTabs [role="tab"] {{ border-radius: 10px; padding: 8px 16px; height: auto; color: {TEXTO2}; }}
.stTabs [role="tab"] p {{ font-weight: 500; }}
.stTabs [role="tab"][aria-selected="true"] {{ background: {AZUL}; }}
.stTabs [role="tab"][aria-selected="true"] p {{ color: #ffffff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
.cartao {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.04); margin-bottom: 12px; height: 100%; }}
.cartao b {{ color: {TEXTO}; }}
.cartao .sub {{ color: {TEXTO2}; font-size: .9rem; }}
.mensagem {{ background: {CARTAO}; border-left: 6px solid {LARANJA}; padding: 16px 22px; font-size: 1.05rem;
    color: {TEXTO}; margin: .4rem 0 1.2rem; box-shadow: 0 4px 12px rgba(16,24,40,.04); line-height: 1.55; }}
.mensagem ul {{ margin: .45rem 0 0 1.1rem; padding: 0; }}
.mensagem li {{ margin-bottom: .2rem; }}
.mensagem .manchete {{ font-weight: 700; font-size: 1.15rem; color: {TEXTO}; }}
.muda {{ display: inline-block; background: {LARANJA_FUNDO}; color: #8a3a05; border: 1px solid #f3c9a8;
    border-radius: 999px; padding: 2px 10px; font-size: .78rem; font-weight: 600; margin-left: 8px; }}
.fixo {{ display: inline-block; background: #eef0f4; color: {TEXTO2}; border: 1px solid {BORDA}; border-radius: 999px;
    padding: 2px 10px; font-size: .78rem; font-weight: 600; margin-left: 8px; }}
.barra-titulo {{ font-size: .88rem; color: {TEXTO2}; margin-bottom: .2rem; }}
.siglas {{ background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 8px 12px;
    font-size: .72rem; color: {TEXTO2}; line-height: 1.6; margin-top: .9rem; white-space: nowrap; overflow-x: auto; }}
.legenda-mapa {{ font-size: .82rem; color: {TEXTO2}; margin: -.3rem 0 .6rem; }}
.legenda-mapa span.q {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin: 0 4px -1px 10px;
    border: 1px solid {BORDA}; }}
.siglas b {{ color: {AZUL}; }}
.nota {{ background: #f0f2f6; border-radius: 12px; padding: 10px 16px; margin: .4rem 0 1rem; color: {TEXTO2};
    font-size: .88rem; }}
.nota b {{ color: {TEXTO}; }}
.nota ul {{ margin: .25rem 0 0 1rem; padding: 0; }}
.pergunta {{ color: {AZUL}; font-weight: 700; font-size: 1rem; margin: 1.2rem 0 .3rem; }}
.aprender {{ background: #eef2f7; border-radius: 12px; padding: 12px 18px; margin: .5rem 0 1.4rem; color: #1f3347; }}
.aprender b {{ color: {AZUL}; }}
.aprender ul {{ margin: .3rem 0 0 1rem; padding: 0; }}
.rotulo-base {{ font-size: .8rem; color: {TEXTO2}; margin-bottom: 8px; }}
.numero-base {{ font-size: 1.25rem; font-weight: 700; color: {AZUL}; line-height: 1.15; font-variant-numeric: tabular-nums; }}
.cob-titulo {{ font-size: .82rem; color: {TEXTO2}; margin: .6rem 0 .3rem; font-weight: 600; }}
.cob {{ background: {CARTAO}; border: 1px solid {BORDA}; border-left: 5px solid {AZUL}; border-radius: 12px;
    padding: 9px 14px; height: 100%; }}
.cob.ok {{ border-left-color: {VERDE}; }}
.cob.medio {{ border-left-color: {AMARELO}; background: #fffaf0; }}
.cob.baixo {{ border-left-color: {CEREJA}; background: #fdf3f5; }}
.cob .rot {{ font-size: .78rem; color: {TEXTO2}; }}
.cob .val {{ font-size: 1.3rem; font-weight: 700; color: {TEXTO}; font-variant-numeric: tabular-nums; line-height: 1.25; }}
.cob .det {{ font-size: .78rem; color: {TEXTO2}; }}
.ficha {{ background: {CARTAO}; border: 1px solid {BORDA}; border-top: 5px solid {AZUL}; border-radius: 16px;
    padding: 14px 20px; margin: .4rem 0 1rem; line-height: 1.6; }}
.ficha .nome {{ font-size: 1.2rem; font-weight: 700; color: {TEXTO}; }}
.ficha .linha {{ color: {TEXTO2}; font-size: .92rem; }}
button[data-variant="segmented_control"][aria-checked="true"] {{ background: {AZUL} !important; border-color: {AZUL} !important; }}
button[data-variant="segmented_control"][aria-checked="true"] * {{ color: #ffffff !important; font-weight: 600; }}
button[data-variant="segmented_control"] {{ background: {CARTAO}; }}
</style>
""", unsafe_allow_html=True)

# ==============================================================================================
# 2. Definições e funções auxiliares
# ==============================================================================================
IND = {
    "agua": {"nome": "Atendimento de Água", "curto": "Água", "meta": 99.0, "melhor": "maior"},
    "esgoto": {"nome": "Atendimento de Esgoto", "curto": "Esgoto", "meta": 90.0, "melhor": "maior"},
    "tratamento": {"nome": "Esgoto Tratado / Água Consumida", "curto": "Esgoto Tratado", "meta": None, "melhor": "maior"},
    "perdas": {"nome": "Perdas na Distribuição", "curto": "Perdas", "meta": None, "melhor": "menor"},
}
IND_RD = {"coleta": "Coleta de Resíduos", "rede_pluvial": "Rede Pluvial"}
REGIOES = ["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]
PREP_REGIAO = {r: "no " + r for r in REGIOES}
UF_NOME = {"AC": ("Acre", "no"), "AL": ("Alagoas", "em"), "AP": ("Amapá", "no"), "AM": ("Amazonas", "no"),
           "BA": ("Bahia", "na"), "CE": ("Ceará", "no"), "DF": ("Distrito Federal", "no"),
           "ES": ("Espírito Santo", "no"), "GO": ("Goiás", "em"), "MA": ("Maranhão", "no"),
           "MT": ("Mato Grosso", "em"), "MS": ("Mato Grosso do Sul", "em"), "MG": ("Minas Gerais", "em"),
           "PA": ("Pará", "no"), "PB": ("Paraíba", "na"), "PR": ("Paraná", "no"), "PE": ("Pernambuco", "em"),
           "PI": ("Piauí", "no"), "RJ": ("Rio de Janeiro", "no"), "RN": ("Rio Grande do Norte", "no"),
           "RS": ("Rio Grande do Sul", "no"), "RO": ("Rondônia", "em"), "RR": ("Roraima", "em"),
           "SC": ("Santa Catarina", "em"), "SP": ("São Paulo", "em"), "SE": ("Sergipe", "em"), "TO": ("Tocantins", "no")}
ANOS = list(range(2017, 2025))
QUEBRA = 2022.5
FAIXAS = [0, 5_000, 10_000, 20_000, 50_000, 100_000, 500_000, np.inf]
CLASSES = ["até 5 mil", "5 a 10 mil", "10 a 20 mil", "20 a 50 mil", "50 a 100 mil", "100 a 500 mil", "acima de 500 mil"]

# Causas das variações anuais acima de 10 p.p. dentro do mesmo sistema (Quadro 4 do artigo)
CAUSAS = {
    ("agua", "PI", 2024): "queda na cobertura da pesquisa: municípios com dado de água caíram de 177 para 36",
    ("esgoto", "PI", 2024): "queda na cobertura da pesquisa: municípios com dado de esgoto caíram de 26 para 7",
    ("perdas", "PI", 2024): "queda na cobertura da pesquisa",
    ("agua", "PB", 2024): "valor anômalo na capital: João Pessoa de 99,6% para 78,5%",
    ("agua", "RR", 2024): "valor anômalo na capital em 2023: Boa Vista em 79,9%, contra 97,0% em 2024",
    ("agua", "AP", 2024): "mudança de prestador: concessão iniciada em 2022; Macapá de 40% para 76%",
    ("perdas", "AP", 2024): "mudança de prestador (concessão iniciada em 2022)",
    ("esgoto", "SE", 2024): "causa não identificada nos dados",
}

# Fichas dos indicadores (as mesmas da Seção 3.4 do artigo e da Seção 3.2 do notebook)
FICHAS = {
    "agua": ("Atendimento de água · código IN055 no SNIS e IAG0001 no SINISA",
             "Quanto da população do município recebe água pela rede pública.",
             "população atendida com água (informada pela empresa ou órgão que presta o serviço) ÷ população do "
             "município (IBGE) × 100.",
             "Em %. Quanto maior, melhor. A meta da lei é 99% em 2033.",
             "Mostra se a pessoa tem acesso à rede, não se a água é de boa qualidade ou chega todos os dias."),
    "esgoto": ("Atendimento de esgoto · código IN056 no SNIS e IES0001 no SINISA",
               "Quanto da população do município está ligada à rede pública que coleta o esgoto.",
               "população atendida pela rede de esgoto ÷ população do município (IBGE) × 100.",
               "Em %. Quanto maior, melhor. A meta da lei é 90% em 2033 (com coleta e tratamento).",
               "Não conta fossas sépticas e mede só a coleta, não o tratamento. Só informa quem tem rede: por isso, "
               "o município que não informa é tratado como \"sem rede de esgoto\"."),
    "tratamento": ("Esgoto tratado · código IN046 no SNIS e IES2003 no SINISA",
                   "Quanto do esgoto produzido passa por tratamento antes de voltar à natureza.",
                   "volume de esgoto tratado ÷ volume de água consumida × 100 (quase toda água consumida vira esgoto).",
                   "Em %. Quanto maior, melhor.",
                   "É calculado com volumes, não com pessoas, então não dá para comparar direto com o atendimento de "
                   "esgoto. Menos da metade dos municípios informa."),
    "perdas": ("Perdas na distribuição · código IN049 no SNIS e IAG2013 no SINISA",
               "Quanto da água colocada na rede se perde antes de chegar às casas.",
               "(água produzida e comprada − água consumida − água usada na operação) ÷ (água produzida e comprada "
               "− água usada na operação) × 100.",
               "Em %. Quanto MENOR, melhor. A referência do governo federal é 25%.",
               "Inclui vazamentos, ligações clandestinas e erros de medição. Valores de 0% ou acima de 95% foram "
               "considerados erro de informação e retirados."),
    "coleta": ("Coleta de resíduos · SNIS e SINISA",
               "Quanto da população tem o lixo de casa recolhido pela coleta.",
               "população atendida pela coleta de lixo ÷ população do município × 100.",
               "Em %. Quanto maior, melhor.",
               "Mostra se o lixo é recolhido, mas não para onde ele vai."),
    "inadequada": ("Disposição inadequada do lixo · só no SINISA (2023–2024)",
                   "Quanto do lixo recolhido vai para lixões ou aterros controlados, que não são o destino correto.",
                   "lixo com destino inadequado ÷ total de lixo recolhido × 100.",
                   "O painel mostra quantos municípios mandam 100% do lixo para destino inadequado. Quanto menor, melhor.",
                   "Não existe no SNIS, então não há dado antes de 2023."),
    "rede_pluvial": ("Rede pluvial (drenagem) · código IN021 no SNIS e IAP0002 no SINISA",
                     "Quanto das ruas da cidade tem tubulação ou canal subterrâneo para escoar a água da chuva.",
                     "ruas com rede de água da chuva ÷ total de ruas da área urbana × 100.",
                     "Em %. Quanto maior, melhor. O painel usa o município típico (mediana).",
                     "Muitos municípios não têm nenhuma rede, então a média engana; por isso se usa a mediana."),
}


def nome(c):
    return IND[c]["nome"]


def uf_artigo(u, maiuscula=False):
    """'o Piauí', 'a Bahia', 'Pernambuco' (UFs sem artigo levam 'em')."""
    nome_uf, prep = UF_NOME[u]
    txt = {"no": "o ", "na": "a ", "em": ""}[prep] + nome_uf
    return txt[0].upper() + txt[1:] if maiuscula else txt


def fmt(v, casas=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pp(v, casas=1):
    """Variação em pontos percentuais para texto (sinal tipográfico). Não pôr ponto final depois."""
    return "sem dado" if v is None or pd.isna(v) else ("+" if v >= 0 else "−") + fmt(abs(v), casas) + " p.p."


def delta(v, casas=1, sufixo=""):
    """Variação para st.metric: hífen comum, que o Streamlit reconhece como negativo."""
    if v is None or pd.isna(v):
        return None
    return ("+" if v >= 0 else "-") + fmt(abs(v), casas) + " p.p." + sufixo


def plural(n, s, p):
    return f"{n} {s if n == 1 else p}"


def com_quebra(df, x="ano", y="valor"):
    """Ponto vazio entre 2022 e 2023: a linha não liga os dois sistemas."""
    df = df.sort_values(x)
    return pd.concat([df[df[x] <= 2022][[x, y]], pd.DataFrame({x: [QUEBRA], y: [None]}),
                      df[df[x] >= 2023][[x, y]]], ignore_index=True)


def titulo(acao, subtitulo=""):
    """Título que traz a conclusão; a unidade vai como subtítulo."""
    acao, subtitulo = acao[:1].upper() + acao[1:], subtitulo[:1].upper() + subtitulo[1:]
    return f"<b>{acao}</b>" + (f"<br><span style='font-size:12px;color:{TEXTO2}'>{subtitulo}</span>" if subtitulo else "")


def visual(fig):
    """Padrão visual de todos os gráficos: decimal com vírgula, legenda embaixo, abaixo do título do eixo."""
    com_legenda = fig.layout.showlegend is True
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.",
                      font=dict(family="Inter, sans-serif", color=TEXTO2, size=12), title_font=dict(size=15, color=TEXTO),
                      legend=dict(orientation="h", yref="container", y=0.01, yanchor="bottom", xanchor="left", x=0,
                                  title_text="", itemsizing="constant", font=dict(size=12), traceorder="normal"),
                      hoverlabel=dict(bgcolor="white", font_size=12, font_color=TEXTO),
                      margin=dict(l=10, r=40, t=80, b=100 if com_legenda else 45))
    fig.update_xaxes(showgrid=False, linecolor=BORDA, tickfont=dict(color=TEXTO2), automargin=True)
    fig.update_yaxes(gridcolor="#eef0f4", zeroline=False, tickfont=dict(color=TEXTO2), automargin=True)
    return fig


def serie_temporal(fig, y_titulo="% da população", censo=True, y_max=100, x_max=2024, destaque=None):
    """Eixo de anos com a quebra SNIS | SINISA e, se houver, a faixa do ano escolhido nos botões."""
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    fig.add_annotation(x=QUEBRA, y=1.02, yref="paper", text="SNIS até 2022  |  SINISA desde 2023", showarrow=False,
                       font=dict(size=11, color=TEXTO2), yanchor="bottom")
    if censo:
        fig.add_annotation(x=2022, y=0.02, yref="paper", text="2022: população do Censo", showarrow=False,
                           font=dict(size=10, color=TEXTO2), bgcolor="rgba(255,255,255,.85)")
    if destaque:
        fig.add_vrect(x0=destaque - 0.4, x1=destaque + 0.4, fillcolor=LARANJA_FUNDO, opacity=0.8, line_width=0, layer="below")
    fig.update_xaxes(tickmode="array", tickvals=ANOS, range=[2016.6, x_max + 1.45])
    fig.update_layout(yaxis_title=y_titulo, xaxis_title="", showlegend=False, hovermode="closest")
    if y_max:
        fig.update_yaxes(range=[0, y_max])
    return fig


def linha(fig, df_ano_valor, rotulo, cor, largura=2, traco="solid", ref=None, unidade="%"):
    """Linha com quebra SNIS|SINISA e tooltip em frase (valor, variação no ano e referência)."""
    s = df_ano_valor.dropna(subset=["valor"]).sort_values("ano").set_index("ano")["valor"]
    d = com_quebra(s.reset_index())
    d["valor"] = pd.to_numeric(d["valor"], errors="coerce")
    var = d["valor"].diff()
    var[d["ano"].isin([2017, 2023, QUEBRA])] = np.nan
    refv = d["ano"].map(ref) if ref is not None else pd.Series([np.nan] * len(d))
    texto_hover = [
        (f"<b>{rotulo}</b> · {int(a)}<br>{fmt(v)}{unidade}"
         + (f" · {pp(dv)} no ano" if pd.notna(dv) else "")
         + (f"<br>Brasil: {fmt(r)}{unidade}" if pd.notna(r) and rotulo != "Brasil" else ""))
        if pd.notna(v) else "" for a, v, dv, r in zip(d["ano"], d["valor"], var, refv)]
    fig.add_trace(go.Scatter(x=d["ano"], y=d["valor"], name=rotulo, mode="lines+markers",
                             line=dict(color=cor, width=largura, dash=traco), marker=dict(size=largura + 3),
                             text=texto_hover, hovertemplate="%{text}<extra></extra>"))
    return s


def rotulos_fim(fig, itens, x=2024, espaco=3.6):
    """Nome de cada linha à direita do último ponto, sem sobreposição (dispensa a legenda)."""
    itens = sorted([i for i in itens if pd.notna(i[1])], key=lambda i: i[1])
    ys = []
    for _, y, _, _ in itens:
        ys.append(max(y, ys[-1] + espaco) if ys else y)
    for (txt, _, cor, negrito), y in zip(itens, ys):
        fig.add_annotation(x=x, y=y, text=f"<b>{txt}</b>" if negrito else txt, showarrow=False, xanchor="left",
                           xshift=10, font=dict(size=11.5, color=cor))


def grafico(fig, fonte_txt=None):
    """Mostra o gráfico e, logo abaixo, uma linha só com fonte, unidade e figura do artigo."""
    visual(fig)
    cfg = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
    st.plotly_chart(fig, width="stretch", config=cfg)
    if fonte_txt:
        st.caption(f"Fonte: {fonte_txt}")


def tabela(df, **kw):
    st.dataframe(df, width="stretch", **kw)


def tabela_br(df, inteiros=(), hide_index=False):
    """Tabela com números no formato brasileiro (vírgula no decimal, ponto no milhar; '...' = sem dado)."""
    f = {c: (lambda v: "..." if pd.isna(v) else fmt(v, 0)) if c in inteiros else (lambda v: "..." if pd.isna(v) else fmt(v, 1))
         for c in df.columns if pd.api.types.is_numeric_dtype(df[c])}
    st.dataframe(df.style.format(f), width="stretch", hide_index=hide_index)


def baixar(df, arquivo):
    st.download_button("Baixar Este Recorte (CSV)", df.to_csv(index=False).encode("utf-8-sig"), arquivo, "text/csv",
                       key=f"dl_{arquivo}")


def nota(titulo_nota, itens, topo=""):
    lis = f"<ul>{''.join(f'<li>{i}</li>' for i in itens)}</ul>" if itens else ""
    st.markdown(f"<div class='nota'><b>{titulo_nota}</b>{topo}{lis}</div>", unsafe_allow_html=True)


def pct(v, casas=1):
    """Valor para cartões: 'Sem dado' quando falta (o traço, na norma do IBGE, significa zero)."""
    return "Sem dado" if v is None or pd.isna(v) else f"{fmt(v, casas)}%"


def aprender(itens):
    lis = "".join(f"<li>{i}</li>" for i in itens[:3])
    st.markdown(f"<div class='aprender'><b>O que este resultado mostra</b><ul>{lis}</ul></div>",
                unsafe_allow_html=True)


def caixa():
    return st.container(border=True)


def sistema(ano):
    return "SNIS" if ano <= 2022 else "SINISA"


def fichas(inds):
    """Expansor 'O que é este indicador?' com as fichas do artigo."""
    with st.expander("ⓘ O que é este indicador e como ele é calculado?"):
        for c in inds:
            t, d, f, l, cau = FICHAS[c]
            st.markdown(f"**{t}**  \n{d}  \n*Como é calculado:* {f}  \n*Como ler:* {l}  \n*Cuidado:* {cau}")


SERIE_ITENS = [
    "<b>Por que a linha é interrompida entre 2022 e 2023?</b> Em 2023, o SINISA substituiu o SNIS e mudou a forma de "
    "calcular. A diferença entre esses dois anos é mudança de método, não melhora ou piora do serviço.",
    "<b>O que muda em 2022?</b> Os percentuais passam a usar a população do Censo 2022. Isso altera os valores de "
    "água e esgoto sem que nenhuma obra tenha sido feita.",
    "<b>Para medir a evolução,</b> compare só anos do mesmo sistema: 2017 a 2021 (SNIS) ou 2023 a 2024 (SINISA).",
]

# ==============================================================================================
# 3. Dados (gerados pelo notebook)
# ==============================================================================================
@st.cache_data
def carregar():
    uf = pd.read_csv(DADOS / "estados_serie_2017_2024.csv")
    serie = pd.read_csv(DADOS / "municipios_serie_2017_2024.csv", dtype={"cod6": str})
    grupos = pd.read_csv(DADOS / "municipios_grupos_2024.csv", dtype={"cod6": str})
    proj = pd.read_csv(DADOS / "projecao_ufs_2033.csv")
    km = pd.read_csv(DADOS / "kmeans_avaliacao.csv")
    rd_uf = pd.read_csv(DADOS / "estados_residuos_drenagem_2017_2024.csv")
    rd_mun = pd.read_csv(DADOS / "municipios_residuos_drenagem_2017_2024.csv", dtype={"cod6": str})
    qual = pd.read_csv(DADOS / "qualidade_uf_ano.csv")
    sens = pd.read_csv(DADOS / "sensibilidade_janelas.csv")
    pop = pd.read_csv(DADOS / "populacao_municipios_2024.csv", dtype={"cod6": str}).set_index("cod6")["populacao"]

    nomes = serie.dropna(subset=["municipio"]).sort_values("ano").groupby("cod6")[["municipio", "UF", "regiao"]].last()
    serie = serie.drop(columns=["municipio"]).merge(nomes[["municipio"]], on="cod6", how="left")
    serie["municipio"] = serie["municipio"].fillna("Município " + serie["cod6"])

    def presentes(anos):
        return set.intersection(*[set(serie.loc[serie["ano"] == a, "cod6"]) for a in anos])
    serie["painel_fixo"] = ((serie["ano"] <= 2022) & serie["cod6"].isin(presentes(range(2017, 2023)))) | \
                           ((serie["ano"] >= 2023) & serie["cod6"].isin(presentes([2023, 2024])))

    # Universo de municípios (todas as fontes), com UF e região a partir do código IBGE
    mapa_uf = dict(zip(serie["cod6"].str[:2], serie["UF"]))
    universo = pd.DataFrame({"cod6": sorted(set(serie["cod6"]) | set(rd_mun["cod6"]))})
    universo["UF"] = universo["cod6"].str[:2].map(mapa_uf)
    reg_uf = uf.loc[uf["nivel"] == "UF"].drop_duplicates("UF").set_index("UF")["regiao"]
    universo["regiao"] = universo["UF"].map(reg_uf)
    universo["pop"] = universo["cod6"].map(pop)
    universo["porte"] = pd.cut(universo["pop"], FAIXAS, labels=CLASSES)
    rd_mun["UF"] = rd_mun["cod6"].str[:2].map(mapa_uf)
    rd_mun["regiao"] = rd_mun["UF"].map(reg_uf)

    # Resíduos e drenagem por região (como no notebook: coleta ponderada pela população)
    def agrega(g):
        r = g.dropna(subset=["coleta", "populacao"])
        ina = g["inadequada"].dropna()
        return pd.Series({"coleta": (r["coleta"] * r["populacao"]).sum() / r["populacao"].sum() if len(r) else np.nan,
                          "mun_inadequada_100_pct": (ina >= 99.9).mean() * 100 if len(ina) else np.nan,
                          "rede_pluvial_mediana": g["rede_pluvial"].median(),
                          "pavimentacao_mediana": g["pavimentacao"].median()})
    rd_reg = rd_mun.groupby(["ano", "regiao"]).apply(agrega, include_groups=False).reset_index().rename(columns={"regiao": "UF"})
    return uf, serie, grupos, proj, km, rd_uf, rd_mun, rd_reg, nomes, universo, qual, sens


@st.cache_data(show_spinner=False)
def carregar_geo_municipios():
    """Malha municipal do IBGE (API de malhas, qualidade mínima), com o código de 6 dígitos como id."""
    arq = DADOS / "municipios_brasil.geojson"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else None


@st.cache_data(show_spinner=False)
def geo_recorte(ufs_codigos):
    """Só os municípios das UFs do filtro (deixa o mapa mais leve)."""
    geo = carregar_geo_municipios()
    if geo is None:
        return None
    return {"type": "FeatureCollection", "features": [f for f in geo["features"] if f["id"][:2] in ufs_codigos]}


uf, serie, grupos, proj, km, rd_uf, rd_mun, rd_reg, nomes, universo, qual, sens = carregar()
painel = serie[serie["painel_fixo"]]
UFS = sorted(uf.loc[uf["nivel"] == "UF", "UF"].unique())
REGIAO_DA_UF = uf.loc[uf["nivel"] == "UF"].drop_duplicates("UF").set_index("UF")["regiao"].to_dict()
COD_UF = {u: c for c, u in zip(universo["cod6"].str[:2], universo["UF"])}
NOME_GRUPO = {1: "Grupo 1 – Atendido", 2: "Grupo 2 – Esgoto Baixo, Perdas Baixas", 3: "Grupo 3 – Esgoto Baixo, Perdas Altas"}
grupos["grupo_nome"] = grupos["grupo"].map(NOME_GRUPO)
BR = uf[uf["nivel"] == "Brasil"].set_index("ano")
UF_LARGA = {c: uf[uf["nivel"] == "UF"].pivot(index="UF", columns="ano", values=c) for c in IND}
POP_UF = universo.groupby("UF")["pop"].sum()
CONCENTRACAO = universo.dropna(subset=["pop"]).sort_values("pop").groupby("UF").last()
CONCENTRACAO = pd.DataFrame({"cidade": CONCENTRACAO["cod6"].map(nomes["municipio"]),
                             "peso": CONCENTRACAO["pop"] / POP_UF * 100})


def saltos(ind, ufs, limite=10.0, ano=None):
    """Variações anuais acima do limite dentro do mesmo sistema (ignora 2022→2023)."""
    larga, out = UF_LARGA[ind].reindex(ufs), []
    for a in [2017, 2018, 2019, 2020, 2021, 2023]:
        if ano is not None and a + 1 != ano:
            continue
        d = (larga[a + 1] - larga[a]).dropna()
        out += [(u, a, a + 1, v) for u, v in d[d.abs() > limite].items()]
    return out


def tipo_salto(a1):
    return "troca SNIS → SINISA" if a1 == 2023 else ("população do Censo" if a1 == 2022 else "mesmo sistema")


# ==============================================================================================
# 4. Filtro do recorte (Região › UF, Indicador e Ano): barra no topo de cada aba, sincronizada entre as abas
# ==============================================================================================
PADRAO = {"rec_reg": "Todas", "rec_uf": "Todas", "rec_ano": "Todos"}
for _k, _v in PADRAO.items():
    st.session_state.setdefault(_k, _v)
if st.session_state["rec_reg"] not in ["Todas"] + REGIOES:
    st.session_state["rec_reg"] = "Todas"
_ufs_validas = UFS if st.session_state["rec_reg"] == "Todas" else [u for u in UFS if REGIAO_DA_UF[u] == st.session_state["rec_reg"]]
if st.session_state["rec_uf"] not in ["Todas"] + _ufs_validas:
    st.session_state["rec_uf"] = "Todas"
OPCOES_ANO = ["Todos"] + [str(a) for a in ANOS]


def sincronizar(aba, campo):
    """Copia a escolha feita numa aba para o recorte comum (as outras abas leem dele)."""
    valor = st.session_state[f"{campo}_{aba}"]
    if campo == "ano" and valor is None:                       # clicar de novo no botão escolhido volta a "Todos"
        valor = "Todos"
    st.session_state[f"rec_{campo}"] = valor
    if campo == "reg":
        st.session_state["rec_uf"] = "Todas"
    if campo == "uf" and st.session_state["rec_uf"] != "Todas":
        st.session_state["rec_reg"] = REGIAO_DA_UF[st.session_state["rec_uf"]]


def limpar_recorte():
    st.session_state.update(PADRAO)


def barra_filtro(aba, ano=True, nota_txt=""):
    """Barra de filtro logo acima dos gráficos da aba; todas as abas compartilham a mesma escolha."""
    reg = st.session_state["rec_reg"]
    ufs_reg = UFS if reg == "Todas" else [u for u in UFS if REGIAO_DA_UF[u] == reg]
    st.session_state[f"reg_{aba}"] = reg
    st.session_state[f"uf_{aba}"] = st.session_state["rec_uf"]
    st.session_state[f"ano_{aba}"] = st.session_state["rec_ano"]
    with caixa():
        st.markdown(f"<div class='barra-titulo'><b>Filtro</b> · muda as partes marcadas em laranja e vale para todas "
                    f"as abas{(' · ' + nota_txt) if nota_txt else ''}</div>", unsafe_allow_html=True)
        cols = st.columns([1.2, 1.6, 0.8], vertical_alignment="bottom")
        cols[0].selectbox("Região", ["Todas"] + REGIOES, key=f"reg_{aba}", on_change=sincronizar, args=(aba, "reg"))
        cols[1].selectbox("Estado (UF)", ["Todas"] + ufs_reg, key=f"uf_{aba}", on_change=sincronizar, args=(aba, "uf"),
                          format_func=lambda u: "Todas" if u == "Todas" else f"{u} · {UF_NOME[u][0]}")
        cols[-1].button("↺ Limpar", key=f"limpar_{aba}", on_click=limpar_recorte, width="stretch")
        if ano:
            st.segmented_control("Ano", OPCOES_ANO, key=f"ano_{aba}", on_change=sincronizar, args=(aba, "ano"),
                                 help="Todos = a série completa; os gráficos de um ano só mostram 2024.")
            st.caption("De 2017 a 2022 os dados são do SNIS; em 2023 e 2024, do SINISA. "
                       "Clique de novo no ano escolhido para voltar a Todos.")


reg_sel, uf_sel = st.session_state["rec_reg"], st.session_state["rec_uf"]
ANO_TXT = st.session_state["rec_ano"] if st.session_state["rec_ano"] in OPCOES_ANO else "Todos"
ANO = 2024 if ANO_TXT == "Todos" else int(ANO_TXT)
DESTAQUE = None if ANO_TXT == "Todos" else ANO

UF_R = None if uf_sel == "Todas" else uf_sel
REG_R = REGIAO_DA_UF[UF_R] if UF_R else (None if reg_sel == "Todas" else reg_sel)
if UF_R:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP = UF_R, UF_NOME[UF_R][0], f"{UF_NOME[UF_R][1]} {UF_NOME[UF_R][0]}"
    LOCAL_DE = {"no": "do", "na": "da", "em": "de"}[UF_NOME[UF_R][1]] + " " + UF_NOME[UF_R][0]
elif REG_R:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP, LOCAL_DE = REG_R, REG_R, PREP_REGIAO[REG_R], "do " + REG_R
else:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP, LOCAL_DE = "BR", "Brasil", "no Brasil", "do Brasil"
UFS_R = [UF_R] if UF_R else ([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else UFS)
LOC = uf[uf["UF"] == LOCAL_ID].set_index("ano")
COD_R = set(universo.loc[universo["UF"].isin(UFS_R), "cod6"])


def pergunta(texto, fixo=None, com_ano=False):
    """Título de seção com pílula: laranja = muda com o filtro; cinza = fixo (texto informado)."""
    if fixo:
        etiqueta = f"<span class='fixo'>{fixo}</span>"
    else:
        etiqueta = f"<span class='muda'>{LOCAL_NOME}{(' · ' + str(ANO)) if com_ano else ''}</span>"
    st.markdown(f"<div class='pergunta'>{texto}{etiqueta}</div>", unsafe_allow_html=True)


def rotulo_ind(c, minuscula=False):
    r = {"agua": "o atendimento de água", "esgoto": "o atendimento de esgoto", "tratamento": "o esgoto tratado",
         "perdas": "as perdas de água", "coleta": "a coleta de lixo", "rede_pluvial": "a rede de água da chuva"}[c]
    return r if minuscula else r[0].upper() + r[1:]


def nome_uf_de(u):
    return {"no": "do", "na": "da", "em": "de"}[UF_NOME[u][1]] + " " + UF_NOME[u][0]


def cartoes_cobertura(inds, ano):
    """Faixa de cartões: municípios do recorte × municípios que informaram × população representada."""
    tot = len(COD_R)
    pop_tot = universo.loc[universo["cod6"].isin(COD_R), "pop"].sum()
    st.markdown(f"<div class='cob-titulo'>Quantos municípios informaram os dados {LOCAL_PREP} em {ano} "
                f"({sistema(ano)})</div>", unsafe_allow_html=True)
    cols = st.columns(len(inds) + 1)
    cols[0].markdown(f"<div class='cob'><div class='rot'>Municípios {LOCAL_DE}</div><div class='val'>{fmt(tot, 0)}</div>"
                     f"<div class='det'>que aparecem nas bases</div></div>", unsafe_allow_html=True)
    for col, c in zip(cols[1:], inds):
        base = rd_mun if c in IND_RD else serie
        inf = set(base.loc[(base["ano"] == ano) & base[c].notna() & base["cod6"].isin(COD_R), "cod6"])
        n = len(inf)
        comp = n / tot * 100 if tot else np.nan
        rep = universo.loc[universo["cod6"].isin(inf), "pop"].sum() / pop_tot * 100 if pop_tot else np.nan
        classe = "ok" if comp >= 50 else ("medio" if comp >= 25 else "baixo")
        rot = {"agua": "água", "esgoto": "esgoto", "tratamento": "esgoto tratado", "perdas": "perdas",
               "coleta": "coleta de lixo", "rede_pluvial": "rede de água da chuva"}[c]
        col.markdown(f"<div class='cob {classe}'><div class='rot'>Informaram {rot}</div>"
                     f"<div class='val'>{fmt(n, 0)} <span style='font-size:.85rem;font-weight:600'>({fmt(comp, 0)}%)</span></div>"
                     f"<div class='det'>onde moram {fmt(rep)}% da população</div></div>", unsafe_allow_html=True)
    st.caption("Verde: mais da metade dos municípios informou · amarelo: entre um quarto e a metade · vermelho: menos "
               "de um quarto. Quando poucos informam, o valor mostrado vale só para esses municípios.")


def alertas(inds, ano, com_saltos=True):
    """Aviso só quando há problema: poucos municípios informaram, capital concentra a população ou salto atípico."""
    avisos = []
    q = qual[qual["ano"] == ano].set_index(["indicador", "UF"])
    if UF_R:
        for c in inds:
            if (c, UF_R) in q.index and q.loc[(c, UF_R), "completude"] < 50:
                r = q.loc[(c, UF_R)]
                n = int(r["informaram"])
                avisos.append(f"Em {ano}, só {fmt(n, 0)} dos {fmt(r['municipios_uf'], 0)} municípios {nome_uf_de(UF_R)} "
                              f"({fmt(r['completude'], 0)}%) {'informou' if n == 1 else 'informaram'} "
                              f"{rotulo_ind(c, True)}. O valor do estado vale para os municípios onde moram "
                              f"{fmt(r['representatividade'])}% da população.")
        if CONCENTRACAO.loc[UF_R, "peso"] > 40:
            avisos.append(f"{CONCENTRACAO.loc[UF_R, 'cidade']} tem {fmt(CONCENTRACAO.loc[UF_R, 'peso'])}% da população "
                          f"{nome_uf_de(UF_R)}: o número do estado é, na prática, o da capital.")
    else:
        for c in inds[:1]:
            baixa = [(u, q.loc[(c, u)]) for u in UFS_R if (c, u) in q.index and q.loc[(c, u), "completude"] < 50]
            if len(baixa) == 1:
                u, r = baixa[0]
                avisos.append(f"{UF_NOME[u][1].capitalize()} {UF_NOME[u][0]}, em {ano}, só {fmt(r['informaram'], 0)} dos {fmt(r['municipios_uf'], 0)} "
                              f"municípios ({fmt(r['completude'], 0)}%) informaram {rotulo_ind(c, True)}. O valor do "
                              f"estado vale para os municípios onde moram {fmt(r['representatividade'])}% da população.")
            elif baixa:
                piores = sorted(baixa, key=lambda x: x[1]["completude"])[:3]
                avisos.append(f"Em {ano}, em {len(baixa)} dos {len(UFS_R)} estados {LOCAL_PREP if LOCAL_ID != 'BR' else 'do país'}, "
                              f"menos da metade dos municípios informou {rotulo_ind(c, True)}. Os casos mais graves: "
                              + ", ".join(f"{UF_NOME[u][0]} ({fmt(r['informaram'], 0)} de {fmt(r['municipios_uf'], 0)})"
                                          for u, r in piores)
                              + ". Nesses estados, o valor vale só para os municípios que informaram.")
    lista_s = [] if not com_saltos else [(c, u, a0, a1, v) for c in inds if c in IND
                                          for u, a0, a1, v in saltos(c, UFS_R, ano=None if ANO_TXT == "Todos" else ano)]
    if UF_R:
        for c, u, a0, a1, v in lista_s:
            if a1 == 2022 and c in ("agua", "esgoto"):
                causa = "ano em que os percentuais passaram a usar a população do Censo 2022; não é evolução do serviço"
            elif a1 == 2022:
                causa = ("ano da troca para a população do Censo, mas este indicador é calculado com volumes; a causa "
                         "provável é revisão da informação pela empresa que presta o serviço")
            else:
                causa = CAUSAS.get((c, u, a1), "causa provável: revisão da informação pela empresa que presta o serviço")
            avisos.append(f"{rotulo_ind(c)} mudou {pp(v)} de {a0} para {a1} ({causa}).")
    elif lista_s:
        ufs_s = sorted({u for _, u, *_ in lista_s})
        avisos.append(f"Houve {plural(len(lista_s), 'mudança', 'mudanças')} de mais de 10 pontos percentuais em um ano "
                      f"em {plural(len(ufs_s), 'estado', 'estados')} ({', '.join(ufs_s)}). Mudanças tão grandes "
                      "raramente são obras: em geral vêm de troca de método, de poucos municípios informando ou de "
                      "revisão dos dados. Escolha o estado no filtro para ver a explicação.")
    if avisos:
        st.warning("**Atenção ao ler os números**\n\n" + "\n".join(f"- {a}" for a in avisos[:6]), icon="⚠️")


def como_ler_painel():
    with st.expander("ⓘ Como ler este painel (termos usados)"):
        st.markdown(
            "- **SNIS e SINISA:** os dois sistemas do Ministério das Cidades que reúnem os dados de saneamento. "
            "O SNIS vai até 2022; o SINISA o substituiu em 2023, com outra forma de cálculo.\n"
            "- **Dado oficial (% da população):** quantas pessoas têm o serviço. Cidades grandes pesam mais, porque "
            "têm mais gente.\n"
            "- **Município típico (mediana):** o município do meio da fila, quando todos são ordenados do pior para o "
            "melhor. Cada município conta igual, seja grande ou pequeno.\n"
            "- **Sem rede de esgoto:** município que informou o serviço de água, mas não informou rede de esgoto. "
            "Fossas sépticas não entram na conta.\n"
            "- **p.p. (pontos percentuais):** diferença entre dois percentuais. De 50% para 53% são 3 p.p.\n"
            "- **Meta de 2033:** a lei do saneamento (Lei 14.026/2020) quer 99% da população com água e 90% com "
            "coleta e tratamento de esgoto até 2033.")


cab1, cab2 = st.columns([2.45, 1.55])
with cab1:
    st.title("Evolução do Saneamento Básico no Brasil, 2017–2024")
    st.caption("Água, Esgoto, Resíduos Sólidos e Drenagem Urbana · Estados e Municípios")
cab2.markdown("<div class='siglas'><b>SNIS</b> · Sistema Nacional de Informações sobre Saneamento (2017–2022)<br>"
              "<b>SINISA</b> · Sistema Nacional de Informações em Saneamento Básico (2023–2024)</div>",
              unsafe_allow_html=True)
como_ler_painel()
abas = st.tabs(["Visão Geral", "Água", "Esgoto", "Resíduos e Drenagem", "Metas"])


def ranking(dd, col, titulo_txt, sub_txt, fonte_txt, meta=None, asteriscos=(), maior_melhor=True, altura_min=360):
    """Barras horizontais por UF: valor dentro da barra (fora só se não couber), meta no pé da linha tracejada."""
    dd = dd.sort_values(col, ascending=maior_melhor)
    cores = [LARANJA if u == UF_R else AZUL_MEDIO for u in dd["UF"]]
    rot = [fmt(v) + (" *" if u in asteriscos else "") for u, v in zip(dd["UF"], dd[col])]
    hov = [f"<b>{UF_NOME[u][0]}</b>: {fmt(v)}%" for u, v in zip(dd["UF"], dd[col])]
    fig = go.Figure(go.Bar(x=dd[col], y=dd["UF"], orientation="h", marker_color=cores, text=rot,
                           textposition=["inside" if v >= 15 else "outside" for v in dd[col]], insidetextanchor="end",
                           textfont=dict(size=11),
                           insidetextfont=dict(color="white"), outsidetextfont=dict(color=TEXTO),
                           cliponaxis=False, hovertext=hov, hovertemplate="%{hovertext}<extra></extra>"))
    if meta:
        fig.add_vline(x=meta, line_dash="dash", line_color=CINZA_ESC)
        fig.add_annotation(x=meta, y=0, yref="paper", yanchor="top", yshift=-22, text=f"meta {meta:.0f}%",
                           showarrow=False, font=dict(size=11, color=TEXTO2))
    fig.update_layout(height=max(altura_min, 27 * len(dd) + 150), xaxis_title="", yaxis_title="", showlegend=False,
                      xaxis_range=[0, 105], title=titulo(titulo_txt, sub_txt))
    grafico(fig, fonte_txt)
    if asteriscos:
        st.caption("\\* Valor que pede cautela: os municípios que informaram reúnem menos da metade da população do "
                   "estado, ou o valor mudou mais de 10 pontos percentuais em um ano.")

# ==============================================================================================
# Aba 1 · Visão Geral — onde estamos, estamos avançando, que municípios existem
# ==============================================================================================
with abas[0]:
    barra_filtro("vg", nota_txt="a Visão Geral reúne água e esgoto; as outras abas detalham cada serviço")
    cartoes_cobertura(list(IND), ANO)
    alertas(list(IND), ANO)

    e24, e17, e21 = (LOC.loc[a, "esgoto"] for a in (2024, 2017, 2021))
    a24, a17, a21 = (LOC.loc[a, "agua"] for a in (2024, 2017, 2021))
    ritmo_e = np.polyfit(range(2017, 2022), LOC.loc[2017:2021, "esgoto"].values, 1)[0]
    ritmo_nec = max(90 - e24, 0) / 9
    frase_ritmo = ("praticamente não avançou" if ritmo_e <= 0.2 else "avançou, mas devagar" if ritmo_e < 1.5 else "avançou")
    pe = proj[(proj["indicador"] == "esgoto") & proj["UF"].isin(UFS_R)]
    if UF_R:
        rot_meta = pe["ano_rotulo"].iloc[0]
        frase_meta = (f"{uf_artigo(UF_R, True)} já atingiu a meta de esgoto" if rot_meta == "já atingiu" else
                      f"se continuar nesse ritmo, {uf_artigo(UF_R)} chega à meta de esgoto "
                      + (f"em <b style='color:{LARANJA}'>{rot_meta}</b>" if rot_meta[0].isdigit()
                         else f"<b style='color:{LARANJA}'>{'só depois de 2100' if 'após' in rot_meta else 'nunca (não avançou)'}</b>"))
        if UF_R == "RR":
            frase_meta += (", mas esse ritmo veio só da capital, Boa Vista, e o estado está parado entre 64% e 66% desde "
                           "2021: na prática, Roraima não está no caminho da meta")
    else:
        n_ok = int(pe["cumpre_ate_2033"].sum())
        tem_rr = "RR" in pe.loc[pe["cumpre_ate_2033"], "UF"].tolist()
        n_real = n_ok - 1 if tem_rr else n_ok
        frase_meta = (f"se continuar nesse ritmo, <b style='color:{LARANJA}'>só {plural(n_real, 'estado chega', 'estados chegam')} "
                      f"à meta de esgoto em 2033</b>" + (f" (de {len(pe)} estados{' da região' if REG_R else ''})")
                      if n_real else f"se continuar nesse ritmo, <b style='color:{LARANJA}'>nenhum estado"
                      f"{' da região' if REG_R else ''} chega à meta de esgoto em 2033</b>")
        if tem_rr:
            frase_meta += ". Roraima também apareceria no cálculo, mas o avanço veio só da capital e já parou"
    manchete = {"praticamente não avançou": "praticamente parado", "avançou, mas devagar": "avanço lento",
                "avançou": "em avanço"}[frase_ritmo]
    manchete = f"Saneamento {LOCAL_PREP}: {manchete}" + (" e desigual" if LOCAL_ID == "BR" and manchete != "praticamente parado" else "")
    topicos = [
        f"<b>Ritmo:</b> de 2017 a 2021, o atendimento de esgoto {LOCAL_PREP} {frase_ritmo}: cerca de {fmt(ritmo_e, 1)} "
        f"ponto percentual por ano. Para chegar a 90% em 2033, precisaria de {fmt(ritmo_nec, 1)} por ano.",
        f"<b>Situação em 2024:</b> {fmt(e24)}% da população tem rede de esgoto e {fmt(a24)}% tem água pela rede pública.",
        f"<b>Meta de 2033:</b> {frase_meta}.",
    ]
    st.markdown(f"<div class='mensagem'><span class='manchete'>{manchete}</span><ul>"
                + "".join(f"<li>{t}</li>" for t in topicos) + "</ul></div>", unsafe_allow_html=True)

    pergunta(f"Como está a situação em {ANO}?", com_ano=True)
    for col, c in zip(st.columns(4), IND):
        v, v_ant = LOC.loc[ANO, c], LOC.loc[ANO - 1, c] if ANO - 1 in LOC.index else np.nan
        dv = None if ANO in (2017, 2023) else v - v_ant
        rotulo_k = {"agua": "Água pela rede", "esgoto": "Rede de esgoto", "tratamento": "Esgoto tratado",
                    "perdas": "Água perdida na rede"}[c]
        col.metric(f"{rotulo_k}, {ANO}", pct(v), delta(dv, sufixo=f" desde {ANO - 1}") if dv is not None else None,
                   delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                   help=FICHAS[c][1] + " Fonte: " + sistema(ANO) + f" {ANO}.")
        meta = IND[c]["meta"]
        if meta:
            partes = [f"Meta: {meta:.0f}% · " + ("meta atingida" if v >= meta else f"faltam {fmt(meta - v)} p.p.")]
        elif c == "perdas":
            partes = [f"Referência: até 25% · {fmt(v - 25)} p.p. acima" if v > 25 else "Dentro da referência de 25%"]
        else:
            partes = ["% do esgoto produzido que é tratado"]
        if LOCAL_ID != "BR":
            partes.append(f"Brasil: {fmt(BR.loc[ANO, c])}%")
        if ANO == 2023:
            partes.append("sem comparação com 2022 (troca de sistema)")
        col.caption(" · ".join(partes))

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for c, cor, larg, traco, rot in [("agua", AZUL, 4, "solid", "Água pela rede"), ("esgoto", LARANJA, 4, "solid", "Rede de esgoto"),
                                     ("tratamento", AZUL_MEDIO, 2.5, "solid", "Esgoto tratado"),
                                     ("perdas", CEREJA, 2.5, "dot", "Água perdida")]:
        s = linha(fig, LOC.reset_index().rename(columns={c: "valor"}), rot, cor, larg, traco,
                  ref=BR[c].to_dict() if LOCAL_ID != "BR" else None)
        fim.append((rot, s.get(2024), cor, c in ("agua", "esgoto")))
    fig.add_hline(y=90, line_dash="dash", line_color=LARANJA, opacity=.45, annotation_text="meta de esgoto: 90%",
                  annotation_position="bottom left", annotation_font=dict(color=LARANJA, size=11))
    serie_temporal(fig, destaque=DESTAQUE)
    rotulos_fim(fig, fim)
    acao = (f"{LOCAL_NOME}: de 2017 a 2021, o esgoto variou {pp(e21 - e17)} e a água {pp(a21 - a17)}; as perdas "
            f"{'aumentaram' if LOC.loc[2021, 'perdas'] > LOC.loc[2017, 'perdas'] else 'diminuíram'}")
    fig.update_layout(title=titulo(acao, "% da população (perdas e tratamento: % da água e do esgoto)"), height=470)
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · Figura 5 do artigo (Brasil)")
    nota("Como ler este gráfico", SERIE_ITENS)

    pergunta("O que o estudo concluiu", fixo="Brasil · não muda com o filtro")
    reg24 = uf[(uf["nivel"] == "Região") & (uf["ano"] == 2024)].set_index("UF")["esgoto"]
    inv17, inv21 = BR.loc[2017, "investimento_hab"], BR.loc[2021, "investimento_hab"]
    ritmo_br = np.polyfit(range(2017, 2022), BR.loc[2017:2021, "esgoto"].values, 1)[0]
    nec_br = (90 - BR.loc[2024, "esgoto"]) / 9
    cod5 = universo.loc[universo["porte"] == "até 5 mil", "cod6"]
    s5 = serie[serie["cod6"].isin(cod5) & serie["agua"].notna()].groupby("ano")["esgoto"].apply(lambda x: x.isna().mean() * 100)
    achados = [
        ("Avanço lento", f"O esgoto avança cerca de {fmt(ritmo_br, 1)} ponto percentual por ano. Para chegar a 90% em "
                         f"2033, precisaria de {fmt(nec_br, 1)} por ano, mais de três vezes mais rápido"),
        ("Desigualdade", f"Em 2024, {fmt(reg24.max())}% da população tem rede de esgoto {PREP_REGIAO[reg24.idxmax()]}, "
                         f"contra {fmt(reg24.min())}% {PREP_REGIAO[reg24.idxmin()]}. Fora do Sudeste, a maioria dos "
                         "municípios não tem rede de esgoto"),
        ("Investimento", f"De 2017 a 2021, o investimento passou de R&#36; {fmt(inv17, 0)} para R&#36; {fmt(inv21, 0)} por "
                         "habitante por ano, mas o esgoto não acelerou. A partir de 2023 a fonte muda e a comparação "
                         "deixa de valer"),
        ("Municípios pequenos", f"Nos municípios com até 5 mil habitantes, {fmt(s5.get(2024))}% não têm rede de esgoto, "
                                f"quase o mesmo de 2021 ({fmt(s5.get(2021))}%). São também os que menos informam dados"),
    ]
    for col, (t, d) in zip(st.columns(4), achados):
        col.markdown(f"<div class='cartao'><b>{t}</b><br><span class='sub'>{d}.</span></div>", unsafe_allow_html=True)

    # ---------- Perfis de municípios (K-Means)
    st.divider()
    pergunta("Que tipos de município existem?", fixo="dados de 2024")
    st.markdown("Os municípios foram separados em **três grupos parecidos entre si**, de acordo com três números: "
                "quanto da população tem água, quanto tem rede de esgoto e quanta água se perde na rede. A separação "
                "foi feita por um método estatístico de agrupamento (K-Means), que junta municípios com valores próximos.")
    G = grupos[grupos["UF"].isin(UFS_R)]
    centro = grupos.groupby("grupo")[["agua", "esgoto", "perdas"]].mean()
    descr = G.groupby("grupo").agg(n=("cod6", "size"), pop=("populacao", "sum")).reindex([1, 2, 3])
    textos = {1: "Têm rede de esgoto para a maior parte da população. Exemplos: São Paulo, Rio de Janeiro e Brasília.",
              2: "Quase não têm rede de esgoto, mas perdem pouca água. Exemplos: São Gonçalo e Duque de Caxias (RJ).",
              3: "Quase não têm rede de esgoto e perdem mais da metade da água. Exemplos: Belém (PA) e Maceió (AL)."}
    for col, k in zip(st.columns(3), [1, 2, 3]):
        r = descr.loc[k]
        corpo = (f"<span class='sub'>Nenhum município deste grupo {LOCAL_PREP}.</span>" if pd.isna(r["n"]) else
                 f"<span class='num'><b>{fmt(r['n'], 0)}</b> municípios ({fmt(r['n'] / len(G) * 100, 0)}% dos municípios "
                 f"{LOCAL_DE}), onde moram <b>{fmt(r['pop'] / 1e6)} milhões</b> de pessoas</span>")
        col.markdown(f"<div class='cartao' style='border-top:5px solid {COR_GRUPO[k]}'><b>{NOME_GRUPO[k]}</b><br>"
                     f"<span class='sub'>{textos[k]}<br>Em média: água {fmt(centro.loc[k, 'agua'], 0)}%, esgoto "
                     f"{fmt(centro.loc[k, 'esgoto'], 0)}%, perdas {fmt(centro.loc[k, 'perdas'], 0)}%.</span><br><br>{corpo}</div>",
                     unsafe_allow_html=True)
    cmap = {NOME_GRUPO[k]: COR_GRUPO[k] for k in NOME_GRUPO}
    fig = px.scatter(G.sort_values("grupo"), x="esgoto", y="perdas", color="grupo_nome", hover_name="municipio",
                     hover_data={"UF": True, "agua": ":.1f", "esgoto": ":.1f", "perdas": ":.1f", "grupo_nome": False},
                     color_discrete_map=cmap, opacity=.6, category_orders={"grupo_nome": list(NOME_GRUPO.values())},
                     labels={"agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)", "UF": "UF"})
    fig.update_traces(marker=dict(size=6))
    n1 = descr.loc[1, "n"] if pd.notna(descr.loc[1, "n"]) else 0
    p1 = descr.loc[1, "pop"] / descr["pop"].sum() * 100 if descr["pop"].sum() else np.nan
    fig.update_layout(height=540, xaxis_title="% da população com rede de esgoto", yaxis_title="% da água perdida na rede",
                      showlegend=True, xaxis_range=[-3, 103], yaxis_range=[-3, 103],
                      title=titulo("Cada ponto é um município: o que separa os grupos 2 e 3 é a água perdida",
                                   f"{fmt(len(G), 0)} municípios {LOCAL_DE} em 2024"))
    grafico(fig, "SINISA 2024 · Figura 10 e Tabela 5 do artigo (Brasil)")
    aprender([f"O grupo 1 reúne {fmt(p1, 0)}% da população {LOCAL_PREP}, mas só {fmt(n1 / max(len(G), 1) * 100, 0)}% "
              "dos municípios: quem tem rede de esgoto são, sobretudo, as cidades grandes.",
              "Os grupos 2 e 3 ficam encostados no zero do eixo de baixo: são municípios sem rede de esgoto. O que os "
              "separa é a água perdida, com a divisa perto de 40%.",
              "Ter rede não quer dizer ser eficiente: 89 municípios do grupo 1 perdem mais da metade da água, como "
              "Boa Vista e Belo Horizonte."])
    dim = "UF" if REG_R else "regiao"
    dist_p = (pd.crosstab(G[dim], G["grupo"], normalize="index") * 100).reindex(UFS_R if REG_R else REGIOES).dropna(how="all")
    fig = go.Figure()
    for k in [1, 2, 3]:
        if k in dist_p.columns:
            fig.add_trace(go.Bar(y=dist_p.index, x=dist_p[k], name=NOME_GRUPO[k], orientation="h", marker_color=COR_GRUPO[k],
                                 text=[f"{fmt(v, 0)}%" if v >= 8 else "" for v in dist_p[k]], textposition="inside",
                                 insidetextfont=dict(color="white"),
                                 hovertemplate=f"%{{y}} · {NOME_GRUPO[k]}: %{{x:.0f}}% dos municípios<extra></extra>"))
    fig.update_layout(barmode="stack", height=max(320, 36 * len(dist_p) + 170), xaxis_title="% dos municípios",
                      showlegend=True, xaxis_range=[0, 100],
                      title=titulo("Em que regiões estão os três tipos de município" if not REG_R else
                                   f"Em que estados {LOCAL_DE} estão os três tipos de município", "% dos municípios de cada lugar"))
    grafico(fig, "SINISA 2024")
    with st.expander("ⓘ Como os grupos foram formados"):
        st.markdown("Foram usados os 5.054 municípios que informaram água e perdas em 2024; quem não informou rede de "
                    "esgoto entrou com esgoto igual a zero. Os três números foram colocados na mesma escala e o método "
                    "K-Means juntou os municípios mais parecidos. Testamos de 2 a 8 grupos: 2 e 3 grupos ficaram "
                    "praticamente empatados na medida de qualidade (silhueta de 0,358 e 0,357), e escolhemos 3 porque o "
                    "terceiro grupo separa os municípios sem rede que perdem muita água. Rodando o método 10 vezes, os "
                    "grupos saem quase idênticos (índice ARI ≥ 0,99). Os grupos são um resumo útil, não categorias exatas.")
        tt = G[["municipio", "UF", "agua", "esgoto", "perdas", "grupo_nome"]].rename(columns={
            "municipio": "Município", "agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)", "grupo_nome": "Grupo"})
        tabela_br(tt.sort_values(["UF", "Município"]), hide_index=True)
        baixar(tt, f"grupos_{LOCAL_ID}.csv")

    # ---------- Consulta de um município
    st.divider()
    pergunta("Consultar um município", fixo="escolha o município")
    lista = nomes[nomes["UF"].isin(UFS_R)].sort_values(["municipio", "UF"])
    with caixa():
        c0 = st.selectbox("Município", [None] + lista.index.tolist(), key=f"ficha_{LOCAL_ID}",
                          format_func=lambda c: "Digite ou escolha um município" if c is None
                          else f"{lista.loc[c, 'municipio']} ({lista.loc[c, 'UF']})",
                          help="Use o filtro de região e estado acima para encurtar a lista.")
    if c0 is None:
        st.caption("Escolha um município para ver a ficha: tamanho, grupo, situação em 2024 e evolução desde 2017.")
    else:
        u0 = universo.set_index("cod6").loc[c0]
        m0 = serie[serie["cod6"] == c0].set_index("ano")
        g0 = grupos[grupos["cod6"] == c0]
        gnum = int(g0["grupo"].iloc[0]) if len(g0) else None
        porte0 = u0["porte"] if pd.notna(u0["porte"]) else None
        classe = universo.loc[universo["porte"] == porte0, "cod6"] if porte0 else pd.Series(dtype=str)
        med_cl = serie[(serie["ano"] == 2024) & serie["cod6"].isin(classe)][list(IND)].median()
        nome0 = lista.loc[c0, "municipio"]
        st.markdown(f"<div class='ficha' style='border-top-color:{COR_GRUPO.get(gnum, CINZA_ESC)}'>"
                    f"<span class='nome'>{nome0} ({lista.loc[c0, 'UF']})</span><br>"
                    f"<span class='linha'>{fmt(u0['pop'], 0)} habitantes em 2024 · município de <b>{porte0 or 'tamanho sem dado'}</b> "
                    f"habitantes · {NOME_GRUPO[gnum] if gnum else 'sem grupo (não informou água ou perdas em 2024)'} · "
                    f"região {u0['regiao']}</span></div>", unsafe_allow_html=True)
        rot_m = {"agua": "Água pela rede", "esgoto": "Rede de esgoto", "tratamento": "Esgoto tratado", "perdas": "Água perdida"}
        for col, c in zip(st.columns(4), IND):
            v = m0.loc[2024, c] if 2024 in m0.index else np.nan
            col.metric(f"{rot_m[c]}, 2024", pct(v),
                       delta(v - med_cl[c], sufixo=" em relação a municípios do mesmo tamanho") if pd.notna(v) and porte0 else None,
                       delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                       help="A comparação é com o município típico (mediana) da mesma faixa de tamanho do IBGE.")
            if pd.isna(v):
                col.caption("não informado em 2024")
            elif IND[c]["meta"]:
                col.caption(f"Meta: {IND[c]['meta']:.0f}% · " + ("atingida" if v >= IND[c]["meta"] else f"faltam {fmt(IND[c]['meta'] - v)} p.p."))
        avisos_m = []
        for c in IND:
            if all(a in m0.index for a in (2022, 2024)) and pd.notna(m0.loc[2022, c]) and pd.notna(m0.loc[2024, c]) \
                    and (2023 not in m0.index or pd.isna(m0.loc[2023, c])):
                avisos_m.append(f"não informou {rotulo_ind(c, True)} em 2023, embora tenha informado em 2022 e 2024")
        if 2024 in m0.index and pd.notna(m0.loc[2024, "agua"]) and pd.isna(m0.loc[2024, "esgoto"]):
            avisos_m.append("não informou rede de esgoto em 2024: pode não ter rede ou não ter enviado o dado "
                            "(fossas sépticas não são contadas)")
        if gnum == 1 and len(g0) and g0["perdas"].iloc[0] > 50:
            avisos_m.append("está no grupo 1 (atendido), mas perde mais da metade da água: ter rede não é o mesmo que ser eficiente")
        if avisos_m:
            st.warning("**Sobre os dados deste município**\n\n" + "\n".join(f"- {nome0} {a}." for a in avisos_m), icon="⚠️")
        fig = go.Figure()
        fim = []
        for c, cor, larg, traco in [("agua", AZUL, 3.5, "solid"), ("esgoto", LARANJA, 3.5, "solid"),
                                    ("tratamento", AZUL_MEDIO, 2.5, "solid"), ("perdas", CEREJA, 2.5, "dot")]:
            s = linha(fig, m0.reset_index().rename(columns={c: "valor"}), rot_m[c], cor, larg, traco)
            fim.append((rot_m[c], s.get(2024), cor, c in ("agua", "esgoto")))
        serie_temporal(fig, censo=False)
        rotulos_fim(fig, fim)
        fig.update_layout(height=430, title=titulo(f"{nome0}: evolução dos quatro indicadores",
                                                   "% · anos sem ponto = o município não informou"))
        grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · dados do município")

    with st.expander("Qualidade dos dados: quantos municípios informaram e quais números mudaram de forma estranha"):
        st.markdown(f"**Quanto dos municípios de cada estado informou cada dado em {ANO}**")
        ROT_Q = {"agua": "Água", "perdas": "Perdas", "esgoto": "Esgoto", "tratamento": "Esgoto tratado",
                 "coleta": "Coleta de lixo", "rede_pluvial": "Água da chuva"}
        ordem_uf = sorted(UFS, key=lambda u: (["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"].index(REGIAO_DA_UF[u]), u))
        mq = qual[qual["ano"] == ANO].pivot(index="UF", columns="indicador", values="completude").reindex(ordem_uf)[list(ROT_Q)]
        fig = go.Figure(go.Heatmap(z=mq.values, x=[ROT_Q[c] for c in mq.columns], y=mq.index, zmin=0, zmax=100,
                                   colorscale="RdYlBu", text=mq.round(0).astype(int).astype(str).values,
                                   texttemplate="%{text}", hovertemplate="%{y} · %{x}: %{z:.0f}% dos municípios informaram<extra></extra>",
                                   colorbar=dict(title="% dos<br>municípios", thickness=10)))
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(height=760, title=titulo(f"O esgoto e o tratamento são os dados menos informados ({ANO})",
                                                   "cada quadrado: % dos municípios do estado que informaram · vermelho = menos da metade"))
        grafico(fig, f"{sistema(ANO)} {ANO} · Figura 2 do artigo (2024)")
        st.markdown("**Mudanças de mais de 10 pontos percentuais de um ano para o outro, nos estados** (Quadro 4 do artigo)")
        lista_s = []
        for c in IND:
            larga_c = UF_LARGA[c]
            for a in range(2018, 2025):
                for u, v in (larga_c[a] - larga_c[a - 1]).dropna().items():
                    if abs(v) > 10:
                        if a == 2023:
                            causa = "troca do SNIS pelo SINISA (mudança de método)"
                        elif a == 2022:
                            causa = ("uso da população do Censo 2022" if c in ("agua", "esgoto")
                                     else "ano da troca para o Censo; indicador de volume, provável revisão da informação")
                        else:
                            causa = CAUSAS.get((c, u, a), "provável revisão da informação pela empresa que presta o serviço")
                        lista_s.append({"Indicador": rotulo_ind(c), "Estado": UF_NOME[u][0], "De → para": f"{a - 1} → {a}",
                                        "Mudança (p.p.)": round(v, 1), "Explicação": causa})
        tabela_br(pd.DataFrame(lista_s).sort_values(["De → para", "Estado"]), hide_index=True)
        st.caption(f"{len(lista_s)} casos. Mudanças tão grandes em um ano raramente são obras: quase sempre vêm de troca "
                   "de método, de poucos municípios informando ou de revisão dos dados. Fonte: dados oficiais por estado, "
                   "SNIS 2017–2022 e SINISA 2023–2024.")
    fichas(list(IND))

# ==============================================================================================
# Abas 2 e 3 · Água e Esgoto — a mesma estrutura, cada uma com seus dois indicadores
# ==============================================================================================
TEXTO_IND = {
    "agua": ("Atendimento de água", "Quanto da população recebe água pela rede pública.", "% da população com água pela rede"),
    "perdas": ("Perdas de água", "Quanto da água colocada na rede se perde antes de chegar às casas (vazamentos, "
               "ligações clandestinas e erros de medição). Aqui, quanto MENOR, melhor.", "% da água perdida na rede"),
    "esgoto": ("Atendimento de esgoto", "Quanto da população está ligada à rede pública que coleta o esgoto. "
               "Fossas sépticas não entram na conta.", "% da população com rede de esgoto"),
    "tratamento": ("Esgoto tratado", "Quanto do esgoto produzido passa por tratamento. É calculado com volumes "
                   "(esgoto tratado ÷ água consumida), não com pessoas.", "% do esgoto que é tratado"),
}


def aba_servico(aba, opcoes, servico):
    barra_filtro(aba, nota_txt=f"escolha abaixo o que ver sobre {servico}")
    c = st.segmented_control("O que ver", opcoes, default=opcoes[0], key=f"sub_{aba}",
                             format_func=lambda x: TEXTO_IND[x][0]) or opcoes[0]
    nome_c, explica_c, unidade_c = TEXTO_IND[c]
    st.markdown(f"<div class='nota'><b>{nome_c}:</b> {explica_c}</div>", unsafe_allow_html=True)
    cartoes_cobertura([c], ANO)
    alertas([c], ANO)
    asc = IND[c]["melhor"] == "maior"
    meta = IND[c]["meta"]
    v_loc = LOC.loc[ANO, c]

    # ---------- Números do recorte
    pergunta(f"{nome_c} em {ANO}", com_ano=True)
    k1, k2, k3 = st.columns(3)
    dv = None if ANO in (2017, 2023) else v_loc - LOC.loc[ANO - 1, c]
    k1.metric(f"{LOCAL_NOME}, {ANO}", pct(v_loc), delta(dv, sufixo=f" desde {ANO - 1}") if dv is not None else None,
              delta_color="inverse" if not asc else "normal", help=unidade_c)
    k1.caption(unidade_c + (f" · Brasil: {fmt(BR.loc[ANO, c])}%" if LOCAL_ID != "BR" else ""))
    if meta:
        k2.metric("Distância até a meta de 2033", "meta atingida" if v_loc >= meta else f"{fmt(meta - v_loc)} p.p.",
                  help=f"A lei quer {meta:.0f}% em 2033.")
        k2.caption(f"Meta da lei: {meta:.0f}% em 2033")
    elif c == "perdas":
        k2.metric("Acima da referência de 25%", f"{fmt(v_loc - 25)} p.p." if v_loc > 25 else "dentro da referência")
        k2.caption("Referência do governo federal: perder no máximo 25%")
    else:
        k2.metric("Diferença para o atendimento de esgoto", f"{fmt(LOC.loc[ANO, 'esgoto'] - v_loc)} p.p.")
        k2.caption("Mostra quanto do que é coletado ainda não é tratado (comparação aproximada)")
    var_17_21 = LOC.loc[2021, c] - LOC.loc[2017, c]
    k3.metric("Mudança de 2017 a 2021", pp(var_17_21), help="Período comparável do SNIS, sem troca de método.")
    k3.caption("período mais longo sem troca de método")

    # ---------- Regiões
    pergunta(f"Como estão as regiões em {ANO}?", com_ano=True)
    ordem_reg = ["Sudeste", "Centro-Oeste", "Sul", "Nordeste", "Norte"]
    rr = uf[(uf["ano"] == ANO) & uf["UF"].isin(ordem_reg + ["BR"])].set_index("UF")[c].rename(index={"BR": "Brasil"})
    rr = rr.reindex(ordem_reg + ["Brasil"]).dropna().sort_values(ascending=asc)
    cores_r = [AZUL if r == "Brasil" else (LARANJA if r == REG_R else AZUL_MEDIO) for r in rr.index]
    fig = go.Figure(go.Bar(x=rr.values, y=rr.index, orientation="h", marker_color=cores_r,
                           text=[fmt(v) for v in rr.values], textposition=["inside" if v >= 15 else "outside" for v in rr.values],
                           insidetextanchor="end",
                           insidetextfont=dict(color="white"), hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    if meta:
        fig.add_vline(x=meta, line_dash="dash", line_color=CINZA_ESC)
        fig.add_annotation(x=meta, y=0, yref="paper", yanchor="top", yshift=-22, text=f"meta {meta:.0f}%",
                           showarrow=False, font=dict(size=11, color=TEXTO2))
    melhor_r, pior_r = (rr.drop("Brasil", errors="ignore").idxmax(), rr.drop("Brasil", errors="ignore").idxmin())
    if not asc:
        melhor_r, pior_r = pior_r, melhor_r
    fig.update_layout(height=330, xaxis_range=[0, 105], showlegend=False,
                      title=titulo(f"{melhor_r}: {fmt(rr[melhor_r])}% · {pior_r}: {fmt(rr[pior_r])}%",
                                   unidade_c + ", " + str(ANO) + " · Brasil em azul escuro"))
    grafico(fig, f"{sistema(ANO)} {ANO} · dados oficiais por região · Tabela 3 do artigo (2024)")

    # ---------- Mapa dos municípios e ranking dos estados
    todas = uf[(uf["nivel"] == "UF") & (uf["ano"] == ANO)][["UF", "regiao", c]].dropna().copy()
    qa = qual[(qual["ano"] == ANO) & (qual["indicador"] == c)].set_index("UF")
    todas["representatividade"] = todas["UF"].map(qa["representatividade"])
    d = todas[todas["UF"].isin([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else UFS)].copy()
    c_mapa, c_rank = st.columns([1.25, 1])
    with c_mapa:
        pergunta("Nos municípios: quem informou e qual o valor", com_ano=True)
        geo = geo_recorte(tuple(sorted(COD_UF[u] for u in UFS_R)))
        if geo is not None:
            mm = serie[(serie["ano"] == ANO) & serie["cod6"].isin(COD_R)][["cod6", "municipio", "UF", c]]
            com = mm.dropna(subset=[c])
            ids_geo = [f["id"] for f in geo["features"]]
            fora = [k for k in ids_geo if k not in COD_R]
            sem = [k for k in ids_geo if k in COD_R and k not in set(com["cod6"])]
            nm = nomes["municipio"]
            fig = go.Figure()
            if fora:
                fig.add_trace(go.Choropleth(geojson=geo, locations=fora, featureidkey="id", z=[0] * len(fora),
                                            colorscale=[[0, "#f3f3f3"], [1, "#f3f3f3"]], showscale=False, marker_line_width=0,
                                            hovertemplate="Município fora das bases: nunca informou ao SNIS nem ao SINISA<extra></extra>"))
            fig.add_trace(go.Choropleth(geojson=geo, locations=sem, featureidkey="id", z=[0] * len(sem),
                                        colorscale=[[0, CINZA_MAPA], [1, CINZA_MAPA]], showscale=False, marker_line_width=0,
                                        text=[f"<b>{nm.get(k, 'Município ' + k)}</b><br>Não informou em {ANO}" for k in sem],
                                        hovertemplate="%{text}<extra></extra>"))
            escala = ESCALA_AZUL[1:] if asc else ESCALA_AZUL[1:][::-1]
            fig.add_trace(go.Choropleth(geojson=geo, locations=com["cod6"], featureidkey="id", z=com[c],
                                        zmin=0, zmax=100, colorscale=escala, marker_line_width=0,
                                        text=[f"<b>{m} ({u})</b><br>{nome_c} em {ANO}: {fmt(v)}%"
                                              for m, u, v in zip(com["municipio"], com["UF"], com[c])],
                                        hovertemplate="%{text}<extra></extra>",
                                        colorbar=dict(title="%", thickness=10, len=.55, x=0.95)))
            fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
            n_tot = len(COD_R)
            fig.update_layout(height=640, margin=dict(l=0, r=0, t=80, b=0),
                              title=titulo(f"Em {ANO}, {fmt(len(sem), 0)} dos {fmt(n_tot, 0)} municípios não informaram "
                                           f"{rotulo_ind(c, True)}",
                                           "Como ler: cinza = não informou; nos demais, quanto mais escuro o azul, "
                                           + ("maior o valor" if asc else "menor a perda")))
            grafico(fig)
            st.markdown(f"<div class='legenda-mapa'><span class='q' style='background:{CINZA_MAPA}'></span>não informou"
                        f"<span class='q' style='background:{ESCALA_AZUL[1]}'></span>{'pouco' if asc else 'muita perda'}"
                        f"<span class='q' style='background:{ESCALA_AZUL[-1]}'></span>{'muito' if asc else 'pouca perda'}</div>",
                        unsafe_allow_html=True)
            st.caption(f"Fonte: {sistema(ANO)} {ANO} e mapa dos municípios do IBGE. O Brasil tem 5.570 municípios; 5 "
                       "deles nunca aparecem nas bases (em cinza bem claro)."
                       + (" No esgoto, o cinza reúne quem não tem rede e quem tem rede, mas não informou: a base não "
                          "permite separar." if c in ("esgoto", "tratamento") else ""))
        else:
            st.info("O mapa dos municípios não foi encontrado na pasta dados/.")
    with c_rank:
        pergunta("Quais estados estão melhor e pior?", com_ano=True)
        atip = {u for u, *_ in saltos(c, d["UF"].tolist(), ano=ANO)} | set(d.loc[d["representatividade"] < 50, "UF"])
        n_meta = int((d[c] >= meta).sum()) if meta else None
        tit = (f"{plural(n_meta, 'estado já atingiu', 'estados já atingiram')} a meta de {meta:.0f}%" if meta and n_meta
               else (f"Nenhum estado atingiu a meta de {meta:.0f}%" if meta else
                     ("Quem perde menos água está no topo" if not asc else "Quem trata mais está no topo")))
        ranking(d, c, tit, f"{unidade_c}, {ANO} · do melhor (no alto) para o pior",
                f"{sistema(ANO)} {ANO} · dados oficiais por estado" + (" · Figura 6 do artigo (esgoto, 2024)" if c == "esgoto" else ""),
                meta=meta, asteriscos=atip, maior_melhor=asc)

    # ---------- Esgoto: pessoas × municípios
    if c == "esgoto":
        st.divider()
        pergunta("Muita gente com rede não quer dizer muitos municípios com rede", com_ano=True)
        st.markdown("Há duas formas de olhar o esgoto: **quantas pessoas** têm rede (o dado oficial, em que as cidades "
                    "grandes pesam mais) e **quantos municípios** têm rede (cada município conta igual).")
        dim = "UF" if REG_R else "regiao"
        ordem_dim = UFS_R if UF_R else ([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else ordem_reg)
        tip = serie[serie["ano"] == ANO].dropna(subset=["agua", "perdas"]).copy()
        tip["sem_rede"] = tip["esgoto"].isna()
        sem_rede = tip.groupby(dim)["sem_rede"].mean().reindex(ordem_dim) * 100
        agreg = uf[uf["ano"] == ANO].set_index("UF")["esgoto"].reindex(ordem_dim)
        contraste = (sem_rede - (100 - agreg)).abs()
        g_ex = (sem_rede + agreg).idxmax() if len(ordem_dim) > 1 else ordem_dim[0]
        cg1, cg2 = st.columns(2)
        with cg1:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=ordem_dim, y=agreg, name="% da população com rede de esgoto (dado oficial)",
                                 marker_color=AZUL, text=agreg.map(fmt), textposition="outside"))
            fig.add_trace(go.Bar(x=ordem_dim, y=sem_rede, name="% dos municípios sem rede de esgoto", marker_color=CEREJA,
                                 text=sem_rede.map(fmt), textposition="outside"))
            fig.update_layout(barmode="group", height=460, yaxis_range=[0, 112], showlegend=True, yaxis_title="%",
                              title=titulo(f"{g_ex}: {fmt(agreg[g_ex])}% das pessoas têm rede, mas {fmt(sem_rede[g_ex])}% "
                                           "dos municípios não têm", f"esgoto, {ANO}"))
            grafico(fig, f"{sistema(ANO)} {ANO} · municípios que informaram água e perdas (os mesmos dos grupos) · "
                         "Figura 7 do artigo (2024)")
        with cg2:
            dist = serie[(serie["ano"] == ANO) & serie["agua"].notna() & serie[dim].isin(ordem_dim)].assign(
                esgoto0=lambda x: x["esgoto"].fillna(0))
            fig = go.Figure(go.Box(x=dist[dim], y=dist["esgoto0"], marker_color=AZUL, boxpoints=False,
                                   name="Municípios", hoverinfo="skip"))
            fig.update_xaxes(categoryorder="array", categoryarray=ordem_dim)
            med_d = dist.groupby(dim)["esgoto0"].median().reindex(ordem_dim)
            sem_med = [g_ for g_ in ordem_dim if med_d.get(g_, np.nan) == 0]
            fig.update_layout(height=460, yaxis_range=[0, 100], yaxis_title="% da população com rede de esgoto",
                              showlegend=False,
                              title=titulo(("O município típico não tem rede em: " + ", ".join(sem_med)) if sem_med
                                           else "Em todos os lugares mostrados, o município típico tem rede",
                                           "cada caixa resume os municípios; a linha no meio é o município típico"))
            grafico(fig, f"{sistema(ANO)} {ANO} · municípios sem rede contam como 0% · Figura 8 do artigo (2024)")
        aprender([f"No Brasil, em {ANO}, {fmt(tip['sem_rede'].mean() * 100, 0)}% dos municípios não têm rede de esgoto informada.",
                  f"No município típico do país, a rede de esgoto atende {fmt(tip['esgoto'].fillna(0).median())}% da população, "
                  f"contra {fmt(BR.loc[ANO, 'esgoto'])}% no dado oficial: o dado oficial é puxado pelas cidades grandes.",
                  "Por isso, olhar só o dado oficial esconde a situação da maioria dos municípios."])
    elif c in ("perdas", "agua", "tratamento"):
        st.divider()
        pergunta("Como os municípios se distribuem", com_ano=True)
        dim = "UF" if REG_R else "regiao"
        ordem_dim = UFS_R if UF_R else ([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else ordem_reg)
        dist = serie[(serie["ano"] == ANO) & serie[c].notna() & serie[dim].isin(ordem_dim)]
        fig = go.Figure(go.Box(x=dist[dim], y=dist[c], marker_color=CEREJA if c == "perdas" else AZUL, boxpoints=False,
                               hoverinfo="skip"))
        fig.update_xaxes(categoryorder="array", categoryarray=ordem_dim)
        med_d = dist.groupby(dim)[c].median().reindex(ordem_dim)
        g_pior = med_d.idxmax() if not asc else med_d.idxmin()
        fig.update_layout(height=430, yaxis_range=[0, 100], yaxis_title=unidade_c, showlegend=False,
                          title=titulo(f"Município típico: {fmt(med_d.min())}% a {fmt(med_d.max())}% entre os lugares mostrados",
                                       "cada caixa resume os municípios que informaram; a linha no meio é o município típico"))
        grafico(fig, f"{sistema(ANO)} {ANO} · municípios que informaram" + (" · Figura 8 do artigo (2024)" if c == "perdas" else ""))
        aprender([f"O município típico em pior situação está {('no ' + g_pior) if g_pior in REGIOES else ('em ' + str(g_pior))}: "
                  f"{fmt(med_d[g_pior])}%.",
                  "Caixas altas mostram muita diferença entre os municípios do mesmo lugar.",
                  "Só entram os municípios que informaram o dado neste ano."])

    # ---------- Evolução
    st.divider()
    pergunta(f"{nome_c}: está melhorando?")
    fig = go.Figure()
    fim = []
    ref = BR[c].to_dict()
    for r in REGIOES:
        dest = (r == REG_R) and not UF_R
        cor = LARANJA if dest else (AZUL_MEDIO if r == REG_R else CINZA)
        s = linha(fig, uf[(uf["nivel"] == "Região") & (uf["UF"] == r)].rename(columns={c: "valor"}), r, cor,
                  4 if dest else (2.5 if r == REG_R else 1.8), "dash" if (r == REG_R and UF_R) else "solid", ref=ref)
        fim.append((r, s.get(2024), LARANJA if dest else (AZUL_MEDIO if r == REG_R else CINZA_ESC), dest or r == REG_R))
    if UF_R:
        s = linha(fig, uf[uf["UF"] == UF_R].rename(columns={c: "valor"}), UF_R, LARANJA, 4, ref=ref)
        fim.append((UF_NOME[UF_R][0], s.get(2024), LARANJA, True))
    s = linha(fig, BR.reset_index().rename(columns={c: "valor"}), "Brasil", AZUL, 4.5)
    fim.append(("Brasil", s.get(2024), AZUL, True))
    if meta:
        fig.add_hline(y=meta, line_dash="dash", line_color=CINZA_ESC, annotation_text=f"meta de 2033: {meta:.0f}%",
                      annotation_position="bottom left")
    serie_temporal(fig, y_titulo=unidade_c, destaque=DESTAQUE)
    rotulos_fim(fig, fim)
    d_br = BR.loc[2021, c] - BR.loc[2017, c]
    if LOCAL_ID == "BR":
        acao = f"Brasil: {pp(d_br)} de 2017 a 2021 e {pp(BR.loc[2024, c] - BR.loc[2023, c])} de 2023 a 2024"
    else:
        d_l = LOC.loc[2021, c] - LOC.loc[2017, c]
        melhor_que = (d_l > d_br) if asc else (d_l < d_br)
        acao = f"{LOCAL_NOME}: {pp(d_l)} de 2017 a 2021, {'melhor' if melhor_que else 'pior'} que o Brasil ({pp(d_br)})"
    fig.update_layout(title=titulo(acao, "regiões em cinza, Brasil em azul, o lugar escolhido no filtro em laranja"), height=500)
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · dados oficiais")
    nota("Como ler este gráfico", SERIE_ITENS)

    # ---------- Comparar
    pergunta("Comparar lugares ao longo do tempo", fixo="escolha até 5")
    opcoes_cmp = ["Brasil"] + REGIOES + UFS
    padrao_cmp = ["Brasil"] + ([REG_R] if REG_R else []) + ([UF_R] if UF_R else [])
    with caixa():
        cmp_sel = st.multiselect("Lugares para comparar (Brasil, regiões ou estados)", opcoes_cmp, max_selections=5,
                                 default=padrao_cmp, key=f"cmp_{aba}_{c}_{LOCAL_ID}",
                                 format_func=lambda o: o if o in ["Brasil"] + REGIOES else UF_NOME[o][0])
    if cmp_sel:
        CMP_CORES = [AZUL, LARANJA, "#8f6b4a", "#2f7a7a", "#7a5aa0"]
        fig = go.Figure()
        fim = []
        for k_, o in enumerate(cmp_sel):
            base = uf[uf["UF"] == ("BR" if o == "Brasil" else o)]
            rot = o if o in ["Brasil"] + REGIOES else UF_NOME[o][0]
            s = linha(fig, base.rename(columns={c: "valor"}), rot, CMP_CORES[k_], 4 if k_ == 0 else 3,
                      ref=BR[c].to_dict() if o != "Brasil" else None)
            fim.append((rot, s.get(2024), CMP_CORES[k_], True))
        if meta:
            fig.add_hline(y=meta, line_dash="dash", line_color=CINZA_ESC, annotation_text=f"meta de 2033: {meta:.0f}%",
                          annotation_position="bottom left")
        serie_temporal(fig, y_titulo=unidade_c, destaque=DESTAQUE)
        rotulos_fim(fig, fim)
        fig.update_layout(height=460, title=titulo(f"{nome_c}: " + ", ".join(r for r, *_ in fim), unidade_c))
        grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · dados oficiais")

    # ---------- Esgoto: tamanho do município
    if c == "esgoto":
        st.divider()
        pergunta("O tamanho do município faz diferença?", fixo="2024 · faixas de tamanho do IBGE")
        st.markdown("Os municípios foram separados pelo **número de habitantes**, nas mesmas faixas que o IBGE usa.")
        pm = serie[serie["agua"].notna() & serie["cod6"].isin(COD_R)].merge(universo[["cod6", "porte"]], on="cod6")
        pm["sem_rede"] = pm["esgoto"].isna()
        pm["esgoto0"] = pm["esgoto"].fillna(0)
        p24 = pm[pm["ano"] == 2024].dropna(subset=["porte"])
        Gp = grupos[grupos["UF"].isin(UFS_R)].merge(universo[["cod6", "porte"]], on="cod6")
        tab_p = p24.groupby("porte", observed=True).agg(**{
            "Municípios": ("cod6", "size"), "Sem rede de esgoto (%)": ("sem_rede", lambda x: x.mean() * 100),
            "Esgoto no município típico (%)": ("esgoto0", "median"), "Água perdida no município típico (%)": ("perdas", "median"),
            "Informam o esgoto tratado (%)": ("tratamento", lambda x: x.notna().mean() * 100)})
        tab_p["No grupo 1, atendido (%)"] = Gp.groupby("porte", observed=True)["grupo"].apply(lambda x: (x == 1).mean() * 100)
        tab_p.index = tab_p.index.astype(str).rename("Tamanho do município (habitantes)")
        tabela_br(tab_p.reset_index(), inteiros=("Municípios",), hide_index=True)
        st.caption("Fonte: SINISA 2024 · municípios que informaram água; quem não informou rede de esgoto conta como "
                   "sem rede · faixas de tamanho do IBGE · Tabela 4 do artigo (Brasil)")
        pequenos = tab_p.iloc[0] if len(tab_p) else None
        grandes = tab_p.iloc[-1] if len(tab_p) else None
        if pequenos is not None:
            v_gr = grandes['Sem rede de esgoto (%)']
            aprender([f"Quanto menor o município, maior a falta de rede: {fmt(pequenos['Sem rede de esgoto (%)'])}% dos "
                      f"municípios {tab_p.index[0]} habitantes não têm rede de esgoto, contra "
                      + (f"nenhum dos municípios {tab_p.index[-1]} habitantes." if v_gr == 0 else
                         f"{fmt(v_gr)}% dos municípios {tab_p.index[-1]} habitantes."),
                      "A água perdida não depende do tamanho: no município típico, as perdas são parecidas em todas as faixas.",
                      f"Os pequenos também informam menos: {fmt(pequenos['Informam o esgoto tratado (%)'])}% informam o "
                      f"esgoto tratado, contra {fmt(grandes['Informam o esgoto tratado (%)'])}% dos maiores."])
        ev = pm.dropna(subset=["porte"]).groupby(["porte", "ano"], observed=True)["sem_rede"].mean().reset_index()
        ev["sem_rede"] *= 100
        fig = go.Figure()
        cores_p = ["#23384d", "#3a5a78", "#6a89a9", "#97afc8", CINZA_ESC, "#c9a227", LARANJA]
        fim = []
        for cl, cor in zip(CLASSES, cores_p):
            dcl = ev[ev["porte"] == cl]
            if len(dcl):
                s = linha(fig, dcl.rename(columns={"sem_rede": "valor"}), cl, cor, 3.5 if cl == "até 5 mil" else 2)
                fim.append((cl + " hab.", s.get(2024), cor, cl == "até 5 mil"))
        serie_temporal(fig, y_titulo="% dos municípios sem rede de esgoto", censo=False)
        rotulos_fim(fig, fim, espaco=4.5)
        fig.update_layout(height=470, title=titulo("Nos municípios pequenos, a falta de rede de esgoto parou de diminuir depois de 2021",
                                                   "% dos municípios sem rede de esgoto, por faixa de tamanho"))
        grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · tamanho pela população de 2024")

    larga = UF_LARGA[c].reindex(d["UF"]).copy()
    larga.index = [UF_NOME[u][0] for u in larga.index]
    larga.insert(0, "Região", [REGIAO_DA_UF[u] for u in d["UF"]])
    larga.columns = [str(x) for x in larga.columns]
    larga["Mudança 2017–2021"] = larga["2021"] - larga["2017"]
    larga["Mudança 2023–2024"] = larga["2024"] - larga["2023"]
    with st.expander("Tabela por estado, ano a ano"):
        tabela_br(larga.rename_axis("Estado").reset_index(), hide_index=True)
        baixar(larga.rename_axis("Estado").reset_index(), f"estados_{c}_{LOCAL_ID}.csv")
    fichas([c])


with abas[1]:
    aba_servico("agua", ["agua", "perdas"], "a água")
with abas[2]:
    aba_servico("esg", ["esgoto", "tratamento"], "o esgoto")

# ==============================================================================================
# Aba 4 · Resíduos e drenagem
# ==============================================================================================
with abas[3]:
    barra_filtro("res", nota_txt="lixo e água da chuva têm indicadores próprios")
    st.markdown("<div class='nota'><b>O que esta aba mostra:</b> se o lixo das casas é recolhido, para onde ele vai e "
                "se as ruas têm rede para escoar a água da chuva (drenagem).</div>", unsafe_allow_html=True)
    cartoes_cobertura(["coleta", "rede_pluvial"], ANO)
    alertas(["coleta", "rede_pluvial"], ANO)
    if LOCAL_ID == "BR":
        d = rd_uf[rd_uf["UF"] == "BR"]
    elif UF_R:
        d = rd_uf[rd_uf["UF"] == UF_R]
    else:
        d = rd_reg[rd_reg["UF"] == REG_R]
    d = d.sort_values("ano").set_index("ano")

    def val(col, a):
        return d[col].get(a, np.nan)

    def var_rd(col):
        return None if ANO in (2017, 2023) else delta(val(col, ANO) - val(col, ANO - 1), sufixo=f" desde {ANO - 1}")
    pergunta(f"Como está a situação em {ANO}?", com_ano=True)
    k1, k2, k3 = st.columns(3)
    k1.metric(f"Lixo recolhido, {ANO}", pct(val("coleta", ANO)), var_rd("coleta"),
              help="% da população que tem o lixo de casa recolhido pela coleta.")
    k1.caption("% da população com coleta de lixo")
    k2.metric(f"Municípios que mandam todo o lixo para lixão, {ANO}", pct(val("mun_inadequada_100_pct", ANO)),
              var_rd("mun_inadequada_100_pct"), delta_color="inverse",
              help="% dos municípios em que 100% do lixo recolhido vai para lixão ou aterro controlado.")
    k2.caption("só existe a partir de 2023 (SINISA)" if ANO <= 2022 else "lixão ou aterro controlado · quanto menor, melhor")
    k3.metric(f"Ruas com rede para água da chuva, {ANO}", pct(val("rede_pluvial_mediana", ANO)), var_rd("rede_pluvial_mediana"),
              help="% das ruas urbanas com tubulação ou canal subterrâneo para a chuva, no município típico.")
    k3.caption("no município típico (mediana)")

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for col, rot, cor, larg in [("coleta", "Lixo recolhido", AZUL, 4), ("pavimentacao_mediana", "Ruas pavimentadas", CINZA_ESC, 2.5),
                                ("rede_pluvial_mediana", "Ruas com rede de chuva", LARANJA, 4),
                                ("mun_inadequada_100_pct", "Municípios só com lixão", CEREJA, 2.5)]:
        s = linha(fig, d.reset_index().rename(columns={col: "valor"}), rot, cor, larg)
        fim.append((rot, s.get(2024), cor, larg > 3))
    serie_temporal(fig, y_titulo="%", censo=False, destaque=DESTAQUE)
    rotulos_fim(fig, fim, espaco=4.2)
    fig.update_layout(height=460, title=titulo(
        f"{LOCAL_NOME}: o lixo é recolhido para {fmt(val('coleta', 2024), 0)}% das pessoas, mas só "
        f"{fmt(val('rede_pluvial_mediana', 2024), 0)}% das ruas têm rede para a chuva (2024)",
        "lixo: % da população · ruas: % das ruas do município típico · lixão: % dos municípios"))
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · todos os municípios que responderam em cada ano · Figura 9 do artigo (Brasil)")
    aprender([f"Recolher o lixo é o serviço mais perto de chegar a todos: {fmt(val('coleta', 2024), 0)}% da população {LOCAL_PREP}.",
              f"A drenagem é o mais atrasado: no município típico, só {fmt(val('rede_pluvial_mediana', 2024), 0)}% das ruas "
              "têm rede para a água da chuva.",
              "Pavimentar não é drenar: há muito mais ruas pavimentadas do que ruas com rede para a chuva."])
    st.caption("O número de municípios que responde aumenta ao longo dos anos. Em 2020 e 2021 entraram muitos municípios "
               "pequenos, o que mexe na média sem que o serviço tenha mudado.")

    pergunta("Quais estados estão melhor e pior?", com_ano=True)
    r_ano = rd_uf[(rd_uf["ano"] == ANO) & rd_uf["UF"].isin([u for u in UFS if (REG_R is None or REGIAO_DA_UF[u] == REG_R)])].copy()
    cl1, cl2 = st.columns(2)
    with cl1:
        ranking(r_ano.dropna(subset=["coleta"]), "coleta", "Lixo recolhido", f"% da população, {ANO} · do melhor para o pior",
                f"{sistema(ANO)} {ANO}")
    with cl2:
        ranking(r_ano.dropna(subset=["rede_pluvial_mediana"]), "rede_pluvial_mediana", "Ruas com rede para a água da chuva",
                f"% das ruas no município típico, {ANO} · do melhor para o pior", f"{sistema(ANO)} {ANO}")
    baixar(r_ano[["UF", "coleta", "mun_inadequada_100_pct", "rede_pluvial_mediana"]], f"residuos_{LOCAL_ID}_{ANO}.csv")
    fichas(["coleta", "inadequada", "rede_pluvial"])

# ==============================================================================================
# Aba 5 · Metas de 2033 — quem chega lá?
# ==============================================================================================
with abas[4]:
    barra_filtro("met", ano=False, nota_txt="as metas da lei existem só para água e esgoto")
    ind_s = st.segmented_control("Meta", ["esgoto", "agua"], default="esgoto", key="sub_met",
                                 format_func=lambda x: {"esgoto": "Esgoto (90%)", "agua": "Água (99%)"}[x]) or "esgoto"
    meta_s = IND[ind_s]["meta"]
    nota("Como funciona a projeção", [
        "<b>A ideia:</b> medir quanto cada estado avançou por ano num período e supor que ele continue no mesmo ritmo "
        "a partir do valor de 2024.",
        "<b>É um cenário, não uma previsão:</b> testamos o método no passado e ele errou mais do que simplesmente repetir "
        "o último valor. Serve para mostrar o tamanho do desafio.",
        "<b>É um cenário otimista:</b> a meta do esgoto é de coleta e tratamento, mas aqui só a coleta é medida.",
    ])
    JANELAS = {"2017–2021 (padrão)": list(range(2017, 2022)), "2018–2022": list(range(2018, 2023)),
               "2017–2022": list(range(2017, 2023)), "2023–2024 (só SINISA)": [2023, 2024]}
    with caixa():
        jan = st.segmented_control("Período usado para medir o ritmo", list(JANELAS), default="2017–2021 (padrão)",
                                   key="janela_metas",
                                   help="Trocar o período mostra se a conclusão depende dessa escolha.") or "2017–2021 (padrão)"
        sb = sens.set_index("janela")
        st.caption("Em qualquer período, o Brasil não chega a 90% de esgoto em 2033: chegaria em 2056, 2062, 2060 ou 2035, "
                   "conforme o período (Tabela 6 do artigo).")
    anos_j = JANELAS[jan]
    rot_j = jan.split(" ")[0]
    linhas_t = []
    for u, s in UF_LARGA[ind_s].iterrows():
        beta = np.polyfit(anos_j, s.loc[anos_j].values, 1)[0]
        falta = max(meta_s - s[2024], 0)
        ano_m = 2024.0 if falta == 0 else (2024 + falta / beta if beta > 0 else np.inf)
        linhas_t.append({"UF": u, "valor_2024": s[2024], "ritmo_observado": beta, "ritmo_necessario": falta / 9,
                         "ano_projetado": ano_m})
    t = pd.DataFrame(linhas_t)
    t["ano_rotulo"] = t["ano_projetado"].map(lambda a: "já atingiu" if a <= 2024 else ("não avançou" if not np.isfinite(a)
                                             else ("depois de 2100" if a > 2100 else str(int(np.ceil(a))))))
    t = t[t["UF"].isin([u for u in UFS if REG_R is None or REGIAO_DA_UF[u] == REG_R])]
    t["status"] = np.select([t["ano_projetado"] <= 2033, t["ano_projetado"] <= 2040], [3, 2], 1)
    t["Situação"] = t["status"].map({3: "Chega até 2033", 2: "Chega entre 2034 e 2040", 1: "Depois de 2040 ou não avança"})
    cont = t["status"].value_counts()

    pergunta(f"Quais estados chegam à meta de {meta_s:.0f}% até 2033?", fixo=f"ritmo de {rot_j} · ponto de partida 2024")
    k1, k2, k3 = st.columns(3)
    k1.metric("Chegam até 2033", plural(int(cont.get(3, 0)), "estado", "estados"))
    k2.metric("Chegam entre 2034 e 2040", plural(int(cont.get(2, 0)), "estado", "estados"))
    k3.metric("Depois de 2040 ou não avançam", plural(int(cont.get(1, 0)), "estado", "estados"))
    if ind_s == "esgoto" and "RR" in t.loc[t["status"] == 3, "UF"].tolist():
        st.warning("**Roraima precisa de cuidado.** O estado aparece no ritmo da meta, mas o avanço veio só da capital, "
                   "Boa Vista, onde vivem 66% dos moradores: lá, a rede de esgoto passou de 62,5% para 92,1% da população "
                   "entre 2017 e 2021. Dos outros 14 municípios, 11 não têm rede, e o estado está parado entre 64% e 66% "
                   "desde 2021. **Na prática, Roraima não está no caminho da meta.**", icon="⚠️")
    if ind_s == "agua" and "PI" in t.loc[t["status"] == 3, "UF"].tolist():
        st.warning("**O Piauí aparece na meta de água por falta de dados, não por avanço.** Em 2024, só 36 dos 222 "
                   "municípios informaram o dado. Na prática, nenhum estado está no caminho da meta de água.", icon="⚠️")
    if jan.startswith("2023"):
        st.info("O período 2023–2024 tem só dois anos e inclui mudanças estranhas no Piauí e em Sergipe: é o mais otimista "
                "e o menos confiável.")

    tt = t.sort_values("ritmo_necessario")
    no_ritmo = tt["ritmo_observado"] >= tt["ritmo_necessario"]
    nomes_t = [UF_NOME[u][0] for u in tt["UF"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=nomes_t, x=tt["ritmo_necessario"], name="Quanto precisaria avançar por ano", orientation="h",
                         marker_color="#cfd6df", hovertemplate="<b>%{y}</b> · precisaria: %{x:.2f} p.p. por ano<extra></extra>"))
    fig.add_trace(go.Bar(y=nomes_t, x=tt["ritmo_observado"].clip(lower=0), name=f"Quanto avançou por ano ({rot_j})",
                         orientation="h", width=.45,
                         marker_color=[LARANJA if u == UF_R else (VERDE if ok else AZUL) for u, ok in zip(tt["UF"], no_ritmo)],
                         showlegend=False, hovertemplate="<b>%{y}</b> · avançou: %{x:.2f} p.p. por ano<extra></extra>"))
    for nome_l, cor_l in [(f"Avançou abaixo do necessário ({rot_j})", AZUL), (f"Avançou no ritmo da meta ({rot_j})", VERDE)]:
        fig.add_trace(go.Bar(y=[None], x=[None], name=nome_l, marker_color=cor_l, orientation="h"))
    fig.update_layout(barmode="overlay", height=max(340, 26 * len(tt) + 190), xaxis_title="pontos percentuais por ano",
                      yaxis_title="", showlegend=True,
                      title=titulo("Na maioria dos estados, seria preciso avançar várias vezes mais rápido",
                                   "barra fina verde = o estado avança no ritmo da meta; azul = abaixo do necessário"))
    grafico(fig, f"SNIS e SINISA · ritmo medido em {rot_j}, a partir do valor de 2024 · Figura 11 do artigo (esgoto, 2017–2021)")
    limite = tt[(tt["status"] == 3) & ((tt["ritmo_observado"] - tt["ritmo_necessario"]).abs() < 0.3) & (tt["ritmo_necessario"] > 0)]
    gapmax = tt.assign(r=tt["ritmo_necessario"] - tt["ritmo_observado"].clip(lower=0)).sort_values("r").iloc[-1]
    itens = [f"{plural(int(cont.get(3, 0)), 'estado chega', 'estados chegam')} à meta até 2033 se mantiver o ritmo de {rot_j}."]
    if len(limite):
        itens.append("Chegam exatamente em 2033, no limite (qualquer freada os tira da meta): <b>"
                     + ", ".join(UF_NOME[u][0] for u in limite["UF"]) + "</b>.")
    itens.append(f"Maior distância: <b>{UF_NOME[gapmax['UF']][0]}</b> precisaria avançar {fmt(gapmax['ritmo_necessario'], 1)} "
                 f"pontos por ano e avançou {fmt(max(gapmax['ritmo_observado'], 0), 1)}.")
    aprender(itens)

    pergunta("Simulador: e se o ritmo mudar?", fixo="escolha o ritmo")
    with caixa():
        c1, c2 = st.columns([1, 2])
        agregado = REG_R if REG_R else "Brasil"
        if UF_R:
            uf_s = UF_R
            c1.markdown(f"<div style='padding-top:.5rem'>Estado do filtro:<br><b>{UF_NOME[UF_R][0]}</b></div>",
                        unsafe_allow_html=True)
        else:
            uf_s = c1.selectbox("Lugar", ["Todas"] + t["UF"].tolist(), key=f"sim_uf_{REG_R}",
                                format_func=lambda u: agregado if u == "Todas" else UF_NOME[u][0])
        if uf_s == "Todas":
            id_s, nome_s = (REG_R if REG_R else "BR"), agregado
            serie_s = uf[uf["UF"] == id_s].set_index("ano")[ind_s]
            p = {"meta": meta_s, "valor_2024": serie_s.loc[2024],
                 "ritmo_observado": float(np.polyfit(anos_j, serie_s.loc[anos_j].values, 1)[0]),
                 "ritmo_necessario": max((meta_s - serie_s.loc[2024]) / 9, 0.0)}
        else:
            id_s, nome_s = uf_s, UF_NOME[uf_s][0]
            p = t[t["UF"] == uf_s].iloc[0].to_dict()
            p["meta"] = meta_s
        opcoes = {f"O que avançou ({rot_j})": max(p["ritmo_observado"], 0.0), "O necessário para a meta": p["ritmo_necessario"],
                  "Escolher": None}
        escolha = c2.radio("Ritmo da simulação", list(opcoes), horizontal=True, key="ritmo_sim")
        ritmo = (st.slider("Pontos percentuais por ano", 0.0, 10.0, float(round(max(p["ritmo_observado"], 0.0), 1)), 0.1,
                           key=f"ritmo_custom_{id_s}") if escolha == "Escolher" else float(opcoes[escolha]))
    meta, y24 = p["meta"], p["valor_2024"]
    anos_p = np.arange(2024, 2034)
    proj_v = np.minimum(y24 + ritmo * (anos_p - 2024), 100)
    if y24 >= meta:
        ano_meta = "a meta já foi atingida"
    elif ritmo > 0:
        a = 2024 + (meta - y24) / ritmo
        ano_meta = f"a meta seria atingida em {int(np.ceil(a))}" if a <= 2100 else "a meta só seria atingida depois de 2100"
    else:
        ano_meta = "a meta nunca seria atingida (ritmo zero)"
    k1, k2 = st.columns(2)
    k1.metric("Ritmo simulado", f"{fmt(ritmo, 2)} p.p. por ano")
    k2.metric("Ritmo necessário até 2033", f"{fmt(p['ritmo_necessario'], 2)} p.p. por ano")
    fig = go.Figure()
    linha(fig, uf[uf["UF"] == id_s].rename(columns={ind_s: "valor"}), f"{nome_s}, valor real", AZUL, 4)
    fig.add_trace(go.Scatter(x=anos_p, y=proj_v, mode="lines+markers", line=dict(color=LARANJA, dash="dash", width=3),
                             hovertemplate="Simulação %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=anos_p, y=np.linspace(y24, max(meta, y24), len(anos_p)), mode="lines",
                             line=dict(color=CINZA_ESC, dash="dot", width=2), hovertemplate="Necessário %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=meta, line_dash="dash", line_color=CEREJA, annotation_text=f"meta: {meta:.0f}%",
                  annotation_position="top left", annotation_font=dict(color=CEREJA))
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    y_cam = max(meta, y24)
    y_sim = proj_v[-1] if abs(proj_v[-1] - y_cam) >= 7 else y_cam - 9
    rotulos_fim(fig, [("Simulação", y_sim, LARANJA, True), ("Caminho necessário", y_cam - 3.5, CINZA_ESC, False)], x=2033, espaco=5)
    fig.update_layout(height=450, yaxis_range=[0, 105], xaxis=dict(tickmode="linear", dtick=1, range=[2016.6, 2036.5]),
                      showlegend=False, yaxis_title="% da população",
                      title=titulo(f"{nome_s}: {fmt(proj_v[-1])}% em 2033 no ritmo escolhido; {ano_meta}",
                                   "azul = valor real · laranja tracejado = simulação · cinza pontilhado = caminho até a meta"))
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · simulação a partir de 2024")
    with st.expander("Tabela dos estados"):
        tab = t.sort_values(["status", "valor_2024"], ascending=[False, False]).assign(Estado=lambda x: x["UF"].map(lambda u: UF_NOME[u][0]))[
            ["Estado", "Situação", "valor_2024", "ritmo_observado", "ritmo_necessario", "ano_rotulo"]].rename(columns={
            "valor_2024": "Valor em 2024 (%)", "ritmo_observado": f"Avançou por ano, {rot_j} (p.p.)",
            "ritmo_necessario": "Precisaria avançar por ano (p.p.)", "ano_rotulo": "Ano em que chegaria à meta"})
        tabela_br(tab, hide_index=True)
        baixar(tab, f"metas_2033_{ind_s}_{LOCAL_ID}.csv")
    fichas([ind_s])

# ==============================================================================================
# Rodapé · sobre os dados e limitações
# ==============================================================================================
st.markdown("<br>", unsafe_allow_html=True)
r1, r2 = st.columns(2)
with r1.expander("ⓘ Sobre os dados"):
    st.markdown(f"""
<div class="numero-base">8 anos</div><div class="rotulo-base">2017 a 2024 · SNIS (2017–2022) e SINISA (2023–2024), Ministério das Cidades</div>
<div class="numero-base">27</div><div class="rotulo-base">estados, contando o Distrito Federal</div>
<div class="numero-base">{fmt(len(universo), 0)}</div><div class="rotulo-base">municípios que aparecem nas bases (o Brasil tem 5.570)</div>
<div class="numero-base">647</div><div class="rotulo-base">planilhas oficiais reunidas no notebook do projeto</div>
""", unsafe_allow_html=True)
    st.markdown("**Onde cada indicador aparece** (artigo · notebook · painel)")
    tabela(pd.DataFrame([
        ("Atendimento de água", "Figura 5; Tabelas 3 e 5", "3.2, 4.8, 4.13, 5 e 7", "Visão Geral; Água; Metas"),
        ("Perdas de água", "Figuras 5, 8 e 10; Tabelas 3 a 5", "3.2, 4.4, 4.8, 4.13, 5, 8 e 9", "Visão Geral; Água"),
        ("Atendimento de esgoto", "Figuras 5 a 8, 10 e 11; Tabelas 3 a 5", "3.2, 4.8, 4.12, 4.13, 5, 7, 8 e 9", "Visão Geral; Esgoto; Metas"),
        ("Esgoto tratado", "Figura 5; Tabelas 3 e 4", "3.2, 4.8, 4.12 e 8", "Visão Geral; Esgoto"),
        ("Lixo e água da chuva", "Figura 9", "3.2 e 4.11", "Resíduos e Drenagem"),
        ("Grupos de municípios", "Figura 10; Tabela 5", "5", "Visão Geral"),
        ("Quantos municípios informaram", "Figuras 1 e 2", "4.2 e 4.12", "cartões de cobertura em todas as abas"),
    ], columns=["Indicador", "Artigo", "Notebook (seções)", "Painel (abas)"]), hide_index=True)
with r2.expander("⚠ Limites dos dados"):
    st.markdown("- Os dados são informados pelas próprias empresas e órgãos que prestam o serviço, sem auditoria.\n"
                "- Em 2022 os percentuais passam a usar a população do Censo, e em 2023 o SINISA substitui o SNIS: nessas "
                "passagens, a mudança nos números não é evolução.\n"
                "- O esgoto conta só a rede pública; fossas sépticas não entram.\n"
                "- Esgoto e esgoto tratado são pouco informados, sobretudo nos municípios pequenos e no Norte e Nordeste; "
                "não dá para separar o município sem rede do que não informou.\n"
                "- O dado oficial conta pessoas e reflete sobretudo as cidades grandes.\n"
                "- Os grupos de municípios são um resumo útil, não categorias exatas.\n"
                "- A projeção até 2033 é um cenário, não uma previsão; para o esgoto, mede só a coleta.\n"
                "- O investimento está em valores da época (sem correção pela inflação) e muda de fonte em 2023.")
st.caption("Projeto Integrador IV · IESB, 2026 · Eduardo Alves de Araújo · Dados: SNIS e SINISA (Ministério das Cidades) · "
           "mapa dos municípios: IBGE")
