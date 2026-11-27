"""
VRA Analytics - Natalidad en Jujuy en el contexto nacional (2010-2024)
Tablero del Trabajo Final Integrador de E.D.I. II - IES N° 1, Abra Pampa, Jujuy.
Autores: Victoria, Romina y Abel

Como ejecutarla:
    pip install -r requirements.txt
    python app.py                 -> se abre en el navegador
    python app.py --escritorio    -> ventana de escritorio

Los datos salen del cuaderno y estan incrustados en datos_embebidos.py (ver preparar_datos.py).
"""
import math
import sys

import flet as ft
import flet_charts as fc

from datos_embebidos import INDICADORES, PROYECCIONES, REGRESION

# =====================================================================================
# PASO 1 - Datos, colores y funciones para consultarlos
# =====================================================================================
PROVINCIAS = ["Jujuy", "Misiones", "Mendoza", "Buenos Aires", "Neuquén"]
REGION = {"Jujuy": "NOA", "Misiones": "NEA", "Mendoza": "Cuyo", "Buenos Aires": "Pampeana", "Neuquén": "Patagonia"}
# Colores fuertes y bien distintos entre si (Jujuy en rojo para que resalte)
COLOR = {"Jujuy": "#E31A1C", "Misiones": "#1F78B4", "Mendoza": "#2CA02C", "Buenos Aires": "#7B2CBF", "Neuquén": "#F2A900"}
AZUL, AZUL2, CELESTE = "#0B2A4A", "#1F4E79", "#7FB3E6"      # colores de la marca
TEXTO, GRIS, GRIS_CLARO = "#111827", "#4B5563", "#9CA3AF"    # texto principal, texto secundario y lineas neutras
ANIOS = list(range(2010, 2025))
IND = {(r["PROVINCIA"], r["ANIO"]): r for r in INDICADORES}
PRO = {(r["PROVINCIA"], r["ANIO"]): r for r in PROYECCIONES}

# Opciones que eligen los filtros (las leen todas las vistas)
ESTADO = {"prov": "Jujuy", "anio": 2024, "solo": False, "ext": False}
REFRESCAR = {"f": None}

W600, W700, W800 = ft.FontWeight.W_600, ft.FontWeight.W_700, ft.FontWeight.W_800


def dato(prov, anio, col):
    return IND[(prov, anio)][col]


# ---- Las 3 medidas propias del tablero (las mismas del cuaderno, seccion 6) ----
def medida_variacion(prov, anio):
    """Medida 1 - Variacion de los nacimientos desde 2010 (%)."""
    return (dato(prov, anio, "NACIMIENTOS") / dato(prov, 2010, "NACIMIENTOS") - 1) * 100


def medida_tasa(prov, anio):
    """Medida 2 - Tasa de natalidad: nacimientos por cada 1.000 habitantes."""
    return dato(prov, anio, "NACIMIENTOS") / dato(prov, anio, "POBLACION") * 1000


def medida_caida_adolescente(prov, anio):
    """Medida 3 - Caida del % de madres menores de 20 anos, en puntos (2010 menos el año elegido)."""
    return dato(prov, 2010, "PCT_MENOR20") - dato(prov, anio, "PCT_MENOR20")


def error_lineal(prov):
    """Error anual (%) de la regresion lineal en la prueba 2022-2024."""
    return next(r["MAPE total anual (%)"] for r in REGRESION if r["Alcance"] == prov and r["Modelo"] == "Regresión lineal")


def f0(n):
    return f"{n:,.0f}".replace(",", ".").replace("-", "−")


def f1(n):
    return f"{n:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def f1s(n):
    """Como f1, pero con + cuando el valor sube (los negativos ya llevan −)."""
    return ("+" if round(n, 1) > 0 else "") + f1(n)


def unir(lista):
    return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " y " + lista[-1]


def titulo_hallazgo():
    """Titulo del tablero: dice el hallazgo, con los numeros calculados desde los datos."""
    v = abs(medida_variacion("Jujuy", 2024))
    es_la_mayor = min(PROVINCIAS, key=lambda q: medida_variacion(q, 2024)) == "Jujuy"
    if es_la_mayor:
        return f"Jujuy: los nacimientos cayeron {f1(v)} % desde 2010, la mayor baja de las cinco provincias comparadas"
    return f"Jujuy: los nacimientos cayeron {f1(v)} % desde 2010"


def visibles(prov):
    """Provincias que se dibujan (todas, o solo Jujuy y la elegida si el interruptor esta activo). La elegida y Jujuy van al final."""
    resto = [q for q in PROVINCIAS if q not in ("Jujuy", prov)]
    todas = resto + ["Jujuy"] + ([prov] if prov != "Jujuy" else [])
    return [q for q in todas if not ESTADO["solo"] or q in ("Jujuy", prov)]


def grosor(q, prov):
    return 5 if q in ("Jujuy", prov) else 2.5


def cambiar(clave, valor):
    ESTADO[clave] = valor
    REFRESCAR["f"]()


# =====================================================================================
# PASO 2 - Piezas reutilizables: graficos nativos de Flet, leyenda y tarjetas
# Todos los graficos pasan por estas funciones, asi tienen ejes con titulo, numeros redondos y textos al pasar el cursor.
# =====================================================================================
def escala(valores):
    """Elige un eje con numeros redondos (por ejemplo 40, 60, 80...) que contenga todos los valores."""
    lo, hi = min(valores), max(valores)
    pasos = (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000)
    paso = next((s for s in pasos if (hi - lo) / s <= 6), pasos[-1])      # si ninguno sirve, usa el mas grande (no se rompe)
    return math.floor(lo / paso) * paso, math.ceil(hi / paso) * paso, paso


