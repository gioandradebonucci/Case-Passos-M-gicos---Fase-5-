# Respostas às 11 perguntas de negócio

> Os números vêm de `notebooks/05_analises_negocio.py` e `06_avaliacao_regra_risco.py`. O resultado de cada consulta está em `docs/evidencias/analises/`.
> Escopo padrão: alunos com INDE, sem Universitários e Formados. Associação não é causa.

## Q1. Adequação do nível (IAN): qual é o perfil de defasagem e como evolui?

**Resposta.** Em 2025, **617 de 1.062 alunos (58,1%) estão em atraso**: 543 moderados e 74 severos. Entre 2022 e 2024 o atraso
caiu de 69,9% para 50,7%. A alta aparente de 2025 **não deve ser lida como piora**, porque a régua mudou.

**Por quê.** Até 2024 uma fase ideal cobria até dois anos escolares; em 2025 cada fase vale um. Com 2025 reexpresso na régua antiga,
o atraso fica em **33,4%**. Refazendo a conta só pela idade, fica em 42,5% (fases regulares). As duas estimativas ficam abaixo de 2024.

**Atenção prioritária.** Fases 3, 4, 5 e 7 de 2025 (68,9% a 83,2% em atraso oficial). A Fase 5 concentra 20 dos 74 casos severos.

**Cuidado.** A régua 2024 é uma estimativa nossa para comparar anos. Para o retrato de 2025, o número oficial continua sendo 58,1%.

Evidência: [`q1_faixas_por_ano`](evidencias/analises/q1_faixas_por_ano.csv), [`q1_segmento`](evidencias/analises/q1_segmento.csv), [`q1_fase_2025`](evidencias/analises/q1_fase_2025.csv), [`q1_sensibilidade_idade`](evidencias/analises/q1_sensibilidade_idade.csv)

## Q2. Desempenho acadêmico (IDA): melhora, estagna ou cai?

**Resposta.** O IDA geral subiu em 2023 (6,67) e **caiu dois anos seguidos**, até 5,98 em 2025. A queda está nos **Anos Iniciais**:
de 7,02 para 5,84 entre 2023 e 2025, em Matemática e em Português. Nos Anos Finais o IDA oscila perto de 5,8.

**Tendência ou oscilação?** Seguimos os mesmos alunos e calculamos a margem de 95%. Nos Anos Iniciais a queda é consistente
(-0,77 em 2023-24 e -1,13 em 2024-25, margem de 0,17). Nos Anos Finais, só 2024-25 passa da margem, e por pouco (+0,21, margem de 0,19).

**Pista.** A queda acontece na **passagem de nível**, e isso se repete nos três períodos: quem avançou caiu 0,33, 1,10 e 1,33 ponto; quem ficou no mesmo
nível subiu ou não mudou (+0,82, +0,18 e +0,01). Parte disso é esperada, porque o conteúdo fica mais difícil. O que preocupa é a queda ter quadruplicado.
Hipótese alternativa: as provas dos novos níveis ficaram mais exigentes. Os dados não separam as duas.

Evidência: [`q2_ida_segmento`](evidencias/analises/q2_ida_segmento.csv), [`q2_ida_geral`](evidencias/analises/q2_ida_geral.csv), [`q2_mesmos_alunos`](evidencias/analises/q2_mesmos_alunos.csv), [`q2_sensibilidade_ida_zero`](evidencias/analises/q2_sensibilidade_ida_zero.csv), [`q2_avanco_de_nivel`](evidencias/analises/q2_avanco_de_nivel.csv)

## Q3. Engajamento (IEG): como se relaciona com IDA e IPV?

**Resposta.** Mais engajamento anda junto com melhor resultado, em todos os anos. A correlação do IEG com o IDA vai de 0,46 a 0,61, e com
o IPV de 0,45 a 0,59. Alunos com IEG 9 ou mais têm IDA médio de 7,14, contra 3,99 de quem está abaixo de 6.

**Padrão favorável.** Quase metade (49,4%) de quem tem IEG 9 ou mais é Topázio. Abaixo de 6, nenhum dos 343 registros é Topázio.

