"""
Dashboard — Evolução do saneamento básico dos estados e municípios brasileiros, 2017–2024
Projeto Integrador IV (P2) — IESB · Eduardo Alves de Araújo

Execução local:
    pip install -r requirements.txt
    streamlit run app.py

Os dados ficam na pasta `dados/`, ao lado deste arquivo. Eles são gerados pela Seção 8 do
notebook `saneamento_2017_2024.ipynb` (pasta `saida/`).

Identidade visual (regra 60-30-10):
    60% neutros (fundo, cartões, cinzas de contexto) · 30% azul (estrutura, série principal)
    · 10% laranja (destaque). Verde e vermelho ficam reservados para melhora/piora e meta.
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
st.set_page_config(page_title="Saneamento básico no Brasil, 2017–2024", page_icon="💧", layout="wide")

# ==============================================================================================
# 1. Identidade visual
# ==============================================================================================
FUNDO, CARTAO, BORDA = "#f4f6fa", "#ffffff", "#dfe3ea"            # 60% · neutros
CINZA, CINZA_ESC, TEXTO = "#b8bec8", "#6b7280", "#1f2937"
AZUL, AZUL_CLARO = "#2b5c8f", "#8fb0d3"                             # 30% · estrutura
LARANJA = "#d95f02"                                                 # 10% · destaque
VERDE, AMARELO, VERMELHO = "#2e9e5b", "#d9a400", "#c4423a"          # reservadas: status e meta
COR_GRUPO = {1: AZUL, 2: CINZA, 3: LARANJA}
ESCALA_AZUL = ["#eef3f9", "#c6d7ea", "#8fb0d3", "#4f7fb0", "#2b5c8f", "#173a5e"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, [data-testid="stMetric"] {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {FUNDO}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
h1 {{ font-weight: 700 !important; color: {TEXTO}; letter-spacing: -.5px; }}
h2, h3 {{ font-weight: 600 !important; color: {TEXTO}; }}
[data-testid="stMetricValue"], .num, table, [data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}
[data-testid="stMetric"] {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.06); transition: .2s ease; }}
[data-testid="stMetric"]:hover {{ transform: translateY(-3px); box-shadow: 0 8px 22px rgba(16,24,40,.10); }}
[data-testid="stMetricLabel"] {{ color: {CINZA_ESC}; }}
[data-testid="stMetricValue"] {{ color: {TEXTO}; font-weight: 700; }}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{ background: {CARTAO}; border-radius: 16px; padding: 8px;
    border: 1px solid {BORDA}; box-shadow: 0 4px 12px rgba(16,24,40,.05); }}
[data-testid="stExpander"] {{ background: {CARTAO}; border-radius: 12px; border: 1px solid {BORDA}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; background: {CARTAO}; padding: 6px; border-radius: 14px; border: 1px solid {BORDA}; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 10px; padding: 8px 14px; height: auto; }}
.stTabs [aria-selected="true"] {{ background: #e8f0fa; color: {AZUL}; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
[data-testid="stSidebar"] {{ background: {CARTAO}; border-right: 1px solid {BORDA}; }}
.cartao {{ background: {CARTAO}; border-radius: 16px; padding: 16px 20px; border: 1px solid {BORDA};
    box-shadow: 0 4px 12px rgba(16,24,40,.05); margin-bottom: 12px; }}
.pergunta {{ color: {AZUL}; font-weight: 600; font-size: .95rem; margin: .4rem 0 .2rem; }}
.mensagem {{ background: {CARTAO}; border-left: 6px solid {LARANJA}; border-radius: 0; padding: 14px 20px;
    font-size: 1.12rem; color: {TEXTO}; margin: .3rem 0 1rem; box-shadow: 0 4px 12px rgba(16,24,40,.05); }}
.aprender {{ background: #eef3f9; border-radius: 12px; padding: 12px 18px; margin: .4rem 0 1.2rem; color: #1e3a5f; }}
.aprender b {{ color: {AZUL}; }}
.aprender ul {{ margin: .3rem 0 0 1rem; padding: 0; }}
.selo {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .78rem; font-weight: 600; }}
.numero-base {{ font-size: 1.3rem; font-weight: 700; color: {AZUL}; line-height: 1.15; font-variant-numeric: tabular-nums; }}
.rotulo-base {{ font-size: .78rem; color: {CINZA_ESC}; margin-bottom: 8px; }}
</style>
""", unsafe_allow_html=True)

# ==============================================================================================
# 2. Definições e funções auxiliares
# ==============================================================================================
IND = {
    "agua": {"nome": "Atendimento de água", "curto": "Água", "meta": 99.0, "melhor": "maior"},
    "esgoto": {"nome": "Atendimento de esgoto", "curto": "Esgoto", "meta": 90.0, "melhor": "maior"},
    "tratamento": {"nome": "Esgoto tratado / água consumida", "curto": "Esgoto tratado", "meta": None, "melhor": "maior"},
    "perdas": {"nome": "Perdas na distribuição", "curto": "Perdas", "meta": None, "melhor": "menor"},
}
REGIOES = ["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]
ANOS = list(range(2017, 2025))
QUEBRA = 2022.5


def nome(c):
    return IND[c]["nome"]


def fmt(v, casas=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pp(v, casas=1):
    """Variação em pontos percentuais com sinal."""
    return "—" if pd.isna(v) else ("+" if v >= 0 else "−") + fmt(abs(v), casas) + " p.p."


def com_quebra(df, x="ano", y="valor"):
    """Insere um ponto vazio entre 2022 e 2023: a linha não liga os dois sistemas."""
    df = df.sort_values(x)
    return pd.concat([df[df[x] <= 2022][[x, y]], pd.DataFrame({x: [QUEBRA], y: [None]}),
                      df[df[x] >= 2023][[x, y]]], ignore_index=True)


def visual(fig, altura=None):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color="#374151"), title_font=dict(size=15, color=TEXTO),
                      legend=dict(orientation="h", yanchor="bottom", y=-0.28, xanchor="left", x=0, title_text=""),
                      hoverlabel=dict(bgcolor="white", font_size=12), margin=dict(l=10, r=10, t=50, b=10))
    if altura:
        fig.update_layout(height=altura)
    fig.update_xaxes(showgrid=False, linecolor=BORDA)
    fig.update_yaxes(gridcolor="#eef0f4", zeroline=False)
    return fig


def serie_temporal(fig, titulo_y="%", censo=True, y_max=100):
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    fig.add_annotation(x=QUEBRA, y=1.04, yref="paper", text="SNIS  |  SINISA", showarrow=False,
                       font=dict(size=11, color=CINZA_ESC))
    if censo:
        fig.add_annotation(x=2022, y=0.03, yref="paper", text="Censo 2022*", showarrow=False,
                           font=dict(size=10, color=CINZA_ESC), bgcolor="rgba(255,255,255,.85)")
    fig.update_xaxes(tickmode="array", tickvals=ANOS)
    fig.update_layout(yaxis_title=titulo_y, xaxis_title="", hovermode="x unified")
    if y_max:
        fig.update_yaxes(range=[0, y_max])
    return fig


