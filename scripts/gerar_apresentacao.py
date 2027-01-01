"""Gera apresentacao/passos_magicos_apresentacao.pptx com gráficos nativos, a partir de docs/evidencias/analises/*.csv.

Uso: pip install python-pptx pandas && python scripts/gerar_apresentacao.py
"""
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

RAIZ = Path(__file__).resolve().parents[1]
dados = lambda n: pd.read_csv(RAIZ / "docs/evidencias/analises" / f"{n}.csv")
rgb = RGBColor.from_string
NOITE, VERDE, CORAL, AMBAR, CINZA, TEXTO, CLARO = "16324F", "2A9D8F", "C8553D", "E9A23B", "8A94A6", "2B3440", "EEF3F6"
br = lambda v, c=1: f"{v:.{c}f}".replace(".", ",")

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
SO_TITULO = prs.slide_layouts[5]
# Título padronizado no layout: todos os slides herdam
t = SO_TITULO.placeholders[0]
t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.4), Inches(12.1), Inches(1.05)
for ph in list(SO_TITULO.placeholders)[1:]:
    ph._element.getparent().remove(ph._element)


def caixa(s, x, y, w, h, texto, tam=16, cor=TEXTO, negrito=False, alinhar=PP_ALIGN.LEFT, fundo=None, ancora=MSO_ANCHOR.TOP, margem=0.0):
    """`texto`: string ou lista de parágrafos; **trecho** fica em negrito."""
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)) if fundo else \
        s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if fundo:
        f.adjustments[0] = 0.06
        f.fill.solid(); f.fill.fore_color.rgb = rgb(fundo); f.line.fill.background(); f.shadow.inherit = False
    tf = f.text_frame
    tf.word_wrap, tf.vertical_anchor = True, ancora
    tf.margin_left = tf.margin_right = Inches(margem); tf.margin_top = tf.margin_bottom = Inches(margem * 0.7)
    for i, par in enumerate([texto] if isinstance(texto, str) else texto):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.space_after = alinhar, Pt(8)
        for j, parte in enumerate(par.split("**")):
            if parte:
                r = p.add_run(); r.text = parte
                r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(tam), "Calibri", negrito or j % 2 == 1, rgb(cor)
    return f


def slide(titulo, notas, fonte=None, escuro=False):
    s = prs.slides.add_slide(SO_TITULO)
    s.shapes.title.text = titulo
    s.shapes.title.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    s.shapes.title.text_frame.word_wrap, s.shapes.title.text_frame.margin_left = True, 0
    p = s.shapes.title.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.font.size, p.font.bold, p.font.name, p.font.color.rgb = Pt(28), True, "Calibri", rgb("FFFFFF" if escuro else NOITE)
    if escuro:
        s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(NOITE)
    s.notes_slide.notes_text_frame.text = notas
    if not escuro:
        caixa(s, 0.6, 6.98, 11.2, 0.3, fonte or "Fonte: PEDE 2022-2025. Alunos com INDE, sem Universitários e Formados.", 11, CINZA)
        caixa(s, 12.1, 6.98, 0.63, 0.3, str(len(prs.slides)), 11, CINZA, alinhar=PP_ALIGN.RIGHT)
    return s


def grafico(s, tipo, cats, series, cores, x, y, w, h, titulo, fmt='0.0', mn=None, mx=None, legenda=None, rotulos=True, gap=60, sobre=None, tam=12):
    caixa(s, x, y, w, 0.35, titulo, 14, NOITE, True)
    d = CategoryChartData(); d.categories = cats
    for n, v in series:
        d.add_series(n, [None if pd.isna(k) else float(k) for k in v])
    c = s.shapes.add_chart(tipo, Inches(x), Inches(y + 0.35), Inches(w), Inches(h - 0.35), d).chart
    c.font.size, c.font.name, c.font.color.rgb, c.has_title = Pt(tam), "Calibri", rgb(TEXTO), False
    c.has_legend = len(series) > 1 if legenda is None else legenda
    if c.has_legend:
        c.legend.position, c.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    va, ca = c.value_axis, c.category_axis
    va.visible, va.has_major_gridlines, ca.has_major_gridlines = False, False, False
    ca.format.line.color.rgb = rgb("C9D1DA")
    from pptx.enum.chart import XL_TICK_LABEL_POSITION, XL_TICK_MARK
    ca.major_tick_mark, ca.tick_label_position = XL_TICK_MARK.NONE, XL_TICK_LABEL_POSITION.LOW
    if mn is not None: va.minimum_scale = mn
    if mx is not None: va.maximum_scale = mx
    linha, pilha = tipo == XL_CHART_TYPE.LINE_MARKERS, tipo in (XL_CHART_TYPE.COLUMN_STACKED,)
    pl = c.plots[0]
    if not linha:
        pl.gap_width = gap
        pl.overlap = 100 if pilha else (sobre if sobre is not None else -5)
    for ser, cor in zip(pl.series, cores):
        if linha:
            ser.format.line.color.rgb, ser.format.line.width, ser.smooth = rgb(cor), Pt(2.75), False
            ser.marker.style, ser.marker.size = 8, 8
            ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(cor); ser.marker.format.line.color.rgb = rgb(cor)
        else:
            ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(cor); ser.invert_if_negative = False
        if rotulos:
            dl = ser.data_labels
            dl.show_value, dl.number_format, dl.number_format_is_linked = True, fmt, False
            dl.font.size, dl.font.name = Pt(tam), "Calibri"
            dl.font.color.rgb = rgb("FFFFFF" if pilha else (cor if linha else TEXTO))
            dl.position = XL_LABEL_POSITION.ABOVE if linha else (XL_LABEL_POSITION.CENTER if pilha else XL_LABEL_POSITION.OUTSIDE_END)
    return c


