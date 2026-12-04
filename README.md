# Evolução do Saneamento Básico no Brasil, 2017–2024

[![Abrir o dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://saneamento-brasil.streamlit.app/)
[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Edu0802/saneamento-brasil-2017-2024/blob/main/notebook/saneamento_2017_2024.ipynb)

**Dashboard interativo:** [saneamento-brasil.streamlit.app](https://saneamento-brasil.streamlit.app/)

Análise da evolução do saneamento básico (**água, esgoto, resíduos sólidos e drenagem urbana**) dos estados e municípios brasileiros de 2017 a 2024, com dados oficiais do Ministério das Cidades:

- **SNIS** · Sistema Nacional de Informações sobre Saneamento (2017–2022)
- **SINISA** · Sistema Nacional de Informações em Saneamento Básico (2023–2024)

**Projeto Integrador IV (P2) · IESB · Bacharelado em Ciência de Dados**
**Autor:** Eduardo Alves de Araújo

---

## Questão de Pesquisa

Como evoluiu o saneamento básico dos estados e municípios brasileiros entre 2017 e 2024, que perfis de atendimento existem entre os municípios e, mantido o ritmo observado, quais estados atingem as metas de 2033 do Marco Legal do Saneamento (Lei 14.026/2020: 99% da população com água e 90% com coleta e tratamento de esgoto)?

## Principais Resultados

- **Avanço lento:** no trecho comparável do SNIS (2017–2021), o esgoto avançou 0,87 ponto percentual por ano; para chegar a 90% em 2033, precisaria de 3,08. A água ficou estável e as perdas pioraram 2,0 pontos.
- **Desigualdade persistente:** em 2024, o esgoto atende 81,9% da população no Sudeste e 24,6% no Norte; fora do Sudeste, o município típico não tem rede de esgoto.
- **Municípios pequenos parados:** nos municípios de até 5 mil habitantes (classes de tamanho do IBGE), 63,4% não têm rede de esgoto, quase o mesmo de 2021.
- **Três perfis de municípios (K-Means):** Grupo 1 – Atendido (64,6% da população), Grupo 2 – Esgoto baixo, perdas baixas e Grupo 3 – Esgoto baixo, perdas altas.
- **Metas de 2033:** no ritmo de 2017–2021, 6 das 27 UFs atingem a meta de esgoto pelo método; na prática, 5, porque o avanço de Roraima veio só da capital. O Brasil não chega à meta em nenhuma janela de tendência testada.
- **Qualidade dos dados:** esgoto e tratamento são informados por menos da metade dos municípios; o painel mostra, em cada recorte, quantos municípios informaram e quanto da população eles representam.

## Dashboard

O dashboard está publicado no **Streamlit Cloud**: [saneamento-brasil.streamlit.app](https://saneamento-brasil.streamlit.app/). Ele mostra os mesmos números, nomes e figuras do artigo científico; a linha de fonte abaixo de cada gráfico indica a base, a unidade e a figura correspondente do artigo.

| Aba | O que mostra |
| --- | --- |
| **Visão Geral** | Mensagem principal, situação do ano com a distância até a meta, evolução nacional, conclusões do estudo, tipos de município (K-Means), consulta de um município e detalhes da qualidade dos dados |
| **Água** | Atendimento de água ou perdas de água: regiões, mapa dos municípios (cinza = não informou), ranking dos estados, distribuição dos municípios, evolução e comparação |
| **Esgoto** | Atendimento de esgoto ou esgoto tratado: a mesma estrutura, mais pessoas × municípios com rede e tamanho do município (faixas do IBGE) |
| **Resíduos e Drenagem** | Coleta de lixo, municípios que mandam todo o lixo para lixão e ruas com rede para a água da chuva |
| **Metas** | Ritmo de avanço × ritmo necessário por estado, período usado para medir o ritmo, caso de Roraima e simulador |

**Como usar os filtros:** cada aba tem uma barra de filtro (Região, Estado e botões de Ano) logo acima dos gráficos, sincronizada entre as abas. O botão **Todos** é a configuração inicial: os gráficos de série mostram 2017–2024 e os de um ano só usam 2024. As partes que mudam com o filtro levam uma pílula laranja; as fixas, uma pílula cinza. Os textos foram escritos para quem não conhece o assunto, e o item "Como ler este painel" explica os termos usados. Os **cartões de cobertura** mostram, para o recorte e o ano, quantos municípios existem, quantos informaram e quanto da população representam; os alertas aparecem só quando há gargalo na informação.

## Conteúdo do Repositório

| Caminho | Conteúdo |
| --- | --- |
| `notebook/saneamento_2017_2024.ipynb` | Notebook completo (Google Colab): leitura da base original, integração, validação, análise exploratória, K-Means, projeção e exportação |
| `app.py` | Dashboard interativo (Streamlit + Plotly), 5 abas |
| `dados/` | Doze arquivos `.csv` gerados pela Seção 10 do notebook e a malha municipal do IBGE (`municipios_brasil.geojson`) |
| `requirements.txt` | Bibliotecas do dashboard |
| `.streamlit/config.toml` | Tema visual do dashboard |

## Como Reproduzir

**Notebook:** clique no botão *Abrir no Colab* acima (ou abra `notebook/saneamento_2017_2024.ipynb` no Google Colab) e use *Ambiente de execução → Executar tudo*. O notebook baixa a base original (planilhas do SNIS e do SINISA, cerca de 200 MB) de um link público do Google Drive e gera os arquivos da pasta `saida/`, que são os mesmos da pasta `dados/` deste repositório.

**Dashboard no computador:**

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Fontes

- Ministério das Cidades. Sistema Nacional de Informações sobre Saneamento (SNIS): diagnósticos de 2017 a 2022.
- Ministério das Cidades. Sistema Nacional de Informações em Saneamento Básico (SINISA): resultados de 2023 e 2024.
- Malha municipal: IBGE, API de malhas geográficas (qualidade mínima).
- Classes de tamanho dos municípios: IBGE, Pesquisa de Informações Básicas Municipais (MUNIC).

## Limitações

- Dados autodeclarados pelos prestadores, sem auditoria.
- Quebras de série em 2022 (população do Censo) e 2023 (troca do SNIS pelo SINISA).
- Esgoto medido apenas como rede pública: fossas sépticas não entram.
- Esgoto e tratamento pouco informados, sobretudo nos municípios pequenos e no Norte e Nordeste.
- Agregados ponderados pela população refletem sobretudo as cidades grandes.
- Grupos do K-Means com estrutura moderada (silhueta 0,36).
- Projeção apresentada como cenário, não como previsão.
- Investimento em valores correntes, com mudança de fonte em 2023.

## Uso de Inteligência Artificial

Ferramentas de inteligência artificial foram usadas como apoio na organização do código e na revisão dos textos. A verificação dos dados, das análises e das conclusões é de responsabilidade do autor.