def grafico(fig):
    visual(fig)
    try:
        st.plotly_chart(fig, width="stretch")
    except Exception:
        st.plotly_chart(fig, use_container_width=True)


def tabela(df, **kw):
    try:
        st.dataframe(df, width="stretch", **kw)
    except Exception:
        st.dataframe(df, use_container_width=True, **kw)


def baixar(df, arquivo, rotulo="⬇ Baixar este recorte (CSV)"):
    st.download_button(rotulo, df.to_csv(index=False).encode("utf-8-sig"), arquivo, "text/csv", key=f"dl_{arquivo}")


def pergunta(texto):
    st.markdown(f"<div class='pergunta'>{texto}</div>", unsafe_allow_html=True)


def aprender(itens):
    lis = "".join(f"<li>{i}</li>" for i in itens)
    st.markdown(f"<div class='aprender'><b>O que aprender com este gráfico</b><ul>{lis}</ul></div>",
                unsafe_allow_html=True)


NOTA_SERIE = ("**Como ler a série.** A linha é interrompida entre 2022 e 2023 porque o SINISA substituiu o SNIS e "
              "mudou o método de cálculo: a diferença entre esses anos não é evolução. *Em 2022 o SNIS passou a usar a "
              "população do Censo, o que altera os percentuais sem que haja obra. Por isso, **2017–2021** é o trecho mais "
              "limpo para medir a evolução no SNIS, e **2023–2024** no SINISA.")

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

    nomes = (serie.dropna(subset=["municipio"]).sort_values("ano").groupby("cod6")[["municipio", "UF", "regiao"]].last())
    serie = serie.drop(columns=["municipio"]).merge(nomes[["municipio"]], on="cod6", how="left")
    serie["municipio"] = serie["municipio"].fillna("Município " + serie["cod6"])

    # Painel fixo (como no notebook): municípios presentes em todos os anos de cada sistema
    def presentes(anos):
        return set.intersection(*[set(serie.loc[serie["ano"] == a, "cod6"]) for a in anos])
    serie["painel_fixo"] = ((serie["ano"] <= 2022) & serie["cod6"].isin(presentes(range(2017, 2023)))) | \
                           ((serie["ano"] >= 2023) & serie["cod6"].isin(presentes([2023, 2024])))

    # Cobertura da pesquisa: % dos municípios de cada UF com dado de água em cada ano
    universo = pd.Series(sorted(set(serie["cod6"]) | set(rd_mun["cod6"])))
    tot_uf = universo.map(dict(zip(nomes.index, nomes["UF"]))).fillna(
        universo.str[:2].map(dict(zip(serie["cod6"].str[:2], serie["UF"])))).value_counts()
    cob = (serie.dropna(subset=["agua"]).groupby(["UF", "ano"])["cod6"].nunique().unstack()
           .div(tot_uf, axis=0) * 100)
    return uf, serie, grupos, proj, km, rd_uf, rd_mun, nomes, cob, len(universo)


@st.cache_data(show_spinner=False, ttl=86400)
def carregar_geojson():
    """Contornos das UFs: arquivo local (dados/uf_brasil.geojson); se faltar, baixa do repositório público
    codeforamerica/click_that_hood e simplifica os contornos para o mapa abrir rápido."""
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
        novo = pts[::passo]
        if len(novo) < 4:
            novo = pts
        novo = [[round(x, 3), round(y, 3)] for x, y in novo]
        if novo[0] != novo[-1]:
            novo.append(novo[0])
        return novo

    for f in geo["features"]:
        g = f["geometry"]
        if g["type"] == "Polygon":
            g["coordinates"] = [anel(r) for r in g["coordinates"]]
        elif g["type"] == "MultiPolygon":
            g["coordinates"] = [[anel(r) for r in p] for p in g["coordinates"]]
    return geo


uf, serie, grupos, proj, km, rd_uf, rd_mun, nomes, cob_uf, n_universo = carregar()
painel = serie[serie["painel_fixo"]]
UFS = sorted(uf.loc[uf["nivel"] == "UF", "UF"].unique())
REGIAO_DA_UF = uf.loc[uf["nivel"] == "UF"].drop_duplicates("UF").set_index("UF")["regiao"].to_dict()
NOME_GRUPO = grupos.drop_duplicates("grupo").set_index("grupo")["grupo_nome"].sort_index().to_dict()
BR = uf[uf["nivel"] == "Brasil"].set_index("ano")
UF_LARGA = {c: uf[uf["nivel"] == "UF"].pivot(index="UF", columns="ano", values=c) for c in IND}


def saltos(ind, limite=10.0):
    """Variações anuais acima do limite dentro do mesmo sistema (ignora 2022→2023)."""
    larga, out = UF_LARGA[ind], []
    for a in [2017, 2018, 2019, 2020, 2021, 2023]:
        d = (larga[a + 1] - larga[a]).dropna()
        out += [(u, a, a + 1, v) for u, v in d[d.abs() > limite].items()]
    return out


# ==============================================================================================
# 4. Barra lateral: sobre os dados e destaques
# ==============================================================================================
with st.sidebar:
    st.markdown("## 💧 Saneamento básico no Brasil")
    st.caption("Estados e municípios, 2017–2024")
    st.markdown("**Destaque nos gráficos**")
    reg_dest = st.selectbox("Região em destaque", REGIOES, index=1, key="reg_dest")
    uf_dest = st.selectbox("UF em destaque", UFS, index=UFS.index("PE") if "PE" in UFS else 0, key="uf_dest")
    st.markdown(f"""
<div class="cartao">
<div class="rotulo-base" style="margin-bottom:10px"><b>Sobre os dados</b></div>
<div class="numero-base">8 anos</div><div class="rotulo-base">2017–2024</div>
<div class="numero-base">27 UFs</div><div class="rotulo-base">26 estados e o Distrito Federal</div>
<div class="numero-base">{n_universo:,}</div><div class="rotulo-base">municípios na base</div>
<div class="numero-base">{len(serie):,}</div><div class="rotulo-base">registros anuais de água e esgoto</div>
<div class="numero-base">647</div><div class="rotulo-base">planilhas originais integradas</div>
</div>""".replace(",", "."), unsafe_allow_html=True)
    st.markdown(
        f"**Fontes:** <span class='selo' style='background:#eef0f4;color:{CINZA_ESC}'>SNIS 2017–2022</span> "
        f"<span class='selo' style='background:#eef0f4;color:{CINZA_ESC}'>SINISA 2023–2024</span><br>"
        "Ministério das Cidades.", unsafe_allow_html=True)
    st.markdown("**Metas de 2033** (Lei 14.026/2020): 99% da população com água e 90% com coleta e "
                "tratamento de esgoto.")
    with st.expander("Limitações"):
        st.markdown("- Dados autodeclarados pelos prestadores, sem auditoria.\n"
                    "- Quebras de série em 2022 (Censo) e 2023 (SINISA).\n"
                    "- Esgoto medido só como rede pública: fossas sépticas não entram.\n"
                    "- Grupos do K-Means com estrutura moderada (silhueta 0,36).\n"
                    "- Projeção é cenário, não previsão.\n"
                    "- Investimento em valores correntes.")
    st.caption("Projeto Integrador IV — IESB, 2026 · Eduardo Alves de Araújo")

