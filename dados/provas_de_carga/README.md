# Banco de provas de carga

Base da calibração de fatores de resistência (Fase 8) e da atualização bayesiana (Fase 9). O roteiro pede que a coleta comece já, em paralelo com as outras fases.

Preencha `modelo_banco_provas_de_carga.csv`, uma linha por prova. Curvas carga × recalque vão em `curvas/<id>.csv` (colunas `carga_kN;recalque_mm`). Sondagens associadas vão em `../sondagens/<sondagem_id>.csv`.

| Coluna | Conteúdo |
| --- | --- |
| id | Código único da prova |
| fonte | Obra própria (anonimizada), artigo, dissertação |
| referencia | Citação completa quando for publicação |
| cidade, uf | Local |
| tipo_estaca | hélice contínua, escavada, raiz, pré-moldada cravada, metálica, Franki, Strauss, ômega |
| diametro_m, comprimento_m | Geometria |
| sondagem_id, distancia_sondagem_m | Furo de sondagem à percussão (SPT) mais próximo |
| ensaio | estatica (prova de carga estática, PCE) ou dinamica (ensaio de carregamento dinâmico) |
| carga_maxima_kN, recalque_maximo_mm | Último estágio |
| rompeu | sim / nao. Prova que não rompeu é dado censurado: a resistência é maior que a carga máxima (Fase 9) |
| criterio_ruptura | NBR 6122 convencional, Van der Veen, Décourt ou outro (registrar sempre) |
| resistencia_medida_kN | Pelo critério escolhido; vazio se não rompeu e não foi extrapolada |
| nega_mm, formula_dinamica | Para estacas cravadas (Brix, Holandeses) |
| observacoes | Livre |
