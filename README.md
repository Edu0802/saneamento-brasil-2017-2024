# Evolução do saneamento básico no Brasil, 2017–2024

Análise da evolução do saneamento básico — **água, esgoto, resíduos sólidos e drenagem urbana** — dos estados e municípios brasileiros de 2017 a 2024, com dados oficiais do **SNIS** (2017–2022) e do **SINISA** (2023–2024), do Ministério das Cidades.

**Projeto Integrador IV (P2) — IESB · Bacharelado em Ciência de Dados**
**Autor:** Eduardo Alves de Araújo

🔗 **Dashboard interativo:** _(cole aqui o link do Streamlit Cloud)_

---

## Questão de pesquisa

Como evoluiu o saneamento básico dos estados e municípios brasileiros entre 2017 e 2024, que perfis de atendimento existem entre os municípios e, mantido o ritmo observado, quais estados atingem as metas de 2033 do Marco Legal do Saneamento (Lei 14.026/2020: 99% com água e 90% com coleta e tratamento de esgoto)?

## Principais resultados

- **Avanço lento:** de 2017 a 2021, o atendimento de água subiu 0,7 ponto percentual e o de esgoto, 3,5; as perdas na distribuição pioraram 2,0 pontos.
- **Desigualdade persistente:** em 2024, o esgoto atende cerca de 82% da população no Sudeste e 25% no Norte.
- **Três perfis de municípios (K-Means):** atendido; esgoto baixo ou ausente com perdas baixas; esgoto baixo ou ausente com perdas altas — este concentrado no Norte e no Nordeste.
- **Metas de 2033:** no ritmo de 2017–2021, só 6 das 27 UFs atingem a meta de esgoto; na água, nenhuma de fato.

## Conteúdo do repositório

| Caminho | Conteúdo |
| --- | --- |
| `notebook/saneamento_2017_2024.ipynb` | Notebook completo (Google Colab): leitura da base original, integração, validação, análise exploratória, K-Means, projeção e exportação |
| `app.py` | Dashboard interativo (Streamlit + Plotly), 7 abas |
| `dados/` | Oito arquivos `.csv` gerados pela Seção 8 do notebook e o contorno das UFs (`uf_brasil.geojson`) |
| `requirements.txt` | Bibliotecas do dashboard |
| `.streamlit/config.toml` | Tema visual do dashboard |

## Como reproduzir

**Notebook:** abra `notebook/saneamento_2017_2024.ipynb` no Google Colab e use *Ambiente de execução → Executar tudo*. O notebook baixa a base original (planilhas do SNIS e do SINISA, cerca de 200 MB) de um link público do Google Drive e gera os arquivos da pasta `saida/`, que são os mesmos da pasta `dados/` deste repositório.

**Dashboard no computador:**

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Fontes

- Ministério das Cidades. Sistema Nacional de Informações sobre Saneamento (SNIS) — diagnósticos de 2017 a 2022.
- Ministério das Cidades. Sistema Nacional de Informações em Saneamento Básico (SINISA) — resultados de 2023 e 2024.
- Contorno das UFs: repositório público `codeforamerica/click_that_hood` (simplificado).

## Limitações

Dados autodeclarados pelos prestadores; quebras de série em 2022 (população do Censo) e 2023 (troca do SNIS pelo SINISA); esgoto medido apenas como rede pública; projeção apresentada como cenário, não como previsão.

## Uso de inteligência artificial

Ferramentas de inteligência artificial foram usadas como apoio na organização do código e na revisão dos textos. A verificação dos dados, das análises e das conclusões é de responsabilidade do autor.