st.title("Evolução do saneamento básico no Brasil, 2017–2024")
st.caption("Água, esgoto, resíduos sólidos e drenagem urbana · estados e municípios · SNIS e SINISA")

abas = st.tabs(["🧭 Visão geral", "📈 Evolução", "🗺️ Estados", "🏙️ Municípios", "🧩 Perfis dos municípios",
                "♻️ Resíduos e drenagem", "🎯 Metas 2033"])

# ==============================================================================================
# Aba 1 · Visão geral — o cenário é bom ou ruim?
# ==============================================================================================
with abas[0]:
    n_esg = int(proj[(proj["indicador"] == "esgoto") & proj["cumpre_ate_2033"]].shape[0])
    st.markdown(
        f"<div class='mensagem'><b>Mensagem principal:</b> o saneamento avançou entre 2017 e 2024, mas devagar e de forma "
        f"desigual. O esgoto chega a {fmt(BR.loc[2024, 'esgoto'])}% da população, a água praticamente não se moveu e, "
        f"no ritmo atual, <b style='color:{LARANJA}'>só {n_esg} das 27 UFs chegam à meta de esgoto em 2033</b>.</div>", unsafe_allow_html=True)

    pergunta("O cenário geral é bom ou ruim? (Brasil, 2024)")
    for col, c in zip(st.columns(4), IND):
        v24, v23 = BR.loc[2024, c], BR.loc[2023, c]
        meta = IND[c]["meta"]
        col.metric(f"{IND[c]['curto']}, 2024", f"{fmt(v24)}%", f"{pp(v24 - v23)} em 2023–2024",
                   delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                   help=f"{nome(c)}. Fonte: SINISA 2024.")
        extra = f"Meta 2033: {meta:.0f}% · distância {pp(v24 - meta)}" if meta else \
            f"SNIS 2017–2021: {pp(BR.loc[2021, c] - BR.loc[2017, c])}"
        col.caption(extra)

    c1, c2 = st.columns([1.6, 1])
    with c1:
        pergunta("Está melhorando?")
        fig = go.Figure()
        for c, cor, traco, larg in [("agua", AZUL, "solid", 4), ("esgoto", LARANJA, "solid", 4),
                                    ("tratamento", AZUL_CLARO, "solid", 2.5), ("perdas", CINZA_ESC, "dot", 2.5)]:
            s = com_quebra(BR.reset_index().rename(columns={c: "valor"}))
            fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=nome(c), mode="lines+markers",
                                     line=dict(color=cor, width=larg, dash=traco),
                                     hovertemplate="%{y:.1f}%"))
        fig.add_hline(y=90, line_dash="dash", line_color=LARANJA, opacity=.5,
                      annotation_text="Meta de esgoto: 90%", annotation_position="top left")
        serie_temporal(fig)
        fig.update_layout(title="Brasil: os quatro indicadores, 2017–2024", height=420)
        grafico(fig)
    with c2:
        pergunta("Principais achados")
        inv17, inv24 = BR.loc[2017, "investimento_hab"], BR.loc[2024, "investimento_hab"]
        achados = [
            ("📉 Avanço lento", f"De 2017 a 2021, a água subiu {pp(BR.loc[2021,'agua']-BR.loc[2017,'agua'])} e o esgoto "
                               f"{pp(BR.loc[2021,'esgoto']-BR.loc[2017,'esgoto'])}; as perdas pioraram "
                               f"{pp(BR.loc[2021,'perdas']-BR.loc[2017,'perdas'])}."),
            ("🗺️ Desigualdade persistente", "Em 2024, o esgoto atende cerca de "
                f"{fmt(uf.query('UF==\"Sudeste\" and ano==2024')['esgoto'].iloc[0], 0)}% no Sudeste e "
                f"{fmt(uf.query('UF==\"Norte\" and ano==2024')['esgoto'].iloc[0], 0)}% no Norte."),
            ("🎯 Metas distantes", f"No ritmo de 2017–2021, {n_esg} UFs chegam à meta de esgoto; na água, nenhuma de fato "
                                  "(o Piauí aparece por baixa cobertura da pesquisa em 2024)."),
            ("💰 Investimento dobrou", f"De R$ {fmt(inv17, 0)} para R$ {fmt(inv24, 0)} por habitante (valores correntes), "
                                      "sem aceleração proporcional do atendimento."),
        ]
        for t, d in achados:
            st.markdown(f"<div class='cartao'><b>{t}</b><br><span style='color:{CINZA_ESC}'>{d}</span></div>",
                        unsafe_allow_html=True)

    pergunta("Qual a cobertura da pesquisa? (% dos municípios com dados em 2024)")
    n24 = serie[serie["ano"] == 2024]
    rd24 = rd_mun[rd_mun["ano"] == 2024]
    for col, (rot, v) in zip(st.columns(4), [
            ("Água", n24["agua"].notna().sum()), ("Esgoto (rede declarada)", n24["esgoto"].notna().sum()),
            ("Resíduos sólidos", rd24["coleta"].notna().sum()), ("Drenagem", rd24["rede_pluvial"].notna().sum())]):
        col.metric(rot, f"{fmt(v / n_universo * 100, 0)}%", help=f"{int(v):,} de {n_universo:,} municípios".replace(",", "."))
    st.caption("Os indicadores valem para os municípios que informaram dados. Esgoto cobre cerca de metade porque só "
               "entram os municípios com rede pública declarada.")

