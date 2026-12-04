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

Abas (todas sobre o desenvolvimento do saneamento):
    1. Visão Geral          · mensagem principal, indicadores do ano com a distância até a meta, evolução e achados
    2. Estados e Regiões    · regiões, mapa dos municípios (cinza = não informou), ranking, agregado × município típico
    3. Municípios           · consulta de municípios (ficha), perfis do K-Means e porte pelas classes do IBGE
    4. Resíduos e Drenagem  · coleta de resíduos, disposição inadequada e rede pluvial
    5. Metas 2033           · ritmo observado × necessário, janela da tendência, caso de Roraima e simulador

Filtros (barra no topo de cada aba, sincronizada entre as abas):
    · Região › UF, Indicador e botões de Ano ("Todos" é a configuração inicial; o botão escolhido fica destacado).
    · Com "Todos", os gráficos de série mostram 2017–2024 e os gráficos de um ano só usam o último ano (2024).
    · Perfis, porte e metas são fixos em 2024 (ano-base do agrupamento e da projeção).
    · Cartões de cobertura mostram, para o recorte e o ano, quantos municípios existem, quantos informaram
      e quanto da população eles representam. Alertas aparecem só quando há gargalo na informação.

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
h1 {{ font-weight: 700 !important; color: {TEXTO}; letter-spacing: -.5px; font-size: 2.1rem !important; }}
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
.siglas {{ background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 10px 14px;
    font-size: .8rem; color: {TEXTO2}; line-height: 1.5; margin-top: .9rem; }}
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
    "agua": ("Atendimento de Água · IN055 (SNIS) / IAG0001 (SINISA)",
             "Percentual da população do município atendida pela rede pública de água.",
             "IN055 = AG001 ÷ G12A × 100 · AG001: população atendida com água (prestador); G12A: população residente (IBGE).",
             "Em %; quanto maior, melhor. Meta legal: 99% em 2033.",
             "Mede o acesso à rede, não a qualidade da água nem a regularidade do fornecimento."),
    "esgoto": ("Atendimento de Esgoto · IN056 (SNIS) / IES0001 (SINISA)",
               "Percentual da população atendida pela rede pública coletora de esgoto.",
               "IN056 = ES001 ÷ G12A × 100 · ES001: população atendida com esgotamento por rede; G12A: população residente.",
               "Em %; quanto maior, melhor. Usado como aproximação da meta de 90% de coleta e tratamento em 2033.",
               "Não inclui fossas sépticas e mede a coleta, não o tratamento. Só é informado por quem tem rede: "
               "a ausência define o município sem rede declarada."),
    "tratamento": ("Esgoto Tratado · IN046 (SNIS) / IES2003 (SINISA)",
                   "Percentual do esgoto gerado que recebe tratamento.",
                   "IN046 = (ES006 + ES015) ÷ (AG010 − AG019) × 100 · volume de esgoto tratado ÷ volume de água consumida.",
                   "Em %; quanto maior, melhor.",
                   "É medido em volume, não em população: não se compara diretamente com o atendimento de esgoto. "
                   "Menos da metade dos municípios informa."),
    "perdas": ("Perdas na Distribuição · IN049 (SNIS) / IAG2013 (SINISA)",
               "Percentual da água disponibilizada que não chega ao consumidor como consumo medido ou estimado.",
               "IN049 = (AG006 + AG018 − AG010 − AG024) ÷ (AG006 + AG018 − AG024) × 100 · produzida e importada, "
               "menos consumida e volume de serviço.",
               "Em %; quanto menor, melhor. Referência federal: 25%.",
               "Reúne vazamentos e perdas aparentes (ligações irregulares e erros de medição). Valores de 0% ou "
               "acima de 95% foram tratados como erro de informação."),
    "coleta": ("Coleta de Resíduos · CO164 ÷ POP_TOT (SNIS) / IRS0001 (SINISA)",
               "Percentual da população atendida pela coleta domiciliar de resíduos sólidos.",
               "coleta = CO164 ÷ POP_TOT × 100 · calculado no notebook para o SNIS; lido pronto no SINISA.",
               "Em %; quanto maior, melhor.",
               "Indica se o lixo é recolhido, mas não para onde vai."),
    "inadequada": ("Disposição Inadequada · IRS3002 (só SINISA)",
                   "Percentual da massa coletada com destino inadequado, como lixões e aterros controlados.",
                   "massa com disposição inadequada ÷ massa total coletada × 100.",
                   "Em %; quanto menor, melhor. O painel mostra a proporção de municípios com 100% de disposição inadequada.",
                   "Só existe no SINISA (2023–2024)."),
    "rede_pluvial": ("Rede Pluvial · IN021 (SNIS) / IAP0002 (SINISA)",
                     "Percentual das vias urbanas com rede ou canal subterrâneo para a água da chuva.",
                     "IN021 = IE024 ÷ IE017 × 100 · vias com rede pluvial ÷ extensão total das vias urbanas.",
                     "Em %; quanto maior, melhor. Resumido pela mediana dos municípios.",
                     "Distribuição muito assimétrica; no SINISA, o participante sem rede recebe 0, como no SNIS."),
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
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color=TEXTO2, size=12), title_font=dict(size=15, color=TEXTO),
                      legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="left", x=0, title_text=""),
                      hoverlabel=dict(bgcolor="white", font_size=12, font_color=TEXTO),
                      margin=dict(l=10, r=20, t=70, b=30))
    fig.update_xaxes(showgrid=False, linecolor=BORDA, tickfont=dict(color=TEXTO2))
    fig.update_yaxes(gridcolor="#eef0f4", zeroline=False, tickfont=dict(color=TEXTO2))
    return fig


def serie_temporal(fig, y_titulo="% da População", censo=True, y_max=100, x_max=2024, destaque=None):
    """Eixo de anos com a quebra SNIS | SINISA e, se houver, a faixa do ano escolhido nos botões."""
    fig.add_vline(x=QUEBRA, line_dash="dot", line_color="#9ca3af")
    fig.add_annotation(x=QUEBRA, y=1.02, yref="paper", text="SNIS  |  SINISA", showarrow=False,
                       font=dict(size=11, color=TEXTO2), yanchor="bottom")
    if censo:
        fig.add_annotation(x=2022, y=0.02, yref="paper", text="Censo 2022*", showarrow=False,
                           font=dict(size=10, color=TEXTO2), bgcolor="rgba(255,255,255,.85)")
    if destaque:
        fig.add_vrect(x0=destaque - 0.4, x1=destaque + 0.4, fillcolor=LARANJA_FUNDO, opacity=0.8, line_width=0, layer="below")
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
    st.markdown(f"<div class='aprender'><b>O que Aprender com Este Gráfico</b><ul>{lis}</ul></div>",
                unsafe_allow_html=True)


def caixa():
    return st.container(border=True)


def sistema(ano):
    return "SNIS" if ano <= 2022 else "SINISA"


def fichas(inds):
    """Expansor 'O que é este indicador?' com as fichas do artigo."""
    with st.expander("ⓘ O que é este indicador?"):
        for c in inds:
            t, d, f, l, cau = FICHAS[c]
            st.markdown(f"**{t}**  \n{d}  \n*Fórmula:* {f}  \n*Leitura:* {l}  \n*Cautela:* {cau}")