def marcas_numericas(lo, hi, paso):
    valores = [lo + i * paso for i in range(round((hi - lo) / paso) + 1)]
    return [fc.ChartAxisLabel(value=v, label=ft.Text(f1(v) if paso < 1 else f0(v), size=12, color=GRIS)) for v in valores]


def marcas_anios(desde, hasta):
    return [fc.ChartAxisLabel(value=a, label=ft.Text(str(a), size=12, color=GRIS)) for a in range(desde, hasta + 1, 2)]


def eje(titulo, etiquetas, tam, paso=None):
    extra = {"label_spacing": paso} if paso else {}
    return fc.ChartAxis(title=ft.Text(titulo, size=13, color=GRIS), title_size=28, label_size=tam, labels=etiquetas, **extra)


def texto_hover(texto):
    """Texto del cuadro que aparece al pasar el cursor: oscuro, grande y en negrita."""
    return fc.LineChartDataPointTooltip(text=texto, text_style=ft.TextStyle(size=15, weight=W700, color=AZUL))


def texto_hover_barra(texto):
    return fc.BarChartRodTooltip(text=texto, text_style=ft.TextStyle(size=15, weight=W700, color=AZUL))


def cuadro_hover():
    """Cuadro blanco con borde azul y esquinas redondeadas."""
    return fc.LineChartTooltip(bgcolor="white", border_radius=10, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                               border_side=ft.BorderSide(2, AZUL2), fit_inside_horizontally=True, fit_inside_vertically=True)


def lineas(series, titulo_y, fmt, marca_x=None, nota=None, alto=380):
    """Grafico de lineas. series = lista de (puntos, color, grosor, punteada, nombre).
    El nombre aparece al pasar el cursor ("Jujuy · 2020: 68"); sin nombre, la linea no muestra texto."""
    lo, hi, paso = escala([y for s in series for _, y in s[0]])
    xs = [x for s in series for x, _ in s[0]]
    datos = []
    for pts, c, g, d, nombre in series:
        puntos = [fc.LineChartDataPoint(x, y, tooltip=texto_hover(f"{nombre} · {int(x)}: {fmt(y)}"), show_tooltip=True) if nombre
                  else fc.LineChartDataPoint(x, y, show_tooltip=False) for x, y in pts]
        datos.append(fc.LineChartData(points=puntos, color=c, stroke_width=g, dash_pattern=[8, 6] if d else None))
    if marca_x:   # linea vertical punteada (por ejemplo el año elegido)
        datos.append(fc.LineChartData(points=[fc.LineChartDataPoint(marca_x, v, tooltip=texto_hover(nota) if nota else None, show_tooltip=bool(nota)) for v in (lo, hi)],
                                      color=GRIS_CLARO, stroke_width=2, dash_pattern=[4, 4]))
    return fc.LineChart(data_series=datos, min_x=min(xs), max_x=max(xs), min_y=lo, max_y=hi, height=alto, expand=True, tooltip=cuadro_hover(),
                        left_axis=eje(titulo_y, marcas_numericas(lo, hi, paso), 56, paso),
                        bottom_axis=eje("Año", marcas_anios(int(min(xs)), int(max(xs))), 32, 2),
                        horizontal_grid_lines=fc.ChartGridLines(interval=paso, color="#E5E7EB", width=1))


def barras(items, titulo_x, titulo_y, alto=320, resaltar=None, abajo=False, tooltip_extra=""):
    """Grafico de barras. items = lista de (nombre, texto_del_valor, valor, color).
    El nombre y el valor van bajo cada barra; 'resaltar' pone ese nombre en rojo y negrita (Jujuy).
    Con abajo=True las barras cuelgan de la linea del 0 (valores negativos, para mostrar caidas): los nombres van arriba y los valores abajo."""
    lo, hi, paso = escala([0] + [v for _, _, v, _ in items])
    grupos = [fc.BarChartGroup(x=i, rods=[fc.BarChartRod(from_y=0, to_y=v, width=38, color=c, border_radius=4,
                                                         tooltip=texto_hover_barra(f"{n}: {t}{tooltip_extra}"))])
              for i, (n, t, v, c) in enumerate(items)]
    nombre_txt = lambda n: ft.Text(n, size=13 if n == resaltar else 12, weight=W700, color=COLOR["Jujuy"] if n == resaltar else TEXTO)
    centrado = ft.CrossAxisAlignment.CENTER
    marcas_y = marcas_numericas(lo, hi, paso)
    comun = dict(groups=grupos, min_y=lo, max_y=hi, height=alto, expand=True, tooltip=fc.BarChartTooltip(
        bgcolor="white", border_radius=10, padding=ft.Padding.symmetric(horizontal=12, vertical=8), border_side=ft.BorderSide(2, AZUL2)),
        horizontal_grid_lines=fc.ChartGridLines(interval=paso, color="#E5E7EB", width=1))
    if abajo:
        nombres = [fc.ChartAxisLabel(value=i, label=ft.Column([nombre_txt(n)], spacing=0, horizontal_alignment=centrado)) for i, (n, _, _, _) in enumerate(items)]
        valores = [fc.ChartAxisLabel(value=i, label=ft.Text(t, size=13, weight=W700, color=GRIS)) for i, (_, t, _, _) in enumerate(items)]
        return fc.BarChart(**comun, left_axis=eje(titulo_y, marcas_y, 56, paso), top_axis=eje(titulo_x, nombres, 30),
                           bottom_axis=fc.ChartAxis(labels=valores, label_size=30))
    etiquetas = [fc.ChartAxisLabel(value=i, label=ft.Column([nombre_txt(n), ft.Text(t, size=12, color=GRIS)], spacing=0, horizontal_alignment=centrado))
                 for i, (n, t, _, _) in enumerate(items)]
    return fc.BarChart(**comun, left_axis=eje(titulo_y, marcas_y, 56, paso), bottom_axis=eje(titulo_x, etiquetas, 56))