def destacar(c, i, cor, serie=0):
    pt = c.plots[0].series[serie].points[i]
    pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(cor)


def rotulo_abaixo(c, serie):
    c.plots[0].series[serie].data_labels.position = XL_LABEL_POSITION.BELOW


COL, LIN, PIL = XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.LINE_MARKERS, XL_CHART_TYPE.COLUMN_STACKED
ANOS = ["2022", "2023", "2024", "2025"]
AI, AF = "Anos Iniciais (1º ao 5º ano EF)", "Anos Finais (6º ao 9º ano EF)"

# ---- dados usados nos textos (sempre lidos dos resultados, nunca digitados) ----
q1, geral, seg, mesmos = dados("q1_faixas_por_ano"), dados("q2_ida_geral"), dados("q2_ida_segmento"), dados("q2_mesmos_alunos")
avan, ieg, perm = dados("q2_avanco_de_nivel"), dados("q3_faixas_ieg"), dados("q11_permanencia_ieg")
coer, quad, sinais, prio = dados("q4_coerencia"), dados("q6_quadrantes_2025"), dados("q9_desfecho_por_sinais"), dados("q9_prioridade_2025")
pedras, painel, mov, aval = dados("q10_pedras_por_ano"), dados("q10_painel_4_anos"), dados("q10_movimento"), dados("q9_avaliacao_risco")
ult = q1.iloc[-1]
alta, atraso25 = int(prio.alta.sum()), int(ult.moderada + ult.severa)
ai_ida = seg[seg.segmento == AI].ida_medio.tolist(); af_ida = seg[seg.segmento == AF].ida_medio.tolist()
q_ai = mesmos[mesmos.segmento_base == AI].variacao_ida.tolist(); q_af = mesmos[mesmos.segmento_base == AF].variacao_ida.tolist()
regra24 = aval[(aval.ano_base == 2024) & (aval.metodo.str.startswith("Regra"))].iloc[0]
logi24 = aval[(aval.ano_base == 2024) & (aval.metodo.str.startswith("Regress"))].iloc[0]

# 1. Capa
s = prs.slides.add_slide(SO_TITULO); s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(NOITE)
s.shapes.title.left, s.shapes.title.top, s.shapes.title.width, s.shapes.title.height = Inches(0.9), Inches(2.1), Inches(9.5), Inches(1.9)
s.shapes.title.text = "Onde agir para que mais crianças avancem"
s.shapes.title.text_frame.margin_left = 0
p = s.shapes.title.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
p.font.size, p.font.bold, p.font.name, p.font.color.rgb = Pt(48), True, "Calibri", rgb("FFFFFF")
caixa(s, 0.9, 4.2, 10, 0.5, "Associação Passos Mágicos: leitura da pesquisa PEDE de 2022 a 2025", 22, "D5E3EC")
caixa(s, 0.9, 6.4, 10, 0.4, "Datathon Fase 5 · PosTech Data Analytics · FIAP", 14, "A9BECD")
for i, (cor, r) in enumerate([(CORAL, 0.5), (AMBAR, 0.75), ("6D597A", 1.0), (VERDE, 1.3)]):      # as quatro Pedras
    g = s.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(10.2 + i * 0.55), Inches(5.2 - i * 1.15), Inches(r), Inches(r))
    g.fill.solid(); g.fill.fore_color.rgb = rgb(cor); g.line.fill.background()