# ==============================================================================================
# Aba 2 · Evolução — o que mudou e onde?
# ==============================================================================================
with abas[1]:
    c1, c2 = st.columns([2, 1])
    ind = c1.radio("Indicador", list(IND), format_func=nome, horizontal=True, key="ind_ev", index=1)
    c2.markdown(f"<br><span style='color:{CINZA_ESC}'>Região em destaque (barra lateral): "
                f"<b style='color:{LARANJA}'>{reg_dest}</b></span>", unsafe_allow_html=True)

    pergunta("Como a região em destaque se compara às demais e ao Brasil?")
    fig = go.Figure()
    for r in REGIOES:
        s = com_quebra(uf[(uf["nivel"] == "Região") & (uf["UF"] == r)].rename(columns={ind: "valor"}))
        dest = r == reg_dest
        fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=r, mode="lines+markers",
                                 line=dict(color=LARANJA if dest else CINZA, width=4 if dest else 1.8),
                                 marker=dict(size=8 if dest else 5), opacity=1 if dest else .8,
                                 hovertemplate=f"{r}: %{{y:.1f}}%<extra></extra>"))
    s = com_quebra(BR.reset_index().rename(columns={ind: "valor"}))
    fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name="Brasil", mode="lines+markers",
                             line=dict(color=AZUL, width=4), hovertemplate="Brasil: %{y:.1f}%<extra></extra>"))
    if IND[ind]["meta"]:
        fig.add_hline(y=IND[ind]["meta"], line_dash="dash", line_color=CINZA_ESC,
                      annotation_text=f"Meta 2033: {IND[ind]['meta']:.0f}%", annotation_position="top left")
    serie_temporal(fig)
    # nomes na ponta das linhas (dispensam a legenda)
    fim = uf[(uf["nivel"].isin(["Região", "Brasil"])) & (uf["ano"] == 2024)].set_index("UF")[ind]
    for r, v in fim.items():
        rot = "Brasil" if r == "BR" else r
        cor = AZUL if r == "BR" else (LARANJA if r == reg_dest else CINZA_ESC)
        fig.add_annotation(x=2024, y=v, text=f"<b>{rot}</b>" if cor != CINZA_ESC else rot, showarrow=False,
                           xanchor="left", xshift=10, font=dict(size=11, color=cor))
    fig.update_xaxes(range=[2016.7, 2025.2])
    fig.update_layout(title=f"{nome(ind)}: regiões e Brasil (%)", height=470, hovermode="closest", showlegend=False)
    grafico(fig)

    tab = (uf[uf["nivel"].isin(["Brasil", "Região"])].pivot(index="UF", columns="ano", values=ind)
           .reindex(["BR"] + REGIOES).rename(index={"BR": "Brasil"}))
    tab["Δ 2017–2021"] = tab[2021] - tab[2017]
    tab["Δ 2023–2024"] = tab[2024] - tab[2023]
    r24 = tab[2024].drop("Brasil")
    melhor = r24.idxmax() if IND[ind]["melhor"] == "maior" else r24.idxmin()
    pior = r24.idxmin() if IND[ind]["melhor"] == "maior" else r24.idxmax()
    aprender([
        f"Em 2024, a melhor região é o <b>{melhor}</b> ({fmt(r24[melhor])}%) e a pior, o <b>{pior}</b> ({fmt(r24[pior])}%): "
        f"uma distância de {fmt(abs(r24[melhor] - r24[pior]))} pontos.",
        f"No Brasil, a variação foi de {pp(tab.loc['Brasil', 'Δ 2017–2021'])} em 2017–2021 e "
        f"{pp(tab.loc['Brasil', 'Δ 2023–2024'])} em 2023–2024.",
        f"{reg_dest}: {fmt(tab.loc[reg_dest, 2024])}% em 2024 ({pp(tab.loc[reg_dest, 2024] - tab.loc['Brasil', 2024])} "
        "em relação ao Brasil).",
    ])
    with st.expander("Tabela: Brasil e regiões, ano a ano"):
        tabela(tab.style.format("{:.1f}"))
        baixar(tab.reset_index().rename(columns={"UF": "local"}), f"regioes_{ind}.csv")
    st.caption(NOTA_SERIE)