def marca(color, forma):
    if isinstance(color, list):                      # varios colores: puntitos juntos
        return ft.Row([ft.Container(width=9, height=9, bgcolor=c, border_radius=5) for c in color], spacing=2, tight=True)
    if forma == "vertical":
        return ft.Container(width=3, height=15, bgcolor=color, border_radius=2)
    if forma == "horizontal":
        return ft.Container(width=18, height=3, bgcolor=color, border_radius=2)
    return ft.Container(width=14, height=14, bgcolor=color, border_radius=7)


def leyenda(items):
    """items = lista de (texto, color) o (texto, color, forma). Cada item ocupa solo su ancho para que queden en una fila."""
    return ft.Row([ft.Row([marca(i[1], i[2] if len(i) > 2 else "punto"), ft.Text(i[0], size=13, weight=W600, color=TEXTO)],
                          spacing=6, tight=True) for i in items], wrap=True, spacing=14, run_spacing=6)


def sombra():
    return ft.BoxShadow(blur_radius=16, spread_radius=0, color=ft.Colors.with_opacity(0.10, AZUL), offset=ft.Offset(0, 5))


def tarjeta(titulo, cuerpo, ayuda=None, col=None, acento=AZUL2):
    """Tarjeta blanca con una barrita de color junto al titulo y una frase que explica que muestra."""
    cabecera = ft.Row([ft.Container(width=5, height=22, bgcolor=acento, border_radius=3),
                       ft.Text(titulo, size=17, weight=W700, color=TEXTO, expand=True)], spacing=10)
    hijos = [cabecera]
    if ayuda:
        hijos.append(ft.Text(ayuda, size=14, color=GRIS))
    return ft.Container(ft.Column(hijos + cuerpo, spacing=10), padding=20, bgcolor="white", border_radius=16,
                        border=ft.Border.all(1, "#E5E7EB"), shadow=sombra(), col=col or {"xs": 12, "lg": 6})


def mensaje(hijos, color=AZUL2):
    """Recuadro celeste con la conclusion principal de una vista, en palabras simples."""
    return ft.Container(ft.Column(hijos, spacing=8), padding=18, border_radius=14, bgcolor=ft.Colors.with_opacity(0.07, color),
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.35, color)), col={"xs": 12})


def dato_grande(titulo, valor):
    return ft.Column([ft.Text(titulo, size=13, color=GRIS), ft.Text(valor, size=22, weight=W800, color=TEXTO)], spacing=0)


def kpi(titulo, valor, detalle, color, icono):
    """Tarjeta de indicador: icono de color, numero grande y una linea con la comparacion contra 2010."""
    insignia = ft.Container(ft.Icon(icono, color=color, size=28), width=54, height=54, border_radius=14,
                            bgcolor=ft.Colors.with_opacity(0.12, color), alignment=ft.Alignment(0, 0))
    texto = ft.Column([ft.Text(titulo, size=13, color=GRIS, weight=W600), ft.Text(valor, size=28, weight=W800, color=TEXTO),
                       ft.Text(detalle, size=13, weight=W600, color=color)], spacing=1, expand=True)
    return ft.Container(ft.Row([insignia, texto], spacing=14), padding=16, bgcolor="white", border_radius=16,
                        border=ft.Border.all(1, "#E5E7EB"), shadow=sombra(), col={"xs": 12, "sm": 6, "lg": 3})