SERIE_ITENS = [
    "<b>Linha interrompida entre 2022 e 2023:</b> o SINISA substituiu o SNIS e mudou o método de cálculo. Essa diferença não é evolução.",
    "<b>Censo 2022*:</b> em 2022 o SNIS passou a usar a população do Censo, o que altera os percentuais sem que haja obra.",
    "<b>Trechos usados para medir a evolução:</b> 2017–2021 no SNIS e 2023–2024 no SINISA.",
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
PADRAO = {"rec_reg": "Todas", "rec_uf": "Todas", "rec_ind": "esgoto", "rec_ano": "Todos"}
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


def barra_filtro(aba, indicador=True, opcoes_ind=None, ano=True, nota_txt=""):
    """Barra de filtro logo acima dos gráficos da aba; todas as abas compartilham a mesma escolha."""
    opcoes_ind = opcoes_ind or list(IND)
    reg = st.session_state["rec_reg"]
    ufs_reg = UFS if reg == "Todas" else [u for u in UFS if REGIAO_DA_UF[u] == reg]
    st.session_state[f"reg_{aba}"] = reg
    st.session_state[f"uf_{aba}"] = st.session_state["rec_uf"]
    st.session_state[f"ano_{aba}"] = st.session_state["rec_ano"]
    if indicador:
        st.session_state[f"ind_{aba}"] = (st.session_state["rec_ind"] if st.session_state["rec_ind"] in opcoes_ind
                                          else opcoes_ind[-1])
    with caixa():
        st.markdown(f"<div class='barra-titulo'><b>Filtro</b> · muda as seções marcadas em laranja e vale também "
                    f"para as outras abas{(' · ' + nota_txt) if nota_txt else ''}</div>", unsafe_allow_html=True)
        larguras = [1.1, 1.4, 2.6, 0.9] if indicador else [1.1, 1.4, 0.9]
        cols = st.columns(larguras, vertical_alignment="bottom")
        cols[0].selectbox("Região", ["Todas"] + REGIOES, key=f"reg_{aba}", on_change=sincronizar, args=(aba, "reg"))
        cols[1].selectbox("UF", ["Todas"] + ufs_reg, key=f"uf_{aba}", on_change=sincronizar, args=(aba, "uf"),
                          format_func=lambda u: "Todas" if u == "Todas" else f"{u} · {UF_NOME[u][0]}")
        if indicador:
            cols[2].radio("Indicador", opcoes_ind, format_func=lambda c: IND[c]["curto"], key=f"ind_{aba}",
                          horizontal=True, on_change=sincronizar, args=(aba, "ind"))
        cols[-1].button("↺ Limpar", key=f"limpar_{aba}", on_click=limpar_recorte, width="stretch")
        if ano:
            st.segmented_control("Ano", OPCOES_ANO, key=f"ano_{aba}", on_change=sincronizar, args=(aba, "ano"),
                                 help="Todos = série completa (os gráficos de um ano só usam 2024). "
                                      "2017–2022: SNIS · 2023–2024: SINISA.")
            st.caption("2017–2022: SNIS · 2023–2024: SINISA. Clique de novo no ano escolhido para voltar a Todos.")


reg_sel, uf_sel, ind_sel = st.session_state["rec_reg"], st.session_state["rec_uf"], st.session_state["rec_ind"]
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


def cartoes_cobertura(inds, ano):
    """Faixa de cartões: municípios do recorte × municípios que informaram × população representada."""
    tot = len(COD_R)
    pop_tot = universo.loc[universo["cod6"].isin(COD_R), "pop"].sum()
    st.markdown(f"<div class='cob-titulo'>Cobertura dos dados {LOCAL_PREP} · {ano} · {sistema(ano)}</div>",
                unsafe_allow_html=True)
    cols = st.columns(len(inds) + 1)
    cols[0].markdown(f"<div class='cob'><div class='rot'>Municípios {LOCAL_DE}</div><div class='val'>{fmt(tot, 0)}</div>"
                     f"<div class='det'>universo da base</div></div>", unsafe_allow_html=True)
    for col, c in zip(cols[1:], inds):
        base = rd_mun if c in IND_RD else serie
        inf = set(base.loc[(base["ano"] == ano) & base[c].notna() & base["cod6"].isin(COD_R), "cod6"])
        n = len(inf)
        comp = n / tot * 100 if tot else np.nan
        rep = universo.loc[universo["cod6"].isin(inf), "pop"].sum() / pop_tot * 100 if pop_tot else np.nan
        classe = "ok" if comp >= 50 else ("medio" if comp >= 25 else "baixo")
        rotulo = IND[c]["curto"] if c in IND else IND_RD[c]
        col.markdown(f"<div class='cob {classe}'><div class='rot'>Informaram {rotulo.lower()}</div>"
                     f"<div class='val'>{fmt(n, 0)} <span style='font-size:.85rem;font-weight:600'>({fmt(comp, 0)}%)</span></div>"
                     f"<div class='det'>população representada: {fmt(rep)}%</div></div>", unsafe_allow_html=True)
    st.caption("Verde: mais da metade dos municípios informou · amarelo: entre 25% e 50% · vermelho: menos de 25%. "
               "No esgoto, só informa quem declara rede pública.")


def alertas(inds, ano, com_saltos=True):
    """Alerta só quando o recorte cai num gargalo: completude < 50%, salto > 10 p.p. ou capital > 40%."""
    avisos = []
    q = qual[qual["ano"] == ano].set_index(["indicador", "UF"])
    if UF_R:
        for c in inds:
            if (c, UF_R) in q.index and q.loc[(c, UF_R), "completude"] < 50:
                r = q.loc[(c, UF_R)]
                rotulo = (IND[c]["curto"] if c in IND else IND_RD[c]).lower()
                avisos.append(f"Em {ano}, só {fmt(r['informaram'], 0)} dos {fmt(r['municipios_uf'], 0)} municípios "
                              f"{LOCAL_DE} informaram {rotulo} ({fmt(r['completude'], 0)}%). "
                              f"O valor da UF representa {fmt(r['representatividade'])}% da população.")
        if CONCENTRACAO.loc[UF_R, "peso"] > 40:
            avisos.append(f"{CONCENTRACAO.loc[UF_R, 'cidade']} concentra {fmt(CONCENTRACAO.loc[UF_R, 'peso'])}% da "
                          f"população {LOCAL_DE}: o valor da UF é, na prática, o da capital.")
    else:
        for c in inds[:1]:
            baixa = [u for u in UFS_R if (c, u) in q.index and q.loc[(c, u), "completude"] < 50]
            if baixa:
                rotulo = (IND[c]["curto"] if c in IND else IND_RD[c]).lower()
                avisos.append(f"Em {ano}, menos da metade dos municípios informou {rotulo} em "
                              f"{plural(len(baixa), 'UF', 'UFs')} {LOCAL_PREP}: {', '.join(baixa)}.")
    lista_s = [] if not com_saltos else [(c, u, a0, a1, v) for c in inds if c in IND
               for u, a0, a1, v in saltos(c, UFS_R, ano=None if ANO_TXT == "Todos" else ano)]
    if UF_R:
        for c, u, a0, a1, v in lista_s:
            if a1 == 2022:
                causa = "mudança para a população do Censo de 2022, não é evolução"
            else:
                causa = "no mesmo sistema; " + CAUSAS.get((c, u, a1), "provável revisão da informação do prestador")
            avisos.append(f"{IND[c]['curto']}, {a0}→{a1}: {pp(v)} em um ano ({causa}).")
    elif lista_s:
        avisos.append(f"{plural(len(lista_s), 'variação anual', 'variações anuais')} acima de 10 p.p. em UFs {LOCAL_DE} "
                      f"({', '.join(sorted({u for _, u, *_ in lista_s}))}): em geral, mudança de população do Censo, "
                      "queda de respondentes ou revisão do prestador. Escolha a UF para ver a causa, ou veja "
                      "\"Qualidade dos dados: detalhes\" na Visão Geral.")
    if avisos:
        st.warning("⚠ " + "  \n⚠ ".join(avisos[:6]) + ("  \n⚠ …" if len(avisos) > 6 else ""))


cab1, cab2 = st.columns([2.6, 1.15])
with cab1:
    st.title("Evolução do Saneamento Básico no Brasil, 2017–2024")
    st.caption("Água, Esgoto, Resíduos Sólidos e Drenagem Urbana · Estados e Municípios · os mesmos resultados do artigo científico")
cab2.markdown("<div class='siglas'><b>SNIS</b> · Sistema Nacional de Informações sobre Saneamento (2017–2022)<br>"
              "<b>SINISA</b> · Sistema Nacional de Informações em Saneamento Básico (2023–2024)</div>",
              unsafe_allow_html=True)
abas = st.tabs(["Visão Geral", "Estados e Regiões", "Municípios", "Resíduos e Drenagem", "Metas 2033"])

# ==============================================================================================
# Aba 1 · Visão Geral — onde estamos e estamos avançando?
# ==============================================================================================
with abas[0]:
    barra_filtro("vg", indicador=False, nota_txt="a Visão Geral mostra os quatro indicadores de água e esgoto")
    cartoes_cobertura(list(IND), ANO)
    alertas(list(IND), ANO)

    e24, e17, e21 = (LOC.loc[a, "esgoto"] for a in (2024, 2017, 2021))
    a24, a17, a21 = (LOC.loc[a, "agua"] for a in (2024, 2017, 2021))
    ritmo_e = np.polyfit(range(2017, 2022), LOC.loc[2017:2021, "esgoto"].values, 1)[0]
    frase_ritmo = ("praticamente não avançou" if ritmo_e <= 0.2 else "avançou, mas devagar" if ritmo_e < 1.5 else "avançou")
    pe = proj[(proj["indicador"] == "esgoto") & proj["UF"].isin(UFS_R)]
    if UF_R:
        rot_meta = pe["ano_rotulo"].iloc[0]
        frase_meta = (f"{uf_artigo(UF_R)} já atingiu a meta de esgoto" if rot_meta == "já atingiu" else
                      f"no ritmo de 2017–2021, {uf_artigo(UF_R)} chega à meta de esgoto "
                      + (f"em <b style='color:{LARANJA}'>{rot_meta}</b>" if rot_meta[0].isdigit()
                         else f"<b style='color:{LARANJA}'>{'só depois de 2100' if 'após' in rot_meta else 'sem previsão (sem avanço)'}</b>"))
        if UF_R == "RR":
            frase_meta += (", mas esse ritmo veio só de Boa Vista, e o estado está parado entre 64% e 66% desde 2021: "
                           "na prática, Roraima está fora do ritmo da meta")
    else:
        n_ok = int(pe["cumpre_ate_2033"].sum())
        tem_rr = "RR" in pe.loc[pe["cumpre_ate_2033"], "UF"].tolist()
        frase_meta = (f"no ritmo de 2017–2021, <b style='color:{LARANJA}'>só {n_ok} das {len(pe)} UFs"
                      f"{' da região' if REG_R else ''} {'universaliza' if n_ok == 1 else 'universalizam'} o esgoto até 2033</b>"
                      if n_ok else f"no ritmo de 2017–2021, <b style='color:{LARANJA}'>nenhuma das {len(pe)} UFs"
                      f"{' da região' if REG_R else ''} universaliza o esgoto até 2033</b>")
        if tem_rr:
            frase_meta += (f" pelo método; na prática, {n_ok - 1}, porque o avanço de Roraima veio só da capital e já se esgotou")
    manchete = {"praticamente não avançou": "praticamente parado", "avançou, mas devagar": "avanço lento",
                "avançou": "em avanço"}[frase_ritmo]
    manchete = f"Saneamento {LOCAL_PREP}: {manchete}" + (" e desigual" if LOCAL_ID == "BR" and manchete != "praticamente parado" else "")
    gap = e24 - 90
    frase_gap = "já acima da meta de 90%" if gap >= 0 else f"a {fmt(abs(gap))} pontos da meta de 90%"
    topicos = [
        f"<b>Ritmo:</b> de 2017 a 2021, trecho comparável do SNIS, o esgoto {LOCAL_PREP} {frase_ritmo} "
        f"({fmt(ritmo_e, 2)} p.p. por ano; a água variou {pp(a21 - a17)} no período).",
        f"<b>Situação em 2024:</b> esgoto em <b>{fmt(e24)}%</b> da população, {frase_gap}; água em {fmt(a24)}%.",
        f"<b>Meta 2033:</b> {frase_meta}.",
    ]
    st.markdown(f"<div class='mensagem'><span class='manchete'>{manchete}</span><ul>"
                + "".join(f"<li>{t}</li>" for t in topicos) + "</ul></div>", unsafe_allow_html=True)

    pergunta(f"Onde estamos em {ANO}?", com_ano=True)
    for col, c in zip(st.columns(4), IND):
        v, v_ant = LOC.loc[ANO, c], LOC.loc[ANO - 1, c] if ANO - 1 in LOC.index else np.nan
        dv = None if ANO in (2017, 2023) else v - v_ant
        col.metric(f"{IND[c]['curto']}, {ANO}", pct(v), delta(dv, sufixo=f" em {ANO - 1}–{ANO}") if dv is not None else None,
                   delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                   help=f"{nome(c)}, % da população (agregado oficial). Fonte: {sistema(ANO)} {ANO}.")
        meta = IND[c]["meta"]
        if meta:
            partes = [f"Meta {meta:.0f}% · " + ("meta atingida" if v >= meta else f"faltam {fmt(meta - v)} p.p.")]
        elif c == "perdas":
            partes = [f"Referência 25% · {fmt(v - 25)} p.p. acima" if v > 25 else "Abaixo da referência de 25%"]
        else:
            partes = [f"2017–2021: {pp(LOC.loc[2021, c] - LOC.loc[2017, c])}"]
        if LOCAL_ID != "BR":
            partes.append(f"Brasil: {fmt(BR.loc[ANO, c])}%")
        if ANO == 2023:
            partes.append("variação não calculada: troca de sistema")
        col.caption(" · ".join(partes))

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for c, cor, larg, traco in [("agua", AZUL, 4, "solid"), ("esgoto", LARANJA, 4, "solid"),
                                ("tratamento", AZUL_MEDIO, 2.5, "solid"), ("perdas", CEREJA, 2.5, "dot")]:
        s = linha(fig, LOC.reset_index().rename(columns={c: "valor"}), IND[c]["curto"], cor, larg, traco,
                  ref=BR[c].to_dict() if LOCAL_ID != "BR" else None)
        fim.append((IND[c]["curto"], s.get(2024), cor, c in ("agua", "esgoto")))
    fig.add_hline(y=90, line_dash="dash", line_color=LARANJA, opacity=.45, annotation_text="Meta de Esgoto: 90%",
                  annotation_position="top left", annotation_font=dict(color=LARANJA, size=11))
    serie_temporal(fig, destaque=DESTAQUE)
    rotulos_fim(fig, fim)
    acao = (f"{LOCAL_NOME}: esgoto {pp(e21 - e17)} e água {pp(a21 - a17)} de 2017 a 2021, "
            f"com {'piora' if LOC.loc[2021, 'perdas'] > LOC.loc[2017, 'perdas'] else 'melhora'} nas perdas")
    fig.update_layout(title=titulo(acao, "% da população · agregados oficiais"), height=460)
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · % da população · Figura 5 do artigo (Brasil)")
    nota("Como Ler a Série", SERIE_ITENS)
    fichas(list(IND))

    pergunta("Principais achados do artigo", fixo="Brasil · fixo")
    reg24 = uf[(uf["nivel"] == "Região") & (uf["ano"] == 2024)].set_index("UF")["esgoto"]
    inv17, inv21 = BR.loc[2017, "investimento_hab"], BR.loc[2021, "investimento_hab"]
    ritmo_br = np.polyfit(range(2017, 2022), BR.loc[2017:2021, "esgoto"].values, 1)[0]
    ritmo_nec = (90 - BR.loc[2024, "esgoto"]) / 9
    sem5 = universo[(universo["porte"] == "até 5 mil")]["cod6"]
    s5 = serie[serie["cod6"].isin(sem5) & serie["agua"].notna()].groupby("ano")["esgoto"].apply(lambda s: s.isna().mean() * 100)
    achados = [
        ("Avanço lento", f"O esgoto avança {fmt(ritmo_br, 2)} p.p. por ano (2017–2021); para chegar a 90% em 2033, "
                         f"precisaria de {fmt(ritmo_nec, 2)}. A água ficou estável e as perdas pioraram "
                         f"{fmt(BR.loc[2021, 'perdas'] - BR.loc[2017, 'perdas'])} p.p. no período"),
        ("Desigualdade persistente", f"Em 2024, o esgoto atende {fmt(reg24.max())}% da população {PREP_REGIAO[reg24.idxmax()]} "
                                     f"e {fmt(reg24.min())}% {PREP_REGIAO[reg24.idxmin()]}. Fora do Sudeste, o município "
                                     "típico não tem rede de esgoto"),
        ("Investimento sem acelerar o atendimento", f"No trecho comparável do SNIS, o investimento foi de R&#36; {fmt(inv17, 0)} "
                                                    f"para R&#36; {fmt(inv21, 0)} por habitante (2017–2021, valores correntes), "
                                                    "sem acelerar o esgoto. Em 2023 a fonte muda para o SINISA"),
        ("Municípios pequenos parados", f"Nos municípios de até 5 mil habitantes, {fmt(s5.get(2024))}% não têm rede de esgoto, "
                                        f"quase o mesmo de 2021 ({fmt(s5.get(2021))}%). Também são os que menos informam"),
    ]
    for col, (t, d) in zip(st.columns(4), achados):
        col.markdown(f"<div class='cartao'><b>{t}</b><br><span class='sub'>{d}.</span></div>", unsafe_allow_html=True)

    with st.expander("Qualidade dos dados: detalhes (completude por UF e saltos investigados)"):
        st.markdown(f"**Completude por UF e indicador, {ANO}** · % dos municípios que informaram")
        ROT_Q = {"agua": "Água", "perdas": "Perdas", "esgoto": "Esgoto", "tratamento": "Tratamento",
                 "coleta": "Coleta", "rede_pluvial": "Rede pluvial"}
        ordem_uf = sorted(UFS, key=lambda u: (["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"].index(REGIAO_DA_UF[u]), u))
        mq = qual[qual["ano"] == ANO].pivot(index="UF", columns="indicador", values="completude").reindex(ordem_uf)[list(ROT_Q)]
        fig = go.Figure(go.Heatmap(z=mq.values, x=[ROT_Q[c] for c in mq.columns], y=mq.index, zmin=0, zmax=100,
                                   colorscale="RdYlBu", text=mq.round(0).astype(int).astype(str).values,
                                   texttemplate="%{text}", hovertemplate="%{y} · %{x}: %{z:.0f}% informaram<extra></extra>",
                                   colorbar=dict(title="%", thickness=10)))
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(height=720, title=titulo(f"Esgoto e tratamento são os indicadores menos informados ({ANO})",
                                                   "vermelho: menos da metade dos municípios informou"))
        grafico(fig, f"{sistema(ANO)} {ANO} · % dos municípios da UF · Figura 2 do artigo (2024)")
        st.markdown("**Variações anuais acima de 10 p.p. nas séries estaduais** (Quadro 4 do artigo)")
        lista_s = []
        for c in IND:
            larga_c = UF_LARGA[c]
            for a in range(2018, 2025):
                for u, v in (larga_c[a] - larga_c[a - 1]).dropna().items():
                    if abs(v) > 10:
                        lista_s.append({"Indicador": IND[c]["curto"], "UF": u, "Transição": f"{a - 1}→{a}",
                                        "Variação (p.p.)": round(v, 1), "Tipo": tipo_salto(a),
                                        "Causa": CAUSAS.get((c, u, a), "mudança de método" if a in (2022, 2023)
                                                            else "provável revisão da informação do prestador")})
        tabela(pd.DataFrame(lista_s).sort_values(["Tipo", "Transição", "UF"]), hide_index=True)
        st.caption(f"{len(lista_s)} casos: as variações na troca de sistema e na mudança para a população do Censo "
                   "não são evolução. Fonte: série oficial por UF, SNIS 2017–2022 e SINISA 2023–2024.")

# ==============================================================================================
# Aba 2 · Estados e Regiões — onde está o problema?
# ==============================================================================================
with abas[1]:
    barra_filtro("est", nota_txt="com Todos, o mapa e o ranking usam 2024, o dado mais recente")
    ind = ind_sel
    cartoes_cobertura([ind], ANO)
    alertas([ind], ANO)
    todas = uf[(uf["nivel"] == "UF") & (uf["ano"] == ANO)][["UF", "regiao", ind]].dropna().copy()
    qa = qual[(qual["ano"] == ANO) & (qual["indicador"] == ind)].set_index("UF")
    todas["completude"] = todas["UF"].map(qa["completude"])
    todas["representatividade"] = todas["UF"].map(qa["representatividade"])
    d = todas[todas["UF"].isin(UFS_R if not UF_R else [u for u in UFS if REGIAO_DA_UF[u] == REG_R])].copy()
    asc = IND[ind]["melhor"] == "maior"
    ordem = d.sort_values(ind, ascending=not asc)["UF"].tolist()
    meta = IND[ind]["meta"]

    pergunta(f"Como estão as regiões em {ANO}?", com_ano=True)
    tr = uf[(uf["ano"] == ANO) & uf["UF"].isin(["Sudeste", "Centro-Oeste", "Sul", "Nordeste", "Norte", "BR"])].set_index("UF")
    tr = tr.loc[["Sudeste", "Centro-Oeste", "Sul", "Nordeste", "Norte", "BR"], list(IND)].rename(
        index={"BR": "Brasil"}, columns={c: IND[c]["curto"] + " (%)" for c in IND})
    tabela(tr.style.format("{:.1f}", na_rep="..."))
    st.caption(f"Fonte: {sistema(ANO)} {ANO} · agregados oficiais, % da população · Tabela 3 do artigo (2024)")

    if UF_R and UF_R in d["UF"].tolist():
        v = d.set_index("UF")[ind][UF_R]
        v_reg = uf[(uf["UF"] == REG_R) & (uf["ano"] == ANO)][ind].iloc[0]
        k1, k2, k3 = st.columns(3)
        k1.metric(f"{UF_NOME[UF_R][0]} · {IND[ind]['curto']}, {ANO}", pct(v))
        k1.caption(f"{REG_R}: {fmt(v_reg)}% · Brasil: {fmt(BR.loc[ANO, ind])}%")
        k2.metric(f"Posição entre as UFs do {REG_R}", f"{ordem.index(UF_R) + 1}ª de {len(ordem)}")
        k2.caption(f"Entre as 27 UFs: {todas.sort_values(ind, ascending=not asc)['UF'].tolist().index(UF_R) + 1}ª")
        if meta:
            k3.metric(f"Distância da Meta ({meta:.0f}%)", "meta atingida" if v >= meta else f"{fmt(meta - v)} p.p.")
        else:
            k3.metric("Mediana das UFs", pct(todas[ind].median()))

    c_mapa, c_rank = st.columns([1.25, 1])
    with c_mapa:
        pergunta(f"{IND[ind]['curto']} nos municípios: quem informou e quanto", com_ano=True)
        geo = geo_recorte(tuple(sorted(COD_UF[u] for u in UFS_R)))
        if geo is not None:
            mm = serie[(serie["ano"] == ANO) & serie["cod6"].isin(COD_R)][["cod6", "municipio", "UF", ind]]
            com = mm.dropna(subset=[ind])
            ids_geo = [f["id"] for f in geo["features"]]
            sem = [c for c in ids_geo if c not in set(com["cod6"])]
            nm = nomes["municipio"]
            fig = go.Figure()
            fig.add_trace(go.Choropleth(geojson=geo, locations=sem, featureidkey="id", z=[0] * len(sem),
                                        colorscale=[[0, CINZA_MAPA], [1, CINZA_MAPA]], showscale=False,
                                        marker_line_width=0, text=[f"<b>{nm.get(c, 'Município ' + c)}</b><br>Não informou "
                                                                   f"{IND[ind]['curto'].lower()} em {ANO}" for c in sem],
                                        hovertemplate="%{text}<extra></extra>", name="Não informou"))
            escala = ESCALA_AZUL[1:] if asc else ESCALA_AZUL[1:][::-1]
            fig.add_trace(go.Choropleth(geojson=geo, locations=com["cod6"], featureidkey="id", z=com[ind],
                                        zmin=0, zmax=100, colorscale=escala, marker_line_width=0,
                                        text=[f"<b>{m} ({u})</b><br>{IND[ind]['curto']} {ANO}: {fmt(v)}%"
                                              for m, u, v in zip(com["municipio"], com["UF"], com[ind])],
                                        hovertemplate="%{text}<extra></extra>",
                                        colorbar=dict(title="%", thickness=10, len=.55, x=1.0)))
            fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
            fig.update_layout(height=640, margin=dict(l=0, r=0, t=70, b=0), geo=dict(domain=dict(x=[0, 0.92], y=[0, 1])),
                              title=titulo(f"{fmt(len(sem), 0)} de {fmt(len(ids_geo), 0)} municípios sem dado de "
                                           f"{IND[ind]['curto'].lower()} em {ANO}",
                                           f"cinza = não informou · azul mais escuro = {'maior' if asc else 'menor'} valor"))
            grafico(fig, f"{sistema(ANO)} {ANO} e malha municipal do IBGE · % da população do município")
            if ind in ("esgoto", "tratamento"):
                st.caption("No esgoto, o cinza reúne o município sem rede e o que tem rede, mas não informou: "
                           "a base não permite separá-los.")
        else:
            st.info("A malha municipal não foi encontrada na pasta dados/. O ranking ao lado mostra os dados por UF.")
    with c_rank:
        pergunta("Quem precisa de atenção?", com_ano=True)
        dd = d.sort_values(ind, ascending=asc)
        atip = {u for u, *_ in saltos(ind, dd["UF"].tolist(), ano=ANO)} | set(dd.loc[dd["representatividade"] < 50, "UF"])
        cores = [LARANJA if u == UF_R else AZUL_MEDIO for u in dd["UF"]]
        hov = [f"<b>{u} · {UF_NOME[u][0]}</b><br>{fmt(v)}%" + (f" · {fmt(c, 0)}% dos municípios informaram" if pd.notna(c) else "")
               for u, v, c in zip(dd["UF"], dd[ind], dd["completude"])]
        fig = go.Figure(go.Bar(x=dd[ind], y=dd["UF"], orientation="h", marker_color=cores,
                               text=[fmt(v) + (" *" if u in atip else "") for u, v in zip(dd["UF"], dd[ind])],
                               textposition="outside", cliponaxis=False, hovertext=hov,
                               hovertemplate="%{hovertext}<extra></extra>"))
        if meta:
            fig.add_vline(x=meta, line_dash="dash", line_color=CINZA_ESC)
            fig.add_annotation(x=meta, y=1.0, yref="paper", yanchor="bottom", text=f"Meta {meta:.0f}%", showarrow=False,
                               font=dict(size=11, color=TEXTO2))
        rot = f"UFs do {REG_R}" if REG_R else "27 UFs"
        fig.update_layout(height=max(360, 30 * len(dd) + 130), xaxis_title="%", yaxis_title="", showlegend=False,
                          xaxis_range=[0, 118], title=titulo(f"Ranking · {rot}, {ANO}",
                                                             "* valor atípico: informantes com menos de metade da população ou salto acima de 10 p.p. no ano"),
                          margin=dict(l=10, r=30, t=70, b=40))
        grafico(fig, f"{sistema(ANO)} {ANO} · % da população · Figura 6 do artigo (esgoto, 2024)")

    pergunta("O agregado esconde o município típico", com_ano=True)
    dim = "UF" if REG_R else "regiao"
    ordem_dim = [u for u in UFS_R] if UF_R else ([u for u in UFS if REGIAO_DA_UF[u] == REG_R] if REG_R else
                                                 ["Sudeste", "Centro-Oeste", "Sul", "Nordeste", "Norte"])
    tip = serie[(serie["ano"] == ANO)].dropna(subset=["agua", "perdas"]).copy()
    tip["sem_rede"] = tip["esgoto"].isna()
    sem_rede = tip.groupby(dim)["sem_rede"].mean().reindex(ordem_dim) * 100
    agreg = uf[(uf["ano"] == ANO)].set_index("UF")["esgoto"].reindex(ordem_dim)
    cg1, cg2 = st.columns(2)
    with cg1:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=ordem_dim, y=agreg, name="Esgoto: % da população (agregado oficial)", marker_color=AZUL,
                             text=agreg.map(fmt), textposition="outside"))
        fig.add_trace(go.Bar(x=ordem_dim, y=sem_rede, name="% dos municípios sem rede declarada", marker_color=CEREJA,
                             text=sem_rede.map(fmt), textposition="outside"))
        fig.update_layout(barmode="group", height=430, yaxis_range=[0, 110], showlegend=True, yaxis_title="%",
                          title=titulo("Muita gente atendida não quer dizer muitos municípios com rede",
                                       f"esgoto, {ANO} · municípios com água e perdas informadas"))
        grafico(fig, f"{sistema(ANO)} {ANO} · % da população e % dos municípios · Figura 7 do artigo (2024)")
    with cg2:
        dist = serie[(serie["ano"] == ANO) & serie["agua"].notna()].assign(esgoto0=lambda x: x["esgoto"].fillna(0))
        fig = go.Figure()
        sub = dist[dist[dim].isin(ordem_dim)]
        for c, rot_c, cor in [("esgoto0", "Esgoto (0 = sem rede declarada)", AZUL), ("perdas", "Perdas na distribuição", CEREJA)]:
            fig.add_trace(go.Box(x=sub[dim], y=sub[c], name=rot_c, marker_color=cor, boxpoints=False))
        fig.update_xaxes(categoryorder="array", categoryarray=ordem_dim)
        fig.update_layout(boxmode="group", height=430, yaxis_range=[0, 100], yaxis_title="%", showlegend=True,
                          title=titulo("Distribuição dos municípios: esgoto e perdas",
                                       f"{ANO} · a linha no meio da caixa é a mediana"))
        grafico(fig, f"{sistema(ANO)} {ANO} · % por município · Figura 8 do artigo (2024)")
    med = dist.groupby(dim)["esgoto0"].median().reindex(ordem_dim)
    sem_mediana = [g_ for g_ in ordem_dim if med.get(g_, np.nan) == 0]
    aprender([f"Em {ANO}, {fmt(tip['sem_rede'].mean() * 100, 0)}% dos municípios do Brasil com água e perdas informadas "
              f"não declaram rede de esgoto; a mediana municipal do esgoto é {fmt(tip['esgoto'].fillna(0).median())}%.",
              (f"O município típico não tem rede em: <b>{', '.join(sem_mediana)}</b>." if sem_mediana else
               "Em todos os recortes mostrados, o município típico tem rede de esgoto."),
              "O agregado conta pessoas e pesa mais as cidades grandes; a mediana conta municípios."])

    st.divider()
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
    serie_temporal(fig, destaque=DESTAQUE)
    rotulos_fim(fig, fim)
    d_br = BR.loc[2021, ind] - BR.loc[2017, ind]
    if LOCAL_ID == "BR":
        acao = f"{IND[ind]['curto']} no Brasil: {pp(d_br)} de 2017 a 2021 e {pp(BR.loc[2024, ind] - BR.loc[2023, ind])} de 2023 a 2024"
    else:
        d_l = LOC.loc[2021, ind] - LOC.loc[2017, ind]
        melhor_que = (d_l > d_br) if asc else (d_l < d_br)
        acao = f"{IND[ind]['curto']} {LOCAL_PREP}: {pp(d_l)} de 2017 a 2021, {'melhor' if melhor_que else 'pior'} que o Brasil ({pp(d_br)})"
    fig.update_layout(title=titulo(acao, "% · regiões em cinza, Brasil em azul, filtro em laranja"), height=500)
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · agregados oficiais, % da população")
    larga = UF_LARGA[ind].reindex(d["UF"]).copy()
    larga.insert(0, "Região", larga.index.map(REGIAO_DA_UF))
    larga["Δ 2017–2021"] = larga[2021] - larga[2017]
    larga["Δ 2023–2024"] = larga[2024] - larga[2023]
    with st.expander("Tabela por UF, Ano a Ano"):
        tabela(larga.style.format("{:.1f}", na_rep="...", subset=[c for c in larga.columns if c != "Região"]))
        baixar(larga.reset_index(), f"ufs_{ind}_{LOCAL_ID}.csv")

    st.divider()
    pergunta("Comparar no tempo", fixo="escolha os itens")
    opcoes_cmp = ["Brasil"] + REGIOES + UFS
    padrao_cmp = ["Brasil"] + ([REG_R] if REG_R else []) + ([UF_R] if UF_R else [])
    with caixa():
        cmp_sel = st.multiselect(f"Comparar {IND[ind]['curto'].lower()} entre (até 5)", opcoes_cmp, max_selections=5,
                                 default=padrao_cmp, key=f"cmp_{LOCAL_ID}",
                                 format_func=lambda o: o if o in ["Brasil"] + REGIOES else f"{o} · {UF_NOME[o][0]}",
                                 help="Escolha até 5 itens entre Brasil, regiões e UFs. Vale só para o gráfico abaixo.")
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
            de_[rot] = (f"do {rot}" if o in ["Brasil"] + REGIOES else {"no": "do", "na": "da", "em": "de"}[UF_NOME[o][1]] + " " + rot)
            if pd.notna(s.get(2021)) and pd.notna(s.get(2017)):
                var[rot] = s.get(2021) - s.get(2017)
        if IND[ind]["meta"]:
            fig.add_hline(y=IND[ind]["meta"], line_dash="dash", line_color=CINZA_ESC,
                          annotation_text=f"Meta 2033: {IND[ind]['meta']:.0f}%", annotation_position="top left")
        serie_temporal(fig, destaque=DESTAQUE)
        rotulos_fim(fig, fim)
        if len(var) > 1:
            mais = max(var, key=var.get) if asc else min(var, key=var.get)
            menos = min(var, key=var.get) if asc else max(var, key=var.get)
            acao_c = f"De 2017 a 2021, a melhor evolução foi {de_[mais]} ({pp(var[mais])}) e a pior, {de_[menos]} ({pp(var[menos])})"
        else:
            acao_c = f"{IND[ind]['curto']}: {', '.join(r for r, *_ in fim)}"
        fig.update_layout(height=460, title=titulo(acao_c, f"{IND[ind]['nome']} · % · escolha os itens acima"))
        grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · agregados oficiais, % da população")
    else:
        st.caption("Escolha pelo menos um item para montar a comparação.")
    fichas([ind])