# ==============================================================================================
# Aba 3 · Estados — onde está o problema?
# ==============================================================================================
with abas[2]:
    c1, c2 = st.columns([2, 1])
    ind = c1.radio("Indicador", list(IND), format_func=nome, horizontal=True, key="ind_uf", index=1)
    ano = c2.selectbox("Ano", ANOS[::-1], key="ano_uf")
    d = uf[(uf["nivel"] == "UF") & (uf["ano"] == ano)][["UF", "regiao", ind]].dropna().copy()
    d["cobertura"] = d["UF"].map(cob_uf[ano]) if ano in cob_uf.columns else np.nan
    sistema = "SNIS" if ano <= 2022 else "SINISA"

    pergunta("Onde está o problema?")
    geo = carregar_geojson()
    if geo is not None:
        escala = ESCALA_AZUL if IND[ind]["melhor"] == "maior" else ESCALA_AZUL[::-1]
        fig = px.choropleth(d, geojson=geo, locations="UF", featureidkey="properties.sigla", color=ind,
                            color_continuous_scale=escala, range_color=(0, 100) if ind != "perdas" else (20, 70),
                            hover_name="UF", hover_data={"regiao": True, ind: ":.1f", "cobertura": ":.0f", "UF": False})
        fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
        fig.update_traces(marker_line_color="white", marker_line_width=0.8)
        fig.update_layout(height=560, title=f"{nome(ind)} por UF, {ano} ({sistema}) — azul escuro = melhor",
                          coloraxis_colorbar=dict(title="%", thickness=12, len=.6))
        grafico(fig)
    else:
        st.info("O mapa não pôde ser carregado agora (sem acesso ao arquivo de contornos). O ranking abaixo mostra os "
                "mesmos dados.")

    # Cartão da UF em destaque (escolhida na barra lateral)
    if uf_dest in d["UF"].tolist():
        ordem_tmp = d.sort_values(ind, ascending=IND[ind]["melhor"] != "maior")["UF"].tolist()
        v_dest = d.set_index("UF")[ind][uf_dest]
        cob_dest = d.set_index("UF")["cobertura"][uf_dest]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"{uf_dest} · {IND[ind]['curto']}, {ano}", f"{fmt(v_dest)}%")
        k2.metric("Posição no ranking", f"{ordem_tmp.index(uf_dest) + 1}ª de {len(ordem_tmp)}")
        k3.metric("Cobertura da pesquisa", f"{fmt(cob_dest, 0)}%" if pd.notna(cob_dest) else "—",
                  help="% dos municípios da UF com dado de água neste ano")
        if IND[ind]["meta"]:
            k4.metric(f"Distância da meta ({IND[ind]['meta']:.0f}%)", pp(v_dest - IND[ind]["meta"]),
                      "meta atingida" if v_dest >= IND[ind]["meta"] else "abaixo da meta",
                      delta_color="normal" if v_dest >= IND[ind]["meta"] else "inverse")
        else:
            k4.metric("Mediana das UFs", f"{fmt(d[ind].median())}%")
        st.caption(f"UF em destaque escolhida na barra lateral: {uf_dest}.")

    pergunta("Quem precisa de atenção?")
    asc = IND[ind]["melhor"] == "maior"
    d = d.sort_values(ind, ascending=asc)
    cores = [LARANJA if u == uf_dest else (AZUL if r == reg_dest else CINZA) for u, r in zip(d["UF"], d["regiao"])]
    fig = go.Figure(go.Bar(x=d[ind], y=d["UF"], orientation="h", marker_color=cores,
                           text=d[ind].map(fmt), textposition="outside",
                           customdata=np.stack([d["regiao"], d["cobertura"].fillna(-1)], axis=1),
                           hovertemplate="<b>%{y}</b> (%{customdata[0]})<br>%{x:.1f}%<br>"
                                         "Cobertura da pesquisa: %{customdata[1]:.0f}%<extra></extra>"))
    if IND[ind]["meta"]:
        fig.add_vline(x=IND[ind]["meta"], line_dash="dash", line_color=CINZA_ESC,
                      annotation_text=f"Meta {IND[ind]['meta']:.0f}%")
    fig.update_layout(height=760, title=f"Ranking das UFs, {ano} — laranja: {uf_dest} · azul: UFs do {reg_dest}",
                      xaxis_title="%", yaxis_title="", xaxis_range=[0, 108], showlegend=False)
    grafico(fig)

    # Alertas: baixa cobertura da pesquisa e saltos de cadastro
    baixa = d[d["cobertura"] < 50]
    if len(baixa):
        st.warning("⚠️ **Baixa cobertura da pesquisa em " + str(ano) + ":** " + "; ".join(
            f"**{u}** ({fmt(c, 0)}% dos municípios informaram)" for u, c in zip(baixa["UF"], baixa["cobertura"]))
            + ". Nesses casos, o valor da UF representa só os municípios que responderam.")
    na_meta = d[d[ind] >= IND[ind]["meta"]]["UF"].tolist() if IND[ind]["meta"] else []
    ordem_melhor = d["UF"].tolist()[::-1]                     # da melhor para a pior
    pos = ordem_melhor.index(uf_dest) + 1 if uf_dest in ordem_melhor else None
    aprender([
        f"Melhor UF em {ano}: <b>{ordem_melhor[0]}</b> ({fmt(d.set_index('UF')[ind][ordem_melhor[0]])}%); pior: "
        f"<b>{ordem_melhor[-1]}</b> ({fmt(d.set_index('UF')[ind][ordem_melhor[-1]])}%).",
        (f"UFs que já atingiram a meta de {IND[ind]['meta']:.0f}%: <b>{', '.join(na_meta) if na_meta else 'nenhuma'}</b>."
         if IND[ind]["meta"] else "Perdas: quanto menor, melhor; a barra mais curta é a UF mais eficiente."),
        (f"{uf_dest}: {fmt(d.set_index('UF')[ind][uf_dest])}%, {pos}ª posição entre as {len(ordem_melhor)} UFs."
         if pos else f"{uf_dest}: sem dado neste ano."),
    ])

    pergunta("Está melhorando? (comparar UFs no tempo)")
    escolhidos = st.multiselect("UFs", UFS, default=[uf_dest] + [u for u in ["SP", "PA"] if u != uf_dest], key="ufs_cmp")
    fig = go.Figure()
    paleta = [LARANJA, AZUL, AZUL_CLARO, CINZA_ESC, CINZA]
    for i, u in enumerate(escolhidos):
        s = com_quebra(uf[(uf["nivel"] == "UF") & (uf["UF"] == u)].rename(columns={ind: "valor"}))
        fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=u, mode="lines+markers",
                                 line=dict(color=paleta[i % len(paleta)], width=3)))
    s = com_quebra(BR.reset_index().rename(columns={ind: "valor"}))
    fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name="Brasil", mode="lines", line=dict(color=TEXTO, dash="dash")))
    serie_temporal(fig)
    fig.update_layout(height=420, title=f"{nome(ind)}: UFs selecionadas (%)")
    grafico(fig)
    alerta = [a for a in saltos(ind) if a[0] in escolhidos]
    if alerta:
        st.warning("⚠️ **Variação anual acima de 10 p.p. dentro do mesmo sistema:** " +
                   "; ".join(f"{u} {a0}→{a1}: {pp(v)}" for u, a0, a1, v in alerta) +
                   ". Saltos desse tamanho raramente são obras: em geral vêm de revisões de cadastro, da troca para a "
                   "população do Censo (2021→2022) ou de baixa cobertura da pesquisa.")
    larga = UF_LARGA[ind].copy()
    larga.insert(0, "Região", larga.index.map(REGIAO_DA_UF))
    larga["Δ 2017–2021"] = larga[2021] - larga[2017]
    larga["Δ 2023–2024"] = larga[2024] - larga[2023]
    with st.expander("Tabela completa por UF"):
        tabela(larga.style.format("{:.1f}", subset=[c for c in larga.columns if c != "Região"]))
        baixar(larga.reset_index(), f"ufs_{ind}.csv")
    st.caption(NOTA_SERIE)