**Cuidado.** O IEG pesa 20% no INDE, que define a Pedra, então parte da relação com Topázio é matemática. A relação com o IDA não tem esse efeito.

Evidência: [`q3_faixas_ieg`](evidencias/analises/q3_faixas_ieg.csv), [`q3_correlacao`](evidencias/analises/q3_correlacao.csv)

## Q4. Autoavaliação (IAA): a percepção do aluno é coerente com o resultado?

**Resposta.** Pouco coerente. A correlação da autoavaliação com o desempenho fica entre 0,11 e 0,15, e com o engajamento entre 0,12 e 0,19.

**O que investigar.** Em 2025, **208 alunos (19,8%) se avaliam com 8 ou mais e têm IDA abaixo de 5**. O oposto é raro: 8 alunos têm IDA 7 ou mais
e se avaliam abaixo de 7. Uma nota alta no IAA não deve tranquilizar a equipe; serve para abrir conversa com o aluno.

**Cuidado.** IAA igual a 0 foi tratado como não resposta: fica nulo e sai da conta, mas o aluno continua na base. Em 2023 foram 186 alunos (20,0%), espalhados por todas as fases.
Nos outros anos são poucos (39, 20 e 10), com IDA e engajamento bem menores que os demais: deixar de responder já é um sinal de atenção.

Evidência: [`q4_coerencia`](evidencias/analises/q4_coerencia.csv), [`q4_sem_resposta`](evidencias/analises/q4_sem_resposta.csv)

## Q5. Aspectos psicossociais (IPS): há padrões ligados a mudanças?

**Resposta.** O IPS sozinho **não antecipa** mudança de desempenho ou engajamento: as correlações com a variação do ano seguinte ficam entre -0,08 e 0,06.

**O que merece atenção.** Em 2025, 20,5% dos alunos têm IPS abaixo de 5, contra 8,1% em 2024. O acompanhamento psicossocial se justifica por si, não como previsor de nota.

**Cuidado.** O IPS médio foi de 6,91 (2022) para 5,13 (2023) e voltou a 6,83 (2024). Um vaivém desse tamanho sugere mudança de critério de avaliação.
Vale confirmar com a equipe de psicologia antes de comparar anos. Em 2022, só 15 alunos do painel têm IPS abaixo de 5.

Evidência: [`q5_ips_baixo`](evidencias/analises/q5_ips_baixo.csv), [`q5_correlacao`](evidencias/analises/q5_correlacao.csv)

## Q6. Aspectos psicopedagógicos (IPP): reforçam ou divergem do IAN?

**Resposta.** Em geral reforçam: quanto maior o atraso, menor o IPP. Em 2025 a média vai de 8,12 (adiantados) a 6,83 (atraso severo). Mas a diferença
é pequena, e os dois indicadores medem coisas distintas.

**Situações para aprofundar (2025).**
* **Alerta oculto:** 142 alunos estão em fase e têm IPP abaixo de 7. O IDA deles (4,70) é tão baixo quanto o dos 108 com atraso confirmado (4,63). O IAN sozinho não os enxerga.
* **Atraso com bom preparo:** 247 alunos estão defasados e têm IPP 7 ou mais, com IDA médio de 6,24. São candidatos a avaliação para avanço de fase.

Evidência: [`q6_ipp_x_atraso`](evidencias/analises/q6_ipp_x_atraso.csv), [`q6_quadrantes_2025`](evidencias/analises/q6_quadrantes_2025.csv)

## Q7. Ponto de virada (IPV): o que mais se associa a ele?

**Resposta.** O IPV se associa mais ao **IPP** (0,52 a 0,83), ao **IDA** (0,51 a 0,66) e ao **IEG** (0,45 a 0,59). IPS, IAA e IAN têm relação fraca.

**Trajetórias.** Quem atingiu o ponto de virada em 2022 tinha IDA de 7,87, contra 5,82 dos demais. No ano seguinte seguia à frente (7,56 contra 6,43) e permaneceu mais no programa (87,6% contra 67,1%).

**Cuidado.** IPV e IPP vêm de avaliações da equipe, possivelmente dos mesmos avaliadores, o que infla a relação. O rótulo "Atingiu PV" só existe em 2022.