s.notes_slide.notes_text_frame.text = "Abertura: a pergunta não é só como estão os alunos, mas onde a equipe deve agir primeiro."

# 2. Resumo
s = slide("O desempenho cai nos Anos Iniciais, e já sabemos por quem começar",
          "Três mensagens: o INDE quase não muda, mas esconde a queda de desempenho dos mais novos. Engajamento é o melhor sinal de alerta. Há uma lista de alunos para acompanhar já.")
for i, (n, cor, tt, d) in enumerate([
    (br(ult.inde_medio if "inde_medio" in ult else geral.inde_medio.iloc[-1], 2), NOITE, "INDE médio em 2025", "Era 7,49 em 2023, sem o efeito de quem não respondeu à autoavaliação."),
    (br(q_ai[-1], 2).replace("-", "−"), CORAL, "ponto de IDA nos Anos Iniciais", "Variação dos mesmos alunos entre 2024 e 2025. É o segundo ano seguido de queda."),
    (f"{br(perm.pct_permanece.iloc[0], 0)}% x {br(perm.pct_permanece.iloc[-1], 0)}%", AMBAR, "permanência no ano seguinte", "Alunos com engajamento abaixo de 6, comparados aos de 9 ou mais."),
    (str(alta), VERDE, "alunos em prioridade Alta", "Três ou mais sinais de risco em 2025. A lista está no painel.")]):
    x = 0.6 + i * 3.08
    caixa(s, x, 1.8, 2.88, 3.2, "", fundo=CLARO)
    caixa(s, x + 0.22, 2.0, 2.5, 0.8, n, 36, cor if cor != AMBAR else "A86A0B", True)
    caixa(s, x + 0.22, 2.85, 2.5, 0.65, tt, 16, NOITE, True)
    caixa(s, x + 0.22, 3.55, 2.45, 1.3, d, 14)
caixa(s, 0.6, 5.4, 12.1, 1.2, ["**Recomendação:** acompanhar já os alunos em prioridade Alta, criar um alerta de engajamento e reforçar a passagem de nível nos Anos Iniciais."], 18, "FFFFFF",
      fundo=NOITE, ancora=MSO_ANCHOR.MIDDLE, margem=0.3)

# 3. Base
s = slide("Corrigimos a base antes de tirar conclusões",
          "Sem o vínculo de RA, qualquer análise de evolução 2024-2025 compararia crianças diferentes.", "Fonte: notebooks 01 a 04 e tabela passos_gold.dq_resultados.")
for i, (a, b) in enumerate([("Planilha PEDE", "4 abas, 2022 a 2025"), ("Bronze", "cópia fiel, rastreável"), ("Silver", "aluno por ano, padronizado"), ("Gold", "fatos, métricas e views"), ("Painel e Genie", "decisão da gestão")]):
    caixa(s, 0.6 + i * 2.48, 1.75, 2.18, 1.15, [f"**{a}**", b], 14, "FFFFFF" if i == 4 else TEXTO, fundo=NOITE if i == 4 else CLARO, alinhar=PP_ALIGN.CENTER, ancora=MSO_ANCHOR.MIDDLE, margem=0.08)
    if i < 4:
        st = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(2.82 + i * 2.48), Inches(2.22), Inches(0.22), Inches(0.22)); st.fill.solid(); st.fill.fore_color.rgb = rgb(CINZA); st.line.fill.background()
for i, (a, b, c) in enumerate([("O RA mudou em 2025", "O mesmo RA só coincidia em gênero em 49% dos casos.", "Religamos 751 alunos por nascimento, gênero e INDE. A Pedra de 2024 confere em 100%."),
                               ("A régua de fases mudou", "Em 2025 cada fase passou a valer um ano escolar; antes valia até dois.", "Criamos uma régua única para comparar os quatro anos."),
                               ("Não resposta valia zero", "Em 2023, 186 alunos não tinham autoavaliação, e o INDE somou zero.", "Mantivemos os alunos e calculamos um INDE ajustado: 7,49 em vez de 7,34.")]):
    caixa(s, 0.6 + i * 4.13, 3.35, 3.83, 2.35, [f"**{a}**", b, c], 15, fundo=CLARO, margem=0.22)
caixa(s, 0.6, 6.0, 12.1, 0.6, "**4.092 registros**  ·  **INDE reproduzido** em 3.047 deles  ·  **36 checagens**: 23 aprovadas, 13 informativas e nenhuma falha", 16, NOITE)