# ==============================================================================================
# Aba 4 · Municípios — e o meu município?
# ==============================================================================================
with abas[3]:
    c1, c2 = st.columns([1, 3])
    uf_sel = c1.selectbox("UF", UFS, index=UFS.index(uf_dest), key="uf_mun")
    lista = nomes[nomes["UF"] == uf_sel].sort_values("municipio")
    cod = c2.selectbox("Município", lista.index.tolist(), format_func=lambda c: lista.loc[c, "municipio"], key="mun")
    m = serie[serie["cod6"] == cod].sort_values("ano")
    g = grupos[grupos["cod6"] == cod]
    perfil_txt = NOME_GRUPO[int(g["grupo"].iloc[0])] if len(g) else "sem dados suficientes para o agrupamento"
    cor_perfil = COR_GRUPO[int(g["grupo"].iloc[0])] if len(g) else CINZA_ESC
    st.markdown(f"### {lista.loc[cod, 'municipio']} ({uf_sel}) "
                f"<span class='selo' style='background:#f1f3f7;color:{cor_perfil};border:1px solid {cor_perfil}'>"
                f"Perfil 2024: {perfil_txt}</span>", unsafe_allow_html=True)

    ano_ult = int(m["ano"].max()) if len(m) else 2024
    ult = m[m["ano"] == ano_ult]
    med_uf = painel[(painel["UF"] == uf_sel) & (painel["ano"] == ano_ult)][list(IND)].median()
    for col, c in zip(st.columns(4), IND):
        v = ult[c].iloc[0] if len(ult) else np.nan
        col.metric(f"{IND[c]['curto']}, {ano_ult}", f"{fmt(v)}%",
                   f"{pp(v - med_uf[c])} vs mediana da UF" if pd.notna(v) else None,
                   delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal")
        if IND[c]["meta"] and pd.notna(v):
            col.caption(f"Meta {IND[c]['meta']:.0f}% · distância {pp(v - IND[c]['meta'])}")

    pergunta("Como o município se compara à UF e ao Brasil?")
    ind_c = st.radio("Indicador", list(IND), format_func=nome, horizontal=True, key="ind_cmp", index=1)
    fig = go.Figure()
    for nome_l, base, cor, traco, larg in [(f"Mediana {uf_sel}", painel[painel["UF"] == uf_sel], AZUL, "solid", 2.5),
                                           ("Mediana Brasil", painel, CINZA_ESC, "dash", 2)]:
        s = com_quebra(base.groupby("ano")[ind_c].median().reset_index().rename(columns={ind_c: "valor"}))
        fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=nome_l, mode="lines+markers",
                                 line=dict(color=cor, width=larg, dash=traco)))
    s = com_quebra(m.rename(columns={ind_c: "valor"}))
    fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=lista.loc[cod, "municipio"], mode="lines+markers",
                             line=dict(color=LARANJA, width=4), marker=dict(size=9)))
    serie_temporal(fig, censo=False)
    fig.update_layout(height=420, title=f"{nome(ind_c)}: município (laranja), mediana da UF e do Brasil")
    grafico(fig)
    if ind_c == "esgoto" and m["esgoto"].isna().all():
        st.info("O município não declara rede pública de esgoto em nenhum ano da série.")
    st.caption("As medianas usam o **painel fixo** do notebook — municípios presentes em todos os anos de cada sistema "
               f"({painel.loc[painel['ano'] == 2017, 'cod6'].nunique():,} no SNIS e "
               f"{painel.loc[painel['ano'] == 2024, 'cod6'].nunique():,} no SINISA)".replace(",", ".") +
               " —, para que a entrada de novos respondentes não distorça a comparação.")

    with st.expander(f"Todos os municípios de {uf_sel} em 2024"):
        t = grupos[grupos["UF"] == uf_sel][["municipio", "agua", "esgoto", "perdas", "tratamento", "grupo_nome"]]
        t = t.rename(columns={"municipio": "Município", "agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)",
                              "tratamento": "Tratamento (%)", "grupo_nome": "Perfil"}).sort_values("Município")
        tabela(t, hide_index=True)
        baixar(t, f"municipios_{uf_sel}.csv")

# ==============================================================================================
# Aba 5 · Perfis — que tipos de município existem?
# ==============================================================================================
with abas[4]:
    st.markdown("Os municípios foram agrupados com **K-Means** a partir de três indicadores de 2024 — água, esgoto e "
                "perdas —, padronizados. Três perfis resumem como o saneamento se organiza no país.")
    descr = grupos.groupby("grupo").agg(n=("cod6", "size"), pop=("populacao", "sum"), agua=("agua", "median"),
                                        esgoto=("esgoto", "median"), perdas=("perdas", "median"),
                                        sem=("sem_rede_declarada", "mean"))
    regiao_top = (pd.crosstab(grupos["grupo"], grupos["regiao"], normalize="columns") * 100)
    textos = {1: "Água e esgoto altos, perdas baixas.", 2: "Água intermediária, quase sempre sem rede de esgoto, "
              "perdas baixas.", 3: "Menor atendimento de água, sem rede de esgoto e perdas altas."}
    for col, gnum in zip(st.columns(3), [1, 2, 3]):
        r = descr.loc[gnum]
        reg = regiao_top.loc[gnum].idxmax()
        col.markdown(f"""<div class="cartao" style="border-top:5px solid {COR_GRUPO[gnum]}">
<b>{NOME_GRUPO[gnum]}</b><br><span style="color:{CINZA_ESC}">{textos[gnum]}</span><br><br>
<span class="num"><b>{fmt(r['n'], 0)}</b> municípios · <b>{fmt(r['pop'] / 1e6)}</b> mi hab.<br>
água {fmt(r['agua'])}% · esgoto {fmt(r['esgoto'])}% · perdas {fmt(r['perdas'])}%<br>
{fmt(r['sem'] * 100, 0)}% sem rede de esgoto · mais presente no {reg} ({fmt(regiao_top.loc[gnum, reg], 0)}% dos municípios da região)</span>
</div>""", unsafe_allow_html=True)

    with st.expander("ℹ️ Como ler os grupos e como o número de grupos foi escolhido"):
        st.markdown("A silhueta de **K = 2** (0,358) e a de **K = 3** (0,357) praticamente empatam, e o índice de "
                    "Davies-Bouldin é até um pouco pior em K = 3. Escolheu-se K = 3 pela interpretação: o terceiro grupo "
                    "separa, entre os municípios sem rede de esgoto, os que **perdem muita água**. Os grupos são estáveis "
                    "(ARI mínimo de 0,99 com 10 sementes). Silhueta em torno de 0,36 indica estrutura moderada: os "
                    "municípios formam um contínuo. Municípios sem rede pública declarada entram com esgoto igual a zero; "
                    "fossas sépticas não são medidas.")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=km["K"], y=km["silhueta"], name="Silhueta (maior é melhor)", mode="lines+markers",
                                 line=dict(color=AZUL, width=3)))
        fig.add_vline(x=3, line_dash="dot", line_color=LARANJA, annotation_text="K escolhido")
        fig.update_layout(height=280, xaxis_title="K", yaxis_title="Silhueta")
        grafico(fig)

    f1, f2 = st.columns(2)
    reg_f = f1.multiselect("Regiões", REGIOES, default=REGIOES, key="reg_km")
    ufs_f = f2.multiselect("UFs (vazio = todas das regiões escolhidas)", UFS, key="uf_km")
    G = grupos[grupos["regiao"].isin(reg_f)]
    if ufs_f:
        G = G[G["UF"].isin(ufs_f)]

    pergunta("Como os municípios se distribuem?")
    pares = {"Água × perdas": ("agua", "perdas"), "Água × esgoto": ("agua", "esgoto"), "Esgoto × perdas": ("esgoto", "perdas")}
    par = st.radio("Eixos", list(pares), horizontal=True, key="eixo_km")
    ex, ey = pares[par]
    fig = px.scatter(G, x=ex, y=ey, color="grupo_nome", hover_name="municipio",
                     hover_data={"UF": True, "agua": ":.1f", "esgoto": ":.1f", "perdas": ":.1f", "grupo_nome": False},
                     color_discrete_map={NOME_GRUPO[k]: COR_GRUPO[k] for k in NOME_GRUPO}, opacity=.55,
                     category_orders={"grupo_nome": list(NOME_GRUPO.values())})
    fig.update_traces(marker=dict(size=6))
    fig.update_layout(height=500, xaxis_title=f"{nome(ex)} (%)", yaxis_title=f"{nome(ey)} (%)")
    grafico(fig)
    aprender(["Um terço dos municípios, com dois terços da população, está no grupo 1 (atendido).",
              "Os grupos 2 e 3 quase não têm rede de esgoto; o que os separa é a eficiência: no gráfico água × perdas, "
              "a fronteira fica em torno de 40% de perdas.",
              "O grupo 3 se concentra no Norte e no Nordeste e é o que mais precisa de atenção."])

    c1, c2 = st.columns(2)
    with c1:
        pergunta("Em que regiões está cada perfil?")
        dist = (pd.crosstab(G["regiao"], G["grupo_nome"], normalize="index") * 100).reindex([r for r in REGIOES if r in reg_f])
        fig = go.Figure()
        for k in NOME_GRUPO:
            if NOME_GRUPO[k] in dist.columns:
                fig.add_trace(go.Bar(y=dist.index, x=dist[NOME_GRUPO[k]], name=f"Grupo {k}", orientation="h",
                                     marker_color=COR_GRUPO[k], hovertemplate="%{x:.0f}%<extra></extra>"))
        fig.update_layout(barmode="stack", height=360, xaxis_title="% dos municípios da região")
        grafico(fig)
    with c2:
        pergunta("Como cada perfil evoluiu? (medianas)")
        ind_e = st.radio("Indicador", ["agua", "esgoto", "perdas"], format_func=nome, horizontal=True, key="ind_ev_g")
        ev = serie[serie["cod6"].isin(G["cod6"])].dropna(subset=["grupo"]).groupby(["grupo", "ano"])[ind_e].median().reset_index()
        fig = go.Figure()
        for k in NOME_GRUPO:
            s = com_quebra(ev[ev["grupo"] == k].rename(columns={ind_e: "valor"}))
            fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=f"Grupo {k}", mode="lines+markers",
                                     line=dict(color=COR_GRUPO[k], width=3)))
        serie_temporal(fig, censo=False, y_max=None)
        fig.update_layout(height=360)
        grafico(fig)
    with st.expander("Tabela dos grupos e download"):
        perfil = G.groupby("grupo_nome").agg(Municípios=("cod6", "size"),
                                            **{"População (mi)": ("populacao", lambda s: s.sum() / 1e6),
                                               "Água (mediana %)": ("agua", "median"), "Esgoto (mediana %)": ("esgoto", "median"),
                                               "Perdas (mediana %)": ("perdas", "median")})
        tabela(perfil.style.format("{:.1f}", subset=perfil.columns[1:]))
        baixar(G[["cod6", "municipio", "UF", "regiao", "agua", "esgoto", "perdas", "grupo_nome"]], "municipios_perfis.csv")