Evidência: [`q7_correlacao_ipv`](evidencias/analises/q7_correlacao_ipv.csv), [`q7_atingiu_pv_2022`](evidencias/analises/q7_atingiu_pv_2022.csv)

## Q8. Visão multidimensional: como IDA, IEG, IPS e IPP se combinam no INDE?

**Resposta.** IDA e IEG são os que mais acompanham o INDE (0,73 a 0,82 e 0,65 a 0,80). O IPP vem em seguida e ganhou força (0,44 para 0,75). O IPS é o mais fraco (0,22 a 0,48).

**Combinações.** O que pesa é o conjunto. Com as quatro dimensões acima da mediana, 80,6% são Topázio e nenhum é Quartzo. Sem nenhuma, 52,3% são Quartzo.
IDA abaixo de 7 **com** engajamento alto resulta em 3,8% de Quartzo; **sem** engajamento, 37,2%.

**Cuidado.** O INDE é calculado a partir desses indicadores, então a correlação é esperada. O valor está em ver quais combinações separam os alunos.

Evidência: [`q8_correlacao_inde`](evidencias/analises/q8_correlacao_inde.csv), [`q8_combinacoes`](evidencias/analises/q8_combinacoes.csv), [`q8_ida_x_ieg`](evidencias/analises/q8_ida_x_ieg.csv)

## Q9. Risco: quem precisa de acompanhamento adicional?

**Resposta.** Propomos uma regra simples, com **1 ponto por sinal**: IEG abaixo de 8, IDA abaixo de 5, IPV abaixo de 6,5 e atraso de fase (régua 2024).
Prioridade **Alta** = 3 ou 4 sinais; **Média** = 2; **Baixa** = 0 ou 1.

**Ela separa bem.** No ano seguinte, saiu da base ou ficou em Quartzo: 16,0% de quem tinha 0 sinais e 81,4% de quem tinha 4.

**Para agir agora.** Em 2025 são **168 alunos em prioridade Alta**: 116 nos Anos Iniciais, 49 nos Anos Finais e 3 no Ensino Médio. A lista, com os sinais de cada um, está em `vw_prioridade_2025`.

**Modelo preditivo.** É viável, mas não compensa por enquanto: ver notebook 06.

**Cuidado.** "Saiu da base" não informa o motivo (mudança, conclusão, desistência). A Casa Mágica 2025 fica fora porque não tem IPV.

Evidência: [`q9_desfecho_por_sinais`](evidencias/analises/q9_desfecho_por_sinais.csv), [`q9_prioridade_por_ano`](evidencias/analises/q9_prioridade_por_ano.csv), [`q9_sensibilidade_desfecho`](evidencias/analises/q9_sensibilidade_desfecho.csv), [`q9_prioridade_2025`](evidencias/analises/q9_prioridade_2025.csv)

## Q10. Efetividade: há evolução positiva de Quartzo a Topázio?

**Resposta.** O retrato melhora: Topázio foi de 15,1% para 32,0% entre 2022 e 2025, e Quartzo caiu de 15,3% para 11,8%. **Mas boa parte vem de quem entra e sai**,
não da evolução de cada aluno.

**Evidência.** Os 321 alunos presentes nos quatro anos praticamente não mudaram de INDE (7,52 para 7,45). Neles, Topázio subiu de 27,7% para 37,4%, mas Quartzo também, de 4,4% para 13,7%: o grupo se polarizou.
**Ajuste de 2023.** O INDE oficial contou como zero a autoavaliação de quem não respondeu. Sem esse efeito, o INDE de 2023 sobe de 7,34 para 7,49, e a série de 2023 a 2025 passa de
estável (7,34, 7,40 e 7,38) para levemente decrescente (7,49, 7,41 e 7,39). Quartzo em 2023 seria 4,1%, e não 7,7%. Os mesmos alunos sobem em 2022-23 (28,6% subiram e 16,7% caíram de Pedra) e recuam em 2023-24 (17,8% e 31,7%).