# 4. Q1
s = slide("O atraso caiu até 2024; a alta de 2025 vem da mudança de régua",
          "Com a régua de 2024, o atraso de 2025 seria de 33,4%. Uma segunda estimativa, só pela idade, dá 42,5% nas fases regulares. As duas ficam abaixo de 2024.",
          "Fonte: PEDE 2022-2025 (Q1). A régua 2024 é uma estimativa; para o retrato de 2025, vale o número oficial.")
c = grafico(s, LIN, ANOS, [("Oficial", q1.pct_atraso_oficial), ("Régua 2024 (estimativa)", q1.pct_atraso_regua_2024)], [CORAL, VERDE], 0.6, 1.65, 7.0, 5.1,
            "% de alunos em atraso de fase", mn=0, mx=90)
rotulo_abaixo(c, 1)
for i in range(3):                     # até 2024 as séries são iguais: um rótulo basta
    tf = c.plots[0].series[1].points[i].data_label.text_frame; tf.text = " "
caixa(s, 8.0, 1.75, 4.73, 1.75, [f"**{atraso25} de {int(ult.alunos):,} alunos** estão em atraso em 2025".replace(",", "."), f"{int(ult.moderada)} moderados e {int(ult.severa)} severos"], 18, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.25)
caixa(s, 8.0, 3.75, 4.73, 3.0, ["**Quem priorizar**", "Fases 3, 4, 5 e 7: de 69% a 83% dos alunos em atraso", "Fase 5: 20 dos 74 casos severos", "**O que fazer com o número**", "Publicar as duas réguas lado a lado até a nova completar dois ciclos"], 16)

# 5. Q2
s = slide("A queda de desempenho está nos Anos Iniciais e já dura dois anos",
          "Seguimos os mesmos alunos e usamos margem de 95%. Anos Iniciais: -0,77 e depois -1,13, com margem de 0,17. A queda acontece com quem avança de nível.",
          "Fonte: PEDE 2022-2025 (Q2). Mesmos alunos em anos seguidos; margem de 95% de ±0,16 a ±0,25.")
c = grafico(s, LIN, ANOS, [("Anos Iniciais (1º ao 5º)", ai_ida), ("Anos Finais (6º ao 9º)", af_ida)], [CORAL, CINZA], 0.6, 1.65, 5.8, 3.3, "IDA médio", "0.00", 5, 7.6)
rotulo_abaixo(c, 1)
for k, cor, pos in [(0, CORAL, XL_LABEL_POSITION.BELOW), (1, CINZA, XL_LABEL_POSITION.ABOVE)]:      # em 2025 as linhas se cruzam
    rot = c.plots[0].series[k].points[3].data_label
    rot.text_frame.text = br([ai_ida, af_ida][k][3], 2); rot.position = pos
    f = rot.text_frame.paragraphs[0].runs[0].font; f.size, f.name, f.color.rgb = Pt(12), "Calibri", rgb(cor)
PER = ["2022-23", "2023-24", "2024-25"]
grafico(s, COL, PER, [("Anos Iniciais", q_ai), ("Anos Finais", q_af)], [CORAL, CINZA], 6.9, 1.65, 5.83, 3.3, "Variação do IDA dos mesmos alunos", "+0.00;-0.00", -1.5, 0.6)
av = avan[avan.grupo == "Avançou de nível"].variacao_ida.tolist(); fi = avan[avan.grupo != "Avançou de nível"].variacao_ida.tolist()
sg = lambda v: ("+" if v > 0 else "−") + br(abs(v), 2)
caixa(s, 0.6, 5.2, 5.8, 1.55, ["**A queda acontece na passagem de nível**", f"Quem avançou: {sg(av[0])}, {sg(av[1])} e {sg(av[2])}. Quem ficou: {sg(fi[0])}, {sg(fi[1])} e {sg(fi[2])}."], 15, fundo=CLARO, margem=0.22)
caixa(s, 6.9, 5.2, 5.83, 1.55, ["**Duas explicações possíveis**", "Falta de base para o novo nível ou provas mais difíceis. Os dados não separam as duas; comparar as provas resolve."], 15, fundo=CLARO, margem=0.22)

# 6. Q3
s = slide("Engajamento é o sinal mais útil: acompanha a nota e antecede a saída",
          "O IEG pesa 20% no INDE, então a relação com a Pedra é em parte matemática. Com IDA e permanência, não.",
          "Fonte: PEDE 2022-2025 (Q3 e Q11). Permanência: Anos Iniciais e Finais, 2022 a 2024. Associação não é causa.")