# ==============================================================================================
# Aba 3 · Municípios — consulta, perfis e porte
# ==============================================================================================
with abas[2]:
    barra_filtro("mun", ano=False, nota_txt="perfis e porte usam 2024, ano-base do agrupamento; o indicador muda o gráfico da consulta")
    ind = ind_sel
    cartoes_cobertura(["agua", "esgoto", "perdas"], 2024)
    alertas(["agua", "esgoto", "perdas"], 2024, com_saltos=False)

    # ---------- Consulta de municípios (ficha)
    lista = nomes[nomes["UF"].isin(UFS_R)].sort_values(["municipio", "UF"])
    rotulo_mun = lambda c: f"{lista.loc[c, 'municipio']} ({lista.loc[c, 'UF']})"
    pergunta("Consultar municípios")
    with caixa():
        escolhidos = st.multiselect("Municípios (até 5)", lista.index.tolist(), max_selections=5, format_func=rotulo_mun,
                                    key=f"mun_{LOCAL_ID}", placeholder="Todos (município típico do filtro)",
                                    help="Digite o nome para buscar. Vazio = Todos: mostra a mediana dos municípios do "
                                         "filtro. Um município abre a ficha; até 5 para comparar.")
    MUN_CORES = [LARANJA, "#8f6b4a", "#2f7a7a", "#7a5aa0", "#5d6d7e"]
    med_br = painel.groupby("ano")[ind].median()
    painel_r = painel[painel["UF"].isin(UFS_R)]
    n_r = painel_r.loc[painel_r["ano"] == 2024, "cod6"].nunique()

    if len(escolhidos) == 1:
        c0 = escolhidos[0]
        u0 = universo.set_index("cod6").loc[c0]
        m0 = serie[serie["cod6"] == c0].set_index("ano")
        g0 = grupos[grupos["cod6"] == c0]
        gnum = int(g0["grupo"].iloc[0]) if len(g0) else None
        porte0 = u0["porte"] if pd.notna(u0["porte"]) else None
        classe = universo[universo["porte"] == porte0]["cod6"] if porte0 else pd.Series(dtype=str)
        med_cl = serie[(serie["ano"] == 2024) & serie["cod6"].isin(classe)][list(IND)].median()
        avisos_m = []
        for c in IND:
            if all(a in m0.index for a in (2022, 2024)) and pd.notna(m0.loc[2022, c]) and pd.notna(m0.loc[2024, c]) \
                    and (2023 not in m0.index or pd.isna(m0.loc[2023, c])):
                avisos_m.append(f"não informou {IND[c]['curto'].lower()} em 2023, mas informou em 2022 e 2024")
        if 2024 in m0.index and pd.notna(m0.loc[2024, "agua"]) and pd.isna(m0.loc[2024, "esgoto"]):
            avisos_m.append("não declara rede pública de esgoto em 2024 (fossas sépticas não são medidas)")
        if gnum == 1 and len(g0) and g0["perdas"].iloc[0] > 50:
            avisos_m.append("está no grupo atendido, mas perde mais da metade da água: 'atendido' descreve o acesso, não a eficiência")
        perfil_txt = NOME_GRUPO[gnum] if gnum else "sem perfil (falta água ou perdas em 2024)"
        st.markdown(f"<div class='ficha' style='border-top-color:{COR_GRUPO.get(gnum, CINZA_ESC)}'>"
                    f"<span class='nome'>{lista.loc[c0, 'municipio']} ({lista.loc[c0, 'UF']})</span><br>"
                    f"<span class='linha'>População (2024): <b>{fmt(u0['pop'], 0)}</b> habitantes · Porte (IBGE): "
                    f"<b>{porte0 or 'sem dado'}</b> · Perfil: <b>{perfil_txt}</b> · Região: {u0['regiao']}</span></div>",
                    unsafe_allow_html=True)
        for col, c in zip(st.columns(4), IND):
            v = m0.loc[2024, c] if 2024 in m0.index else np.nan
            col.metric(f"{IND[c]['curto']}, 2024", pct(v),
                       delta(v - med_cl[c], sufixo=f" vs mediana dos municípios de {porte0}") if pd.notna(v) and porte0 else None,
                       delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                       help="% do município em 2024. A comparação é com a mediana dos municípios da mesma classe de porte do IBGE.")
            if IND[c]["meta"] and pd.notna(v):
                col.caption(f"Meta {IND[c]['meta']:.0f}% · " + ("atingida" if v >= IND[c]["meta"] else f"faltam {fmt(IND[c]['meta'] - v)} p.p."))
        if avisos_m:
            st.warning("⚠ " + "  \n⚠ ".join(f"{lista.loc[c0, 'municipio']} {a}." for a in avisos_m))

    if not escolhidos:
        med24 = painel_r[painel_r["ano"] == 2024][list(IND)].median()
        br24 = painel[painel["ano"] == 2024][list(IND)].median()
        for col, c in zip(st.columns(4), IND):
            col.metric(f"{IND[c]['curto']} · Mediana, 2024", pct(med24[c]),
                       delta(med24[c] - br24[c], sufixo=" vs mediana do Brasil") if LOCAL_ID != "BR" else None,
                       delta_color="inverse" if IND[c]["melhor"] == "menor" else "normal",
                       help="Mediana dos municípios do filtro (cada município pesa igual).")
        st.caption(f"Município típico {LOCAL_PREP}: mediana de {n_r:,} municípios do painel fixo.".replace(",", "."))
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
            bom = (v_l >= v_b) if IND[ind]["melhor"] == "maior" else (v_l < v_b)
            acao = (f"Município típico {LOCAL_PREP}: {IND[ind]['curto'].lower()} em {fmt(v_l)}% em 2024, "
                    f"{'melhor' if bom else 'pior'} que o do Brasil ({fmt(v_b)}%)")
        else:
            acao = f"Município típico do Brasil: {IND[ind]['curto'].lower()} em {fmt(v_b)}% em 2024"
        subt = "Mediana dos municípios do painel fixo · escolha municípios acima para consultá-los"
    else:
        ufs_esc = sorted({lista.loc[c, "UF"] for c in escolhidos})
        uf_ref = ufs_esc[0] if len(ufs_esc) == 1 else None
        fig = go.Figure()
        fim = []
        base_ref = painel[painel["UF"] == uf_ref] if uf_ref else painel_r
        rot_ref = f"Mediana {uf_ref}" if uf_ref else f"Mediana {LOCAL_NOME}"
        refs = [(rot_ref, base_ref, AZUL, 3, "solid")] + ([("Mediana Brasil", painel, CINZA_ESC, 2, "dash")]
                                                          if rot_ref != "Mediana Brasil" else [])
        for rot, base, cor, larg, traco in refs:
            s = linha(fig, base.groupby("ano")[ind].median().reset_index().rename(columns={ind: "valor"}), rot, cor, larg, traco)
            fim.append((rot, s.get(2024), cor, False))
        vals = {}
        for k_, c in enumerate(escolhidos):
            mm = serie[serie["cod6"] == c].sort_values("ano")
            s = linha(fig, mm.rename(columns={ind: "valor"}), lista.loc[c, "municipio"], MUN_CORES[k_], 4 if k_ == 0 else 3,
                      ref=med_br.to_dict())
            fim.append((lista.loc[c, "municipio"], s.get(2024), MUN_CORES[k_], True))
            vals[lista.loc[c, "municipio"]] = s.get(2024)
        vv = {k: v for k, v in vals.items() if pd.notna(v)}
        v_ref = base_ref[base_ref["ano"] == 2024][ind].median()
        if len(escolhidos) == 1 and vv:
            nm_, v_m = next(iter(vv.items()))
            bom = (v_m >= v_ref) if IND[ind]["melhor"] == "maior" else (v_m < v_ref)
            acao = f"{nm_}: {IND[ind]['curto'].lower()} em {fmt(v_m)}% em 2024, {'melhor' if bom else 'pior'} que a {rot_ref.lower()} ({fmt(v_ref)}%)"
        elif len(vv) > 1:
            asc = IND[ind]["melhor"] == "maior"
            melhor = max(vv, key=vv.get) if asc else min(vv, key=vv.get)
            pior = min(vv, key=vv.get) if asc else max(vv, key=vv.get)
            acao = f"{IND[ind]['curto']} em 2024: melhor {melhor} ({fmt(vv[melhor])}%), pior {pior} ({fmt(vv[pior])}%)"
        else:
            acao = f"{IND[ind]['curto']}: sem dado em 2024 para os municípios escolhidos"
        subt = "% da população do município · medianas no painel fixo"
    serie_temporal(fig, censo=False)
    rotulos_fim(fig, fim)
    fig.update_layout(height=440, title=titulo(acao, subt))
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · % da população do município")

    # ---------- Perfis (K-Means, K = 3)
    st.divider()
    pergunta("Que perfis de município existem?", fixo="2024 · fixo")
    G = grupos[grupos["UF"].isin(UFS_R)]
    centro = grupos.groupby("grupo")[["agua", "esgoto", "perdas"]].mean()
    descr = G.groupby("grupo").agg(n=("cod6", "size"), pop=("populacao", "sum"), agua=("agua", "median"),
                                   esgoto=("esgoto", "median"), perdas=("perdas", "median")).reindex([1, 2, 3])
    textos = {1: "Rede de esgoto ampla. Exemplos: São Paulo, Rio de Janeiro e Brasília.",
              2: "Sem rede ou com rede pequena, mas perdas próximas às do grupo 1. Exemplos: São Gonçalo, Duque de Caxias.",
              3: "Sem rede ou com rede pequena e perde mais da metade da água. Exemplos: Belém, Maceió."}
    for col, k in zip(st.columns(3), [1, 2, 3]):
        r = descr.loc[k]
        corpo = (f"<span class='sub'>Nenhum município deste grupo {LOCAL_PREP}.</span>" if pd.isna(r["n"]) else
                 f"<span class='num'><b>{fmt(r['n'], 0)}</b> municípios ({fmt(r['n'] / len(G) * 100, 0)}% {LOCAL_PREP}) · "
                 f"<b>{fmt(r['pop'] / 1e6)}</b> mi hab.<br>Medianas: água {fmt(r['agua'])}% · esgoto {fmt(r['esgoto'])}% · "
                 f"perdas {fmt(r['perdas'])}%</span>")
        col.markdown(f"<div class='cartao' style='border-top:5px solid {COR_GRUPO[k]}'><b>{NOME_GRUPO[k]}</b><br>"
                     f"<span class='sub'>Centro (Brasil): água {fmt(centro.loc[k, 'agua'])}% · esgoto {fmt(centro.loc[k, 'esgoto'])}% · "
                     f"perdas {fmt(centro.loc[k, 'perdas'])}%. {textos[k]}</span><br><br>{corpo}</div>", unsafe_allow_html=True)
    with st.expander("ⓘ Como os perfis foram definidos (K-Means, K = 3)"):
        st.markdown("Os 5.054 municípios com água e perdas informadas em 2024 foram agrupados pelo **K-Means**, com "
                    "água, esgoto e perdas padronizados (escore-z). Cada perfil é definido pelo seu **centro**, os valores "
                    "médios dos municípios que o compõem. A silhueta de K = 2 (0,358) e a de K = 3 (0,357) empatam; "
                    "K = 3 foi escolhido porque separa, entre os municípios sem rede, os que **perdem muita água**. "
                    "Os grupos são estáveis (ARI ≥ 0,99 com 10 sementes). Os grupos 2 e 3 se diferenciam só pelas perdas, "
                    "com fronteira em torno de 40%. Sem rede pública declarada, o esgoto entra como zero.")
        fig = go.Figure(go.Scatter(x=km["K"], y=km["silhueta"], mode="lines+markers", line=dict(color=AZUL, width=3),
                                   hovertemplate="K = %{x}: silhueta %{y:.3f}<extra></extra>"))
        fig.add_vline(x=3, line_dash="dot", line_color=LARANJA, annotation_text="K escolhido")
        fig.update_layout(height=280, xaxis_title="K (número de grupos)", yaxis_title="Silhueta média",
                          title=titulo("Silhueta: K = 2 e K = 3 empatam", "maior é melhor"))
        grafico(fig, "SINISA 2024 · Figura 3 do artigo")

    cmap = {NOME_GRUPO[k]: COR_GRUPO[k] for k in NOME_GRUPO}
    fig = px.scatter(G.sort_values("grupo"), x="esgoto", y="perdas", color="grupo_nome", hover_name="municipio",
                     hover_data={"UF": True, "agua": ":.1f", "esgoto": ":.1f", "perdas": ":.1f", "grupo_nome": False},
                     color_discrete_map=cmap, opacity=.6, category_orders={"grupo_nome": list(NOME_GRUPO.values())},
                     labels={"agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)", "UF": "UF"})
    fig.update_traces(marker=dict(size=6))
    n1 = descr.loc[1, "n"] if pd.notna(descr.loc[1, "n"]) else 0
    p1 = descr.loc[1, "pop"] / descr["pop"].sum() * 100 if descr["pop"].sum() else np.nan
    fig.update_layout(height=520, xaxis_title="Atendimento de esgoto (%)", yaxis_title="Perdas na distribuição (%)",
                      showlegend=True, xaxis_range=[-3, 103], yaxis_range=[-3, 103],
                      title=titulo(f"{fmt(n1 / max(len(G), 1) * 100, 0)}% dos municípios {LOCAL_PREP} estão no grupo atendido, "
                                   f"com {fmt(p1, 0)}% da população", f"{len(G):,} municípios em 2024".replace(",", ".")))
    grafico(fig, "SINISA 2024 · % · Figura 10 e Tabela 5 do artigo (Brasil)")
    aprender(["Os grupos 2 e 3 ficam colados no esgoto zero (sem rede declarada): o que os separa é a eficiência, "
              "com fronteira em torno de 40% de perdas.",
              f"O grupo atendido reúne {fmt(p1, 0)}% da população {LOCAL_PREP} em {fmt(n1 / max(len(G), 1) * 100, 0)}% dos "
              "municípios: o atendimento está concentrado nas cidades maiores.",
              "89 municípios do grupo atendido perdem mais da metade da água, como Boa Vista e Belo Horizonte."])
    dim = "UF" if REG_R else "regiao"
    dist_p = (pd.crosstab(G[dim], G["grupo"], normalize="index") * 100).reindex(UFS_R if REG_R else REGIOES).dropna(how="all")
    fig = go.Figure()
    for k in [1, 2, 3]:
        if k in dist_p.columns:
            fig.add_trace(go.Bar(y=dist_p.index, x=dist_p[k], name=NOME_GRUPO[k], orientation="h", marker_color=COR_GRUPO[k],
                                 hovertemplate=f"%{{y}} · grupo {k}: %{{x:.0f}}% dos municípios<extra></extra>"))
    fig.update_layout(barmode="stack", height=max(300, 34 * len(dist_p) + 120), xaxis_title="% dos municípios",
                      showlegend=True, xaxis_range=[0, 100],
                      title=titulo("Distribuição dos perfis " + ("por UF" if REG_R else "por região"), "% dos municípios"))
    grafico(fig, "SINISA 2024 · % dos municípios")
    with st.expander("Tabela dos municípios e download"):
        tt = G[["municipio", "UF", "agua", "esgoto", "perdas", "tratamento", "grupo_nome"]].rename(columns={
            "municipio": "Município", "agua": "Água (%)", "esgoto": "Esgoto (%)", "perdas": "Perdas (%)",
            "tratamento": "Tratamento (%)", "grupo_nome": "Perfil"})
        tabela(tt.sort_values(["UF", "Município"]), hide_index=True)
        baixar(tt, f"perfis_{LOCAL_ID}.csv")

    # ---------- Porte (classes de tamanho do IBGE)
    st.divider()
    pergunta("O tamanho do município faz diferença?", fixo="2024 · classes do IBGE")
    pm = serie[serie["agua"].notna() & serie["cod6"].isin(COD_R)].merge(universo[["cod6", "porte"]], on="cod6")
    pm["sem_rede"] = pm["esgoto"].isna()
    pm["esgoto0"] = pm["esgoto"].fillna(0)
    p24 = pm[pm["ano"] == 2024].dropna(subset=["porte"])
    tab_p = p24.groupby("porte", observed=True).agg(**{
        "Municípios": ("cod6", "size"), "Sem rede (%)": ("sem_rede", lambda s: s.mean() * 100),
        "Esgoto, mediana (%)": ("esgoto0", "median"), "Perdas, mediana (%)": ("perdas", "median"),
        "Informam tratamento (%)": ("tratamento", lambda s: s.notna().mean() * 100)})
    gp = G.merge(universo[["cod6", "porte"]], on="cod6")
    tab_p["No grupo 1 (%)"] = gp.groupby("porte", observed=True)["grupo"].apply(lambda s: (s == 1).mean() * 100)
    cp1, cp2 = st.container(), st.container()
    with cp1:
        tabela(tab_p.style.format({"Municípios": "{:,.0f}", "Sem rede (%)": "{:.1f}", "Esgoto, mediana (%)": "{:.1f}",
                                   "Perdas, mediana (%)": "{:.1f}", "Informam tratamento (%)": "{:.1f}",
                                   "No grupo 1 (%)": "{:.1f}"}, na_rep="..."))
        st.caption("Fonte: SINISA 2024 · municípios com água informada; esgoto ausente = sem rede declarada · "
                   "classes de tamanho do IBGE (MUNIC) · Tabela 4 do artigo (Brasil)")
    with cp2:
        ev = pm.dropna(subset=["porte"]).groupby(["porte", "ano"], observed=True)["sem_rede"].mean().reset_index()
        ev["sem_rede"] *= 100
        fig = go.Figure()
        cores_p = ["#23384d", "#3a5a78", "#6a89a9", "#97afc8", CINZA_ESC, "#c9a227", LARANJA]
        fim = []
        for cl, cor in zip(CLASSES, cores_p):
            dcl = ev[ev["porte"] == cl]
            if len(dcl):
                s = linha(fig, dcl.rename(columns={"sem_rede": "valor"}), cl, cor, 3 if cl == "até 5 mil" else 2)
                fim.append((cl, s.get(2024), cor, cl == "até 5 mil"))
        serie_temporal(fig, y_titulo="% dos municípios sem rede", censo=False, destaque=None)
        rotulos_fim(fig, fim, espaco=4.5)
        fig.update_layout(height=430, title=titulo("Nos municípios pequenos, a rede de esgoto parou de avançar depois de 2021",
                                                   "% dos municípios sem rede de esgoto declarada, por classe de tamanho"))
        grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · porte pela população de 2024")
    fichas(["agua", "esgoto", "perdas"])

