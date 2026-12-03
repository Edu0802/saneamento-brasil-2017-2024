"""
Dashboard · Evolução do Saneamento Básico no Brasil, 2017–2024
Projeto Integrador IV (P2) · IESB · Eduardo Alves de Araújo
Publicado em: https://saneamento-brasil.streamlit.app/

Execução local:
    pip install -r requirements.txt
    streamlit run app.py

Os dados ficam na pasta `dados/`, gerados pela Seção 8 do notebook `notebook/saneamento_2017_2024.ipynb`.
Fontes: SNIS (Sistema Nacional de Informações sobre Saneamento, 2017–2022) e
        SINISA (Sistema Nacional de Informações em Saneamento Básico, 2023–2024).

Abas:
    1. Visão Geral          · mensagem principal, quatro indicadores, evolução e principais achados (Brasil, fixos)
    2. Estados e Regiões    · mapa e ranking de 2024, evolução da UF contra região e Brasil, comparação de até 5 itens
    3. Municípios           · perfis do K-Means (K = 3) e comparação de até 5 municípios (vazio = município típico)
    4. Resíduos e Drenagem  · coleta de resíduos, disposição inadequada e rede pluvial
    5. Metas 2033           · ritmo observado x necessário por UF e simulador (Todas = Brasil ou região do filtro)

Filtros:
    · Região › UF e Indicador numa barra no topo de cada aba, logo acima dos gráficos.
      As barras são sincronizadas: escolher Pernambuco numa aba vale para todas.
      Escolher a UF atualiza a Região; trocar a Região volta a UF para "Todas".
    · Cada seção que muda com o filtro leva a etiqueta laranja 📍; o que é fixo (Brasil) leva etiqueta cinza.

Identidade visual (regra 60-30-10 + status):
    60% neutros · 30% azul ardósia (estrutura, Brasil) · 10% laranja queimado (destaque do filtro)
    · cereja e verde reservados para status (abaixo/acima da meta, piora/melhora).

Textos: maiúsculas nas palavras principais de rótulos e títulos de seção; frases e títulos-conclusão
em formato de frase; siglas (UF, SNIS, SINISA) sempre em maiúsculas; "Sem dado" nos cartões e "..." nas
tabelas para dado não disponível (Normas de Apresentação Tabular do IBGE).
"""
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DADOS = Path(__file__).parent / "dados"
st.set_page_config(page_title="Saneamento Básico no Brasil, 2017–2024", page_icon="💧", layout="wide")

# ==============================================================================================
# 1. Identidade visual
# ==============================================================================================
FUNDO, CARTAO, BORDA = "#f4f6fa", "#ffffff", "#dfe3ea"                # 60% · neutros
TEXTO, TEXTO2 = "#1f2937", "#4b5563"                                  # texto (contraste ≥ 7:1 e 7,5:1)
CINZA, CINZA_ESC = "#b8bec8", "#6b7280"                               # linhas e barras de contexto
AZUL, AZUL_MEDIO, AZUL_CLARO = "#3a5a78", "#7f9bb8", "#dbe4ee"        # 30% · azul ardósia
LARANJA, LARANJA_FUNDO = "#c2540a", "#fdf0e7"                         # 10% · destaque
CEREJA, VERDE, AMARELO = "#b3123a", "#2e7d4f", "#a86b00"              # status
COR_GRUPO = {1: AZUL, 2: "#9aa3ae", 3: CEREJA}
ESCALA_AZUL = ["#eef2f7", "#c9d6e3", "#97afc8", "#6a89a9", "#3a5a78", "#23384d"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, [data-testid="stMetric"] {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {FUNDO}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
h1 {{ font-weight: 700 !important; color: {TEXTO}; letter-spacing: -.5px; font-size: 2.1rem !important; }}
h2, h3 {{ font-weight: 600 !important; color: {TEXTO}; }}
[data-testid="stMetricValue"], .num, table {{ font-variant-numeric: tabular-nums; }}
[data-testid="stMetric"] {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.05); transition: .2s ease; }}
[data-testid="stMetric"]:hover {{ transform: translateY(-3px); box-shadow: 0 8px 22px rgba(16,24,40,.09); }}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {{ color: {TEXTO2} !important; font-size: .85rem; }}
[data-testid="stMetricValue"] {{ color: {TEXTO}; font-weight: 700; font-size: 2rem; }}
[data-testid="stCaptionContainer"], .stCaption, small {{ color: {TEXTO2} !important; }}
[data-testid="stPlotlyChart"] {{ background: {CARTAO}; border-radius: 16px; padding: 8px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.04); }}
[data-testid="stExpander"] {{ background: {CARTAO}; border-radius: 12px; border: 1px solid {BORDA}; }}
/* abas (seletores por papel, estáveis entre versões do Streamlit) */
.stTabs [role="tablist"] {{ gap: 6px; background: {CARTAO}; padding: 6px; border-radius: 14px; border: 1px solid {BORDA};
    flex-wrap: wrap; }}
.stTabs [role="tab"] {{ border-radius: 10px; padding: 8px 14px; height: auto; color: {TEXTO2}; }}
.stTabs [role="tab"] p {{ font-weight: 500; }}
.stTabs [role="tab"][aria-selected="true"] {{ background: {AZUL}; }}
.stTabs [role="tab"][aria-selected="true"] p {{ color: #ffffff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
[data-testid="stSidebar"] {{ background: {CARTAO}; border-right: 1px solid {BORDA}; }}
.cartao {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.04); margin-bottom: 12px; height: 100%; }}
.cartao b {{ color: {TEXTO}; }}
.cartao .sub {{ color: {TEXTO2}; font-size: .9rem; }}
.mensagem {{ background: {CARTAO}; border-left: 6px solid {LARANJA}; padding: 16px 22px; font-size: 1.08rem;
    color: {TEXTO}; margin: .4rem 0 1.2rem; box-shadow: 0 4px 12px rgba(16,24,40,.04); line-height: 1.55; }}
.selo {{ display: inline-block; background: {LARANJA_FUNDO}; color: #8a3a05; border: 1px solid #f3c9a8;
    border-radius: 999px; padding: 4px 14px; font-size: .86rem; font-weight: 600; margin: .2rem 0 .6rem; }}
.muda {{ display: inline-block; background: {LARANJA_FUNDO}; color: #8a3a05; border: 1px solid #f3c9a8;
    border-radius: 999px; padding: 2px 10px; font-size: .78rem; font-weight: 600; margin-left: 8px; }}
.barra-titulo {{ font-size: .88rem; color: {TEXTO2}; margin-bottom: .2rem; }}
.siglas {{ background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 10px 14px;
    font-size: .8rem; color: {TEXTO2}; line-height: 1.5; margin-top: .9rem; }}
.siglas b {{ color: {AZUL}; }}
.mensagem ul {{ margin: .45rem 0 0 1.1rem; padding: 0; }}
.mensagem li {{ margin-bottom: .2rem; }}
.mensagem .manchete {{ font-weight: 700; font-size: 1.15rem; color: {TEXTO}; }}
.nota {{ background: #f0f2f6; border-radius: 12px; padding: 10px 16px; margin: .4rem 0 1rem; color: {TEXTO2};
    font-size: .88rem; }}
.nota b {{ color: {TEXTO}; }}
.nota ul {{ margin: .25rem 0 0 1rem; padding: 0; }}
.chip {{ display: inline-block; background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 999px;
    padding: 2px 10px; margin: 4px 6px 2px 0; font-size: .82rem; color: {TEXTO}; font-weight: 600; }}
