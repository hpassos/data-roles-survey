# Guia de montagem no Tableau

Referência visual: [mock.png](mock.png), gerado com os números reais por [make_mock.py](make_mock.py).
Tamanho do painel: fixo, 1200 × 1000. Textos em inglês. Fontes: Tableau Book e Tableau Semibold.

## Dados

Rode o pipeline antes (`python -m pipeline.run`) e conecte cada CSV de `output/` como uma fonte de texto separada. Não precisa de relacionamento: cada gráfico usa uma tabela agregada.

| Fonte | Usada em | Colunas |
|---|---|---|
| `mart_work_setting.csv` | Remoto | role_group, work_setting, n, base_n, share |
| `mart_comp_market.csv` | Salário | role_group, market, n, p25_usd, median_usd, p75_usd |
| `mart_ai_use.csv` | IA | role_group, ai_use_level, n, base_n, share |
| `mart_tech_vs_all.csv` | Ferramentas | role_group, category, tech, n, base_n, share, share_all, gap_pp, in_tools_view |

Em todas as fontes, tire `Other role` com filtro.

## Parâmetro e campos calculados

**Parâmetro `Role`:** string, lista com Data engineer, Data scientist, Data analyst, AI/ML engineer e Software developer. O padrão é Data engineer. Mostre o controle no canto superior direito, como lista suspensa.

Crie em cada fonte:

```
// Is selected
[role_group] = [Role]

// Role plural
CASE [Role]
  WHEN 'Data engineer' THEN 'data engineers'
  WHEN 'Data scientist' THEN 'data scientists'
  WHEN 'Data analyst' THEN 'data analysts'
  WHEN 'AI/ML engineer' THEN 'AI/ML engineers'
  WHEN 'Software developer' THEN 'software developers'
END
```

**Cores:**
- `Is selected` verdadeiro: `#257de0`.
- `Is selected` falso: `#c9c9c9`.
- Texto: `#191919`.
- Texto secundário: `#666666`.
- Grade: `#e7e7e7`.

**Ordem das linhas:** fixa em todos os gráficos, nunca por valor. Data engineer, Data scientist, Data analyst, AI/ML engineer, Software developer, All respondents. Assim os três painéis de cima ficam alinhados.

## Planilha 1: Remote

- **Fonte e filtros:** `mart_work_setting`, filtro `work_setting = Remote`.
- **Montagem:**
  - Linhas: `role_group`. Colunas: `SUM(share)`. Marca: barra fina, tamanho 1/3.
  - Cor: `Is selected`. Rótulo: `SUM(share)` em % sem casas decimais.
  - Esconda os eixos e as linhas de grade.
- **Dica de ferramenta:** `<role_group>: <share> fully remote (<n> of <base_n> who answered)`.
- **Título dinâmico:**
  - Crie `Remote selected = { FIXED : MAX(IF [Is selected] AND [work_setting]='Remote' THEN [share] END) }` e coloque em Detalhe.
  - Título: `<AGG(Remote selected)> of <Role plural> work fully remote`. Formate `Remote selected` como %.
- **Subtítulo:** `Share fully remote · n = <base_n do selecionado>`.

## Planilha 2: Pay (halteres EUA × resto)

- **Fonte:** `mart_comp_market`.
- **Montagem:**
  - Linhas: `role_group`.
  - Colunas: `median_usd` duas vezes, em eixo duplo **sincronizado** (mesma escala; não é um segundo eixo de outra medida).
  - Marca 1: linha, com `market` em Caminho, cor `#c2c2c2`, tamanho 2px.
  - Marca 2: círculo, forma por `market`: United States = círculo cheio, Outside the US = círculo vazado. Cor por `Is selected`.
- **Eixo:** de $0 a $200k, marcas a cada $50k, só embaixo.
- **Dica de ferramenta:** `<role_group>, <market>: median <median_usd>, middle half <p25_usd>–<p75_usd> (n = <n>)`.
- **Título:** `Median pay: $<EUA>k in the US, $<resto>k elsewhere`, com dois FIXED como na planilha 1.
- **Subtítulo:** mostra o n de cada mercado.
- **Por que dividir:** um terço dos data engineers da amostra mora nos EUA (mediana de US$ 168k, contra US$ 73k fora). Uma mediana única retrataria a mistura de países, não o cargo.

## Planilha 3: AI agents

- **Montagem:** igual à planilha 1, com `mart_ai_use` e filtro `ai_use_level = Agents or automated workflows`.
- **Título:** `<x>% of <Role plural> use AI agents at work`.
- **Dica de ferramenta:** mostra a distribuição completa das quatro opções do selecionado. Use uma planilha de dica de ferramenta com barras empilhadas.

## Planilha 4: Tools that set them apart

- **Fonte:** `mart_tech_vs_all`.
- **Filtros:**
  - `[role_group] = [Role]` (campo calculado, verdadeiro).
  - `in_tools_view = TRUE`.
  - `share >= 0.20`.
  - Top 10 de `tech` por `SUM(gap_pp)`.
- **Montagem:**
  - Linhas: `tech`, ordenado por `gap_pp`, decrescente.
  - Colunas: `Measure Values`, com `share` e `share_all`. Faça o halter igual ao da planilha 2: linha mais círculos, em eixo duplo sincronizado.
  - Círculo cheio azul: `share` (cargo selecionado). Círculo vazado cinza `#8a8a8a`: `share_all`.
- **Eixo:** de 0 a 100%, grade a cada 25%.
- **Coluna "Gap":** à direita, com `+<gap_pp> pts` (uma planilha de texto ao lado ou rótulo no fim da linha).
- **Rótulos diretos só na primeira linha:** "90% of data engineers" e "59% of all". A legenda fica acima do gráfico.
- **Dica de ferramenta:** `<tech> (<category>): <share> of <Role plural> (<n> of <base_n>) vs <share_all> of all respondents`.

## Painel

1. **Título:** `<Role plural> in the 2026 Stack Overflow Developer Survey`, com a primeira letra maiúscula. Use texto dinâmico com o parâmetro.
2. **Linha de apoio:** `How they work, what they earn and which tools set them apart. <n> <role plural> among 30,903 respondents.`
3. **Três painéis lado a lado:** planilhas 1, 2 e 3, com 32 px entre eles.
4. **Planilha 4 em largura total,** embaixo.
5. **Rodapé:** igual ao do mock. Informa a fonte e a licença, avisa que a amostra é autosselecionada e sem ponderação, define a base de cada percentual e explica o corte de salário e a divisão por EUA. Inclui o link do GitHub.

## Publicar no Tableau Public

- **Nome:** `Data roles in the 2026 Stack Overflow Developer Survey`.
- **Descrição:** uma linha sobre o que o painel mostra, mais o link do repositório.
- **Opções:** deixe o download da pasta de trabalho permitido. Um recrutador técnico gosta de abrir e ver como foi feito.
- **Depois:** o link entra no LinkedIn em "Em destaque" e no README do repositório.