# ==============================================================================================
# Aba 6 · Resíduos e drenagem — e os outros componentes?
# ==============================================================================================
with abas[5]:
    local = st.selectbox("Recorte", ["BR"] + UFS, format_func=lambda u: "Brasil" if u == "BR" else u, key="uf_rd")
    d = rd_uf[rd_uf["UF"] == local].sort_values("ano").set_index("ano")
    k1, k2, k3 = st.columns(3)
    k1.metric("Coleta de resíduos, 2024", f"{fmt(d['coleta'].get(2024))}%",
              f"{pp(d['coleta'].get(2024) - d['coleta'].get(2023))} em 2023–2024")
    k2.metric("Municípios com disposição 100% inadequada", f"{fmt(d['mun_inadequada_100_pct'].get(2024))}%",
              f"{pp(d['mun_inadequada_100_pct'].get(2024) - d['mun_inadequada_100_pct'].get(2023))} em 2023–2024",
              delta_color="inverse")
    k3.metric("Vias com rede pluvial (mediana), 2024", f"{fmt(d['rede_pluvial_mediana'].get(2024))}%",
              f"{pp(d['rede_pluvial_mediana'].get(2024) - d['rede_pluvial_mediana'].get(2023))} em 2023–2024")

    pergunta("Está melhorando?")
    fig = go.Figure()
    for c, rot, cor, larg in [("coleta", "Coleta de resíduos (% da população)", AZUL, 4),
                              ("pavimentacao_mediana", "Vias pavimentadas (mediana %)", CINZA, 2.5),
                              ("rede_pluvial_mediana", "Vias com rede pluvial (mediana %)", LARANJA, 4)]:
        s = com_quebra(d.reset_index().rename(columns={c: "valor"}))
        fig.add_trace(go.Scatter(x=s["ano"], y=s["valor"], name=rot, mode="lines+markers", line=dict(color=cor, width=larg)))
    serie_temporal(fig, censo=False)
    fig.update_layout(height=420, title=f"Resíduos sólidos e drenagem — {'Brasil' if local == 'BR' else local}")
    grafico(fig)
    aprender(["A coleta de resíduos alcança cerca de 9 em cada 10 habitantes e é o componente mais próximo da universalização.",
              "A drenagem é o mais atrasado: na mediana, só cerca de 15–20% das vias urbanas têm rede pluvial.",
              "A disposição inadequada só é medida no SINISA (2023–2024) e começa a cair."])
    st.caption("Agregados sobre os municípios que responderam em cada ano, cujo número cresce ao longo da série.")

    pergunta("Quem precisa de atenção? (UFs em 2024)")
    rot_rd = {"coleta": "Coleta de resíduos", "mun_inadequada_100_pct": "Disposição 100% inadequada",
              "rede_pluvial_mediana": "Rede pluvial"}
    ind_rd = st.radio("Indicador", list(rot_rd), format_func=rot_rd.get, horizontal=True, key="ind_rd")
    r24 = rd_uf[(rd_uf["ano"] == 2024) & (rd_uf["UF"] != "BR")].copy()
    r24["regiao"] = r24["UF"].map(REGIAO_DA_UF)
    r24 = r24.sort_values(ind_rd, ascending=ind_rd != "mun_inadequada_100_pct")
    cores = [LARANJA if u == uf_dest else (AZUL if r == reg_dest else CINZA) for u, r in zip(r24["UF"], r24["regiao"])]
    fig = go.Figure(go.Bar(x=r24[ind_rd], y=r24["UF"], orientation="h", marker_color=cores, text=r24[ind_rd].map(fmt),
                           textposition="outside"))
    fig.update_layout(height=720, xaxis_title="%", yaxis_title="", xaxis_range=[0, 108],
                      title=f"{rot_rd[ind_rd]} por UF, 2024 — laranja: {uf_dest} · azul: UFs do {reg_dest}")
    grafico(fig)
    baixar(r24[["UF", "regiao", ind_rd]], f"residuos_drenagem_{ind_rd}.csv")