.chip.alerta {{ background: #fff6e0; border-color: #e8c66a; color: #7a4e00; }}
.fixo {{ display: inline-block; background: #eef0f4; color: {TEXTO2}; border-radius: 999px; padding: 2px 10px;
    font-size: .78rem; font-weight: 600; margin-left: 6px; }}
.pergunta {{ color: {AZUL}; font-weight: 700; font-size: 1rem; margin: 1.2rem 0 .3rem; }}
.aprender {{ background: #eef2f7; border-radius: 12px; padding: 12px 18px; margin: .5rem 0 1.4rem; color: #1f3347; }}
.aprender b {{ color: {AZUL}; }}
.aprender ul {{ margin: .3rem 0 0 1rem; padding: 0; }}
.rotulo-base {{ font-size: .8rem; color: {TEXTO2}; margin-bottom: 8px; }}
.numero-base {{ font-size: 1.25rem; font-weight: 700; color: {AZUL}; line-height: 1.15; font-variant-numeric: tabular-nums; }}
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


def nome(c):
    return IND[c]["nome"]


def uf_artigo(u, maiuscula=False):
    """'o Piauí', 'a Bahia', 'Pernambuco' (UFs sem artigo levam 'em')."""
    nome_uf, prep = UF_NOME[u]
    art = {"no": "o ", "na": "a ", "em": ""}[prep]
    txt = art + nome_uf
    return txt[0].upper() + txt[1:] if maiuscula else txt


def fmt(v, casas=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pp(v, casas=1):
    """Variação em pontos percentuais para TEXTO (sinal tipográfico)."""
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


def titulo(acao, pergunta_txt=""):
    """Título que traz a conclusão; a pergunta/unidade vai como subtítulo."""
    def maiusc(t):                                                       # regra 3: começa com maiúscula
        return t[:1].upper() + t[1:]
    acao, pergunta_txt = maiusc(acao), maiusc(pergunta_txt)
    return f"<b>{acao}</b>" + (f"<br><span style='font-size:12px;color:{TEXTO2}'>{pergunta_txt}</span>" if pergunta_txt else "")


def visual(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color=TEXTO2, size=12), title_font=dict(size=15, color=TEXTO),
                      legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="left", x=0, title_text=""),
                      hoverlabel=dict(bgcolor="white", font_size=12, font_color=TEXTO),
                      margin=dict(l=10, r=20, t=70, b=10))
    fig.update_xaxes(showgrid=False, linecolor=BORDA, tickfont=dict(color=TEXTO2))
    fig.update_yaxes(gridcolor="#eef0f4", zeroline=False, tickfont=dict(color=TEXTO2))
    return fig


def serie_temporal(fig, y_titulo="% da População", censo=True, y_max=100, x_max=2024):
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    fig.add_annotation(x=QUEBRA, y=1.02, yref="paper", text="SNIS  |  SINISA", showarrow=False,
                       font=dict(size=11, color=TEXTO2), yanchor="bottom")
    if censo:
        fig.add_annotation(x=2022, y=0.02, yref="paper", text="Censo 2022*", showarrow=False,
                           font=dict(size=10, color=TEXTO2), bgcolor="rgba(255,255,255,.85)")
    fig.update_xaxes(tickmode="array", tickvals=ANOS, range=[2016.6, x_max + 1.25])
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
    var[d["ano"].isin([2017, 2023, QUEBRA])] = np.nan                     # sem variação entre sistemas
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


def grafico(fig):
    visual(fig)
    cfg = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg)
    except Exception:
        st.plotly_chart(fig, use_container_width=True, config=cfg)


def tabela(df, **kw):
    try:
        st.dataframe(df, width="stretch", **kw)
    except Exception:
        st.dataframe(df, use_container_width=True, **kw)


def baixar(df, arquivo):
    st.download_button("⬇ Baixar Este Recorte (CSV)", df.to_csv(index=False).encode("utf-8-sig"), arquivo, "text/csv",
                       key=f"dl_{arquivo}")


def pergunta(texto, fixo=False, muda=True):
    """Título de seção com etiqueta: 📍 laranja = muda com o filtro; cinza = fixo (Brasil)."""
    if fixo:
        etiqueta = "<span class='fixo'>Brasil · Não Muda com o Filtro</span>"
    elif muda:
        etiqueta = f"<span class='muda'>📍 {globals().get('LOCAL_NOME', 'Brasil')}</span>"
    else:
        etiqueta = ""
    st.markdown(f"<div class='pergunta'>{texto}{etiqueta}</div>", unsafe_allow_html=True)


def nota(titulo_nota, itens, topo=""):
    """Nota em título curto + tópicos (regra: nota com mais de duas frases vira tópicos)."""
    lis = f"<ul>{''.join(f'<li>{i}</li>' for i in itens)}</ul>" if itens else ""
    st.markdown(f"<div class='nota'><b>{titulo_nota}</b>{topo}{lis}</div>", unsafe_allow_html=True)


def pct(v, casas=1):
    """Valor para cartões: 'Sem dado' quando falta (o traço, na norma do IBGE, significa zero)."""
    return "Sem dado" if v is None or pd.isna(v) else f"{fmt(v, casas)}%"


def aprender(itens):
    lis = "".join(f"<li>{i}</li>" for i in itens[:3])
    st.markdown(f"<div class='aprender'><b>O que Aprender com Este Gráfico</b><ul>{lis}</ul></div>",
                unsafe_allow_html=True)


SERIE_ITENS = [
    "<b>Linha interrompida entre 2022 e 2023:</b> o SINISA substituiu o SNIS e mudou o método de cálculo. Essa diferença não é evolução.",
    "<b>Censo 2022*:</b> em 2022 o SNIS passou a usar a população do Censo, o que altera os percentuais sem que haja obra.",
    "<b>Trechos usados para medir a evolução:</b> 2017–2021 no SNIS e 2023–2024 no SINISA.",
]
LEITURA_ITENS = [
    "<b>Brasil, região e UF:</b> agregados oficiais, em % da população. Cada habitante pesa igual, então as grandes "
    "cidades pesam mais.",
    "<b>Aba Municípios:</b> mediana dos municípios. Cada município pesa igual, por isso o valor costuma ser menor.",
]

# ==============================================================================================
# 3. Dados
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

    nomes = serie.dropna(subset=["municipio"]).sort_values("ano").groupby("cod6")[["municipio", "UF", "regiao"]].last()
    serie = serie.drop(columns=["municipio"]).merge(nomes[["municipio"]], on="cod6", how="left")
    serie["municipio"] = serie["municipio"].fillna("Município " + serie["cod6"])

    def presentes(anos):
        return set.intersection(*[set(serie.loc[serie["ano"] == a, "cod6"]) for a in anos])
    serie["painel_fixo"] = ((serie["ano"] <= 2022) & serie["cod6"].isin(presentes(range(2017, 2023)))) | \
                           ((serie["ano"] >= 2023) & serie["cod6"].isin(presentes([2023, 2024])))

    # Universo de municípios (todas as fontes) com UF e região a partir do código IBGE
    mapa_uf = dict(zip(serie["cod6"].str[:2], serie["UF"]))
    universo = pd.DataFrame({"cod6": sorted(set(serie["cod6"]) | set(rd_mun["cod6"]))})
    universo["UF"] = universo["cod6"].str[:2].map(mapa_uf)
    reg_uf = uf.loc[uf["nivel"] == "UF"].drop_duplicates("UF").set_index("UF")["regiao"]
    universo["regiao"] = universo["UF"].map(reg_uf)
    rd_mun["UF"] = rd_mun["cod6"].str[:2].map(mapa_uf)
    rd_mun["regiao"] = rd_mun["UF"].map(reg_uf)

    # Cobertura da pesquisa: % dos municípios de cada UF com dado de água em cada ano
    tot_uf = universo["UF"].value_counts()
    cob = serie.dropna(subset=["agua"]).groupby(["UF", "ano"])["cod6"].nunique().unstack().div(tot_uf, axis=0) * 100

    # Resíduos e drenagem por região (agregado como no notebook: coleta ponderada pela população)
    def agrega(g):
        r = g.dropna(subset=["coleta", "populacao"])
        ina = g["inadequada"].dropna()
        return pd.Series({"coleta": (r["coleta"] * r["populacao"]).sum() / r["populacao"].sum() if len(r) else np.nan,
                          "mun_inadequada_100_pct": (ina >= 99.9).mean() * 100 if len(ina) else np.nan,
                          "rede_pluvial_mediana": g["rede_pluvial"].median(),
                          "pavimentacao_mediana": g["pavimentacao"].median()})
    rd_reg = rd_mun.groupby(["ano", "regiao"]).apply(agrega).reset_index().rename(columns={"regiao": "UF"})
    return uf, serie, grupos, proj, km, rd_uf, rd_mun, rd_reg, nomes, cob, universo


@st.cache_data(show_spinner=False, ttl=86400)
def carregar_geojson():
    """Contornos das UFs: arquivo local (dados/uf_brasil.geojson); se faltar, baixa do repositório público
    codeforamerica/click_that_hood e simplifica os contornos."""
    local = DADOS / "uf_brasil.geojson"
    if local.exists():
        return json.loads(local.read_text(encoding="utf-8"))
    url = "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/brazil-states.geojson"
    try:
        with urllib.request.urlopen(url, timeout=8) as r:
            geo = json.loads(r.read().decode("utf-8"))
    except Exception:
        return None

    def anel(pts, passo=6):
        novo = pts[::passo] if len(pts[::passo]) >= 4 else pts
        novo = [[round(x, 3), round(y, 3)] for x, y in novo]
        return novo + [novo[0]] if novo[0] != novo[-1] else novo

    for f in geo["features"]:
        g = f["geometry"]
        if g["type"] == "Polygon":
            g["coordinates"] = [anel(r) for r in g["coordinates"]]
        elif g["type"] == "MultiPolygon":
            g["coordinates"] = [[anel(r) for r in p] for p in g["coordinates"]]
    return geo


uf, serie, grupos, proj, km, rd_uf, rd_mun, rd_reg, nomes, cob_uf, universo = carregar()
painel = serie[serie["painel_fixo"]]
UFS = sorted(uf.loc[uf["nivel"] == "UF", "UF"].unique())
REGIAO_DA_UF = uf.loc[uf["nivel"] == "UF"].drop_duplicates("UF").set_index("UF")["regiao"].to_dict()
NOME_GRUPO = {1: "1 · Atendido: Água e Esgoto Altos, Perdas Baixas",          # rótulos (regra de maiúsculas)
              2: "2 · Esgoto Baixo ou Ausente, Perdas Baixas",
              3: "3 · Esgoto Baixo ou Ausente, Perdas Altas"}
grupos["grupo_nome"] = grupos["grupo"].map(NOME_GRUPO)
BR = uf[uf["nivel"] == "Brasil"].set_index("ano")
UF_LARGA = {c: uf[uf["nivel"] == "UF"].pivot(index="UF", columns="ano", values=c) for c in IND}


def saltos(ind, ufs, limite=10.0):
    """Variações anuais acima do limite dentro do mesmo sistema (ignora 2022→2023)."""
    larga, out = UF_LARGA[ind].reindex(ufs), []
    for a in [2017, 2018, 2019, 2020, 2021, 2023]:
        d = (larga[a + 1] - larga[a]).dropna()
        out += [(u, a, a + 1, v) for u, v in d[d.abs() > limite].items()]
    return out


# ==============================================================================================
# 4. Filtro do recorte (Região › UF, Indicador): uma barra no topo de cada aba, sincronizada entre as abas
# ==============================================================================================
PADRAO = {"rec_reg": "Todas", "rec_uf": "Todas", "rec_ind": "esgoto"}
for _k, _v in PADRAO.items():
    st.session_state.setdefault(_k, _v)
if st.session_state["rec_reg"] not in ["Todas"] + REGIOES:
    st.session_state["rec_reg"] = "Todas"
_ufs_validas = UFS if st.session_state["rec_reg"] == "Todas" else [u for u in UFS if REGIAO_DA_UF[u] == st.session_state["rec_reg"]]
if st.session_state["rec_uf"] not in ["Todas"] + _ufs_validas:
    st.session_state["rec_uf"] = "Todas"


def sincronizar(aba, campo):
    """Copia a escolha feita numa aba para o recorte comum (as outras abas leem dele)."""
    st.session_state[f"rec_{campo}"] = st.session_state[f"{campo}_{aba}"]
    if campo == "reg":
        st.session_state["rec_uf"] = "Todas"
    if campo == "uf" and st.session_state["rec_uf"] != "Todas":                # UF escolhida define a Região
        st.session_state["rec_reg"] = REGIAO_DA_UF[st.session_state["rec_uf"]]


def limpar_recorte():
    st.session_state.update(PADRAO)


def barra_filtro(aba, indicador=True, opcoes_ind=None, nota=""):
    """Barra de filtro logo acima dos gráficos da aba; todas as abas compartilham a mesma escolha."""
    opcoes_ind = opcoes_ind or list(IND)
    reg = st.session_state["rec_reg"]
    ufs_reg = UFS if reg == "Todas" else [u for u in UFS if REGIAO_DA_UF[u] == reg]
    st.session_state[f"reg_{aba}"] = reg
    st.session_state[f"uf_{aba}"] = st.session_state["rec_uf"]
    if indicador:
        st.session_state[f"ind_{aba}"] = (st.session_state["rec_ind"] if st.session_state["rec_ind"] in opcoes_ind
                                          else opcoes_ind[-1])
    try:
        caixa = st.container(border=True)
    except TypeError:
        caixa = st.container()
    with caixa:
        st.markdown(f"<div class='barra-titulo'>🔎 <b>Filtro</b> · Muda as seções marcadas com 📍 "
                    f"e vale também para as outras abas{(' · ' + nota) if nota else ''}</div>", unsafe_allow_html=True)
        larguras = [1.1, 1.4, 2.6, 0.9] if indicador else [1.1, 1.4, 0.9]
        cols = st.columns(larguras, vertical_alignment="bottom") if _tem_alinhamento() else st.columns(larguras)
        cols[0].selectbox("📍 Região", ["Todas"] + REGIOES, key=f"reg_{aba}", on_change=sincronizar, args=(aba, "reg"))
        cols[1].selectbox("📍 UF", ["Todas"] + ufs_reg, key=f"uf_{aba}", on_change=sincronizar, args=(aba, "uf"),
                          format_func=lambda u: "Todas" if u == "Todas" else f"{u} · {UF_NOME[u][0]}")
        if indicador:
            cols[2].radio("📊 Indicador", opcoes_ind, format_func=lambda c: IND[c]["curto"], key=f"ind_{aba}",
                          horizontal=True, on_change=sincronizar, args=(aba, "ind"))
        try:
            cols[-1].button("↺ Limpar", key=f"limpar_{aba}", on_click=limpar_recorte, width="stretch")
        except TypeError:
            cols[-1].button("↺ Limpar", key=f"limpar_{aba}", on_click=limpar_recorte, use_container_width=True)


def _tem_alinhamento():
    try:
        import inspect
        return "vertical_alignment" in inspect.signature(st.columns).parameters
    except Exception:
        return False


reg_sel, uf_sel, ind_sel = st.session_state["rec_reg"], st.session_state["rec_uf"], st.session_state["rec_ind"]

# Recorte derivado
UF_R = None if uf_sel == "Todas" else uf_sel
REG_R = REGIAO_DA_UF[UF_R] if UF_R else (None if reg_sel == "Todas" else reg_sel)
if UF_R:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP = UF_R, UF_NOME[UF_R][0], f"{UF_NOME[UF_R][1]} {UF_NOME[UF_R][0]}"
elif REG_R:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP = REG_R, REG_R, PREP_REGIAO[REG_R]
else:
    LOCAL_ID, LOCAL_NOME, LOCAL_PREP = "BR", "Brasil", "no Brasil"
UFS_R = [UF_R] if UF_R else ([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else UFS)
LOC = uf[uf["UF"] == LOCAL_ID].set_index("ano")
COD_R = set(universo.loc[universo["UF"].isin(UFS_R), "cod6"])


def caixa():
    """Moldura do simulador (o único controle que fica dentro de uma aba)."""
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()


cab1, cab2 = st.columns([2.6, 1.15])
with cab1:
    st.title("Evolução do Saneamento Básico no Brasil, 2017–2024")
    st.caption("Água, Esgoto, Resíduos Sólidos e Drenagem Urbana · Estados e Municípios · SNIS e SINISA")
cab2.markdown("<div class='siglas'><b>SNIS</b> · Sistema Nacional de Informações sobre Saneamento (2017–2022)<br>"
              "<b>SINISA</b> · Sistema Nacional de Informações em Saneamento Básico (2023–2024)</div>",
              unsafe_allow_html=True)
abas = st.tabs(["🧭 Visão Geral", "🗺️ Estados e Regiões", "🏙️ Municípios", "♻️ Resíduos e Drenagem", "🎯 Metas 2033"])

# ==============================================================================================
# Aba 1 · Visão geral — o cenário é bom ou ruim?
# ==============================================================================================
with abas[0]:
    barra_filtro("vg", indicador=False, nota="a Visão Geral mostra os quatro indicadores")
    e24, e23, e17, e21 = (LOC.loc[a, "esgoto"] for a in (2024, 2023, 2017, 2021))
    a24, a17, a21 = (LOC.loc[a, "agua"] for a in (2024, 2017, 2021))
    ritmo_e = (e21 - e17) / 4
    frase_ritmo = ("praticamente não avançou" if ritmo_e <= 0.2 else
                   "avançou, mas devagar" if ritmo_e < 1.5 else "avançou")
    frase_agua = (f"a água ficou estável em torno de {fmt(a24, 0)}%" if abs(a21 - a17) < 1.5 else
                  f"a água {'subiu' if a21 > a17 else 'caiu'} {fmt(abs(a21 - a17))} pontos de 2017 a 2021 e está em {fmt(a24)}%")
    pe = proj[(proj["indicador"] == "esgoto") & proj["UF"].isin(UFS_R)]
    if UF_R:
        rot_meta = pe["ano_rotulo"].iloc[0]
        frase_meta = (f"{uf_artigo(UF_R)} já atingiu a meta de esgoto" if rot_meta == "já atingiu" else
                      f"no ritmo atual, {uf_artigo(UF_R)} chega à meta de esgoto "
                      + (f"em <b style='color:{LARANJA}'>{rot_meta}</b>" if rot_meta[0].isdigit()
                         else f"<b style='color:{LARANJA}'>{'só depois de 2100' if 'após' in rot_meta else 'sem previsão (sem avanço)'}</b>"))
    else:
        n_ok = int(pe["cumpre_ate_2033"].sum())
        if n_ok == 0:
            frase_meta = (f"no ritmo atual, <b style='color:{LARANJA}'>nenhuma das {len(pe)} UFs"
                          f"{' da região' if REG_R else ''} universaliza o esgoto até 2033</b>")
        else:
            frase_meta = (f"no ritmo atual, <b style='color:{LARANJA}'>só {n_ok} das {len(pe)} UFs"
                          f"{' da região' if REG_R else ''} {'universaliza' if n_ok == 1 else 'universalizam'} o esgoto até 2033</b>")
    desig = " e desigual" if LOCAL_ID == "BR" else ""
    manchete = {"praticamente não avançou": "saneamento praticamente parado",
                "avançou, mas devagar": "avanço lento", "avançou": "em avanço"}[frase_ritmo]
    manchete = (f"Saneamento {LOCAL_PREP}: {manchete}{desig}" if manchete != "saneamento praticamente parado"
                else f"Saneamento {LOCAL_PREP}: praticamente parado")
    gap = e24 - 90
    frase_gap = "já acima da meta de 90%" if gap >= 0 else f"{fmt(abs(gap))} pontos abaixo da meta de 90%"
    topicos = [
        f"<b>Ritmo:</b> de 2017 a 2021, trecho comparável do SNIS, o saneamento {LOCAL_PREP} {frase_ritmo} "
        f"(esgoto {pp(e21 - e17)} e água {pp(a21 - a17)}).",
        f"<b>Situação em 2024:</b> esgoto em <b>{fmt(e24)}%</b> da população, {frase_gap}. "
        + (f"Água estável em torno de {fmt(a24, 0)}%." if abs(a21 - a17) < 1.5 else f"Água em {fmt(a24)}%."),
        f"<b>Meta 2033:</b> {frase_meta}.",
    ]
    if UF_R and pd.notna(cob_uf.get(2024, pd.Series()).get(UF_R)) and cob_uf[2024][UF_R] < 50:
        topicos.append(f"<b>Atenção:</b> em 2024, só {fmt(cob_uf[2024][UF_R], 0)}% dos municípios da UF informaram "
                       "dados. O valor do ano representa apenas esses municípios.")
    st.markdown(f"<div class='mensagem'><span class='manchete'>{manchete}</span><ul>"
                + "".join(f"<li>{t}</li>" for t in topicos) + "</ul></div>", unsafe_allow_html=True)

    pergunta(f"O cenário é bom ou ruim? ({LOCAL_NOME}, 2024)")
    for col, c in zip(st.columns(4), IND):
        v24, v23 = LOC.loc[2024, c], LOC.loc[2023, c]
        meta = IND[c]["meta"]
        col.metric(f"{IND[c]['curto']}, 2024", pct(v24), delta(v24 - v23, sufixo=" em 2023–2024"),
                   delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                   help=f"{nome(c)}, % da população (agregado oficial). Fonte: SINISA 2024.")
        partes = [f"Meta {meta:.0f}% · distância {pp(v24 - meta)}" if meta else f"2017–2021: {pp(LOC.loc[2021, c] - LOC.loc[2017, c])}"]
        if LOCAL_ID != "BR":
            partes.append(f"Brasil: {fmt(BR.loc[2024, c])}%")
        col.caption(" · ".join(partes))

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for c, cor, larg, traco in [("agua", AZUL, 4, "solid"), ("esgoto", LARANJA, 4, "solid"),
                                ("tratamento", AZUL_MEDIO, 2.5, "solid"), ("perdas", CINZA_ESC, 2.5, "dot")]:
        s = linha(fig, LOC.reset_index().rename(columns={c: "valor"}), IND[c]["curto"], cor, larg, traco,
                  ref=BR[c].to_dict() if LOCAL_ID != "BR" else None)
        fim.append((IND[c]["curto"], s.get(2024), cor, c in ("agua", "esgoto")))
    fig.add_hline(y=90, line_dash="dash", line_color=LARANJA, opacity=.45,
                  annotation_text="Meta de Esgoto: 90%", annotation_position="top left",
                  annotation_font=dict(color=LARANJA, size=11))
    serie_temporal(fig)
    rotulos_fim(fig, fim)
    acao = (f"{LOCAL_NOME}: esgoto {pp(e21 - e17)} e água {pp(a21 - a17)} de 2017 a 2021, "
            f"com {'piora' if LOC.loc[2021, 'perdas'] > LOC.loc[2017, 'perdas'] else 'melhora'} nas perdas")
    fig.update_layout(title=titulo(acao, "% da população · agregados oficiais"), height=460)
    grafico(fig)
    n24 = serie[(serie["ano"] == 2024) & serie["cod6"].isin(COD_R)]
    rd24 = rd_mun[(rd_mun["ano"] == 2024) & rd_mun["cod6"].isin(COD_R)]
    tot = max(len(COD_R), 1)
    cobs = [("Água", n24["agua"].notna().sum()), ("Esgoto (Rede Declarada)", n24["esgoto"].notna().sum()),
            ("Resíduos", rd24["coleta"].notna().sum()), ("Drenagem", rd24["rede_pluvial"].notna().sum())]
    chips = "".join(f"<span class='chip{' alerta' if n / tot * 100 < 50 else ''}'>{r} {fmt(n / tot * 100, 0)}%</span>"
                    for r, n in cobs)
    c_cob, c_ler = st.columns(2)
    with c_cob:
        nota(f"Cobertura da Pesquisa {LOCAL_PREP}, 2024", [],
             topo=f" · % dos municípios com dados<br>{chips}<br><span style='font-size:.8rem'>Em amarelo: abaixo de 50%. "
                  "No esgoto, conta só quem declara rede pública.</span>")
    with c_ler:
        nota("Como Ler os Valores", LEITURA_ITENS)

    pergunta("Principais Achados", fixo=True)
    inv17, inv24 = BR.loc[2017, "investimento_hab"], BR.loc[2024, "investimento_hab"]
    reg24 = uf[(uf["nivel"] == "Região") & (uf["ano"] == 2024)].set_index("UF")["esgoto"]
    achados = [
        ("📉 Avanço Lento", f"De 2017 a 2021, a água variou {pp(BR.loc[2021, 'agua'] - BR.loc[2017, 'agua'])} e o esgoto "
                           f"{pp(BR.loc[2021, 'esgoto'] - BR.loc[2017, 'esgoto'])}. As perdas pioraram "
                           f"{pp(BR.loc[2021, 'perdas'] - BR.loc[2017, 'perdas'])}."),
        ("🗺️ Desigualdade Persistente", f"Em 2024, o esgoto atende {fmt(reg24.max(), 0)}% da população {PREP_REGIAO[reg24.idxmax()]} "
                                        f"e {fmt(reg24.min(), 0)}% {PREP_REGIAO[reg24.idxmin()]}."),
        ("💰 Investimento Dobrou", f"De R\\$ {fmt(inv17, 0)} para R\\$ {fmt(inv24, 0)} por habitante (valores correntes), "
                                  "sem aceleração proporcional do atendimento."),
        ("⚠ Leia com Cuidado", "Dados autodeclarados. Em 2024, só 16% dos municípios do Piauí informaram. "
                              "Esgoto mede só rede pública, sem fossas sépticas."),
    ]
    for col, (t, d) in zip(st.columns(4), achados):
        col.markdown(f"<div class='cartao'><b>{t}</b><br><span class='sub'>{d}</span></div>", unsafe_allow_html=True)

# ==============================================================================================
# Aba 2 · Estados e Regiões — onde está o problema e está melhorando?
# ==============================================================================================
with abas[1]:
    barra_filtro("est", nota="mapa e ranking em 2024, o dado mais recente")
    ind = ind_sel
    ano = 2024
    sistema = "SNIS" if ano <= 2022 else "SINISA"
    todas = uf[(uf["nivel"] == "UF") & (uf["ano"] == ano)][["UF", "regiao", ind]].dropna().copy()
    todas["cobertura"] = todas["UF"].map(cob_uf[ano]) if ano in cob_uf.columns else np.nan
    todas["v2017"] = todas["UF"].map(UF_LARGA[ind][2017])
    d = todas[todas["UF"].isin(UFS_R if not UF_R else [u for u in UFS if REGIAO_DA_UF[u] == REG_R])].copy()
    asc = IND[ind]["melhor"] == "maior"
    ordem = d.sort_values(ind, ascending=not asc)["UF"].tolist()         # da melhor para a pior
    meta = IND[ind]["meta"]

    # Cartão da UF do filtro, com contexto da região e do Brasil
    if UF_R and UF_R in d["UF"].tolist():
        v = d.set_index("UF")[ind][UF_R]
        cobv = d.set_index("UF")["cobertura"][UF_R]
        v_reg = uf[(uf["UF"] == REG_R) & (uf["ano"] == ano)][ind].iloc[0]
        v_br = BR.loc[ano, ind]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"{UF_NOME[UF_R][0]} · {IND[ind]['curto']}, {ano}", pct(v))
        k1.caption(f"{REG_R}: {fmt(v_reg)}% · Brasil: {fmt(v_br)}%")
        k2.metric(f"Posição entre as UFs do {REG_R}", f"{ordem.index(UF_R) + 1}ª de {len(ordem)}")
        k2.caption(f"Entre as 27 UFs: {todas.sort_values(ind, ascending=not asc)['UF'].tolist().index(UF_R) + 1}ª")
        k3.metric("Cobertura da Pesquisa", pct(cobv, 0),
                  help="% dos municípios da UF com dado de água neste ano")
        if meta:
            k4.metric(f"Distância da Meta ({meta:.0f}%)", pp(v - meta))
            k4.caption("✅ meta atingida" if v >= meta else "Abaixo da meta")
        else:
            k4.metric("Mediana das UFs", pct(todas[ind].median()))

    c_mapa, c_rank = st.columns([1.15, 1])
    with c_mapa:
        pergunta(f"{IND[ind]['curto']}: onde está o problema?")
        geo = carregar_geojson()
        if geo is not None:
            escala = ESCALA_AZUL if asc else ESCALA_AZUL[::-1]
            fora = todas[~todas["UF"].isin(d["UF"])]
            fig = go.Figure()
            if len(fora):
                fig.add_trace(go.Choropleth(geojson=geo, locations=fora["UF"], featureidkey="properties.sigla",
                                            z=[0] * len(fora), colorscale=[[0, "#e9ecf1"], [1, "#e9ecf1"]], showscale=False,
                                            marker_line_color="white", marker_line_width=0.6, hoverinfo="skip"))
            larg = [2.5 if u == UF_R else 0.7 for u in d["UF"]]
            corl = [LARANJA if u == UF_R else "white" for u in d["UF"]]
            hov = [f"<b>{u} · {UF_NOME[u][0]}</b> ({r})<br>{IND[ind]['curto']} {ano}: {fmt(v)}%"
                   + (f"<br>Em 2017: {fmt(v17)}% (SNIS)" if pd.notna(v17) else "")
                   + (f"<br>Cobertura da pesquisa: {fmt(c, 0)}%" if pd.notna(c) else "")
                   for u, r, v, c, v17 in zip(d["UF"], d["regiao"], d[ind], d["cobertura"], d["v2017"])]
            fig.add_trace(go.Choropleth(geojson=geo, locations=d["UF"], featureidkey="properties.sigla", z=d[ind],
                                        zmin=0 if ind != "perdas" else 20, zmax=100 if ind != "perdas" else 70,
                                        colorscale=escala, marker_line_color=corl, marker_line_width=larg,
                                        text=hov, hovertemplate="%{text}<extra></extra>",
                                        colorbar=dict(title="%", thickness=10, len=.55, x=1.0)))
            fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
            n_meta = int((d[ind] >= meta).sum()) if meta else 0
            acao = ((f"Nenhuma das {len(d)} UFs na meta de {meta:.0f}% em {ano}" if n_meta == 0 else
                     f"{plural(n_meta, 'UF', 'UFs')} de {len(d)} na meta de {meta:.0f}% em {ano}") if meta else
                    f"{IND[ind]['curto']} por UF em {ano}: azul mais escuro = menos perdas")
            fig.update_layout(height=600, title=titulo(acao, f"% da população · {sistema} · azul escuro = melhor"),
                              margin=dict(l=0, r=0, t=70, b=0))
            grafico(fig)
            st.caption("UFs extensas dominam o mapa, então compare os valores no ranking ao lado. Passe o mouse sobre "
                       "a UF para ver também o valor de 2017. A evolução ano a ano está logo abaixo.")
        else:
            st.info("O mapa não pôde ser carregado (arquivo de contornos ausente). O ranking ao lado mostra os mesmos dados.")
    with c_rank:
        pergunta("Quem precisa de atenção?")
        dd = d.sort_values(ind, ascending=asc)                              # pior embaixo, melhor no topo
        cores = [LARANJA if u == UF_R else AZUL_MEDIO for u in dd["UF"]]
        hov = [f"<b>{u} · {UF_NOME[u][0]}</b><br>{fmt(v)}%" + (f" · cobertura {fmt(c, 0)}%" if pd.notna(c) else "")
               for u, v, c in zip(dd["UF"], dd[ind], dd["cobertura"])]
        fig = go.Figure(go.Bar(x=dd[ind], y=dd["UF"], orientation="h", marker_color=cores, text=dd[ind].map(fmt),
                               textposition="outside", cliponaxis=False, hovertext=hov,
                               hovertemplate="%{hovertext}<extra></extra>"))
        if meta:
            fig.add_vline(x=meta, line_dash="dash", line_color=CINZA_ESC)
            fig.add_annotation(x=meta, y=1.0, yref="paper", yanchor="bottom", text=f"Meta {meta:.0f}%", showarrow=False,
                               font=dict(size=11, color=TEXTO2))
        rot = f"UFs do {REG_R}" if REG_R else "27 UFs"
        fig.update_layout(height=max(360, 30 * len(dd) + 130), xaxis_title="%", yaxis_title="", showlegend=False,
                          xaxis_range=[0, 115], title=titulo(f"Ranking · {rot}, {ano}",
                                                            "laranja = UF do filtro" if UF_R else "melhor no topo"),
                          margin=dict(l=10, r=30, t=70, b=40))
        grafico(fig)

    # Alertas: baixa cobertura da pesquisa e saltos de cadastro (UFs visíveis)
    baixa = d[d["cobertura"] < 50]
    avisos = []
    if len(baixa):
        avisos.append(f"**Baixa cobertura da pesquisa em {ano}:** " + "; ".join(
            f"{u} ({fmt(c, 0)}% dos municípios informaram)" for u, c in zip(baixa["UF"], baixa["cobertura"])) +
            ". O valor dessas UFs representa só os municípios que responderam.")
    sal = saltos(ind, [UF_R] if UF_R else d["UF"].tolist())
    if sal:
        avisos.append("**Saltos acima de 10 p.p. em um ano** (mesmo sistema): " +
                      ", ".join(sorted({f"{u} ({a0}→{a1})" for u, a0, a1, _ in sal})) +
                      ". Em geral, são revisões de cadastro, troca para a população do Censo ou baixa cobertura.")
    if avisos:
        st.warning("⚠️ " + "  \n⚠️ ".join(avisos))
    itens = [f"Melhor: <b>{ordem[0]}</b> ({fmt(d.set_index('UF')[ind][ordem[0]])}%). Pior: <b>{ordem[-1]}</b> "
             f"({fmt(d.set_index('UF')[ind][ordem[-1]])}%)."]
    if meta:
        na = [u for u in ordem if d.set_index("UF")[ind][u] >= meta]
        itens.append(f"Já atingiram a meta de {meta:.0f}%: <b>{', '.join(na) if na else 'nenhuma'}</b>.")
    if UF_R:
        itens.append(f"{UF_NOME[UF_R][0]}: {ordem.index(UF_R) + 1}ª posição entre as UFs do {REG_R}.")
    aprender(itens)
    larga = UF_LARGA[ind].reindex(d["UF"]).copy()
    larga.insert(0, "Região", larga.index.map(REGIAO_DA_UF))
    larga["Δ 2017–2021"] = larga[2021] - larga[2017]
    larga["Δ 2023–2024"] = larga[2024] - larga[2023]
    with st.expander("Tabela por UF, Ano a Ano"):
        tabela(larga.style.format("{:.1f}", na_rep="...", subset=[c for c in larga.columns if c != "Região"]))
        baixar(larga.reset_index(), f"ufs_{ind}_{LOCAL_ID}.csv")

# ==============================================================================================
# Aba 2 (continuação) · evolução no tempo
# ==============================================================================================
with abas[1]:
    st.divider()
    ind = ind_sel
    pergunta(f"{IND[ind]['curto']}: está melhorando?")
    fig = go.Figure()
    fim = []
    ref = BR[ind].to_dict()
    for r in REGIOES:
        dest = (r == REG_R) and not UF_R
        cor = LARANJA if dest else (AZUL_MEDIO if r == REG_R else CINZA)
        s = linha(fig, uf[(uf["nivel"] == "Região") & (uf["UF"] == r)].rename(columns={ind: "valor"}), r, cor,
                  4 if dest else (2.5 if r == REG_R else 1.8), "dash" if (r == REG_R and UF_R) else "solid", ref=ref)
        fim.append((r, s.get(2024), LARANJA if dest else (AZUL_MEDIO if r == REG_R else CINZA_ESC), dest or r == REG_R))
    if UF_R:
        s = linha(fig, uf[uf["UF"] == UF_R].rename(columns={ind: "valor"}), UF_R, LARANJA, 4, ref=ref)
        fim.append((UF_NOME[UF_R][0], s.get(2024), LARANJA, True))
    s = linha(fig, BR.reset_index().rename(columns={ind: "valor"}), "Brasil", AZUL, 4.5)
    fim.append(("Brasil", s.get(2024), AZUL, True))
    if IND[ind]["meta"]:
        fig.add_hline(y=IND[ind]["meta"], line_dash="dash", line_color=CINZA_ESC,
                      annotation_text=f"Meta 2033: {IND[ind]['meta']:.0f}%", annotation_position="top left")
    serie_temporal(fig)
    rotulos_fim(fig, fim)
    d_br = BR.loc[2021, ind] - BR.loc[2017, ind]
    if LOCAL_ID == "BR":
        acao = f"{IND[ind]['curto']} no Brasil: {pp(d_br)} de 2017 a 2021 e {pp(BR.loc[2024, ind] - BR.loc[2023, ind])} de 2023 a 2024"
    else:
        d_l = LOC.loc[2021, ind] - LOC.loc[2017, ind]
        melhor_que = (d_l > d_br) if IND[ind]["melhor"] == "maior" else (d_l < d_br)
        acao = (f"{IND[ind]['curto']} {LOCAL_PREP}: {pp(d_l)} de 2017 a 2021, "
                f"{'melhor' if melhor_que else 'pior'} que o Brasil ({pp(d_br)})")
    fig.update_layout(title=titulo(acao, "% · regiões em cinza, Brasil em azul, filtro em laranja"), height=500)
    grafico(fig)

    r24 = uf[(uf["nivel"] == "Região") & (uf["ano"] == 2024)].set_index("UF")[ind]
    melhor = r24.idxmax() if IND[ind]["melhor"] == "maior" else r24.idxmin()
    pior = r24.idxmin() if IND[ind]["melhor"] == "maior" else r24.idxmax()
    itens = [f"Em 2024, a melhor região é o <b>{melhor}</b> ({fmt(r24[melhor])}%) e a pior, o <b>{pior}</b> "
             f"({fmt(r24[pior])}%): {fmt(abs(r24[melhor] - r24[pior]))} pontos de distância."]
    if LOCAL_ID != "BR":
        itens.append(f"{LOCAL_NOME}: {fmt(LOC.loc[2024, ind])}% em 2024, {pp(LOC.loc[2024, ind] - BR.loc[2024, ind])} "
                     "em relação ao Brasil.")
    if IND[ind]["meta"]:
        na_meta = [r for r in REGIOES if r24[r] >= IND[ind]["meta"]]
        itens.append(f"Regiões na meta de {IND[ind]['meta']:.0f}%: <b>{', '.join(na_meta) if na_meta else 'nenhuma'}</b>.")
    aprender(itens)

    tab = (uf[uf["nivel"].isin(["Brasil", "Região"])].pivot(index="UF", columns="ano", values=ind)
           .reindex(["BR"] + REGIOES).rename(index={"BR": "Brasil"}))
    tab["Δ 2017–2021"] = tab[2021] - tab[2017]
    tab["Δ 2023–2024"] = tab[2024] - tab[2023]
    with st.expander("Tabela: Brasil e Regiões, Ano a Ano"):
        tabela(tab.style.format("{:.1f}", na_rep="..."))
        baixar(tab.reset_index().rename(columns={"UF": "local"}), f"regioes_{ind}.csv")
    st.divider()
    pergunta("Comparar no Tempo", muda=False)
    opcoes_cmp = ["Brasil"] + REGIOES + UFS
    padrao_cmp = ["Brasil"] + ([REG_R] if REG_R else []) + ([UF_R] if UF_R else [])
    with caixa():
        kw = dict(default=padrao_cmp, key=f"cmp_{LOCAL_ID}",
                  format_func=lambda o: o if o in ["Brasil"] + REGIOES else f"{o} · {UF_NOME[o][0]}",
                  help="Escolha até 5 itens entre Brasil, regiões e UFs. Vale só para o gráfico abaixo.")
        try:
            cmp_sel = st.multiselect(f"📊 Comparar {IND[ind]['curto'].lower()} entre (até 5)", opcoes_cmp,
                                     max_selections=5, **kw)
        except TypeError:
            cmp_sel = st.multiselect(f"📊 Comparar {IND[ind]['curto'].lower()} entre (até 5)", opcoes_cmp, **kw)[:5]
    if cmp_sel:
        CMP_CORES = [AZUL, LARANJA, "#8f6b4a", "#2f7a7a", "#7a5aa0"]
        fig = go.Figure()
        fim, var, de_ = [], {}, {}
        for k_, o in enumerate(cmp_sel):
            base = uf[uf["UF"] == ("BR" if o == "Brasil" else o)]
            rot = o if o in ["Brasil"] + REGIOES else UF_NOME[o][0]
            s = linha(fig, base.rename(columns={ind: "valor"}), rot, CMP_CORES[k_], 4 if k_ == 0 else 3,
                      ref=BR[ind].to_dict() if o != "Brasil" else None)
            fim.append((rot, s.get(2024), CMP_CORES[k_], True))
            de_[rot] = (f"do {rot}" if o in ["Brasil"] + REGIOES else
                        {"no": "do", "na": "da", "em": "de"}[UF_NOME[o][1]] + " " + rot)
            if pd.notna(s.get(2021)) and pd.notna(s.get(2017)):
                var[rot] = s.get(2021) - s.get(2017)
        if IND[ind]["meta"]:
            fig.add_hline(y=IND[ind]["meta"], line_dash="dash", line_color=CINZA_ESC,
                          annotation_text=f"Meta 2033: {IND[ind]['meta']:.0f}%", annotation_position="top left")
        serie_temporal(fig)
        rotulos_fim(fig, fim)
        if len(var) > 1:
            asc = IND[ind]["melhor"] == "maior"
            mais = max(var, key=var.get) if asc else min(var, key=var.get)
            menos = min(var, key=var.get) if asc else max(var, key=var.get)
            acao_c = (f"De 2017 a 2021, a melhor evolução foi {de_[mais]} ({pp(var[mais])}) e a pior, "
                      f"{de_[menos]} ({pp(var[menos])})")
        else:
            acao_c = f"{IND[ind]['curto']}: {', '.join(r for r, *_ in fim)}"
        fig.update_layout(height=460, title=titulo(acao_c, f"{IND[ind]['nome']} · % · escolha os itens acima"))
        grafico(fig)
        alerta = saltos(ind, [o for o in cmp_sel if o in UFS])
        if alerta:
            st.warning("⚠️ **Variação anual acima de 10 p.p. dentro do mesmo sistema:** " +
                       "; ".join(f"{u} {a0}→{a1}: {pp(v)}" for u, a0, a1, v in alerta) +
                       ". Saltos assim raramente são obras. Em geral vêm de revisões de cadastro, da troca para a "
                       "população do Censo (2021→2022) ou de baixa cobertura da pesquisa.")
    else:
        st.caption("Escolha pelo menos um item para montar a comparação.")
    nota("Como Ler a Série", SERIE_ITENS)

# ==============================================================================================
# Aba 3 · Municípios — que tipos de município existem e como o meu se compara?
# ==============================================================================================
with abas[2]:
    barra_filtro("mun", nota="o indicador muda só o gráfico do município, mais abaixo")
    pergunta("Que tipos de município existem?")
    G = grupos[grupos["UF"].isin(UFS_R)]
    descr = G.groupby("grupo").agg(n=("cod6", "size"), pop=("populacao", "sum"), agua=("agua", "median"),
                                   esgoto=("esgoto", "median"), perdas=("perdas", "median"),
                                   sem=("sem_rede_declarada", "mean")).reindex([1, 2, 3])
    textos = {1: "Água e esgoto altos, perdas baixas.", 2: "Água intermediária, quase sempre sem rede de esgoto, perdas baixas.",
              3: "Menor atendimento de água, sem rede de esgoto e perdas altas."}
    for col, k in zip(st.columns(3), [1, 2, 3]):
        r = descr.loc[k]
        if pd.isna(r["n"]):
            col.markdown(f"<div class='cartao' style='border-top:5px solid {COR_GRUPO[k]}'><b>{NOME_GRUPO[k]}</b><br>"
                         f"<span class='sub'>Nenhum município deste grupo {LOCAL_PREP}.</span></div>", unsafe_allow_html=True)
            continue
        col.markdown(f"""<div class="cartao" style="border-top:5px solid {COR_GRUPO[k]}">
<b>{NOME_GRUPO[k]}</b><br><span class="sub">{textos[k]}</span><br><br>
<span class="num"><b>{fmt(r['n'], 0)}</b> municípios ({fmt(r['n'] / len(G) * 100, 0)}% {LOCAL_PREP}) · <b>{fmt(r['pop'] / 1e6)}</b> mi hab.<br>
água {fmt(r['agua'])}% · esgoto {fmt(r['esgoto'])}% · perdas {fmt(r['perdas'])}% · {fmt(r['sem'] * 100, 0)}% sem rede de esgoto</span>
</div>""", unsafe_allow_html=True)
    with st.expander("ℹ️ Como Ler os Grupos e Por que K = 3"):
        st.markdown("A silhueta de **K = 2** (0,358) e a de **K = 3** (0,357) praticamente empatam, e o índice de "
                    "Davies-Bouldin é até um pouco pior em K = 3. Escolheu-se K = 3 pela interpretação: o terceiro grupo "
                    "separa, entre os municípios sem rede de esgoto, os que **perdem muita água**. Os grupos são estáveis "
                    "(ARI mínimo de 0,99 com 10 sementes). Silhueta em torno de 0,36 indica estrutura moderada: os "
                    "municípios formam um contínuo. Sem rede pública declarada, o esgoto entra como zero. Fossas sépticas "
                    "não são medidas.")
        fig = go.Figure(go.Scatter(x=km["K"], y=km["silhueta"], mode="lines+markers", line=dict(color=AZUL, width=3),
                                   hovertemplate="K = %{x}: silhueta %{y:.3f}<extra></extra>"))
        fig.add_vline(x=3, line_dash="dot", line_color=LARANJA, annotation_text="K Escolhido")
        fig.update_layout(height=280, xaxis_title="K (Número de Grupos)", yaxis_title="Silhueta Média",
                          title=titulo("Silhueta: K = 2 e K = 3 empatam", "maior é melhor"))
        grafico(fig)

    pergunta("Como os municípios se distribuem?")
    ex, ey = "esgoto", "perdas"                      # par que melhor separa os 3 grupos
    cmap = {NOME_GRUPO[k]: COR_GRUPO[k] for k in NOME_GRUPO}
    fig = px.scatter(G.sort_values("grupo"), x=ex, y=ey, color="grupo_nome",
                     hover_name="municipio", hover_data={"UF": True, "agua": ":.1f", "esgoto": ":.1f", "perdas": ":.1f",
                                                         "grupo_nome": False},
                     color_discrete_map=cmap, opacity=.6, category_orders={"grupo_nome": list(NOME_GRUPO.values())},
                     labels={"agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)", "UF": "UF"})
    fig.update_traces(marker=dict(size=6))
    n1 = descr.loc[1, "n"] if pd.notna(descr.loc[1, "n"]) else 0
    p1 = descr.loc[1, "pop"] / descr["pop"].sum() * 100 if descr["pop"].sum() else np.nan
    fig.update_layout(height=520, xaxis_title=f"{nome(ex)} (%)", yaxis_title=f"{nome(ey)} (%)", showlegend=True,
                      xaxis_range=[-3, 103], yaxis_range=[-3, 103],
                      title=titulo(f"{fmt(n1 / max(len(G), 1) * 100, 0)}% dos municípios {LOCAL_PREP} estão no grupo atendido, "
                                   f"com {fmt(p1, 0)}% da população", f"{len(G):,} municípios em 2024".replace(",", ".")))
    grafico(fig)
    g3 = G[G["grupo"] == 3].groupby("UF" if REG_R else "regiao").size()
    base3 = G.groupby("UF" if REG_R else "regiao").size()
    sh3 = (g3 / base3 * 100).dropna()
    st.caption("Clique num grupo da legenda para escondê-lo ou mostrá-lo. Clique duas vezes para ver só ele.")
    itens = ["Os grupos 2 e 3 ficam colados no esgoto zero (sem rede declarada). O que os separa é a eficiência, "
             "com a fronteira entre eles em torno de 40% de perdas."]
    if len(sh3) and not UF_R:
        itens.append(f"O grupo 3 (perdas altas) pesa mais {('em ' + sh3.idxmax()) if REG_R else PREP_REGIAO[sh3.idxmax()]}: "
                     f"{fmt(sh3.max(), 0)}% dos municípios.")
    itens.append(f"O grupo atendido reúne {fmt(p1, 0)}% da população {LOCAL_PREP} em "
                 f"{fmt(n1 / max(len(G), 1) * 100, 0)}% dos municípios: atendimento concentrado nas cidades maiores.")
    aprender(itens)

    pergunta("Onde está cada perfil?")
    dim = "UF" if REG_R else "regiao"
    ordem_dim = UFS_R if REG_R else REGIOES
    dist = (pd.crosstab(G[dim], G["grupo"], normalize="index") * 100).reindex(ordem_dim).dropna(how="all")
    fig = go.Figure()
    for k in [1, 2, 3]:
        if k in dist.columns:
            fig.add_trace(go.Bar(y=dist.index, x=dist[k], name=NOME_GRUPO[k], orientation="h",
                                 marker_color=COR_GRUPO[k],
                                 hovertemplate=f"%{{y}} · grupo {k}: %{{x:.0f}}% dos municípios<extra></extra>"))
    fig.update_layout(barmode="stack", height=max(300, 34 * len(dist) + 120), xaxis_title="% dos Municípios",
                      showlegend=True, xaxis_range=[0, 100],
                      title=titulo("Distribuição dos perfis " + ("por UF" if REG_R else "por região"), "% dos municípios"))
    grafico(fig)
    with st.expander("Evolução das Perdas por Perfil (Medianas, 2017–2024)"):
        ind_e = "perdas"
        ev = serie[serie["cod6"].isin(G["cod6"])].dropna(subset=["grupo"]).groupby(["grupo", "ano"])[ind_e].median().reset_index()
        fig = go.Figure()
        fim = []
        for k in [1, 2, 3]:
            s = linha(fig, ev[ev["grupo"] == k].rename(columns={ind_e: "valor"}), f"Grupo {k}", COR_GRUPO[k], 3)
            fim.append((f"Grupo {k}", s.get(2024), COR_GRUPO[k], True))
        serie_temporal(fig, censo=False)
        rotulos_fim(fig, fim)
        fig.update_layout(height=380, title=titulo("Perdas na distribuição: mediana por perfil", "% da água produzida"))
        grafico(fig)
    with st.expander("Tabela dos Municípios e Download"):
        tt = G[["municipio", "UF", "agua", "esgoto", "perdas", "grupo_nome"]].rename(columns={
            "municipio": "Município", "agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)", "grupo_nome": "Perfil"})
        tabela(tt.sort_values(["UF", "Município"]), hide_index=True)
        baixar(tt, f"perfis_{LOCAL_ID}.csv")

# ==============================================================================================
# Aba 3 (continuação) · busca do município
# ==============================================================================================
with abas[2]:
    st.divider()
    ind = ind_sel
    lista = nomes[nomes["UF"].isin(UFS_R)].sort_values(["municipio", "UF"])
    rotulo_mun = lambda c: f"{lista.loc[c, 'municipio']} ({lista.loc[c, 'UF']})"
    pergunta("Como os municípios se comparam?")
    with caixa():
        kw = dict(format_func=rotulo_mun, key=f"mun_{LOCAL_ID}", placeholder="Todos (município típico do filtro)",
                  help="Digite o nome para buscar. Vazio = Todos: mostra a mediana dos municípios do filtro. "
                       "Escolha até 5 municípios para comparar.")
        try:
            escolhidos = st.multiselect("🏙️ Municípios (até 5)", lista.index.tolist(), max_selections=5, **kw)
        except TypeError:
            escolhidos = st.multiselect("🏙️ Municípios (até 5)", lista.index.tolist(), **kw)[:5]
    MUN_CORES = [LARANJA, "#8f6b4a", "#2f7a7a", "#7a5aa0", "#5d6d7e"]
    med_br = painel.groupby("ano")[ind].median()
    painel_r = painel[painel["UF"].isin(UFS_R)]
    n_r = painel_r.loc[painel_r["ano"] == 2024, "cod6"].nunique()

    if not escolhidos:
        # ---- Todos: retrato do município típico (mediana) do filtro
        med24 = painel_r[painel_r["ano"] == 2024][list(IND)].median()
        br24 = painel[painel["ano"] == 2024][list(IND)].median()
        for col, c in zip(st.columns(4), IND):
            col.metric(f"{IND[c]['curto']} · Mediana, 2024", pct(med24[c]),
                       delta(med24[c] - br24[c], sufixo=" vs mediana do Brasil") if LOCAL_ID != "BR" else None,
                       delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                       help="Mediana dos municípios do filtro (cada município pesa igual).")
        col_c = st.columns(1)[0]
        col_c.caption(f"Município típico {LOCAL_PREP}: mediana de {n_r:,} municípios do painel fixo.".replace(",", "."))
        fig = go.Figure()
        fim = []
        if LOCAL_ID != "BR":
            s = linha(fig, painel_r.groupby("ano")[ind].median().reset_index().rename(columns={ind: "valor"}),
                      f"Mediana {LOCAL_NOME}", LARANJA, 4, ref=med_br.to_dict())
            fim.append((f"Mediana {LOCAL_NOME}", s.get(2024), LARANJA, True))
        s = linha(fig, med_br.reset_index().rename(columns={ind: "valor"}), "Mediana Brasil",
                  AZUL if LOCAL_ID != "BR" else LARANJA, 3 if LOCAL_ID != "BR" else 4, "dash" if LOCAL_ID != "BR" else "solid")
        fim.append(("Mediana Brasil", s.get(2024), AZUL if LOCAL_ID != "BR" else LARANJA, True))
        v_l, v_b = med24[ind], br24[ind]
        if LOCAL_ID != "BR" and pd.notna(v_l) and pd.notna(v_b):
            acima = v_l >= v_b
            bom = acima if IND[ind]["melhor"] == "maior" else not acima
            acao = (f"Município típico {LOCAL_PREP}: {IND[ind]['curto'].lower()} em {fmt(v_l)}% em 2024, "
                    f"{'melhor' if bom else 'pior'} que o do Brasil ({fmt(v_b)}%)")
        else:
            acao = f"Município típico do Brasil: {IND[ind]['curto'].lower()} em {fmt(v_b)}% em 2024"
        subt = "Mediana dos municípios do painel fixo · escolha municípios acima para compará-los"
    else:
        # ---- Até 5 municípios, contra a mediana da UF (ou do filtro) e a do Brasil
        ufs_esc = sorted({lista.loc[c, "UF"] for c in escolhidos})
        uf_ref = ufs_esc[0] if len(ufs_esc) == 1 else None
        selos = []
        for k_, c in enumerate(escolhidos):
            g = grupos[grupos["cod6"] == c]
            gnum = int(g["grupo"].iloc[0]) if len(g) else None
            cor_p = COR_GRUPO.get(gnum, CINZA_ESC)
            selos.append(f"<span style='color:{MUN_CORES[k_]};font-weight:700'>● {rotulo_mun(c)}</span> "
                         f"<span style='font-size:.8rem;color:{cor_p};border:1px solid {cor_p};border-radius:999px;"
                         f"padding:1px 8px;margin-right:14px'>Perfil 2024: {NOME_GRUPO[gnum] if gnum else 'Sem Dados Suficientes'}</span>")
        st.markdown("<div style='line-height:2.1'>" + " ".join(selos) + "</div>", unsafe_allow_html=True)
        c0 = escolhidos[0]
        m0 = serie[serie["cod6"] == c0].sort_values("ano")
        ano_ult = int(m0["ano"].max()) if len(m0) else 2024
        ult = m0[m0["ano"] == ano_ult]
        uf0 = lista.loc[c0, "UF"]
        med_uf = painel[(painel["UF"] == uf0) & (painel["ano"] == ano_ult)][list(IND)].median()
        for col, c in zip(st.columns(4), IND):
            v = ult[c].iloc[0] if len(ult) else np.nan
            col.metric(f"{IND[c]['curto']}, {ano_ult}", pct(v),
                       delta(v - med_uf[c], sufixo=f" vs mediana de {uf0}") if pd.notna(v) else None,
                       delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                       help="% da população do município. Comparação com a mediana dos municípios da UF.")
            if IND[c]["meta"] and pd.notna(v):
                col.caption(f"Meta {IND[c]['meta']:.0f}% · distância {pp(v - IND[c]['meta'])}")
        if len(escolhidos) > 1:
            st.caption(f"Os números acima são de {lista.loc[c0, 'municipio']}, o primeiro município escolhido.")
        fig = go.Figure()
        fim = []
        base_ref = painel[painel["UF"] == uf_ref] if uf_ref else painel_r
        rot_ref = f"Mediana {uf_ref}" if uf_ref else f"Mediana {LOCAL_NOME}"
        refs = [(rot_ref, base_ref, AZUL, 3, "solid")]
        if rot_ref != "Mediana Brasil":
            refs.append(("Mediana Brasil", painel, CINZA_ESC, 2, "dash"))
        for rot, base, cor, larg, traco in refs:
            med = base.groupby("ano")[ind].median().reset_index().rename(columns={ind: "valor"})
            s = linha(fig, med, rot, cor, larg, traco)
            fim.append((rot, s.get(2024), cor, False))
        vals = {}
        for k_, c in enumerate(escolhidos):
            mm = serie[serie["cod6"] == c].sort_values("ano")
            s = linha(fig, mm.rename(columns={ind: "valor"}), lista.loc[c, "municipio"], MUN_CORES[k_], 4 if k_ == 0 else 3,
                      ref=med_br.to_dict())
            fim.append((lista.loc[c, "municipio"], s.get(2024), MUN_CORES[k_], True))
            vals[lista.loc[c, "municipio"]] = s.get(2024)
            if ind in ("esgoto", "tratamento") and mm[ind].isna().all():
                st.info(f"{rotulo_mun(c)} não declara rede pública de esgoto em nenhum ano da série "
                        "(fossas sépticas não são medidas).")
        v_ref = base_ref[base_ref["ano"] == 2024][ind].median()
        ref_txt = (f"da mediana de {uf_ref}" if uf_ref else "da mediana do Brasil" if LOCAL_ID == "BR" else
                   "da mediana " + {"no": "do", "na": "da", "em": "de"}[LOCAL_PREP.split()[0]] + LOCAL_PREP[LOCAL_PREP.index(" "):])
        vv = {k: v for k, v in vals.items() if pd.notna(v)}
        if len(escolhidos) == 1 and vv:
            nm, v_m = next(iter(vv.items()))
            acima = v_m >= v_ref
            bom = acima if IND[ind]["melhor"] == "maior" else not acima
            acao = (f"{nm}: {IND[ind]['curto'].lower()} {'acima' if acima else 'abaixo'} {ref_txt} "
                    f"em 2024 ({pp(v_m - v_ref)}), {'melhor' if bom else 'pior'} que o município típico")
        elif len(vv) > 1:
            asc = IND[ind]["melhor"] == "maior"
            melhor = max(vv, key=vv.get) if asc else min(vv, key=vv.get)
            pior = min(vv, key=vv.get) if asc else max(vv, key=vv.get)
            acao = (f"{IND[ind]['curto']} em 2024: melhor {melhor} ({fmt(vv[melhor])}%), pior {pior} "
                    f"({fmt(vv[pior])}%)")
        else:
            acao = f"{IND[ind]['curto']}: sem dado em 2024 para os municípios escolhidos"
        subt = "% da população do município · medianas no painel fixo"
    serie_temporal(fig, censo=False)
    rotulos_fim(fig, fim)
    fig.update_layout(height=460, title=titulo(acao, subt))
    grafico(fig)
    nota("Como Ler as Medianas", [
        f"<b>Painel fixo:</b> as medianas usam só os municípios presentes em todos os anos de cada sistema "
        f"({painel.loc[painel['ano'] == 2017, 'cod6'].nunique():,} no SNIS e "
        f"{painel.loc[painel['ano'] == 2024, 'cod6'].nunique():,} no SINISA).".replace(",", "."),
        "<b>Mediana menor que o valor da UF:</b> a mediana trata cada município como uma unidade. O valor da UF "
        "pondera pela população, e as cidades grandes costumam ser mais bem atendidas.",
    ])
    with st.expander(f"Todos os Municípios {LOCAL_PREP} em 2024"):
        t = grupos[grupos["UF"].isin(UFS_R)][["municipio", "UF", "agua", "esgoto", "perdas", "tratamento", "grupo_nome"]]
        t = t.rename(columns={"municipio": "Município", "agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)",
                              "tratamento": "Tratamento (%)", "grupo_nome": "Perfil"}).sort_values(["Município", "UF"])
        tabela(t, hide_index=True)
        baixar(t, f"municipios_{LOCAL_ID}.csv")

# ==============================================================================================
# Aba 4 · Resíduos e drenagem — e os outros componentes?
# ==============================================================================================
with abas[3]:
    rot_rd = {"coleta": "Coleta de Resíduos", "mun_inadequada_100_pct": "Disposição 100% Inadequada",
              "rede_pluvial_mediana": "Vias com Rede Pluvial"}
    barra_filtro("res", indicador=False, nota="resíduos e drenagem têm indicadores próprios")
    pergunta("Como estão os outros componentes? (2024)")
    if LOCAL_ID == "BR":
        d = rd_uf[rd_uf["UF"] == "BR"]
    elif UF_R:
        d = rd_uf[rd_uf["UF"] == UF_R]
    else:
        d = rd_reg[rd_reg["UF"] == REG_R]
    d = d.sort_values("ano").set_index("ano")

    def val(c, a):
        return d[c].get(a, np.nan)
    k1, k2, k3 = st.columns(3)
    k1.metric("Coleta de Resíduos, 2024", pct(val('coleta', 2024)),
              delta(val("coleta", 2024) - val("coleta", 2023), sufixo=" em 2023–2024"),
              help="% da população com coleta de resíduos domiciliares (ponderado pela população)")
    k2.metric("Municípios com Disposição 100% Inadequada", pct(val('mun_inadequada_100_pct', 2024)),
              delta(val("mun_inadequada_100_pct", 2024) - val("mun_inadequada_100_pct", 2023), sufixo=" em 2023–2024"),
              delta_color="inverse", help="Só medido no SINISA (2023–2024)")
    k3.metric("Vias com Rede Pluvial (Mediana), 2024", pct(val('rede_pluvial_mediana', 2024)),
              delta(val("rede_pluvial_mediana", 2024) - val("rede_pluvial_mediana", 2023), sufixo=" em 2023–2024"))

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for c, rot, cor, larg in [("coleta", "Coleta de Resíduos", AZUL, 4), ("pavimentacao_mediana", "Vias Pavimentadas", CINZA_ESC, 2.5),
                              ("rede_pluvial_mediana", "Rede Pluvial", LARANJA, 4)]:
        s = linha(fig, d.reset_index().rename(columns={c: "valor"}), rot, cor, larg)
        fim.append((rot, s.get(2024), cor, larg > 3))
    serie_temporal(fig, censo=False)
    rotulos_fim(fig, fim)
    fig.update_layout(height=440, title=titulo(
        f"{LOCAL_NOME}: coleta de resíduos em {fmt(val('coleta', 2024), 0)}%, mas rede pluvial em só "
        f"{fmt(val('rede_pluvial_mediana', 2024), 0)}% das vias", "% · coleta ponderada pela população · drenagem pela mediana dos municípios"))
    grafico(fig)
    ina23, ina24 = val("mun_inadequada_100_pct", 2023), val("mun_inadequada_100_pct", 2024)
    aprender([f"A coleta de resíduos alcança {fmt(val('coleta', 2024), 0)}% da população {LOCAL_PREP}: é o componente mais "
              "próximo da universalização.",
              f"A drenagem é o mais atrasado: na mediana, {fmt(val('rede_pluvial_mediana', 2024), 0)}% das vias urbanas têm "
              "rede pluvial.",
              f"Municípios com disposição 100% inadequada: {fmt(ina23)}% em 2023 e {fmt(ina24)}% em 2024 "
              "(indicador só existe no SINISA)."])
    st.caption("Agregados sobre os municípios que responderam em cada ano, cujo número cresce ao longo da série.")

    pergunta("Quem precisa de atenção?")
    r24 = rd_uf[(rd_uf["ano"] == 2024) & rd_uf["UF"].isin([u for u in UFS if (REG_R is None or REGIAO_DA_UF[u] == REG_R)])].copy()
    for col, ind_rd in zip(st.columns(2), ["coleta", "rede_pluvial_mediana"]):
        rr = r24.dropna(subset=[ind_rd]).sort_values(ind_rd)
        fig = go.Figure(go.Bar(x=rr[ind_rd], y=rr["UF"], orientation="h",
                               marker_color=[LARANJA if u == UF_R else AZUL_MEDIO for u in rr["UF"]],
                               text=rr[ind_rd].map(fmt), textposition="outside", cliponaxis=False,
                               hovertemplate="<b>%{y}</b>: %{x:.1f}%<extra></extra>"))
        fig.update_layout(height=max(360, 26 * len(rr) + 130), xaxis_title="%", yaxis_title="", xaxis_range=[0, 118],
                          showlegend=False,
                          title=titulo(f"{rot_rd[ind_rd]} por UF, 2024",
                                       "melhor no topo" + (" · laranja = UF do filtro" if UF_R else "")),
                          margin=dict(l=10, r=30, t=70, b=10))
        with col:
            grafico(fig)
    baixar(r24[["UF", "coleta", "mun_inadequada_100_pct", "rede_pluvial_mediana"]], f"residuos_{LOCAL_ID}.csv")

# ==============================================================================================
# Aba 5 · Metas 2033 — vamos chegar lá?
# ==============================================================================================
with abas[4]:
    barra_filtro("met", opcoes_ind=["agua", "esgoto"], nota="metas de 2033 só existem para água e esgoto")
    ind_s = ind_sel if ind_sel in ("agua", "esgoto") else "esgoto"
    nota("📌 Cenário, não Previsão", [
        "<b>Como é feita:</b> aplica ao valor de 2024 o ritmo de 2017–2021 (reta de mínimos quadrados).",
        "<b>O que significa:</b> mostra o que acontece se o ritmo continuar igual. Na validação, a reta errou mais do "
        "que repetir o último valor, por isso não é uma previsão.",
    ])
    t = proj[(proj["indicador"] == ind_s) & proj["UF"].isin([u for u in UFS if REG_R is None or REGIAO_DA_UF[u] == REG_R])].copy()
    t["status"] = np.select([t["ano_projetado"] <= 2033, t["ano_projetado"] <= 2040], [3, 2], 1)
    t["Situação"] = t["status"].map({3: "🟢 Até 2033", 2: "🟡 Entre 2034 e 2040", 1: "🔴 Depois de 2040 ou sem Avanço"})
    cont = t["status"].value_counts()

    pergunta(f"Vamos chegar lá? ({len(t)} UFs{' do ' + REG_R if REG_R else ''})")
    k1, k2, k3 = st.columns(3)
    k1.metric("🟢 Atingem até 2033", plural(int(cont.get(3, 0)), "UF", "UFs"))
    k2.metric("🟡 Entre 2034 e 2040", plural(int(cont.get(2, 0)), "UF", "UFs"))
    k3.metric("🔴 Depois de 2040 ou sem Avanço", plural(int(cont.get(1, 0)), "UF", "UFs"))
    if ind_s == "agua" and "PI" in t["UF"].tolist():
        st.warning("⚠️ O **Piauí** aparece na meta de água por causa da baixa cobertura da pesquisa em 2024 (só 16% dos "
                   "municípios informaram). Na prática, nenhuma UF está no ritmo da meta de água.")

    tt = t.sort_values("ritmo_necessario")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_necessario"], name="Ritmo Necessário até 2033", orientation="h",
                         marker_color=AZUL_CLARO, hovertemplate="<b>%{y}</b> · necessário: %{x:.2f} p.p./ano<extra></extra>"))
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_observado"].clip(lower=0), name="Ritmo Observado 2017–2021",
                         orientation="h", width=.45, marker_color=[LARANJA if u == UF_R else AZUL for u in tt["UF"]],
                         hovertemplate="<b>%{y}</b> · observado: %{x:.2f} p.p./ano<extra></extra>"))
    limite = tt[(tt["status"] == 3) & ((tt["ritmo_observado"] - tt["ritmo_necessario"]).abs() < 0.3) & (tt["ritmo_necessario"] > 0)]
    fig.update_layout(barmode="overlay", height=max(320, 26 * len(tt) + 140), xaxis_title="Pontos Percentuais por Ano",
                      yaxis_title="", showlegend=True,
                      title=titulo(f"Na maioria das UFs, o ritmo necessário é várias vezes o observado",
                                   "barra escura alcança a clara = UF no ritmo da meta"))
    grafico(fig)
    gapmax = tt.assign(r=tt["ritmo_necessario"] - tt["ritmo_observado"].clip(lower=0)).sort_values("r").iloc[-1]
    itens = [f"{plural(int(cont.get(3, 0)), 'UF chega', 'UFs chegam')} à meta até 2033 no ritmo observado."]
    if len(limite):
        itens.append(f"No limite, chegam exatamente em 2033 e qualquer desaceleração as tira da meta: <b>{', '.join(limite['UF'])}</b>.")
    itens.append(f"Maior distância: <b>{gapmax['UF']}</b>, que precisaria de {fmt(gapmax['ritmo_necessario'], 2)} p.p./ano e "
                 f"avançou {fmt(max(gapmax['ritmo_observado'], 0), 2)}.")
    aprender(itens)

    pergunta("Simulador: e se o ritmo mudar?")
    with caixa():
        c1, c2 = st.columns([1, 2])
        agregado = REG_R if REG_R else "Brasil"                                  # "Todas" = região do filtro ou Brasil
        if UF_R:
            uf_s = UF_R
            c1.markdown(f"<div style='padding-top:.5rem'>UF do filtro:<br><b>{UF_R} · {UF_NOME[UF_R][0]}</b></div>",
                        unsafe_allow_html=True)
        else:
            uf_s = c1.selectbox("UF", ["Todas"] + t["UF"].tolist(), key=f"sim_uf_{REG_R}",
                                format_func=lambda u: f"Todas ({agregado})" if u == "Todas" else f"{u} · {UF_NOME[u][0]}")
        if uf_s == "Todas":
            id_s = REG_R if REG_R else "BR"
            nome_s = agregado
            serie_s = uf[uf["UF"] == id_s].set_index("ano")[ind_s]
            trecho = serie_s.loc[2017:2021].dropna()
            meta_s = IND[ind_s]["meta"]
            p = {"meta": meta_s, "valor_2024": serie_s.loc[2024],
                 "ritmo_observado": float(np.polyfit(trecho.index, trecho.values, 1)[0]),
                 "ritmo_necessario": max((meta_s - serie_s.loc[2024]) / (2033 - 2024), 0.0)}
        else:
            id_s, nome_s = uf_s, UF_NOME[uf_s][0]
            p = t[t["UF"] == uf_s].iloc[0]
        opcoes = {"Observado 2017–2021": max(p["ritmo_observado"], 0.0), "Necessário para a Meta": p["ritmo_necessario"],
                  "Personalizado": None}
        escolha = c2.radio("🎯 Ritmo da Simulação", list(opcoes), horizontal=True, key="ritmo_sim")
        ritmo = (st.slider("Ritmo Anual (p.p. por Ano)", 0.0, 10.0, float(round(max(p["ritmo_observado"], 0.0), 1)), 0.1,
                           key=f"ritmo_custom_{id_s}") if escolha == "Personalizado" else float(opcoes[escolha]))
    meta, y24 = p["meta"], p["valor_2024"]
    anos_p = np.arange(2024, 2034)
    proj_v = np.minimum(y24 + ritmo * (anos_p - 2024), 100)
    if y24 >= meta:
        ano_meta = "já atingiu a meta"
    elif ritmo > 0:
        a = 2024 + (meta - y24) / ritmo
        ano_meta = f"atinge a meta em {int(np.ceil(a))}" if a <= 2100 else "atinge a meta só depois de 2100"
    else:
        ano_meta = "não atinge a meta (ritmo zero)"
    k1, k2 = st.columns(2)
    k1.metric("Ritmo Simulado", f"{fmt(ritmo, 2)} p.p./ano")
    k2.metric("Ritmo Necessário até 2033", f"{fmt(p['ritmo_necessario'], 2)} p.p./ano")
    fig = go.Figure()
    linha(fig, uf[uf["UF"] == id_s].rename(columns={ind_s: "valor"}), f"{nome_s}, observado", AZUL, 4)
    fig.add_trace(go.Scatter(x=anos_p, y=proj_v, mode="lines+markers", line=dict(color=LARANJA, dash="dash", width=3),
                             hovertemplate="Simulação %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=anos_p, y=np.linspace(y24, max(meta, y24), len(anos_p)), mode="lines",
                             line=dict(color=CINZA_ESC, dash="dot", width=2), hovertemplate="Necessário %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=meta, line_dash="dash", line_color=CEREJA, annotation_text=f"Meta: {meta:.0f}%",
                  annotation_position="top left", annotation_font=dict(color=CEREJA))
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    rotulos_fim(fig, [("Simulação", proj_v[-1], LARANJA, True), ("Necessária", max(meta, y24), CINZA_ESC, False)], x=2033)
    fig.update_layout(height=440, yaxis_range=[0, 105], xaxis=dict(tickmode="linear", dtick=1, range=[2016.6, 2035.5]),
                      showlegend=False, yaxis_title="% da População",
                      title=titulo(f"{nome_s}: {fmt(proj_v[-1])}% em 2033 no ritmo escolhido, {ano_meta}",
                                   f"{IND[ind_s]['nome']} · azul = observado, laranja = simulação, pontilhado = trajetória necessária"))
    grafico(fig)
    with st.expander("Tabela das UFs"):
        tab = t.sort_values(["status", "valor_2024"], ascending=[False, False])[
            ["UF", "Situação", "valor_2024", "ritmo_observado", "ritmo_necessario", "ritmo_2023_2024", "ano_rotulo"]].rename(columns={
            "valor_2024": "Valor 2024 (%)", "ritmo_observado": "Ritmo 2017–2021", "ritmo_necessario": "Ritmo Necessário",
            "ritmo_2023_2024": "Variação 2023–2024", "ano_rotulo": "Ano Projetado da Meta"})
        tabela(tab.style.format({"Valor 2024 (%)": "{:.1f}", "Ritmo 2017–2021": "{:+.2f}", "Ritmo Necessário": "{:.2f}",
                                 "Variação 2023–2024": "{:+.1f}"}, na_rep="..."), hide_index=True)
        baixar(tab, f"metas_2033_{ind_s}_{LOCAL_ID}.csv")

# ==============================================================================================
# Rodapé · sobre os dados e limitações (antes ficavam na barra lateral)
# ==============================================================================================
st.markdown("<br>", unsafe_allow_html=True)
r1, r2 = st.columns(2)
with r1.expander("ⓘ Sobre os Dados"):
    st.markdown(f"""
<div class="numero-base">8 anos</div><div class="rotulo-base">2017–2024 · SNIS (2017–2022) e SINISA (2023–2024), Ministério das Cidades</div>
<div class="numero-base">27 UFs</div><div class="rotulo-base">26 Estados e o Distrito Federal</div>
<div class="numero-base">{len(universo):,}</div><div class="rotulo-base">Municípios na Base</div>
<div class="numero-base">{len(serie):,}</div><div class="rotulo-base">Registros Anuais de Água e Esgoto</div>
<div class="numero-base">647</div><div class="rotulo-base">Planilhas Originais Integradas</div>
""".replace(",", "."), unsafe_allow_html=True)
    st.markdown("**Metas de 2033** (Lei 14.026/2020): 99% da população com água e 90% com coleta e tratamento de esgoto.")
with r2.expander("⚠ Limitações"):
    st.markdown("- Dados autodeclarados pelos prestadores, sem auditoria.\n"
                "- Quebras de série em 2022 (Censo) e 2023 (SINISA).\n"
                "- Esgoto medido só como rede pública: fossas sépticas não entram.\n"
                "- Grupos do K-Means com estrutura moderada (silhueta 0,36).\n"
                "- Projeção é cenário, não previsão.\n"
                "- Investimento em valores correntes.")
st.caption("Projeto Integrador IV · IESB, 2026 · Eduardo Alves de Araújo · Dados: SNIS e SINISA (Ministério das Cidades)")