**O recuo mais recente não depende do ajuste.** Entre 2024 e 2025, 32,9% caíram de Pedra e 15,7% subiram. Quem sai já tinha INDE menor (6,84 contra 7,58 em 2024), o que eleva a média de quem fica.

**Por que não atribuir ao programa.** Não há grupo de comparação, a permanência não é aleatória, e a estrutura de fases e a métrica do INDE mudaram no período.

Evidência: [`q10_pedras_por_ano`](evidencias/analises/q10_pedras_por_ano.csv), [`q10_movimento`](evidencias/analises/q10_movimento.csv), [`q10_painel_4_anos`](evidencias/analises/q10_painel_4_anos.csv), [`q10_sensibilidade_autoavaliacao`](evidencias/analises/q10_sensibilidade_autoavaliacao.csv), [`q10_movimento_ajustado`](evidencias/analises/q10_movimento_ajustado.csv), [`q10_alternativas_de_tratamento`](evidencias/analises/q10_alternativas_de_tratamento.csv), [`q10_quem_sai`](evidencias/analises/q10_quem_sai.csv)

## Q11. Achados adicionais e oportunidades

**1. Engajamento baixo antecede a saída.** Permanecem no ano seguinte 40,6% dos alunos com IEG abaixo de 6, contra 85,5% com IEG 9 ou mais (Ensino Fundamental, 2022-2024).

**2. A vantagem da escola privada é, em boa parte, seleção.** Bolsistas têm INDE de 8,42, contra 7,20 na rede pública. Mas quem migrou da pública em 2024-25 já tinha 8,37 antes da mudança.

**3. A régua de 2025 infla o atraso.** Sem esse ajuste, a gestão poderia concluir que o programa piorou (ver Q1).

**4. Há dispersão entre escolas.** Entre as 14 escolas com 25 alunos ou mais, o IDA médio vai de 5,05 a 7,53. Serve para organizar o apoio por território, não para ranquear escolas.

**Ações, por ordem de prioridade**

| # | Ação | Evidência | Impacto | Viabilidade |
|---|---|---|---|---|
| 1 | Acompanhar já os 168 alunos em prioridade Alta | 78,4% dos marcados em 2024 tiveram desfecho desfavorável | Alto | Alta: lista pronta |
| 2 | Alerta de engajamento: contato quando o IEG cair abaixo de 8 | permanência de 61,4% ou menos abaixo de 8 | Alto | Alta: dado já coletado |
| 3 | Reforço na passagem de nível dos Anos Iniciais | quem avançou de nível perdeu 1,33 ponto de IDA em 2024-25 (era 0,33 em 2022-23) | Alto | Média: exige horas de professor |
| 4 | Conversa de devolutiva com os 208 alunos que se veem bem com IDA baixo | distância entre IAA e IDA | Médio | Alta |
| 5 | Registrar o motivo de saída e publicar as duas réguas de defasagem | hoje não dá para separar conclusão de desistência | Médio (destrava análises) | Alta |

Evidência: [`q11_permanencia_ieg`](evidencias/analises/q11_permanencia_ieg.csv), [`q11_tipo_instituicao_2025`](evidencias/analises/q11_tipo_instituicao_2025.csv), [`q11_bolsa_antes_depois`](evidencias/analises/q11_bolsa_antes_depois.csv), [`q11_escolas_2025`](evidencias/analises/q11_escolas_2025.csv), [`q11_notas_anos_iniciais`](evidencias/analises/q11_notas_anos_iniciais.csv)

## Regra x modelo preditivo (Q9)

**Ficamos com a regra de 4 sinais.** No teste de 2024, com a mesma lista de 185 alunos, a regra acerta 78,4% e a regressão logística 80,5%.
A diferença é de quatro alunos. O modelo ordena um pouco melhor (AUC 0,802 contra 0,771), mas a regra mostra **por que** o aluno está na lista e **por onde começar**.
Os dois métodos capturam perto de 40% dos casos: a lista orienta prioridade e não substitui o olhar da equipe.

**Quando rever:** com os dados de 2026, repetir este notebook. Se o modelo abrir vantagem, vale trocar.

Evidência: [`q9_avaliacao_risco`](evidencias/analises/q9_avaliacao_risco.csv)