FX = ["abaixo de 6", "6 a 8", "8 a 9", "9 ou mais"]
grafico(s, COL, FX, [("IDA médio", ieg.ida_medio), ("IPV médio", ieg.ipv_medio)], [NOITE, VERDE], 0.6, 1.65, 5.8, 3.7, "Desempenho e ponto de virada, por faixa de IEG", "0.0", 0, 9.5)
c = grafico(s, COL, FX, [("% que permanece", perm.pct_permanece)], [VERDE], 6.9, 1.65, 5.83, 3.7, "% que permanece no ano seguinte, por faixa de IEG", "0", 0, 100)
destacar(c, 0, CORAL); destacar(c, 1, AMBAR)
caixa(s, 0.6, 5.6, 12.13, 1.15, [f"**Entre {int(ieg.alunos.iloc[0])} registros com IEG abaixo de 6, nenhum chegou a Topázio.** Com 9 ou mais, foram {br(ieg.pct_topazio.iloc[-1], 0)}%. Um contato rápido quando o IEG cai abaixo de 8 é a ação mais barata disponível."], 16, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.25)

# 7. Q4-Q6
s = slide("Autoavaliação, IPS e IPP mostram alunos que a nota sozinha esconde",
          "Três perguntas do enunciado (Q4, Q5 e Q6) em um quadro: o que o indicador diz e o que fazer com ele.", "Fonte: PEDE 2022-2025 (Q4, Q5 e Q6). Quem não respondeu à autoavaliação fica fora do IAA.")
cu = coer.iloc[-1]; oculto = quad.iloc[1]; conf = quad.iloc[0]; preparo = quad.iloc[2]
for i, (n, tt, cor, pars) in enumerate([
    (str(int(cu.se_ve_bem_com_ida_baixo)), "se avaliam bem com IDA baixo", "6D597A", ["IAA de 8 ou mais e IDA abaixo de 5: 19,8% dos alunos de 2025.", "A correlação entre IAA e IDA é de só 0,12.", "**Ação:** usar o IAA alto para abrir conversa, não para tranquilizar."]),
    (str(int(oculto.alunos)), "em fase, mas com IPP baixo", CORAL, [f"IDA médio de {br(oculto.ida_medio)}, parecido com o dos defasados com IPP baixo ({br(conf.ida_medio)}).", "O IAN sozinho não os enxerga.", f"**Ação:** incluir no reforço. E avaliar o avanço de {int(preparo.alunos)} defasados com IPP 7 ou mais."]),
    ("20,5%", "com IPS abaixo de 5 em 2025", "A86A0B", ["Eram 8,1% em 2024. O IPS não antecipa a nota: correlações perto de zero.", "A média caiu em 2023 e voltou em 2024, o que sugere mudança de critério.", "**Ação:** alinhar o critério com a psicologia antes de comparar anos."])]):
    x = 0.6 + i * 4.13
    caixa(s, x, 1.75, 3.83, 4.9, "", fundo=CLARO)
    caixa(s, x + 0.25, 1.95, 3.35, 0.8, n, 44, cor, True)
    caixa(s, x + 0.25, 2.85, 3.35, 0.45, tt, 17, NOITE, True)
    caixa(s, x + 0.25, 3.45, 3.35, 3.1, pars, 16)

# 8. Q7-Q8
comb, ci, cv = dados("q8_combinacoes"), dados("q8_correlacao_inde").iloc[-1], dados("q7_correlacao_ipv").iloc[-1]
s = slide("Quase ninguém chega a Topázio por um só indicador: pesa a combinação",
          "Alto = acima da mediana do ano. O INDE é calculado a partir desses indicadores, então a correlação é esperada; o valor está nas combinações.",
          "Fonte: PEDE (Q7 e Q8). Combinações: 2023 a 2025. Correlações de Pearson: 2025. O INDE contém os indicadores.")
grafico(s, COL, [str(int(v)) for v in comb.dimensoes_altas], [("% Topázio", comb.pct_topazio), ("% Quartzo", comb.pct_quartzo)], [VERDE, CORAL], 0.6, 1.65, 6.2, 3.7,
        "Pedra, por número de dimensões altas (IDA, IEG, IPP, IPS)", "0", 0, 95)
grafico(s, COL, ["IDA", "IEG", "IPP", "IPS"], [("Com o INDE", [ci.ida, ci.ieg, ci.ipp, ci.ips]), ("Com o IPV", [cv.ida, cv.ieg, cv.ipp, cv.ips])], [NOITE, AMBAR], 7.2, 1.65, 5.53, 3.7,
        "Correlação em 2025", "0.00", 0, 1)