def pastilla(numero, detalle):
    """Dato destacado del encabezado (siempre sobre Jujuy): es el hallazgo en tres numeros."""
    return ft.Container(ft.Column([ft.Text(numero, size=21, weight=W800, color="white"), ft.Text(detalle, size=12, color="#BFD7F0")],
                                  spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.Padding.symmetric(horizontal=18, vertical=10), border_radius=14,
                        bgcolor=ft.Colors.with_opacity(0.12, "white"), border=ft.Border.all(1, ft.Colors.with_opacity(0.35, CELESTE)))


def nombres_equipo(tam=10, claro="white"):
    """VICTORIA · ROMINA · ABEL en mayusculas chicas, con la inicial resaltada (son las letras del logo)."""
    def uno(n):
        estilo = lambda color: ft.TextStyle(size=tam, weight=W700, color=color, letter_spacing=2)
        return ft.Row([ft.Text(n[0], style=estilo(CELESTE)), ft.Text(n[1:], style=estilo(claro))], spacing=0, tight=True)
    nombres = [uno(n) for n in ("VICTORIA", "ROMINA", "ABEL")]
    fila = [nombres[0], ft.Text("·", color=CELESTE), nombres[1], ft.Text("·", color=CELESTE), nombres[2]]
    return ft.Row(fila, spacing=8, tight=True, wrap=True)


# =====================================================================================
# PASO 3 - Vistas (una funcion por pestaña; reciben la provincia elegida p y el año elegido a)
# =====================================================================================
def vista_panel(p, a):
    """Panel principal: todo lo importante en una sola pantalla."""
    vis = visibles(p)
    orden_leyenda = [q for q in PROVINCIAS if q in vis]
    marca_anio = a if a < 2024 else None

    # --- 1. Indice de nacimientos (2010 = 100) ---
    indice = []
    for q in vis:
        base = dato(q, 2010, "NACIMIENTOS")
        indice.append(([(x, dato(q, x, "NACIMIENTOS") / base * 100) for x in ANIOS], COLOR[q], grosor(q, p), False, q))
    indice.append(([(2010, 100), (2024, 100)], GRIS_CLARO, 2, True, None))      # referencia: nivel de 2010
    ley_i = leyenda([(f"{q}: en {a} quedó en {100 + medida_variacion(q, a):.0f}", COLOR[q]) for q in orden_leyenda] + [("Punto de partida: 2010 = 100", GRIS_CLARO, "horizontal")])
    tarjeta_indice = tarjeta("¿Cuánto bajaron los nacimientos desde 2010?",
                             [ley_i, lineas(indice, "Nacimientos (2010 = 100)", lambda v: f"{v:.0f} (2010 = 100)", marca_x=marca_anio, nota=f"Año elegido: {a}")],
                             f"Si en 2010 hubo 100 nacimientos, ¿cuántos hubo cada año? En {a}, {p} quedó en {100 + medida_variacion(p, a):.0f}.")

    # --- 2. Ranking de caida (barras que cuelgan del 0) ---
    var = {q: medida_variacion(q, a) for q in PROVINCIAS}
    mayor_caida, menor_caida = min(var, key=var.get), max(var, key=var.get)
    items = [(q, f"{f1s(var[q])} %", var[q], COLOR[q]) for q in PROVINCIAS]
    suben = [q for q in PROVINCIAS if var[q] > 0]
    if var[mayor_caida] >= 0:
        explicacion = f"En {a} los nacimientos de las cinco provincias están por encima de los de 2010."
    elif suben:
        explicacion = (f"Cada barra hacia abajo es una caída y hacia arriba, una suba. La mayor caída es la de {mayor_caida} ({f1(var[mayor_caida])} %). "
                       f"En {unir(suben)} los nacimientos subieron respecto de 2010.")
    else:
        explicacion = f"Cada barra hacia abajo es una caída. La mayor es la de {mayor_caida} ({f1(var[mayor_caida])} %) y la menor, la de {menor_caida} ({f1(var[menor_caida])} %)."
    tarjeta_ranking = tarjeta(f"¿Dónde bajaron más? Cambio 2010 → {a}",
                              [barras(items, "Provincia (0 % = los nacimientos de 2010)", "Variación de los nacimientos (%)", 430, resaltar="Jujuy", abajo=True,
                                      tooltip_extra=f" entre 2010 y {a}")],
                              explicacion, acento=COLOR["Jujuy"])

    # --- 3. Madres menores de 20 años: 2010 contra el año elegido ---
    grupos, etiquetas, bajas = [], [], {}
    for i, q in enumerate(PROVINCIAS):
        v10, va = dato(q, 2010, "PCT_MENOR20"), dato(q, a, "PCT_MENOR20")
        bajas[q] = medida_caida_adolescente(q, a)
        varillas = [fc.BarChartRod(from_y=0, to_y=v10, width=26, color=GRIS_CLARO, border_radius=4, tooltip=texto_hover_barra(f"{q} 2010: {f1(v10)} % de madres menores de 20")),
                    fc.BarChartRod(from_y=0, to_y=va, width=26, color=COLOR[q], border_radius=4, tooltip=texto_hover_barra(f"{q} {a}: {f1(va)} % de madres menores de 20"))]
        grupos.append(fc.BarChartGroup(x=i, rods=varillas, spacing=4))
        es_j = q == "Jujuy"
        etiquetas.append(fc.ChartAxisLabel(value=i, label=ft.Column([
            ft.Text(q, size=13 if es_j else 12, weight=W700, color=COLOR["Jujuy"] if es_j else TEXTO),
            ft.Text(f"{f1(v10)} → {f1(va)} %", size=12, color=GRIS),
            ft.Text(f"{f1s(-bajas[q])} puntos", size=12, weight=W700, color=COLOR["Jujuy"] if es_j else GRIS)],
            spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)))
    lo, hi, paso = escala([0] + [dato(q, 2010, "PCT_MENOR20") for q in PROVINCIAS])
    grafico_barras = fc.BarChart(groups=grupos, min_y=lo, max_y=hi, height=380, expand=True,
                                 tooltip=fc.BarChartTooltip(bgcolor="white", border_radius=10, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                                                            border_side=ft.BorderSide(2, AZUL2)),
                                 left_axis=eje("Madres menores de 20 años (%)", marcas_numericas(lo, hi, paso), 56, paso),
                                 bottom_axis=eje("Provincia", etiquetas, 74),
                                 horizontal_grid_lines=fc.ChartGridLines(interval=paso, color="#E5E7EB", width=1))
    mayor_baja = " Es la mayor baja de las cinco." if (max(bajas, key=bajas.get) == "Jujuy" and bajas["Jujuy"] > 0) else ""
    tarjeta_madres = tarjeta(f"Maternidad adolescente: 2010 vs {a}",
                             [leyenda([("2010", GRIS_CLARO), (f"{a} (color de cada provincia)", list(COLOR.values()))]), grafico_barras],
                             f"Jujuy pasó de {f1(dato('Jujuy', 2010, 'PCT_MENOR20'))} % a {f1(dato('Jujuy', a, 'PCT_MENOR20'))} % de madres menores de 20 años.{mayor_baja}",
                             acento=COLOR["Neuquén"])

    # --- 4. Edad media de la madre ---
    edad = [([(x, dato(q, x, "EDAD_MEDIA")) for x in ANIOS], COLOR[q], grosor(q, p), False, q) for q in vis]
    ley_e = leyenda([(f"{q}: {f1(dato(q, a, 'EDAD_MEDIA'))} años en {a}", COLOR[q]) for q in orden_leyenda])
    sube = max(PROVINCIAS, key=lambda q: dato(q, a, "EDAD_MEDIA") - dato(q, 2010, "EDAD_MEDIA"))
    todas_suben = all(dato(q, a, "EDAD_MEDIA") > dato(q, 2010, "EDAD_MEDIA") for q in PROVINCIAS)
    tarjeta_edad = tarjeta("Edad media de la madre",
                           [ley_e, lineas(edad, "Edad media de la madre (años)", lambda v: f"{f1(v)} años", marca_x=marca_anio, nota=f"Año elegido: {a}")],
                           ("Sube en todas las provincias. " if todas_suben else "") + f"La mayor suba hasta {a}: {sube}, de {f1(dato(sube, 2010, 'EDAD_MEDIA'))} a {f1(dato(sube, a, 'EDAD_MEDIA'))} años.",
                           acento=COLOR["Mendoza"])

    # --- 5. Tasa de natalidad ---
    tasa = [([(x, dato(q, x, "TASA")) for x in ANIOS], COLOR[q], grosor(q, p), False, q) for q in vis]
    ley_t = leyenda([(f"{q}: {f1(dato(q, a, 'TASA'))} en {a}", COLOR[q]) for q in orden_leyenda] + [("2022: cambio de base de población (Censo 2022)", GRIS_CLARO, "vertical")])
    nota = ft.Text("Desde 2022 el INDEC usa la población del Censo 2022: es un cambio de serie, no una variación real.", size=13, color=GRIS)
    tarjeta_tasa = tarjeta("Tasa de natalidad",
                           [ley_t, lineas(tasa, "Nacimientos por 1.000 habitantes (‰)", lambda v: f"{f1(v)} ‰", marca_x=2022, nota="2022: el INDEC cambia la base de población"), nota],
                           "Cuántos bebés nacen por cada 1.000 habitantes en un año. Sirve para comparar provincias de distinto tamaño.",
                           acento=COLOR["Buenos Aires"])

    # --- 6. Tabla resumen ---
    cabeceras = ("Provincia", "Región", f"Nacimientos {a}", "vs 2010", "Tasa ‰", "Madres < 20", "Edad media")
    filas = []
    for q in PROVINCIAS:
        fuerte = q in ("Jujuy", p)
        est = {"weight": W800 if fuerte else ft.FontWeight.W_400, "color": COLOR["Jujuy"] if q == "Jujuy" else TEXTO}
        celdas = [q, REGION[q], f0(dato(q, a, "NACIMIENTOS")), f"{f1s(var[q])} %", f1(dato(q, a, "TASA")), f"{f1(dato(q, a, 'PCT_MENOR20'))} %", f"{f1(dato(q, a, 'EDAD_MEDIA'))} años"]
        filas.append(ft.DataRow(cells=[ft.DataCell(ft.Text(c, size=13, **est)) for c in celdas]))
    tabla = ft.DataTable(columns=[ft.DataColumn(ft.Text(t, size=13, weight=W700, color=AZUL)) for t in cabeceras], rows=filas,
                         heading_row_height=40, data_row_min_height=38, data_row_max_height=40, column_spacing=56)
    tarjeta_tabla = tarjeta(f"Resumen por provincia · {a}", [ft.Row([tabla], scroll=ft.ScrollMode.AUTO)],
                            "Los mismos números de los gráficos, juntos. Jujuy en rojo.", {"xs": 12}, acento=AZUL)

    # --- 7. Las 3 medidas propias del tablero ---
    def medida(num, nombre, valor, formula, color):
        return ft.Container(ft.Column([ft.Text(f"MEDIDA {num}", size=11, weight=W700, color=color, style=ft.TextStyle(letter_spacing=2)),
                                       ft.Text(nombre, size=15, weight=W700, color=TEXTO), ft.Text(valor, size=26, weight=W800, color=color),
                                       ft.Text(formula, size=12, color=GRIS)], spacing=2),
                            padding=16, border_radius=14, bgcolor=ft.Colors.with_opacity(0.06, color), border=ft.Border.all(1, ft.Colors.with_opacity(0.3, color)),
                            col={"xs": 12})
    tarjeta_medidas = tarjeta(f"Las 3 medidas propias del tablero · {p}, {a}",
                              [ft.ResponsiveRow([
                                  medida(1, "Variación de los nacimientos desde 2010", f"{f1s(medida_variacion(p, a))} %",
                                         "(nacimientos del año ÷ nacimientos de 2010 − 1) × 100", AZUL2),
                                  medida(2, "Tasa de natalidad", f"{f1(medida_tasa(p, a))} ‰", "nacimientos ÷ población × 1.000", COLOR["Jujuy"]),
                                  medida(3, "Caída de madres menores de 20", f"{f1(medida_caida_adolescente(p, a))} puntos",
                                         "% de menores de 20 en 2010 − % en el año elegido", "#B7791F")], spacing=14, run_spacing=14)],
                              "Son las mismas medidas que se calculan en el cuaderno (sección 6).", {"xs": 12, "lg": 6}, acento=AZUL)

    return ft.ResponsiveRow([tarjeta_indice, tarjeta_ranking, tarjeta_madres, tarjeta_edad, tarjeta_tasa, tarjeta_medidas, tarjeta_tabla],
                            spacing=14, run_spacing=14)


def vista_proyeccion(p):
    """Proyeccion 2025-2027 de la provincia elegida (la extension hasta 2030 es opcional y orientativa)."""
    hasta = 2030 if ESTADO["ext"] else 2027
    anios_p = range(2025, hasta + 1)
    obs = [(x, dato(p, x, "NACIMIENTOS")) for x in ANIOS]
    ultimo = obs[-1]

    def serie(col):
        return [ultimo] + [(x, PRO[(p, x)][col]) for x in anios_p]

    f27 = PRO[(p, 2027)]
    var = (f27["NACIMIENTOS_PROYECTADOS"] / ultimo[1] - 1) * 100
    aviso = mensaje([
        ft.Text("Pestaña orientativa", size=15, weight=W700, color="#B7791F"),
        ft.Text("Esta proyección viene del trabajo de Programación II (regresión lineal). Es una extrapolación de la tendencia: "
                "sirve para orientar, no para decidir. No forma parte del análisis de E.D.I. II.", size=14, color=GRIS)], color="#B7791F")
    resumen = mensaje([
        ft.Text(f"Si la tendencia actual continúa, {p} pasaría de {f0(ultimo[1])} nacimientos en 2024 a {f0(f27['NACIMIENTOS_PROYECTADOS'])} en 2027.",
                size=16, weight=W700, color=TEXTO),
        ft.Row([dato_grande("Cambio 2024 → 2027", f"{f1(var)} %"), dato_grande("Rango probable en 2027", f"{f0(f27['MINIMO'])} a {f0(f27['MAXIMO'])}"),
                dato_grande("Tasa estimada 2027", f"{f1(f27['TASA'])} ‰")], wrap=True, spacing=40, run_spacing=10),
        ft.Text(f"Confiabilidad: en la prueba con 2022-2024, este modelo se equivocó {f1(error_lineal(p))} % en el total anual.", size=14, color=GRIS)])
    grafico = lineas([(obs, COLOR[p], 5, False, "Observado"), (serie("NACIMIENTOS_PROYECTADOS"), TEXTO, 4, False, "Proyección central"),
                      (serie("MINIMO"), GRIS, 2.5, True, "Mínimo probable"), (serie("MAXIMO"), GRIS, 2.5, True, "Máximo probable")],
                     "Nacimientos por año", lambda v: f"{f0(v)} nacimientos", marca_x=2024, nota="Último dato real (2024)")
    filas = []
    for x in anios_p:
        f = PRO[(p, x)]
        est = {"italic": True, "color": GRIS} if x > 2027 else {}
        filas.append(ft.DataRow(cells=[
            ft.DataCell(ft.Text(f"{x}" + ("*" if x > 2027 else ""), **est)),
            ft.DataCell(ft.Text(f0(f["NACIMIENTOS_PROYECTADOS"]), weight=W700, **est)),
            ft.DataCell(ft.Text(f"{f0(f['MINIMO'])} a {f0(f['MAXIMO'])}", **est)),
            ft.DataCell(ft.Text(f"{f1((f['NACIMIENTOS_PROYECTADOS'] / ultimo[1] - 1) * 100)} %", **est)),
            ft.DataCell(ft.Text(f1(f["TASA"]), **est))]))
    tabla = ft.DataTable(columns=[ft.DataColumn(ft.Text(t, size=13)) for t in ("Año", "Nacimientos", "Rango probable", "vs 2024", "Tasa ‰")],
                         rows=filas, heading_row_height=38, data_row_min_height=36, data_row_max_height=38, column_spacing=18)
    pie_tabla = "Tasa = nacimientos por 1.000 habitantes (población proyectada por el INDEC)."
    if ESTADO["ext"]:
        pie_tabla = "* Extensión orientativa: la incertidumbre crece con el horizonte. " + pie_tabla
    # Variacion 2024 -> 2027 de cada provincia: una caida es un numero NEGATIVO (la barra cuelga hacia abajo)
    var27 = {q: (PRO[(q, 2027)]["NACIMIENTOS_PROYECTADOS"] / dato(q, 2024, "NACIMIENTOS") - 1) * 100 for q in PROVINCIAS}
    grupo = [q for q in PROVINCIAS if var27[q] <= min(var27.values()) + 1.5]
    menor = max(var27, key=var27.get)
    if len(grupo) == 1:
        conclusion = f"{grupo[0]} es la provincia donde más caerían los nacimientos ({f1(var27[grupo[0]])} %)."
    else:
        conclusion = f"{unir(grupo)} tienen las caídas más grandes y casi iguales (entre {f1(min(var27.values()))} % y {f1(max(var27[q] for q in grupo))} %)."
    conclusion += f" {menor} es la que menos cae ({f1(var27[menor])} %)."
    conclusion += " Cada barra hacia abajo es una caída respecto de 2024 (la línea del 0). Es lo que pasaría si la tendencia actual continúa."
    items = [(q, f"{f1(var27[q])} %", var27[q], COLOR[q]) for q in PROVINCIAS]
    return ft.ResponsiveRow([
        aviso,
        resumen,
        tarjeta(f"{p}: nacimientos observados y proyectados",
                [ft.Switch(label="Mostrar extensión 2028-2030 (orientativa)", value=ESTADO["ext"], active_color=AZUL2, on_change=lambda e: cambiar("ext", e.control.value)),
                 leyenda([("Observado", COLOR[p]), ("Proyección central", TEXTO), ("Rango probable (mínimo y máximo)", GRIS, "horizontal"),
                          ("Último dato real (2024)", GRIS_CLARO, "vertical")]), grafico],
                "El rango máximo incluye un escenario donde los nacimientos bajan más lento.", {"xs": 12, "lg": 7}),
        tarjeta("Valores proyectados", [tabla, ft.Text(pie_tabla, size=13, color=GRIS)],
                "Regresión lineal por perfil de madre, entrenada con 2014-2024.", {"xs": 12, "lg": 5}),
        tarjeta("¿Y las otras provincias? Cuánto cambiarían los nacimientos de 2024 a 2027",
                [barras(items, "Provincia (0 % = los nacimientos de 2024)", "Variación 2024 → 2027 (%)", 340, resaltar="Jujuy", abajo=True, tooltip_extra=" entre 2024 y 2027")],
                conclusion, {"xs": 12}),
    ], spacing=14, run_spacing=14)


# =====================================================================================
# PASO 4 - Pantalla principal: encabezado, filtros, tarjetas y pestañas
# Al cambiar la provincia, el año, un interruptor o la pestaña se vuelve a dibujar solo lo que corresponde.
# =====================================================================================
def main(page: ft.Page):
    page.title = "Natalidad en Jujuy | VRA Analytics"
    page.bgcolor = "#EEF2F7"
    page.padding = 0
    page.scroll = ft.ScrollMode.AUTO

    # Encabezado: logo con los nombres | titulo con el hallazgo | tres numeros clave
    logo = ft.Container(ft.Row([ft.Text("V", size=22, weight=ft.FontWeight.W_900, color="white"),
                                ft.Text("R", size=22, weight=ft.FontWeight.W_900, color=CELESTE),
                                ft.Text("A", size=22, weight=ft.FontWeight.W_900, color="white")], spacing=0, tight=True),
                        width=64, height=64, border_radius=14, alignment=ft.Alignment(0, 0), border=ft.Border.all(2, CELESTE),
                        gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=[AZUL, AZUL2]))
    izquierda = ft.Column([logo, ft.Container(height=1, width=190, bgcolor=ft.Colors.with_opacity(0.5, CELESTE)), nombres_equipo()],
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=7)
    centro = ft.Column([ft.Text("VRA ANALYTICS  ·  E.D.I. II  ·  TRABAJO FINAL INTEGRADOR 2026",
                                style=ft.TextStyle(size=12, weight=W700, color=CELESTE, letter_spacing=3), text_align=ft.TextAlign.CENTER),
                        ft.Text(titulo_hallazgo(), size=32, weight=W800, color="white", text_align=ft.TextAlign.CENTER),
                        ft.Text("Natalidad en Jujuy en el contexto nacional · 2010-2024 · Fuentes: DEIS e INDEC", size=14, color="#BFD7F0", text_align=ft.TextAlign.CENTER),
                        ft.Row([pastilla(f"{f0(dato('Jujuy', 2010, 'NACIMIENTOS'))} → {f0(dato('Jujuy', 2024, 'NACIMIENTOS'))}", "nacimientos por año en Jujuy"),
                                pastilla(f"{f1(dato('Jujuy', 2010, 'TASA'))} → {f1(dato('Jujuy', 2024, 'TASA'))} ‰", "tasa de natalidad"),
                                pastilla(f"{f1(dato('Jujuy', 2010, 'PCT_MENOR20'))} → {f1(dato('Jujuy', 2024, 'PCT_MENOR20'))} %", "madres menores de 20 años")],
                               alignment=ft.MainAxisAlignment.CENTER, wrap=True, spacing=12, run_spacing=10)],
                       horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8)
    encabezado = ft.Container(ft.ResponsiveRow([
        ft.Container(izquierda, col={"xs": 12, "md": 3}, alignment=ft.Alignment(0, 0)),
        ft.Container(centro, col={"xs": 12, "md": 9}, alignment=ft.Alignment(0, 0)),
    ], vertical_alignment=ft.CrossAxisAlignment.CENTER, run_spacing=14), padding=ft.Padding.symmetric(horizontal=26, vertical=24),
        gradient=ft.LinearGradient(begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0), colors=[AZUL, AZUL2]))

    # Filtros (segmentaciones): provincia, año e interruptor
    selector_prov = ft.Dropdown(value="Jujuy", label="Provincia", options=[ft.DropdownOption(key=q, text=q) for q in PROVINCIAS],
                                filled=True, fill_color="white", color=AZUL, text_size=16, border=ft.OutlineInputBorder(side=ft.BorderSide(2, CELESTE), border_radius=10),
                                on_select=lambda e: cambiar("prov", selector_prov.value))
    selector_anio = ft.Dropdown(value="2024", label="Año de análisis", options=[ft.DropdownOption(key=str(x), text=str(x)) for x in range(2011, 2025)],
                                filled=True, fill_color="white", color=AZUL, text_size=16, border=ft.OutlineInputBorder(side=ft.BorderSide(2, CELESTE), border_radius=10),
                                on_select=lambda e: cambiar("anio", int(selector_anio.value)))
    interruptor = ft.Switch(label="Mostrar solo Jujuy y la provincia elegida", value=False, active_color=AZUL2,
                            on_change=lambda e: cambiar("solo", e.control.value))
    filtros = ft.Container(ft.ResponsiveRow([
        ft.Container(ft.Row([ft.Icon(ft.Icons.TUNE, color=AZUL2, size=24), ft.Text("Filtros", size=17, weight=W800, color=AZUL)], spacing=8),
                     col={"xs": 12, "md": 2}, alignment=ft.Alignment(-1, 0)),
        ft.Container(selector_prov, col={"xs": 12, "sm": 6, "md": 3}),
        ft.Container(selector_anio, col={"xs": 12, "sm": 6, "md": 3}),
        ft.Container(interruptor, col={"xs": 12, "md": 4}, alignment=ft.Alignment(-1, 0)),
    ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=14, run_spacing=10),
        padding=ft.Padding.symmetric(horizontal=20, vertical=14), bgcolor="white", border_radius=16, border=ft.Border.all(1, "#E5E7EB"), shadow=sombra())

    kpis = ft.ResponsiveRow(spacing=14, run_spacing=14)
    cuerpo = ft.Container(padding=ft.Padding.only(top=6))
    tabs = ft.Tabs(length=2, selected_index=0, on_change=lambda e: dibujar(),
                   content=ft.TabBar(tabs=[ft.Tab(label="Panel principal"), ft.Tab(label="Proyección (orientativa)")]))
    estado_filtros = ft.Text("", size=13, color=GRIS, italic=True)

    def dibujar():
        """Redibuja las tarjetas de arriba y la pestaña activa para la provincia y el año elegidos."""
        p, a = ESTADO["prov"], ESTADO["anio"]
        v = medida_variacion(p, a)
        kpis.controls = [
            kpi(f"Nacimientos {a}", f0(dato(p, a, "NACIMIENTOS")), f"{f1s(v)} % vs 2010 ({f0(dato(p, 2010, 'NACIMIENTOS'))})", AZUL2, ft.Icons.CHILD_CARE),
            kpi(f"Tasa de natalidad {a}", f"{f1(medida_tasa(p, a))} ‰", f"2010: {f1(dato(p, 2010, 'TASA'))} ‰", COLOR["Jujuy"], ft.Icons.TRENDING_DOWN),
            kpi("Madres menores de 20", f"{f1(dato(p, a, 'PCT_MENOR20'))} %", f"2010: {f1(dato(p, 2010, 'PCT_MENOR20'))} % ({f1s(-medida_caida_adolescente(p, a))} puntos)",
                "#B7791F", ft.Icons.FAMILY_RESTROOM),
            kpi("Edad media de la madre", f"{f1(dato(p, a, 'EDAD_MEDIA'))} años", f"2010: {f1(dato(p, 2010, 'EDAD_MEDIA'))} años", "#2C7A4B", ft.Icons.CAKE),
        ]
        en_panel = tabs.selected_index == 0
        selector_anio.disabled = not en_panel          # el año y el interruptor solo actuan sobre el panel principal
        interruptor.disabled = not en_panel
        estado_filtros.value = f"Mostrando: {p} ({REGION[p]})" + ("" if p == "Jujuy" else ", comparada con Jujuy") + (f" · año {a}" if en_panel else " · la proyección no usa el año ni el interruptor")
        cuerpo.content = vista_panel(p, a) if en_panel else vista_proyeccion(p)
        page.update()

    REFRESCAR["f"] = dibujar
    pie = ft.Container(ft.Column([nombres_equipo(10, "#374151"),
                                  ft.Text("VRA Analytics · E.D.I. II · IES N° 1, Abra Pampa, Jujuy · Docente: Prof. Mendoza Manuel Santiago",
                                          size=12, color=GRIS, text_align=ft.TextAlign.CENTER),
                                  ft.Text("Fuentes: DEIS (nacidos vivos) e INDEC (proyecciones de población). Describe y compara; no establece causas.",
                                          size=12, color=GRIS, text_align=ft.TextAlign.CENTER)],
                                 horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6), padding=22, alignment=ft.Alignment(0, 0))
    page.add(encabezado,
             ft.Container(ft.Column([filtros, estado_filtros, kpis, tabs, cuerpo], spacing=14), padding=ft.Padding.symmetric(horizontal=26, vertical=18)),
             pie)
    dibujar()


# Se ejecuta al abrir el archivo. En GitHub Pages (navegador, "emscripten") y en escritorio se abre tal cual;
# en tu computadora, por defecto, se abre en el navegador.
if sys.platform == "emscripten" or "--escritorio" in sys.argv:
    ft.run(main)
else:
    ft.run(main, view=ft.AppView.WEB_BROWSER)
