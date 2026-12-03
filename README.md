# Evolução do Saneamento Básico no Brasil, 2017–2024

[![Abrir o dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://saneamento-brasil.streamlit.app/)
[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Edu0802/saneamento-brasil-2017-2024/blob/main/notebook/saneamento_2017_2024.ipynb)

🔗 **Dashboard interativo:** [saneamento-brasil.streamlit.app](https://saneamento-brasil.streamlit.app/)

Análise da evolução do saneamento básico (**água, esgoto, resíduos sólidos e drenagem urbana**) dos estados e municípios brasileiros de 2017 a 2024, com dados oficiais do Ministério das Cidades:

- **SNIS** · Sistema Nacional de Informações sobre Saneamento (2017–2022)
- **SINISA** · Sistema Nacional de Informações em Saneamento Básico (2023–2024)

**Projeto Integrador IV (P2) · IESB · Bacharelado em Ciência de Dados**
**Autor:** Eduardo Alves de Araújo

---

## Questão de Pesquisa

Como evoluiu o saneamento básico dos estados e municípios brasileiros entre 2017 e 2024, que perfis de atendimento existem entre os municípios e, mantido o ritmo observado, quais estados atingem as metas de 2033 do Marco Legal do Saneamento (Lei 14.026/2020: 99% da população com água e 90% com coleta e tratamento de esgoto)?

## Principais Resultados

- **Avanço lento:** de 2017 a 2021, trecho comparável do SNIS, o atendimento de água subiu 0,7 ponto percentual e o de esgoto, 3,5. As perdas na distribuição pioraram 2,0 pontos.
- **Desigualdade persistente:** em 2024, o esgoto atende cerca de 82% da população no Sudeste e 25% no Norte.
- **Três perfis de municípios (K-Means):** atendido, esgoto baixo ou ausente com perdas baixas, e esgoto baixo ou ausente com perdas altas. O terceiro se concentra no Norte e no Nordeste.
- **Metas de 2033:** no ritmo de 2017–2021, só 6 das 27 UFs atingem a meta de esgoto. Na água, nenhuma de fato (o Piauí aparece na meta por causa da baixa cobertura da pesquisa em 2024).

## Dashboard

O dashboard está publicado no **Streamlit Cloud**: [saneamento-brasil.streamlit.app](https://saneamento-brasil.streamlit.app/).

| Aba | Pergunta que responde |
| --- | --- |
| **Visão Geral** | O cenário é bom ou ruim? Está melhorando? |
| **Estados e Regiões** | Onde está o problema? Como cada UF evoluiu? (inclui a comparação de até 5 itens no tempo) |
| **Municípios** | Que perfis de município existem? Como o meu município se compara? (até 5 municípios) |
| **Resíduos e Drenagem** | Como estão os outros componentes do saneamento? |
| **Metas 2033** | Vamos chegar lá? (inclui um simulador de ritmo) |

**Como usar os filtros:** cada aba tem uma barra de filtro (Região, UF e Indicador) logo acima dos gráficos. As barras são sincronizadas: a escolha feita numa aba vale para todas. As seções que mudam com o filtro levam a etiqueta laranja 📍, e as que mostram sempre o Brasil levam a etiqueta cinza.

## Conteúdo do Repositório

| Caminho | Conteúdo |
| --- | --- |
| `notebook/saneamento_2017_2024.ipynb` | Notebook completo (Google Colab): leitura da base original, integração, validação, análise exploratória, K-Means, projeção e exportação |
| `app.py` | Dashboard interativo (Streamlit + Plotly), 5 abas |
| `dados/` | Oito arquivos `.csv` gerados pela Seção 8 do notebook e o contorno das UFs (`uf_brasil.geojson`) |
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
- Contorno das UFs: repositório público `codeforamerica/click_that_hood` (simplificado).

## Limitações

- Dados autodeclarados pelos prestadores, sem auditoria.
- Quebras de série em 2022 (população do Censo) e 2023 (troca do SNIS pelo SINISA).
- Esgoto medido apenas como rede pública: fossas sépticas não entram.
- Grupos do K-Means com estrutura moderada (silhueta 0,36).
- Projeção apresentada como cenário, não como previsão.
- Investimento em valores correntes.

## Uso de Inteligência Artificial

Ferramentas de inteligência artificial foram usadas como apoio na organização do código e na revisão dos textos. A verificação dos dados, das análises e das conclusões é de responsabilidade do autor.