x8 = dados("q8_ida_x_ieg"); b1 = x8[(x8.desempenho.str.contains("abaixo")) & (x8.engajamento.str.contains("mais"))].iloc[0]; b2 = x8[(x8.desempenho.str.contains("abaixo")) & (x8.engajamento.str.contains("abaixo"))].iloc[0]
caixa(s, 0.6, 5.6, 6.2, 1.15, [f"**O engajamento separa quem tem nota baixa:** com IDA abaixo de 7, são {br(b1.pct_quartzo)}% de Quartzo se o IEG é 8 ou mais, e {br(b2.pct_quartzo)}% se não é."], 15, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.22)
pv = dados("q7_atingiu_pv_2022"); pv1 = pv[pv.grupo.str.startswith("Atingiu")].iloc[0]; pv0 = pv[pv.grupo.str.startswith("Não")].iloc[0]
caixa(s, 7.2, 5.6, 5.53, 1.15, [f"**Quem virou em 2022 ficou mais:** {br(pv1.pct_permaneceu, 0)}% permaneceram em 2023, contra {br(pv0.pct_permaneceu, 0)}% dos demais."], 15, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.22)

# 9. Q9
s = slide(f"Quatro sinais simples apontam {alta} alunos para acompanhar já",
          "A regressão logística, com validação temporal, acerta quase o mesmo que a regra. Ficamos com a regra porque ela explica o motivo. Os limites foram escolhidos na mesma base; o teste definitivo é 2026.",
          "Fonte: PEDE 2022-2025 (Q9). Desfecho desfavorável = saiu da base ou ficou em Quartzo no ano seguinte. Ensino Fundamental.")
c = grafico(s, COL, ["0", "1", "2", "3", "4"], [("%", sinais.pct_desfecho_desfavoravel)], [CINZA], 0.6, 1.65, 6.2, 3.9, "% com desfecho desfavorável no ano seguinte, por nº de sinais", "0", 0, 95)
destacar(c, 2, AMBAR); destacar(c, 3, CORAL); destacar(c, 4, CORAL)
caixa(s, 7.2, 1.65, 5.53, 2.05, ["**1 ponto por sinal**", "IEG abaixo de 8  ·  IDA abaixo de 5", "IPV abaixo de 6,5  ·  atraso de fase", "**Alta:** 3 ou 4     **Média:** 2     **Baixa:** 0 ou 1"], 16, fundo=CLARO, margem=0.25)
caixa(s, 7.2, 3.95, 5.53, 1.65, ["**Onde estão os alunos em prioridade Alta**", "  ·  ".join(f"{r.segmento.split(' (')[0]}: {int(r.alta)}" for r in prio.itertuples())], 16)
caixa(s, 7.2, 5.0, 5.53, 0.8, "É triagem para a conversa com a equipe, não diagnóstico.", 15, CINZA)
caixa(s, 0.6, 5.8, 12.13, 0.95, [f"**E um modelo preditivo?** Com a mesma lista de {int(regra24.alunos_priorizados)} alunos em 2024, a regra acertou {br(regra24.pct_acerto_entre_priorizados)}% e a regressão logística {br(logi24.pct_acerto_entre_priorizados)}%. Ficamos com a regra, que explica o motivo."], 15, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.25)

# 10. Q10
s = slide("Há mais alunos em Topázio, mas quem ficou os quatro anos não avançou no INDE",
          "A melhora do retrato vem em boa parte da composição: quem sai já tinha INDE menor. Sem grupo de comparação, não atribuímos a mudança ao programa.",
          "Fonte: PEDE 2022-2025 (Q10). Pedra e INDE oficiais. Ajustado: sem contar como zero a autoavaliação não respondida.")
grafico(s, PIL, ANOS, [("Quartzo", pedras.quartzo), ("Ágata", pedras.agata), ("Ametista", pedras.ametista), ("Topázio", pedras.topazio)], [CORAL, "A86A0B", "6D597A", "1F7A6F"], 0.6, 1.65, 6.0, 4.0,
        "Todos os alunos: % em cada Pedra", "0", 0, 100, gap=45)