# ==============================================================================================
# Aba 7 · Metas 2033 — vamos chegar lá?
# ==============================================================================================
with abas[6]:
    st.info("📌 **Cenário, não previsão.** A projeção aplica ao valor de 2024 o ritmo de 2017–2021 (inclinação da reta de "
            "mínimos quadrados). Na validação, a reta errou mais do que repetir o último valor; por isso ela mostra o que "
            "acontece *se o ritmo continuar igual*.")
    ind_s = st.radio("Indicador", ["esgoto", "agua"], format_func=lambda c: f"{nome(c)} (meta {IND[c]['meta']:.0f}%)",
                     horizontal=True, key="ind_sim")
    t = proj[proj["indicador"] == ind_s].copy()

    def situacao(a):
        if pd.notna(a) and a <= 2033:
            return "🟢 Até 2033"
        if pd.notna(a) and a <= 2040:
            return "🟡 Entre 2034 e 2040"
        return "🔴 Depois de 2040 ou sem avanço"
    t["Situação"] = t["ano_projetado"].map(situacao)
    cont = t["Situação"].str[0].value_counts()

    pergunta("Vamos chegar lá?")
    k1, k2, k3 = st.columns(3)
    k1.metric("🟢 Atingem até 2033", f"{cont.get('🟢', 0)} UFs")
    k2.metric("🟡 Entre 2034 e 2040", f"{cont.get('🟡', 0)} UFs")
    k3.metric("🔴 Depois de 2040 ou sem avanço", f"{cont.get('🔴', 0)} UFs")
    if ind_s == "agua":
        st.warning("⚠️ A única UF que aparece na meta de água é o **Piauí**, por causa da baixa cobertura da pesquisa em "
                   "2024 (só 16% dos municípios informaram). Na prática, nenhuma UF está no ritmo da meta de água.")

    pergunta("Quanto falta? Ritmo observado × ritmo necessário (pontos percentuais por ano)")
    tt = t.sort_values("ritmo_necessario")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_necessario"], name="Ritmo necessário até 2033", orientation="h",
                         marker_color="#dfe3ea"))
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_observado"].clip(lower=0), name="Ritmo observado 2017–2021",
                         orientation="h", marker_color=[LARANJA if u == uf_dest else AZUL for u in tt["UF"]], width=.45))
    fig.update_layout(barmode="overlay", height=720, xaxis_title="p.p. por ano", yaxis_title="")
    grafico(fig)
    aprender(["Quando a barra azul alcança a cinza, a UF está no ritmo da meta.",
              "Na maioria das UFs, o ritmo necessário é várias vezes o observado.",
              "No esgoto, Goiás, Paraná e Mato Grosso do Sul chegam exatamente em 2033: qualquer desaceleração as tira da meta."])

    pergunta("Simulador: e se o ritmo mudar?")
    c1, c2 = st.columns([1, 2])
    uf_s = c1.selectbox("UF", UFS, index=UFS.index(uf_dest), key="uf_sim")
    p = t[t["UF"] == uf_s].iloc[0]
    opcoes = {"Observado 2017–2021": max(p["ritmo_observado"], 0.0), "Necessário para a meta": p["ritmo_necessario"],
              "Personalizado": None}
    escolha = c2.radio("Ritmo", list(opcoes), horizontal=True, key="ritmo_sim")
    ritmo = st.slider("Ritmo anual (p.p. por ano)", 0.0, 10.0, float(round(max(p["ritmo_observado"], 0.0), 1)), 0.1,
                      key="ritmo_custom") if escolha == "Personalizado" else float(opcoes[escolha])
    meta, y24 = p["meta"], p["valor_2024"]
    anos_p = np.arange(2024, 2034)
    proj_v = np.minimum(y24 + ritmo * (anos_p - 2024), 100)
    if y24 >= meta:
        ano_meta = "já atingiu"
    elif ritmo > 0:
        a = 2024 + (meta - y24) / ritmo
        ano_meta = str(int(np.ceil(a))) if a <= 2100 else "depois de 2100"
    else:
        ano_meta = "não atinge"
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"{IND[ind_s]['curto']} em {uf_s}, 2024", f"{fmt(y24)}%", f"distância {pp(y24 - meta)}", delta_color="off")
    k2.metric("Ritmo simulado", f"{fmt(ritmo, 2)} p.p./ano")
    k3.metric("Ritmo necessário", f"{fmt(p['ritmo_necessario'], 2)} p.p./ano")
    k4.metric("Valor em 2033 · ano da meta", f"{fmt(proj_v[-1])}%", ano_meta, delta_color="off")
    hist = com_quebra(uf[(uf["nivel"] == "UF") & (uf["UF"] == uf_s)].rename(columns={ind_s: "valor"}))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist["ano"], y=hist["valor"], name="Observado", mode="lines+markers",
                             line=dict(color=AZUL, width=4)))
    fig.add_trace(go.Scatter(x=anos_p, y=proj_v, name=f"Simulação ({escolha.lower()})", mode="lines+markers",
                             line=dict(color=LARANJA, dash="dash", width=3)))
    fig.add_trace(go.Scatter(x=anos_p, y=np.linspace(y24, max(meta, y24), len(anos_p)), name="Trajetória necessária",
                             mode="lines", line=dict(color=CINZA_ESC, dash="dot", width=2)))
    fig.add_hline(y=meta, line_dash="dash", line_color=VERMELHO, annotation_text=f"Meta: {meta:.0f}%",
                  annotation_position="top left")
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    fig.update_layout(height=440, yaxis_range=[0, 102], xaxis=dict(tickmode="linear", dtick=1),
                      title=f"{nome(ind_s)} em {uf_s}: observado e simulado até 2033", yaxis_title="%")
    grafico(fig)

    with st.expander("Tabela das 27 UFs"):
        tab = t[["UF", "Situação", "valor_2024", "ritmo_observado", "ritmo_necessario", "ritmo_2023_2024", "ano_rotulo"]]
        tab = tab.sort_values(["Situação", "valor_2024"], ascending=[True, False]).rename(columns={
            "valor_2024": "Valor 2024 (%)", "ritmo_observado": "Ritmo 2017–2021", "ritmo_necessario": "Ritmo necessário",
            "ritmo_2023_2024": "Variação 2023–2024", "ano_rotulo": "Ano projetado da meta"})
        tabela(tab.style.format({"Valor 2024 (%)": "{:.1f}", "Ritmo 2017–2021": "{:+.2f}", "Ritmo necessário": "{:.2f}",
                                 "Variação 2023–2024": "{:+.1f}"}), hide_index=True)
        baixar(tab, f"metas_2033_{ind_s}.csv")