# ==============================================================================================
# Aba 4 · Resíduos e drenagem
# ==============================================================================================
with abas[3]:
    rot_rd = {"coleta": "Coleta de Resíduos", "mun_inadequada_100_pct": "Disposição 100% Inadequada",
              "rede_pluvial_mediana": "Vias com Rede Pluvial"}
    barra_filtro("res", indicador=False, nota_txt="resíduos e drenagem têm indicadores próprios")
    cartoes_cobertura(["coleta", "rede_pluvial"], ANO)
    alertas(["coleta", "rede_pluvial"], ANO)
    if LOCAL_ID == "BR":
        d = rd_uf[rd_uf["UF"] == "BR"]
    elif UF_R:
        d = rd_uf[rd_uf["UF"] == UF_R]
    else:
        d = rd_reg[rd_reg["UF"] == REG_R]
    d = d.sort_values("ano").set_index("ano")

    def val(c, a):
        return d[c].get(a, np.nan)

    def var_rd(c):
        return None if ANO in (2017, 2023) else delta(val(c, ANO) - val(c, ANO - 1), sufixo=f" em {ANO - 1}–{ANO}")
    pergunta(f"Como estão os outros componentes em {ANO}?", com_ano=True)
    k1, k2, k3 = st.columns(3)
    k1.metric(f"Coleta de Resíduos, {ANO}", pct(val("coleta", ANO)), var_rd("coleta"),
              help="% da população com coleta de resíduos domiciliares (ponderado pela população)")
    k2.metric(f"Municípios com Disposição 100% Inadequada, {ANO}", pct(val("mun_inadequada_100_pct", ANO)),
              var_rd("mun_inadequada_100_pct"), delta_color="inverse", help="Só medido no SINISA (2023–2024)")
    if ANO <= 2022:
        k2.caption("Indicador só existe no SINISA (2023–2024).")
    k3.metric(f"Vias com Rede Pluvial (Mediana), {ANO}", pct(val("rede_pluvial_mediana", ANO)), var_rd("rede_pluvial_mediana"))

    pergunta("Está melhorando?")
    fig = go.Figure()
    fim = []
    for c, rot, cor, larg in [("coleta", "Coleta de Resíduos", AZUL, 4), ("pavimentacao_mediana", "Vias Pavimentadas", CINZA_ESC, 2.5),
                              ("rede_pluvial_mediana", "Rede Pluvial", LARANJA, 4), ("mun_inadequada_100_pct", "Disp. 100% Inadequada", CEREJA, 2.5)]:
        s = linha(fig, d.reset_index().rename(columns={c: "valor"}), rot, cor, larg)
        fim.append((rot, s.get(2024), cor, larg > 3))
    serie_temporal(fig, censo=False, destaque=DESTAQUE)
    rotulos_fim(fig, fim)
    fig.update_layout(height=440, title=titulo(
        f"{LOCAL_NOME}: coleta de resíduos em {fmt(val('coleta', 2024), 0)}%, mas rede pluvial em só "
        f"{fmt(val('rede_pluvial_mediana', 2024), 0)}% das vias (2024)",
        "% · coleta ponderada pela população · drenagem pela mediana dos municípios"))
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · todos os respondentes de cada ano · Figura 9 do artigo (Brasil)")
    aprender([f"A coleta de resíduos alcança {fmt(val('coleta', 2024), 0)}% da população {LOCAL_PREP}: é o componente mais "
              "próximo da universalização.",
              f"A drenagem é o mais atrasado: na mediana, {fmt(val('rede_pluvial_mediana', 2024), 0)}% das vias urbanas têm rede pluvial.",
              "Pavimentar não é drenar: a pavimentação avança muito mais do que a rede pluvial."])
    st.caption("O número de municípios que responde cresce ao longo da série; a entrada de municípios menores em "
               "2020–2021 afeta a coleta (efeito de composição).")

    pergunta("Quem precisa de atenção?", com_ano=True)
    r_ano = rd_uf[(rd_uf["ano"] == ANO) & rd_uf["UF"].isin([u for u in UFS if (REG_R is None or REGIAO_DA_UF[u] == REG_R)])].copy()
    for col, ind_rd in zip(st.columns(2), ["coleta", "rede_pluvial_mediana"]):
        rr = r_ano.dropna(subset=[ind_rd]).sort_values(ind_rd)
        fig = go.Figure(go.Bar(x=rr[ind_rd], y=rr["UF"], orientation="h",
                               marker_color=[LARANJA if u == UF_R else AZUL_MEDIO for u in rr["UF"]],
                               text=rr[ind_rd].map(fmt), textposition="outside", cliponaxis=False,
                               hovertemplate="<b>%{y}</b>: %{x:.1f}%<extra></extra>"))
        fig.update_layout(height=max(360, 26 * len(rr) + 130), xaxis_title="%", yaxis_title="", xaxis_range=[0, 118],
                          showlegend=False, title=titulo(f"{rot_rd[ind_rd]} por UF, {ANO}",
                                                         "melhor no topo" + (" · laranja = UF do filtro" if UF_R else "")),
                          margin=dict(l=10, r=30, t=70, b=10))
        with col:
            grafico(fig, f"{sistema(ANO)} {ANO} · %")
    baixar(r_ano[["UF", "coleta", "mun_inadequada_100_pct", "rede_pluvial_mediana"]], f"residuos_{LOCAL_ID}_{ANO}.csv")
    fichas(["coleta", "inadequada", "rede_pluvial"])