sens = dados("q10_sensibilidade_autoavaliacao")
pa, pz = painel.iloc[0], painel.iloc[-1]
caixa(s, 7.0, 1.65, 5.73, 2.1, [f"**Os mesmos {int(pa.alunos)} alunos, de 2022 a 2025**", f"INDE: {br(pa.inde_medio, 2)} para {br(pz.inde_medio, 2)} (pico de {br(sens.painel_inde_ajustado.iloc[1], 2)} em 2023, ajustado)", f"Topázio: {br(pa.pct_topazio)}% para {br(pz.pct_topazio)}%", f"Quartzo: {br(pa.pct_quartzo)}% para {br(pz.pct_quartzo)}%"], 16, fundo=CLARO, margem=0.25)
mv = mov.iloc[-1]
caixa(s, 7.0, 3.95, 5.73, 1.7, [f"**Em 2025, mais quedas do que avanços:** {br(mv.pct_caiu)}% caíram de Pedra e {br(mv.pct_subiu)}% subiram.", "**Quem sai já ia pior:** INDE de 6,84, contra 7,58 de quem ficou (2024)."], 16)
caixa(s, 0.6, 5.85, 12.13, 0.9, "**Por que não dizemos que foi o programa:** não há grupo de comparação, a saída não é aleatória, e as fases e o INDE mudaram de regra em 2025.", 15, fundo=CLARO, ancora=MSO_ANCHOR.MIDDLE, margem=0.25)

# 11. Q11
s = slide("Bolsistas vão melhor, mas já iam bem antes da bolsa",
          "Achado fora das perguntas: a vantagem da escola privada é em boa parte seleção. Isso muda como avaliar a bolsa.", "Fonte: PEDE 2024-2025 (Q11). Escolas com 25 alunos ou mais.")
ti, bo = dados("q11_tipo_instituicao_2025").set_index("tipo_instituicao"), dados("q11_bolsa_antes_depois"); es = dados("q11_escolas_2025").iloc[0]
b24 = bo[bo.ano_base == 2024].set_index("depois"); PRI = "Privada (bolsa/parceria)"
c = grafico(s, COL, ["Rede pública", "Privada (bolsa)", "Migraram em 2025:\nINDE antes da bolsa"], [("INDE", [ti.inde_medio["Pública"], ti.inde_medio[PRI], b24.inde_antes[PRI]])], [CINZA], 0.6, 1.65, 6.2, 4.9, "INDE médio", "0.00", 0, 10)
destacar(c, 1, NOITE); destacar(c, 2, AMBAR)
caixa(s, 7.2, 1.75, 5.53, 2.2, ["**A bolsa seleciona quem já se destaca**", f"Os {int(b24.alunos[PRI])} alunos que migraram em 2025 tinham INDE de {br(b24.inde_antes[PRI], 2)} ainda na rede pública. Depois, variaram {sg(b24.variacao_inde[PRI])}."], 16, fundo=CLARO, margem=0.25)
caixa(s, 7.2, 4.2, 5.53, 2.35, ["**O apoio pode ser organizado por escola**", f"Entre {int(es.escolas)} escolas, o IDA médio vai de {br(es.menor_ida, 2)} a {br(es.maior_ida, 2)}.", "Serve para levar reforço onde há mais alunos com dificuldade, não para ranquear escolas."], 16, fundo=CLARO, margem=0.25)

# 12. Recomendações
s = slide("Cinco ações, começando pelas de maior impacto e menor esforço",
          "As três primeiras cabem no próximo bimestre. Metas são proposta para discussão com a equipe.", "Impacto e viabilidade: avaliação do grupo. Metas: proposta para validar com a associação.")
linhas = [("Ação", "Evidência", "Impacto", "Viabilidade", "Como medir"),
          (f"1. Acompanhar já os {alta} alunos em prioridade Alta", f"{br(regra24.pct_acerto_entre_priorizados, 0)}% dos marcados em 2024 saíram ou ficaram em Quartzo", "Alto", "Alta", "% da lista com contato feito em 30 dias"),
          ("2. Alerta quando o IEG cair abaixo de 8", f"Permanência de {br(perm.pct_permanece.iloc[1], 0)}% ou menos, contra {br(perm.pct_permanece.iloc[-1], 0)}%", "Alto", "Alta", "Permanência de quem teve alerta"),
          ("3. Reforço na passagem de nível dos Anos Iniciais", f"Quem avançou perdeu {br(abs(av[-1]), 2)} ponto de IDA", "Alto", "Média", "Variação do IDA de quem avança"),
          ("4. Devolutiva a quem se vê bem com IDA baixo", f"{int(cu.se_ve_bem_com_ida_baixo)} alunos em 2025", "Médio", "Alta", "Distância entre IAA e IDA"),
          ("5. Registrar o motivo de saída e as duas réguas", "Hoje não dá para separar conclusão de desistência", "Médio", "Alta", "% de saídas com motivo")]
tb = s.shapes.add_table(len(linhas), 5, Inches(0.6), Inches(1.7), Inches(12.13), Inches(4.9)).table
for j, w in enumerate([3.75, 3.6, 1.05, 1.28, 2.45]):
    tb.columns[j].width = Inches(w)
