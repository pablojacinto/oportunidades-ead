# Orienta EAD | Bolsas e TCC

Site público e gratuito que reúne seleções de instituições públicas brasileiras na educação a distância:

- **Para docentes**: orientação de TCC, professor formador ou regente, conteudista, tutoria e mediação pedagógica (UAB/CAPES e outros programas).
- **Para estudantes**: especialização, graduação e mestrado nas modalidades EaD ou semipresencial, em instituições públicas ou gratuitas.

Site: https://pablojacinto.github.io/oportunidades-ead/

## Como os dados são mantidos

| Arquivo | Conteúdo |
|---|---|
| `data/docentes.json`, `data/estudantes.json` | Registros conferidos. `confirmada: true` só quando o edital foi lido na fonte oficial. Campos não lidos ficam `null`. |
| `data/fontes.json` | Listas-mestras, portais de descoberta e instituições acompanhadas (federais, estaduais/municipais, IFs/CEFETs, demais da UAB). |
| `data/radar.json` | Achados automáticos ainda não conferidos. |
| `data/rodadas.json`, `data/rodada_atual.json` | Registro de cada rodada: instituições lidas, inacessíveis, lacunas, cruzamento com ABRUEM, CAPES/UAB e e-MEC. |

A rotina `.github/workflows/radar-semanal.yml` roda a cada quinze dias, nos dias 1 e 15 de cada mês, às 8h (America/Sao_Paulo) e executa `scripts/radar.py`, que percorre cada instituição, procura o núcleo de EaD/UAB e as páginas de editais, lê os portais de descoberta e as listas-mestras e grava o resultado em `data/`. Também pode ser disparada manualmente na aba *Actions*.

A situação de cada seleção (inscrições abertas, prazo a confirmar, encerrada) é calculada no navegador pela data do dia.

## Créditos

Mapa do Brasil: [SVG Maps](https://github.com/VictorCazanave/svg-maps), CC BY 4.0. Fontes Source Serif 4 e Barlow, SIL Open Font License.