# ==============================================================================================
# Aba 5 · Metas 2033 — quem chega lá?
# ==============================================================================================
with abas[4]:
    barra_filtro("met", opcoes_ind=["agua", "esgoto"], ano=False, nota_txt="metas de 2033 só existem para água e esgoto")
    ind_s = ind_sel if ind_sel in ("agua", "esgoto") else "esgoto"
    meta_s = IND[ind_s]["meta"]
    nota("Cenário, não previsão", [
        "<b>Como é feito:</b> aplica ao valor de 2024 o ritmo de uma janela de anos (reta de mínimos quadrados).",
        "<b>O que significa:</b> mostra o que acontece se o ritmo continuar igual. Na validação, a reta errou mais do "
        "que repetir o último valor, por isso não é uma previsão.",
        "<b>Cenário otimista:</b> a meta legal é de coleta e tratamento, e o indicador mede só a coleta.",
    ])
    JANELAS = {"2017–2021 (adotada)": list(range(2017, 2022)), "2018–2022": list(range(2018, 2023)),
               "2017–2022": list(range(2017, 2023)), "2023–2024 (só SINISA)": [2023, 2024]}
    with caixa():
        jan = st.segmented_control("Janela da tendência", list(JANELAS), default="2017–2021 (adotada)", key="janela_metas",
                                   help="Muda os anos usados para medir o ritmo observado (análise de sensibilidade do artigo).")
        jan = jan or "2017–2021 (adotada)"
        sb = sens.set_index("janela")
        st.caption("Brasil chega a 90% de esgoto em " + " · ".join(f"{fmt(sb.loc[j, 'Brasil chega a 90% em'], 0).replace('.', '')} "
                                                                   f"({j.split(' ')[0]})" for j in sb.index)
                   + ": em nenhuma janela antes de 2033 (Tabela 6 do artigo).")
    anos_j = JANELAS[jan]
    linhas_t = []
    for u, s in UF_LARGA[ind_s].iterrows():
        beta = np.polyfit(anos_j, s.loc[anos_j].values, 1)[0]
        falta = max(meta_s - s[2024], 0)
        ano_m = 2024.0 if falta == 0 else (2024 + falta / beta if beta > 0 else np.inf)
        linhas_t.append({"UF": u, "valor_2024": s[2024], "ritmo_observado": beta, "ritmo_necessario": falta / 9,
                         "ritmo_2023_2024": s[2024] - s[2023], "ano_projetado": ano_m})
    t = pd.DataFrame(linhas_t)
    t["ano_rotulo"] = t["ano_projetado"].map(lambda a: "já atingiu" if a <= 2024 else ("sem avanço" if not np.isfinite(a)
                                             else ("após 2100" if a > 2100 else str(int(np.ceil(a))))))
    t = t[t["UF"].isin([u for u in UFS if REG_R is None or REGIAO_DA_UF[u] == REG_R])]
    t["status"] = np.select([t["ano_projetado"] <= 2033, t["ano_projetado"] <= 2040], [3, 2], 1)
    t["Situação"] = t["status"].map({3: "Até 2033", 2: "Entre 2034 e 2040", 1: "Depois de 2040 ou sem avanço"})
    cont = t["status"].value_counts()

    pergunta(f"Quem chega à meta de {meta_s:.0f}% em 2033? ({len(t)} UFs{' do ' + REG_R if REG_R else ''})", fixo=f"2024 · janela {jan}")
    k1, k2, k3 = st.columns(3)
    k1.metric("Atingem até 2033", plural(int(cont.get(3, 0)), "UF", "UFs"))
    k2.metric("Entre 2034 e 2040", plural(int(cont.get(2, 0)), "UF", "UFs"))
    k3.metric("Depois de 2040 ou sem avanço", plural(int(cont.get(1, 0)), "UF", "UFs"))
    if ind_s == "esgoto" and "RR" in t.loc[t["status"] == 3, "UF"].tolist():
        st.warning("⚠ **Roraima** aparece no ritmo da meta, mas esse ritmo veio só de **Boa Vista** (66% da população), "
                   "que levou o esgoto de 62,5% para 92,1% entre 2017 e 2021. Dos outros 14 municípios, 11 não têm rede, "
                   "e o estado está parado entre 64% e 66% desde 2021. **Na prática, Roraima está fora do ritmo.**")
    if ind_s == "agua" and "PI" in t.loc[t["status"] == 3, "UF"].tolist():
        st.warning("⚠ O **Piauí** aparece na meta de água por causa da baixa cobertura da pesquisa em 2024 (só 36 dos 222 "
                   "municípios informaram). Na prática, nenhuma UF está no ritmo da meta de água.")
    if jan.startswith("2023"):
        st.info("A janela 2023–2024 tem só dois pontos e inclui saltos atípicos (Piauí e Sergipe): é a mais otimista e a menos confiável.")

    tt = t.sort_values("ritmo_necessario")
    no_ritmo = tt["ritmo_observado"] >= tt["ritmo_necessario"]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_necessario"], name="Ritmo necessário até 2033", orientation="h",
                         marker_color="#cfd6df", hovertemplate="<b>%{y}</b> · necessário: %{x:.2f} p.p./ano<extra></extra>"))
    fig.add_trace(go.Bar(y=tt["UF"], x=tt["ritmo_observado"].clip(lower=0), name=f"Ritmo observado {jan.split(' ')[0]}",
                         orientation="h", width=.45,
                         marker_color=[LARANJA if u == UF_R else (VERDE if ok else AZUL) for u, ok in zip(tt["UF"], no_ritmo)],
                         hovertemplate="<b>%{y}</b> · observado: %{x:.2f} p.p./ano<extra></extra>"))
    fig.update_layout(barmode="overlay", height=max(320, 26 * len(tt) + 140), xaxis_title="Pontos percentuais por ano",
                      yaxis_title="", showlegend=True,
                      title=titulo("Na maioria das UFs, o ritmo necessário é várias vezes o observado",
                                   "verde = UF no ritmo da meta · cinza claro = ritmo necessário"))
    grafico(fig, f"SNIS e SINISA · tendência {jan.split(' ')[0]}, ponto de partida 2024 · Figura 11 do artigo (esgoto, 2017–2021)")
    limite = tt[(tt["status"] == 3) & ((tt["ritmo_observado"] - tt["ritmo_necessario"]).abs() < 0.3) & (tt["ritmo_necessario"] > 0)]
    gapmax = tt.assign(r=tt["ritmo_necessario"] - tt["ritmo_observado"].clip(lower=0)).sort_values("r").iloc[-1]
    itens = [f"{plural(int(cont.get(3, 0)), 'UF chega', 'UFs chegam')} à meta até 2033 no ritmo de {jan.split(' ')[0]}."]
    if len(limite):
        itens.append(f"No limite, chegam exatamente em 2033 e qualquer desaceleração as tira da meta: <b>{', '.join(limite['UF'])}</b>.")
    itens.append(f"Maior distância: <b>{gapmax['UF']}</b>, que precisaria de {fmt(gapmax['ritmo_necessario'], 2)} p.p. por ano e "
                 f"avançou {fmt(max(gapmax['ritmo_observado'], 0), 2)}.")
    aprender(itens)

    pergunta("Simulador: e se o ritmo mudar?", fixo="escolha o ritmo")
    with caixa():
        c1, c2 = st.columns([1, 2])
        agregado = REG_R if REG_R else "Brasil"
        if UF_R:
            uf_s = UF_R
            c1.markdown(f"<div style='padding-top:.5rem'>UF do filtro:<br><b>{UF_R} · {UF_NOME[UF_R][0]}</b></div>",
                        unsafe_allow_html=True)
        else:
            uf_s = c1.selectbox("UF", ["Todas"] + t["UF"].tolist(), key=f"sim_uf_{REG_R}",
                                format_func=lambda u: f"Todas ({agregado})" if u == "Todas" else f"{u} · {UF_NOME[u][0]}")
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
        opcoes = {f"Observado {jan.split(' ')[0]}": max(p["ritmo_observado"], 0.0), "Necessário para a meta": p["ritmo_necessario"],
                  "Personalizado": None}
        escolha = c2.radio("Ritmo da simulação", list(opcoes), horizontal=True, key="ritmo_sim")
        ritmo = (st.slider("Ritmo anual (p.p. por ano)", 0.0, 10.0, float(round(max(p["ritmo_observado"], 0.0), 1)), 0.1,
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
    k1.metric("Ritmo simulado", f"{fmt(ritmo, 2)} p.p./ano")
    k2.metric("Ritmo necessário até 2033", f"{fmt(p['ritmo_necessario'], 2)} p.p./ano")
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
                      showlegend=False, yaxis_title="% da população",
                      title=titulo(f"{nome_s}: {fmt(proj_v[-1])}% em 2033 no ritmo escolhido, {ano_meta}",
                                   f"{IND[ind_s]['nome']} · azul = observado, laranja = simulação, pontilhado = trajetória necessária"))
    grafico(fig, "SNIS 2017–2022 e SINISA 2023–2024 · simulação a partir de 2024")
    with st.expander("Tabela das UFs"):
        tab = t.sort_values(["status", "valor_2024"], ascending=[False, False])[
            ["UF", "Situação", "valor_2024", "ritmo_observado", "ritmo_necessario", "ritmo_2023_2024", "ano_rotulo"]].rename(columns={
            "valor_2024": "Valor 2024 (%)", "ritmo_observado": f"Ritmo {jan.split(' ')[0]}", "ritmo_necessario": "Ritmo necessário",
            "ritmo_2023_2024": "Variação 2023–2024", "ano_rotulo": "Ano projetado da meta"})
        tabela(tab.style.format({"Valor 2024 (%)": "{:.1f}", f"Ritmo {jan.split(' ')[0]}": "{:+.2f}", "Ritmo necessário": "{:.2f}",
                                 "Variação 2023–2024": "{:+.1f}"}, na_rep="..."), hide_index=True)
        baixar(tab, f"metas_2033_{ind_s}_{LOCAL_ID}.csv")
    fichas([ind_s])

# ==============================================================================================
# Rodapé · sobre os dados, rastreabilidade e limitações
# ==============================================================================================
st.markdown("<br>", unsafe_allow_html=True)
r1, r2 = st.columns(2)
with r1.expander("ⓘ Sobre os dados"):
    st.markdown(f"""
<div class="numero-base">8 anos</div><div class="rotulo-base">2017–2024 · SNIS (2017–2022) e SINISA (2023–2024), Ministério das Cidades</div>
<div class="numero-base">27 UFs</div><div class="rotulo-base">26 Estados e o Distrito Federal</div>
<div class="numero-base">{len(universo):,}</div><div class="rotulo-base">Municípios na base</div>
<div class="numero-base">647</div><div class="rotulo-base">Planilhas originais integradas no notebook</div>
""".replace(",", "."), unsafe_allow_html=True)
    st.markdown("**Metas de 2033** (Lei 14.026/2020): 99% da população com água e 90% com coleta e tratamento de esgoto.")
    st.markdown("**Onde cada indicador aparece** (artigo · notebook · painel)")
    tabela(pd.DataFrame([
        ("Atendimento de água", "Figura 5; Tabelas 3 e 5", "3.2, 4.8, 4.13, 5 e 7", "Visão Geral; Estados e Regiões; Municípios; Metas 2033"),
        ("Atendimento de esgoto", "Figuras 5 a 8, 10 e 11; Tabelas 3 a 5", "3.2, 4.8, 4.12, 4.13, 5, 7, 8 e 9", "todas as abas de água e esgoto"),
        ("Esgoto tratado", "Figura 5; Tabelas 3 e 4", "3.2, 4.8, 4.12 e 8", "Visão Geral; Estados e Regiões; Municípios"),
        ("Perdas na distribuição", "Figuras 5, 8 e 10; Tabelas 3 a 5", "3.2, 4.4, 4.8, 4.13, 5, 8 e 9", "Visão Geral; Estados e Regiões; Municípios"),
        ("Coleta, disposição e rede pluvial", "Figura 9", "3.2 e 4.11", "Resíduos e Drenagem"),
        ("Sem rede declarada", "Figuras 7 e 8; Tabela 4", "3.2, 4.3, 4.13, 5, 8 e 9", "Estados e Regiões; Municípios"),
        ("Completude da informação", "Figuras 1 e 2", "4.2 e 4.12", "cartões de cobertura em todas as abas"),
    ], columns=["Indicador", "Artigo", "Notebook (seções)", "Painel"]), hide_index=True)
with r2.expander("⚠ Limitações"):
    st.markdown("- Dados autodeclarados pelos prestadores, sem auditoria.\n"
                "- Quebras de série em 2022 (Censo) e 2023 (SINISA).\n"
                "- Esgoto medido só como rede pública: fossas sépticas não entram.\n"
                "- Esgoto e tratamento pouco informados, sobretudo nos municípios pequenos e no Norte e Nordeste; "
                "a base não distingue o município sem rede do que não informou.\n"
                "- Agregados ponderados pela população refletem sobretudo as cidades grandes.\n"
                "- Grupos do K-Means com estrutura moderada (silhueta 0,36).\n"
                "- Projeção é cenário, não previsão; a meta de esgoto é aproximada pela coleta.\n"
                "- Investimento em valores correntes, com mudança de fonte em 2023.")
st.caption("Projeto Integrador IV · IESB, 2026 · Eduardo Alves de Araújo · Dados: SNIS e SINISA (Ministério das Cidades) · "
           "malha municipal: IBGE")