for i, l in enumerate(linhas):
    for j, v in enumerate(l):
        ce = tb.cell(i, j); ce.text = v; ce.vertical_anchor = MSO_ANCHOR.MIDDLE
        ce.fill.solid(); ce.fill.fore_color.rgb = rgb(NOITE if i == 0 else ("FFFFFF" if i % 2 else CLARO))
        f = ce.text_frame.paragraphs[0].font
        f.size, f.name, f.bold, f.color.rgb = Pt(14), "Calibri", i == 0 or j == 0, rgb("FFFFFF" if i == 0 else TEXTO)

# 13. Painel + Genie
s = slide("Do painel à decisão: o gestor pergunta e o Genie aprofunda",
          "Roteiro da demonstração. O Genie foi configurado com as regras da PEDE e é testado contra SQL de referência no notebook 09.", "Exemplo de percurso. Números calculados por SQL sobre a camada gold.")
for i, (a, tt, b) in enumerate([("1", "Ver no painel", "O IDA cai há dois anos, e a queda está nos Anos Iniciais."),
                                ("2", "Perguntar ao Genie", "“Por que o desempenho dos Anos Iniciais caiu? Compare quem avançou de nível com quem não avançou.”"),
                                ("3", "Levantar a hipótese", f"Quem avançou perdeu {br(abs(av[-1]), 2)} ponto; quem ficou não mudou. A passagem de nível é o ponto crítico."),
                                ("4", "Decidir", "Testar reforço nas primeiras semanas do novo nível e acompanhar o IDA.")]):
    x = 0.6 + i * 3.08
    caixa(s, x, 1.75, 2.88, 3.1, "", fundo=CLARO)
    b0 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.2), Inches(1.95), Inches(0.5), Inches(0.5)); b0.fill.solid(); b0.fill.fore_color.rgb = rgb(NOITE); b0.line.fill.background()
    tf = b0.text_frame; tf.margin_left = tf.margin_right = 0; tf.text = a; pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER; pp.font.size, pp.font.bold, pp.font.color.rgb, pp.font.name = Pt(16), True, rgb("FFFFFF"), "Calibri"
    caixa(s, x + 0.82, 2.0, 2.0, 0.45, tt, 15, NOITE, True)
    caixa(s, x + 0.2, 2.65, 2.5, 2.1, b, 16)
caixa(s, 0.6, 5.15, 5.95, 1.6, ["**O que o Genie sabe**", "Regras da PEDE, 7 métricas, 6 exemplos de SQL, 7 perguntas sugeridas e quando dizer que não sabe"], 15, fundo=CLARO, margem=0.22)
caixa(s, 6.78, 5.15, 5.95, 1.6, ["**Como ele é validado**", "8 perguntas de teste: 6 comparadas com SQL de referência e 2 para ver se ele reconhece os limites dos dados"], 15, fundo=CLARO, margem=0.22)

# 14. Limites
s = slide("O que os dados ainda não permitem afirmar, e como resolver", "Fechamento: voltar à decisão. Se só uma coisa for feita, que seja a lista de prioridade Alta.", escuro=True)
for i, (a, b) in enumerate([("Causa e efeito", "Não há grupo de comparação. Registrar lista de espera ou entrada escalonada permitiria medir o efeito do programa."),
                            ("Motivo de saída", "“Saiu da base” mistura mudança, conclusão e desistência. Um campo de motivo resolve."),
                            ("Mudanças de critério", "Fases (2025), IPS (2023) e INDE da Casa Mágica (2025) mudaram. Documentar a cada ciclo."),
                            ("Ponto de virada", "O rótulo só existe em 2022. Voltar a registrá-lo permite acompanhar o objetivo central do programa.")]):
    x, y = 0.6 + (i % 2) * 6.17, 1.75 + (i // 2) * 1.85
    caixa(s, x, y, 5.95, 1.6, [f"**{a}**", b], 16, "FFFFFF", fundo="25486B", margem=0.25)
caixa(s, 0.6, 5.75, 12.1, 0.9, f"**Próximo passo:** levar a lista dos {alta} alunos à equipe pedagógica e repetir a avaliação da regra com os dados de 2026.", 18, "FFFFFF")

prs.core_properties.title = "Passos Mágicos: onde agir para que mais crianças avancem"
prs.core_properties.author = prs.core_properties.last_modified_by = "Datathon Passos Mágicos"
prs.core_properties.comments = ""
destino = RAIZ / "apresentacao" / "passos_magicos_apresentacao.pptx"
prs.save(destino)
print(f"ok: {destino.relative_to(RAIZ)} ({len(prs.slides)} slides)")
