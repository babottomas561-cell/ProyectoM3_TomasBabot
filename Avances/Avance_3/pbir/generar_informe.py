"""Genera el informe del Avance 3 en formato PBIR (Power BI Enhanced Report Format).

Escribe en ./informe/ la carpeta definition/ con páginas y objetos visuales, más el tema propio
StaticResources/RegisteredResources/TechCoreTema.json. Después ese contenido se publica en el
servicio con la API de Fabric (Create Report / Update Report Definition) atado al modelo semántico
Avance_3_Dashboard_PowerBI.

Lienzo: 1280 x 720. Columna izquierda oscura con navegación; contenido a la derecha.
"""
import json
import shutil
from pathlib import Path

AQUI = Path(__file__).parent
SALIDA = AQUI / "informe"

# ---------------------------------------------------------------------------
# Paleta y medidas de diseño
# ---------------------------------------------------------------------------
NAVY = "#0F172A"
NAVY_2 = "#1E293B"
FONDO = "#F1F5F9"
BLANCO = "#FFFFFF"
TEXTO = "#0F172A"
TEXTO_2 = "#64748B"
AZUL = "#2563EB"
TURQUESA = "#0EA5A4"
VIOLETA = "#7C3AED"
AMBAR = "#F59E0B"
ROJO = "#D64550"
VERDE = "#1A7F5A"
PALETA = [AZUL, TURQUESA, VIOLETA, AMBAR, "#EC4899", "#10B981", "#64748B", "#F97316", "#06B6D4", "#84CC16"]

ANCHO, ALTO = 1280, 720
RIEL = 184          # ancho de la columna de navegación
X0 = RIEL + 16      # inicio del contenido
XF = ANCHO - 16     # fin del contenido
GAP = 12

FUENTE = "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
FUENTE_B = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif"


# ---------------------------------------------------------------------------
# Helpers de expresiones PBIR
# ---------------------------------------------------------------------------
def lit(v):
    """Literal PBIR: strings entre comillas simples, números con sufijo D, booleanos tal cual."""
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def color_medida(medida):
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}},
                                                     "Property": medida}}}}}


def props(**kw):
    return [{"properties": kw}]


MEDIDAS_PARAMETRO = {"Valor Costo Estimado", "Margen Bruto Simulado", "Margen Bruto Simulado %"}

# Nombres visibles más cortos y legibles para encabezados de tablas, leyendas e información sobre herramientas
ALIAS = {
    "Ventas Netas": "Venta neta", "Ventas Año Anterior": "Año anterior", "Cantidad Facturas": "Facturas",
    "Unidades Vendidas": "Unidades", "% Participación Categoría": "% de la categoría",
    "% Participación Ciudad": "% del total", "Ranking Producto": "Ranking", "Ranking Sucursal": "Ranking",
    "Ticket Promedio": "Ticket", "Variación Último Año %": "Var. último año", "Vendedores Activos": "Vendedores",
    "% Acumulado Pareto": "% acumulado", "Descuentos Otorgados": "Descuentos", "% Descuento": "% descuento",
    "Margen Bruto Simulado": "Margen simulado", "Venta Promedio Mensual": "Promedio mensual",
    "Precio Promedio por Unidad": "Precio efectivo", "% Participación": "% de la venta",
}


def M(nombre, tabla=None):
    if tabla is None:
        tabla = "Costo Estimado" if nombre in MEDIDAS_PARAMETRO else "Medidas"
    return ("measure", tabla, nombre)


def C(tabla, columna):
    return ("column", tabla, columna)


def H(tabla, jerarquia, nivel):
    return ("level", tabla, jerarquia, nivel)


def campo(ref):
    if ref[0] == "measure":
        _, t, n = ref
        return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": n}}, f"{t}.{n}", n
    if ref[0] == "column":
        _, t, n = ref
        return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": n}}, f"{t}.{n}", n
    _, t, h, n = ref
    jerarquia = {"Hierarchy": {"Expression": {"SourceRef": {"Entity": t}}, "Hierarchy": h}}
    return ({"HierarchyLevel": {"Expression": jerarquia, "Level": n}}, f"{t}.{h}.{n}", n)


def proyecciones(refs, activa=True):
    out = []
    for i, r in enumerate(refs):
        f, q, n = campo(r)
        p = {"field": f, "queryRef": q, "nativeQueryRef": n}
        if r[0] == "measure" and n in ALIAS:
            p["displayName"] = ALIAS[n]
        if r[0] != "measure" and activa and (r[0] != "level" or i == 0):
            p["active"] = True
        out.append(p)
    return {"projections": out}


def contenedor(titulo=None, fondo=BLANCO, borde=True, sombra=True, radio=10, padding=8, subtitulo=None):
    o = {
        "background": props(show=lit(True), color=color(fondo), transparency=lit(0)),
        "border": props(show=lit(borde), color=color("#E2E8F0"), radius=lit(radio), width=lit(1)),
        "dropShadow": props(show=lit(sombra), color=color("#0F172A"), transparency=lit(92),
                            position=lit("Outer"), preset=lit("Custom"), shadowBlur=lit(10),
                            shadowDistance=lit(2), shadowSpread=lit(0), angle=lit(90)),
        "padding": props(top=lit(padding), bottom=lit(padding), left=lit(padding + 4), right=lit(padding + 4)),
        "visualHeader": props(show=lit(False)),
    }
    if titulo:
        o["title"] = props(show=lit(True), text=lit(titulo), fontColor=color(TEXTO), fontSize=lit(11),
                           fontFamily=lit(FUENTE_B), bold=lit(False))
        if subtitulo:
            o["subTitle"] = props(show=lit(True), text=lit(subtitulo), fontColor=color(TEXTO_2), fontSize=lit(8),
                                  fontFamily=lit(FUENTE))
        else:
            o["subTitle"] = props(show=lit(False))
    else:
        o["title"] = props(show=lit(False))
    return o


class Pagina:
    def __init__(self, nombre, titulo, oculta=False, ancho=ANCHO, alto=ALTO, tipo=None):
        self.nombre, self.titulo, self.oculta = nombre, titulo, oculta
        self.ancho, self.alto, self.tipo = ancho, alto, tipo
        self.visuales = []
        self.z = 0
        self.extra = {}

    def agregar(self, nombre, tipo, x, y, w, h, query=None, objects=None, vco=None, orden=None, extra=None):
        self.z += 1000
        v = {"visualType": tipo}
        if query:
            v["query"] = {"queryState": {rol: proyecciones(refs) for rol, refs in query.items()}}
            if orden:
                ref, dirn = orden
                f, _, _ = campo(ref)
                v["query"]["sortDefinition"] = {"sort": [{"field": f, "direction": dirn}], "isDefaultSort": True}
        if objects:
            v["objects"] = objects
        v["visualContainerObjects"] = vco if vco is not None else contenedor()
        v["drillFilterOtherVisuals"] = True
        if extra:
            v.update(extra)
        self.visuales.append({
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json",
            "name": nombre,
            "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
            "visual": v,
        })


# ---------------------------------------------------------------------------
# Bloques reutilizables
# ---------------------------------------------------------------------------
def con_tooltip(vco, pagina="tooltip_detalle"):
    """Asigna la página de información sobre herramientas personalizada al visual."""
    vco["visualTooltip"] = props(show=lit(True), type=lit("Canvas"), section=lit(pagina))
    return vco


def boton_volver(p, x, y, w, h):
    sel = {"id": "default"}
    objs = {
        "text": [{"properties": {"show": lit(True), "text": lit("Volver"), "fontColor": color(BLANCO),
                  "fontSize": lit(9), "fontFamily": lit(FUENTE_B), "horizontalAlignment": lit("center")}},
                 {"properties": {"show": lit(True), "text": lit("Volver"), "fontColor": color(BLANCO),
                  "fontSize": lit(9), "fontFamily": lit(FUENTE_B), "horizontalAlignment": lit("center")}, "selector": sel}],
        "fill": [{"properties": {"show": lit(True), "fillColor": color(AZUL), "transparency": lit(0)}, "selector": sel}],
        "outline": [{"properties": {"show": lit(False)}, "selector": sel}],
        "icon": [{"properties": {"show": lit(True), "shapeType": lit("back"), "lineColor": color(BLANCO),
                                 "lineWeight": lit(2), "iconPlacement": lit("left")}},
                 {"properties": {"show": lit(True), "shapeType": lit("back"), "lineColor": color(BLANCO),
                                 "lineWeight": lit(2), "iconPlacement": lit("left")}, "selector": sel}],
    }
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False)), "visualLink": props(show=lit(True), type=lit("Back"))}
    p.agregar("boton_volver", "actionButton", x, y, w, h, objects=objs, vco=vco)


def texto(p, nombre, x, y, w, h, corridas, fondo=None, align="left", padding=0):
    """corridas: lista de párrafos; cada párrafo es lista de (texto, tamaño, color, negrita)."""
    parrafos = []
    for par in corridas:
        runs = []
        for (t, size, col, bold) in par:
            estilo = {"fontSize": f"{size}pt", "color": col, "fontFamily": FUENTE_B if bold else FUENTE}
            if bold:
                estilo["fontWeight"] = "bold"
            runs.append({"value": t, "textStyle": estilo})
        parrafos.append({"textRuns": runs, "horizontalTextAlignment": align})
    vco = contenedor(fondo=fondo or BLANCO, borde=False, sombra=False, padding=padding)
    vco["background"] = props(show=lit(fondo is not None), color=color(fondo or BLANCO), transparency=lit(0))
    p.agregar(nombre, "textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": parrafos}}]}, vco=vco)


def rectangulo(p, nombre, x, y, w, h, relleno, radio=0):
    objs = {
        "shape": props(tileShape=lit("rectangleRounded" if radio else "rectangle"), roundEdge=lit(radio)),
        "fill": [{"properties": {"show": lit(True), "fillColor": color(relleno), "transparency": lit(0)},
                  "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
    }
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False))}
    p.agregar(nombre, "shape", x, y, w, h, objects=objs, vco=vco)


def tarjeta(p, nombre, x, y, w, h, medida, etiqueta, acento=AZUL, unidades="Auto", decimales=None, tam=19):
    labels = dict(color=color(TEXTO), fontSize=lit(tam), fontFamily=lit(FUENTE_B), labelDisplayUnits=lit(
        {"Auto": 0, "Miles": 1000, "Millones": 1000000, "MilesMillones": 1000000000, "Ninguna": 1}[unidades]))
    if decimales is not None:
        labels["labelPrecision"] = lit(decimales)
    objs = {
        "labels": props(**labels),
        "categoryLabels": props(show=lit(True), color=color(TEXTO_2), fontSize=lit(9), fontFamily=lit(FUENTE)),
    }
    vco = contenedor(padding=6)
    vco["border"] = props(show=lit(True), color=color("#E2E8F0"), radius=lit(10), width=lit(1))
    # franja de color a la izquierda que identifica la tarjeta
    rectangulo(p, nombre + "_acento", x, y + 14, 4, h - 28, acento, radio=2)
    p.agregar(nombre, "card", x, y, w, h, query={"Values": [M(medida)]}, objects=objs, vco=vco,
              extra={"visualContainerObjects": {**vco, "title": props(show=lit(False))}})
    # el nombre visible de la tarjeta lo da categoryLabels; se renombra con la etiqueta pedida
    p.visuales[-1]["visual"]["query"]["queryState"]["Values"]["projections"][0]["displayName"] = etiqueta


def segmentador(p, nombre, x, y, w, h, ref, titulo, modo="Dropdown"):
    objs = {
        "data": props(mode=lit(modo)),
        "header": props(show=lit(True), fontColor=color(TEXTO_2), textSize=lit(8), fontFamily=lit(FUENTE)),
        "items": props(fontColor=color(TEXTO), textSize=lit(9), fontFamily=lit(FUENTE)),
        "selection": props(selectAllCheckboxEnabled=lit(True), singleSelect=lit(False)),
    }
    vco = contenedor(padding=2, sombra=False, radio=8)
    vco["border"] = props(show=lit(False))
    p.agregar(nombre, "slicer", x, y, w, h, query={"Values": [ref]}, objects=objs, vco=vco)
    p.visuales[-1]["visual"]["query"]["queryState"]["Values"]["projections"][0]["displayName"] = titulo


def boton_limpiar(p, x, y, w, h):
    """Botón que limpia todos los segmentadores de la página."""
    sel = {"id": "default"}
    objs = {
        "text": [{"properties": {"show": lit(True), "text": lit("Limpiar filtros"), "fontColor": color("#93C5FD"),
                                 "fontSize": lit(8), "fontFamily": lit(FUENTE_B), "horizontalAlignment": lit("center")},
                  "selector": sel}],
        "fill": [{"properties": {"show": lit(True), "fillColor": color(NAVY_2), "transparency": lit(0)}, "selector": sel}],
        "outline": [{"properties": {"show": lit(False)}, "selector": sel}],
        "icon": [{"properties": {"show": lit(False)}, "selector": sel}],
    }
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False)),
           "visualLink": props(show=lit(True), type=lit("ClearAllSlicers"))}
    p.agregar("boton_limpiar", "actionButton", x, y, w, h, objects=objs, vco=vco)


def riel(p, activa, filtros=True):
    """Columna izquierda: marca, navegación entre páginas, filtros comunes y pie."""
    rectangulo(p, "riel_fondo", 0, 0, RIEL, ALTO, NAVY)
    texto(p, "riel_marca", 14, 16, RIEL - 20, 56, [
        [("TechCore", 19, BLANCO, True)],
        [("Ventas Colombia · 2014 a 2025", 8, "#94A3B8", False)],
    ])
    rectangulo(p, "riel_linea", 16, 76, RIEL - 32, 1, NAVY_2)
    objs = {
        "fill": [
            {"properties": {"show": lit(True), "fillColor": color(NAVY), "transparency": lit(0)}},
            {"properties": {"fillColor": color(NAVY)}, "selector": {"id": "default"}},
            {"properties": {"fillColor": color(AZUL)}, "selector": {"id": "selected"}},
            {"properties": {"fillColor": color(NAVY_2)}, "selector": {"id": "hover"}},
        ],
        "text": [
            {"properties": {"show": lit(True), "fontColor": color("#CBD5E1"), "fontSize": lit(9),
                            "fontFamily": lit(FUENTE), "horizontalAlignment": lit("left"),
                            "leftMargin": lit(10)}},
            {"properties": {"fontColor": color("#CBD5E1"), "fontSize": lit(9), "fontFamily": lit(FUENTE),
                            "horizontalAlignment": lit("left"), "leftMargin": lit(10)}, "selector": {"id": "default"}},
            {"properties": {"fontColor": color(BLANCO), "fontFamily": lit(FUENTE_B), "fontSize": lit(9)}, "selector": {"id": "selected"}},
            {"properties": {"fontColor": color(BLANCO)}, "selector": {"id": "hover"}},
        ],
        "outline": props(show=lit(False)),
        "shape": props(tileShape=lit("rectangleRounded"), roundEdge=lit(6)),
        "layout": props(orientation=lit(1), cellPadding=lit(4), rowCount=lit(7)),
        "pages": props(showHiddenPages=lit(False), showTooltipPages=lit(False)),
    }
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False))}
    p.agregar("riel_navegacion", "pageNavigator", 10, 86, RIEL - 20, 236, objects=objs, vco=vco)

    if filtros:
        rectangulo(p, "riel_linea2", 16, 328, RIEL - 32, 1, NAVY_2)
        texto(p, "riel_filtros", 14, 334, 80, 20, [[("FILTROS", 8, "#94A3B8", True)]])
        boton_limpiar(p, 78, 333, RIEL - 90, 22)
        x, w = 12, RIEL - 24
        segmentador(p, "seg_fecha", x, 358, w, 86, C("Calendario", "Fecha"), "Rango de fechas", modo="Between")
        defs = [("seg_ciudad", C("Ciudades", "NombreCiudad"), "Ciudad"),
                ("seg_marca", C("Productos", "Marca"), "Marca"),
                ("seg_pago", C("Facturas", "MetodoPago"), "Método de pago"),
                ("seg_edad", C("Clientes", "RangoEdad"), "Rango de edad")]
        y = 450
        for nombre, ref, titulo in defs:
            segmentador(p, nombre, x, y, w, 48, ref, titulo)
            y += 52
    texto(p, "riel_pie", 14, ALTO - 44, RIEL - 20, 40, [
        [("DataVision Analytics · Henry M3", 7, "#94A3B8", True)],
        [("Fuente: ventas.csv (30.000 ventas)", 7, "#64748B", False)],
    ])


def encabezado(p, subtitulo):
    """Título dinámico (tarjeta con la medida Título Dashboard) y subtítulo de la página."""
    objs = {
        "labels": props(color=color(TEXTO), fontSize=lit(17), fontFamily=lit(FUENTE_B)),
        "categoryLabels": props(show=lit(False)),
    }
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False)), "padding": props(top=lit(0), bottom=lit(0), left=lit(0), right=lit(0))}
    p.agregar("titulo_dinamico", "card", X0, 10, XF - X0, 34, query={"Values": [M("Título Dashboard")]},
              objects=objs, vco=vco)
    texto(p, "subtitulo", X0, 44, XF - X0, 22, [[(subtitulo, 9, TEXTO_2, False)]], align="center")


def ejes_estilo(categoria=True, valores=True, unidades=1000000000, sufijo_titulo=False):
    o = {}
    if categoria:
        o["categoryAxis"] = props(show=lit(True), labelColor=color(TEXTO_2), fontSize=lit(9),
                                  fontFamily=lit(FUENTE), showAxisTitle=lit(False), gridlineShow=lit(False))
    if valores:
        o["valueAxis"] = props(show=lit(True), labelColor=color(TEXTO_2), fontSize=lit(8), fontFamily=lit(FUENTE),
                               showAxisTitle=lit(False), labelDisplayUnits=lit(unidades),
                               gridlineShow=lit(True), gridlineColor=color("#E2E8F0"), gridlineStyle=lit("dotted"))
    return o


def leyenda(show=True, pos="Top"):
    return {"legend": props(show=lit(show), position=lit(pos), labelColor=color(TEXTO_2), fontSize=lit(8),
                            fontFamily=lit(FUENTE))}


def etiquetas(show=True, unidades=1000000000, decimales=1, size=8, col=TEXTO_2):
    return {"labels": props(show=lit(show), color=color(col), fontSize=lit(size), fontFamily=lit(FUENTE),
                            labelDisplayUnits=lit(unidades), labelPrecision=lit(decimales),
                            labelPosition=lit("OutsideEnd"))}


def colores_serie(c):
    return {"dataPoint": props(fill=color(c))}


# ---------------------------------------------------------------------------
# Página 1: Resumen ejecutivo
# ---------------------------------------------------------------------------
def pagina_resumen():
    p = Pagina("resumen", "Resumen ejecutivo")
    riel(p, "resumen")
    encabezado(p, "Panorama general de ventas, ticket y descuentos. Los filtros del panel izquierdo afectan a toda la página.")

    y = 76
    w = (XF - X0 - 4 * GAP) / 5
    kpis = [("kpi_ventas", "Ventas Netas", "Ventas netas (COP)", AZUL, "MilesMillones", 1),
            ("kpi_facturas", "Cantidad Facturas", "Facturas", TURQUESA, "Ninguna", 0),
            ("kpi_ticket", "Ticket Promedio", "Ticket promedio (COP)", VIOLETA, "Millones", 2),
            ("kpi_unidades", "Unidades Vendidas", "Unidades vendidas", AMBAR, "Ninguna", 0),
            ("kpi_margen", "Margen por Descuento %", "Venta neta / precio de lista", VERDE, "Ninguna", 1)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=col, unidades=u, decimales=d)

    # Tendencia mensual: venta actual vs año anterior
    y2 = y + 84 + GAP
    w_line = 430
    w_mapa = 300
    objs = {**ejes_estilo(unidades=1000000000), **leyenda(show=False), **colores_serie(AZUL),
            **etiquetas(unidades=1000000000, decimales=1, size=8, col=TEXTO),
            "lineStyles": props(strokeWidth=lit(3), showMarker=lit(True), markerSize=lit(5), shadeArea=lit(True),
                                areaTransparency=lit(85)),
            "valueAxis": props(show=lit(False), start=lit(0))}
    # Etiquetas debajo del punto: arriba se recortaban contra el borde del gráfico
    objs["labels"] = props(show=lit(True), color=color(TEXTO), fontSize=lit(8), fontFamily=lit(FUENTE),
                           labelDisplayUnits=lit(1000000000), labelPrecision=lit(1),
                           labelPosition=lit("Under"), labelDensity=lit(60))
    p.agregar("linea_tendencia", "areaChart", X0, y2, w_line, 250,
              query={"Category": [H("Calendario", "Jerarquía Fecha", "Año"), H("Calendario", "Jerarquía Fecha", "Trimestre"),
                                  H("Calendario", "Jerarquía Fecha", "Mes")],
                     "Y": [M("Venta Promedio Mensual")]},
              objects=objs, vco=contenedor("Venta promedio mensual por año",
                                           subtitulo="Miles de millones de COP · compara bien 2014 y 2025, que son parciales"))

    # Ranking de sucursales (el visual de mapa está deshabilitado en el inquilino)
    # Mapa de burbujas por ciudad (Azure Maps, con latitud y longitud del modelo)
    p.agregar("mapa_ciudades", "azureMap", X0 + w_line + GAP, y2, w_mapa, 250,
              query={"Category": [C("Ciudades", "NombreCiudad")], "Latitude": [C("Ciudades", "Latitud")],
                     "Longitude": [C("Ciudades", "Longitud")], "Size": [M("Ventas Netas")]},
              objects={"bubbleLayer": props(bubbleRadius=lit(10)),
                       "categoryLabels": props(show=lit(False)),
                       # Nombres de propiedades leídos de lo que guarda Power BI al apagar las opciones en edición
                       "mapControls": props(showLabels=lit(False), showStylePicker=lit(False),
                                            showNavigationControls=lit(False), pitch=lit(False),
                                            zoom=lit(5.55), centerLatitude=lit(5.05),
                                            centerLongitude=lit(-75.15))},
              vco=con_tooltip(contenedor("Mapa de ventas por ciudad", subtitulo="Norte Medellín · este Bogotá · centro Pereira · sur Cali")))
    x_suc = X0 + w_line + GAP + w_mapa + GAP
    p.agregar("barras_sucursal", "clusteredBarChart", x_suc, y2, XF - x_suc, 250,
              query={"Category": [C("Sucursales", "NombreSucursal")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), "valueAxis": props(show=lit(False)),
                       **leyenda(show=False),
                       "dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"FillRule": {
                           "Input": {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}},
                                                 "Property": "Ventas Netas"}},
                           "FillRule": {"linearGradient2": {
                               "min": {"color": {"Literal": {"Value": "'#BFDBFE'"}}},
                               "max": {"color": {"Literal": {"Value": "'#1D4ED8'"}}},
                               "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
                           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]},
              vco=con_tooltip(contenedor("Ventas netas por sucursal", subtitulo="Miles de millones · clic derecho > Obtener detalles")),
              orden=(M("Ventas Netas"), "Descending"))

    # Fila inferior: marcas, métodos de pago, categorías
    y3 = y2 + 250 + GAP
    h3 = ALTO - y3 - 12
    w3 = (XF - X0 - 2 * GAP) / 3
    p.agregar("barras_marca", "clusteredBarChart", X0, y3, w3, h3,
              query={"Category": [C("Productos", "Marca")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(AZUL),
                       "valueAxis": props(show=lit(False))},
              vco=con_tooltip(contenedor("Ventas netas por marca", subtitulo="Miles de millones de COP")),
              orden=(M("Ventas Netas"), "Descending"))
    p.agregar("barras_pago", "clusteredBarChart", X0 + w3 + GAP, y3, w3, h3,
              query={"Category": [C("Facturas", "MetodoPago")], "Y": [M("% Participación")]},
              objects={**ejes_estilo(valores=False), **colores_serie(VIOLETA), "valueAxis": props(show=lit(False)),
                       "labels": props(show=lit(True), color=color(TEXTO_2), fontSize=lit(8), labelPrecision=lit(1))},
              vco=contenedor("Participación por método de pago", subtitulo="% de la venta neta"),
              orden=(M("% Participación"), "Descending"))
    p.agregar("barras_categoria", "clusteredBarChart", X0 + 2 * (w3 + GAP), y3, w3, h3,
              query={"Category": [C("Productos", "Categoria")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(TURQUESA),
                       "valueAxis": props(show=lit(False))},
              vco=con_tooltip(contenedor("Ventas netas por categoría", subtitulo="Miles de millones de COP")),
              orden=(M("Ventas Netas"), "Descending"))
    return p


# ---------------------------------------------------------------------------
# Página 2: Productos y marcas
# ---------------------------------------------------------------------------
def pagina_productos():
    p = Pagina("productos", "Productos y marcas")
    riel(p, "productos")
    encabezado(p, "Qué se vende: concentración 80/20, precio efectivo y peso de cada marca y categoría.")

    y = 76
    w = (XF - X0 - 3 * GAP) / 4
    kpis = [("kpi_unid", "Unidades Vendidas", "Unidades vendidas", AMBAR, "Ninguna", 0),
            ("kpi_precio", "Precio Promedio por Unidad", "Precio efectivo por unidad (COP)", AZUL, "Millones", 2),
            ("kpi_upf", "Unidades por Factura", "Unidades por factura", TURQUESA, "Ninguna", 2),
            ("kpi_desc", "% Descuento", "Descuento sobre precio de lista", ROJO, "Ninguna", 2)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=col, unidades=u, decimales=d)

    y2 = y + 84 + GAP
    w_par = 640
    objs = {**ejes_estilo(unidades=1000000000), **leyenda(),
            "dataPoint": [{"properties": {"fill": color(AZUL)}, "selector": {"metadata": "Medidas.Ventas Netas"}},
                          {"properties": {"fill": color(AMBAR)},
                           "selector": {"metadata": "Medidas.% Acumulado Pareto"}}],
            "lineStyles": props(strokeWidth=lit(3), showMarker=lit(True)),
            "categoryAxis": props(show=lit(True), labelColor=color(TEXTO_2), fontSize=lit(7),
                                  showAxisTitle=lit(False), maxMarginFactor=lit(40)),
            "y2AxisReferenceLine": [{"properties": {"show": lit(True), "value": lit(0.8), "lineColor": color(ROJO),
                                                    "style": lit("dashed"), "displayName": lit("80 %")},
                                     "selector": {"id": "1"}}]}
    p.agregar("pareto_productos", "lineClusteredColumnComboChart", X0, y2, w_par, 260,
              query={"Category": [C("Productos", "Nombre")], "Y": [M("Ventas Netas")],
                     "Y2": [M("% Acumulado Pareto")]},
              objects=objs, vco=contenedor("Curva de Pareto de productos",
                                           subtitulo="Barras: venta neta · Línea: % acumulado de la venta"),
              orden=(M("Ventas Netas"), "Descending"))

    p.agregar("treemap_categoria", "treemap", X0 + w_par + GAP, y2, XF - X0 - w_par - GAP, 260,
              query={"Group": [C("Productos", "Categoria")], "Details": [C("Productos", "Marca")],
                     "Values": [M("Ventas Netas")]},
              objects={**leyenda(show=False), "labels": props(show=lit(True), fontSize=lit(8)),
                       "categoryLabels": props(show=lit(True), fontSize=lit(9))},
              vco=contenedor("Mapa de árbol: categoría y marca", subtitulo="Área = venta neta"))

    y3 = y2 + 260 + GAP
    h3 = ALTO - y3 - 12
    w_sc = 470
    p.agregar("dispersion_productos", "scatterChart", X0, y3, w_sc, h3,
              query={"Category": [C("Productos", "Nombre")], "Series": [C("Productos", "Categoria")],
                     "X": [M("Precio Promedio por Unidad")], "Y": [M("Unidades Vendidas")],
                     "Size": [M("Ventas Netas")]},
              objects={**leyenda(pos="Top"),
                       "categoryAxis": props(show=lit(True), labelColor=color(TEXTO_2), fontSize=lit(8),
                                             showAxisTitle=lit(True), titleText=lit("Precio efectivo por unidad"),
                                             labelDisplayUnits=lit(1000000), gridlineShow=lit(False)),
                       "valueAxis": props(show=lit(True), labelColor=color(TEXTO_2), fontSize=lit(8),
                                          showAxisTitle=lit(True), titleText=lit("Unidades"),
                                          gridlineColor=color("#E2E8F0"), gridlineStyle=lit("dotted")),
                       "bubbles": props(bubbleSize=lit(-10))},
              vco=contenedor("Precio vs. volumen por producto", subtitulo="Burbuja = venta neta · color = categoría"))

    p.agregar("matriz_productos", "pivotTable", X0 + w_sc + GAP, y3, XF - X0 - w_sc - GAP, h3,
              query={"Rows": [H("Productos", "Jerarquía Producto", "Categoría"),
                              H("Productos", "Jerarquía Producto", "Marca"),
                              H("Productos", "Jerarquía Producto", "Producto")],
                     "Values": [M("Ventas Netas"), M("% Participación Categoría"), M("Unidades Vendidas"),
                                M("Ranking Producto")]},
              objects=estilo_matriz(), vco=contenedor("Detalle por categoría, marca y producto",
                                                      subtitulo="Expandí con + para bajar de nivel"),
              orden=(M("Ventas Netas"), "Descending"))
    return p


def estilo_matriz(barras=("Medidas.Ventas Netas",)):
    o = {
        "grid": props(gridVertical=lit(False), gridHorizontal=lit(True), gridHorizontalColor=color("#E2E8F0"),
                      rowPadding=lit(3), textSize=lit(9), outlineColor=color("#E2E8F0")),
        "columnHeaders": props(fontColor=color(TEXTO_2), backColor=color(BLANCO), fontSize=lit(9),
                               fontFamily=lit(FUENTE_B), wordWrap=lit(True), alignment=lit("Center")),
        "rowHeaders": props(fontColor=color(TEXTO), fontSize=lit(9), fontFamily=lit(FUENTE),
                            showExpandCollapseButtons=lit(True)),
        "values": props(fontColorPrimary=color(TEXTO), fontSize=lit(9), backColorPrimary=color(BLANCO),
                        backColorSecondary=color("#F8FAFC")),
        "subTotals": props(rowSubtotals=lit(True)),
        "total": props(fontColor=color(TEXTO), fontFamily=lit(FUENTE_B), backColor=color("#EFF6FF")),
    }
    return o


# ---------------------------------------------------------------------------
# Página 3: Clientes y canales
# ---------------------------------------------------------------------------
def pagina_clientes():
    p = Pagina("clientes", "Clientes y canales")
    riel(p, "clientes")
    encabezado(p, "Quién compra, cómo paga y en qué momento del día y de la semana se concentran las ventas.")

    y = 76
    w = (XF - X0 - 3 * GAP) / 4
    kpis = [("kpi_clientes", "Clientes Únicos", "Clientes únicos", AZUL, "Ninguna", 0),
            ("kpi_recurrentes", "% Clientes Recurrentes", "Clientes que repiten compra", TURQUESA, "Ninguna", 1),
            ("kpi_vxc", "Ventas por Cliente", "Venta por cliente (COP)", VIOLETA, "Millones", 2),
            ("kpi_edad", "Edad Promedio Cliente", "Edad promedio", AMBAR, "Ninguna", 1)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=col, unidades=u, decimales=d)

    y2 = y + 84 + GAP
    h2 = 250
    w_a = 550
    p.agregar("barras_edad_genero", "clusteredColumnChart", X0, y2, w_a, h2,
              query={"Category": [C("Clientes", "RangoEdad")], "Series": [C("Clientes", "Género")],
                     "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **leyenda(), **etiquetas(size=7),
                       "valueAxis": props(show=lit(False))},
              vco=contenedor("Ventas por rango de edad y género", subtitulo="Miles de millones de COP"))

    w_b = XF - X0 - w_a - GAP
    p.agregar("mapa_calor", "pivotTable", X0 + w_a + GAP, y2, w_b, h2 + GAP + (ALTO - y2 - h2 - GAP - 12),
              query={"Rows": [C("Facturas", "HoraDia")], "Columns": [C("Calendario", "DiaSemana")],
                     "Values": [M("Cantidad Facturas")]},
              objects={**estilo_matriz(),
                       "grid": props(gridVertical=lit(True), gridVerticalColor=color(BLANCO), gridHorizontal=lit(True),
                                     gridHorizontalColor=color(BLANCO), rowPadding=lit(0), textSize=lit(8)),
                       "values": [{"properties": {
                           "backColor": {"solid": {"color": {"expr": {"FillRule": {
                               "Input": {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}},
                                                     "Property": "Cantidad Facturas"}},
                               "FillRule": {"linearGradient2": {
                                   "min": {"color": {"Literal": {"Value": "'#EFF6FF'"}}},
                                   "max": {"color": {"Literal": {"Value": f"'{AZUL}'"}}},
                                   "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}},
                           "fontColor": color(TEXTO)},
                           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                        "metadata": "Medidas.Cantidad Facturas"}}],
                       "subTotals": props(rowSubtotals=lit(False), columnSubtotals=lit(False))},
              vco=contenedor("Mapa de calor: facturas por día y hora",
                             subtitulo="Más oscuro = más facturas · hora del día (0 a 23) por día de la semana"))

    y3 = y2 + h2 + GAP
    h3 = ALTO - y3 - 12
    p.agregar("dona_pago_cli", "donutChart", X0, y3, w_a, h3,
              query={"Category": [C("Facturas", "MetodoPago")], "Y": [M("Cantidad Facturas")]},
              objects={**leyenda(pos="Right"),
                       "labels": props(show=lit(True), labelStyle=lit("Percent of total"), fontSize=lit(8)),
                       "slices": props(innerRadiusRatio=lit(62))},
              vco=contenedor("Facturas por método de pago"))
    return p


# ---------------------------------------------------------------------------
# Página 4: Sucursales y vendedores
# ---------------------------------------------------------------------------
def pagina_sucursales():
    p = Pagina("sucursales", "Sucursales y vendedores")
    riel(p, "sucursales")
    encabezado(p, "Desempeño geográfico: ranking de sucursales, crecimiento interanual y productividad de vendedores.")

    y = 76
    w = (XF - X0 - 3 * GAP) / 4
    kpis = [("kpi_suc_ventas", "Ventas Netas", "Ventas netas (COP)", AZUL, "MilesMillones", 1),
            ("kpi_suc_yoy", "Variación Último Año %", "Último año completo vs. anterior", VERDE, "Ninguna", 1),
            ("kpi_vend", "Vendedores Activos", "Vendedores activos", TURQUESA, "Ninguna", 0),
            ("kpi_vxv", "Ventas por Vendedor", "Venta por vendedor (COP)", VIOLETA, "MilesMillones", 2)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=col, unidades=u, decimales=d)

    y2 = y + 84 + GAP
    w_m = 560
    h2 = 250
    obj_m = estilo_matriz()
    obj_m["values"] = [
        {"properties": {"fontColorPrimary": color(TEXTO), "fontSize": lit(9), "backColorPrimary": color(BLANCO),
                        "backColorSecondary": color("#F8FAFC")}},
        {"properties": {"fontColor": color_medida("Color Variación Último Año")},
         "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                      "metadata": "Medidas.Variación Último Año %"}},
    ]
    p.agregar("matriz_sucursales", "pivotTable", X0, y2, w_m, h2,
              query={"Rows": [H("Sucursales", "Jerarquía Geográfica", "Ciudad"),
                              H("Sucursales", "Jerarquía Geográfica", "Sucursal")],
                     "Values": [M("Ventas Netas"), M("% Participación Ciudad"), M("Ranking Sucursal"),
                                M("Ticket Promedio"), M("Variación Último Año %")]},
              objects=obj_m, vco=contenedor("Ciudad y sucursal", subtitulo="Var. último año = último año completo vs. el anterior · verde si crece, rojo si cae"),
              orden=(M("Ventas Netas"), "Descending"))

    p.agregar("linea_ciudades", "lineChart", X0 + w_m + GAP, y2, XF - X0 - w_m - GAP, h2,
              query={"Category": [C("Calendario", "Anio")], "Series": [C("Sucursales", "Ciudad")],
                     "Y": [M("Venta Promedio Mensual")]},
              objects={**ejes_estilo(unidades=1000000000), **leyenda(),
                       "lineStyles": props(strokeWidth=lit(3), showMarker=lit(True))},
              vco=contenedor("Venta promedio mensual por año y ciudad",
                             subtitulo="Miles de millones de COP · el promedio mensual permite comparar 2014 y 2025, que son parciales"))

    y3 = y2 + h2 + GAP
    h3 = ALTO - y3 - 12
    p.agregar("barras_vendedores", "clusteredBarChart", X0, y3, XF - X0, h3,
              query={"Category": [C("Vendedores", "NombreVendedor")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(VIOLETA),
                       "valueAxis": props(show=lit(False))},
              vco=contenedor("Ranking de vendedores por venta neta", subtitulo="Miles de millones de COP · deslizá para ver los 30"),
              orden=(M("Ventas Netas"), "Descending"))
    return p


# ---------------------------------------------------------------------------
# Página 5: Margen y escenarios (parámetro de costo)
# ---------------------------------------------------------------------------
def pagina_margen():
    p = Pagina("margen", "Margen y escenarios")
    riel(p, "margen")
    encabezado(p, "El dataset no trae costos: el margen se mide contra el precio de lista y se simula con un costo supuesto.")

    y = 76
    w_s = 220
    seg = {
        "data": props(mode=lit("Dropdown")),
        "header": props(show=lit(False)),
        "items": props(fontColor=color(TEXTO), textSize=lit(10)),
        "selection": props(singleSelect=lit(True), selectAllCheckboxEnabled=lit(False)),
        "general": props(orientation=lit(1)),
    }
    p.agregar("seg_costo", "slicer", X0, y, w_s, 80, query={"Values": [C("Costo Estimado", "Costo Estimado")]},
              objects=seg, vco=contenedor("Costo supuesto", padding=6))
    texto(p, "nota_costo", X0, y + 92, w_s, 80, [
        [("Supuesto de trabajo", 9, TEXTO, True)],
        [("El costo de cada equipo se estima como un % del precio de lista (75 % por defecto, rango 50 a 90 %). "
          "Es un escenario, no un dato del dataset.", 8, TEXTO_2, False)]], fondo=BLANCO)

    w = (XF - X0 - w_s - 4 * GAP) / 4
    x = X0 + w_s + GAP
    kpis = [("kpi_bruta", "Ventas Brutas", "Venta a precio de lista (COP)", "#64748B", "MilesMillones", 1),
            ("kpi_desc_m", "Descuentos Otorgados", "Descuentos otorgados (COP)", ROJO, "MilesMillones", 2),
            ("kpi_margen_sim", "Margen Bruto Simulado", "Margen bruto simulado (COP)", VERDE, "MilesMillones", 1),
            ("kpi_margen_sim_pct", "Margen Bruto Simulado %", "Margen simulado sobre venta", TURQUESA, "Ninguna", 1)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, x + i * (w + GAP), y, w, 80, med, et, acento=col, unidades=u, decimales=d)
    kpis2 = [("kpi_pctdesc", "% Descuento", "Descuento sobre precio de lista", ROJO, "Ninguna", 2),
             ("kpi_margen_desc", "Margen por Descuento %", "Margen por descuento", VERDE, "Ninguna", 2),
             ("kpi_fact_desc", "% Facturas con Descuento", "Ventas con descuento", AMBAR, "Ninguna", 1),
             ("kpi_costo", "Valor Costo Estimado", "Costo supuesto elegido", "#64748B", "Ninguna", 0)]
    for i, (n, med, et, col, u, d) in enumerate(kpis2):
        tarjeta(p, n, x + i * (w + GAP), y + 92, w, 80, med, et, acento=col, unidades=u, decimales=d)

    y2 = y + 172 + GAP
    h2 = ALTO - y2 - 12
    w_a = 520
    p.agregar("columnas_desc_anio", "lineClusteredColumnComboChart", X0, y2, w_a, h2,
              query={"Category": [C("Calendario", "Anio")], "Y": [M("Descuentos Otorgados")],
                     "Y2": [M("% Descuento")]},
              objects={**ejes_estilo(unidades=1000000), **leyenda(),
                       "dataPoint": [{"properties": {"defaultColor": color(ROJO), "fill": color(ROJO)}},
                                     {"properties": {"fill": color(ROJO)},
                                      "selector": {"metadata": "Descuentos Otorgados"}},
                                     {"properties": {"fill": color(ROJO)},
                                      "selector": {"metadata": "Medidas.Descuentos Otorgados"}},
                                     {"properties": {"fill": color(NAVY)},
                                      "selector": {"metadata": "Medidas.% Descuento"}}],
                       "lineStyles": props(strokeWidth=lit(3), showMarker=lit(True), lineChartType=lit("straight"))},
              vco=contenedor("Descuentos por año", subtitulo="Barras: pesos descontados (millones) · Línea: % sobre precio de lista (eje derecho desde 0)"))
    # Eje secundario desde 0: con un eje de 2,3 % a 2,7 % la línea exageraba variaciones de 0,2 puntos
    combo = p.visuales[-1]["visual"]["objects"]
    combo["valueAxis"][0]["properties"].update({"secStart": lit(0), "secEnd": lit(0.04), "secShow": lit(True),
                                                "secLabelDisplayUnits": lit(0)})
    p.agregar("barras_margen_cat", "clusteredBarChart", X0 + w_a + GAP, y2, XF - X0 - w_a - GAP, h2,
              query={"Category": [C("Productos", "Categoria")],
                     "Y": [M("Margen Bruto Simulado", "Costo Estimado"), M("Descuentos Otorgados")]},
              objects={**ejes_estilo(valores=False), **leyenda(), **etiquetas(),
                       "valueAxis": props(show=lit(False)),
                       "dataPoint": [{"properties": {"fill": color(VERDE)},
                                      "selector": {"metadata": "Costo Estimado.Margen Bruto Simulado"}},
                                     {"properties": {"fill": color(ROJO)},
                                      "selector": {"metadata": "Medidas.Descuentos Otorgados"}}]},
              vco=contenedor("Margen simulado vs. descuentos por categoría",
                             subtitulo="Miles de millones de COP · mové el costo supuesto para ver el escenario"),
              orden=(M("Margen Bruto Simulado", "Costo Estimado"), "Descending"))
    return p


# ---------------------------------------------------------------------------
# Página 6: Seguridad (RLS)
# ---------------------------------------------------------------------------
def pagina_rls():
    p = Pagina("seguridad", "Seguridad (RLS)")
    riel(p, "seguridad", filtros=False)
    encabezado(p, "Cada gerente ve solo lo que le corresponde. Probalo con Seguridad > Probar como rol en el modelo semántico.")

    y = 76
    w = (XF - X0 - 2 * GAP) / 3
    tarjeta(p, "kpi_usuario", X0, y, w * 1.4, 84, "Usuario Actual", "Usuario conectado", acento=AZUL, tam=15)
    tarjeta(p, "kpi_rol", X0 + w * 1.4 + GAP, y, w * 0.9, 84, "Rol Usuario Actual", "Rol en la tabla Usuarios",
            acento=VIOLETA, tam=13)
    tarjeta(p, "kpi_rls_ventas", X0 + w * 2.3 + 2 * GAP, y, XF - (X0 + w * 2.3 + 2 * GAP), 84, "Ventas Netas",
            "Ventas visibles para este usuario (COP)", acento=TURQUESA, unidades="MilesMillones", decimales=1)

    y2 = y + 84 + GAP
    h2 = ALTO - y2 - 12
    w_t = 455
    p.agregar("tabla_visible", "pivotTable", X0, y2, w_t, h2,
              query={"Rows": [H("Sucursales", "Jerarquía Geográfica", "Ciudad"),
                              H("Sucursales", "Jerarquía Geográfica", "Sucursal")],
                     "Values": [M("Ventas Netas"), M("Cantidad Facturas"), M("Vendedores Activos")]},
              objects=estilo_matriz(), vco=contenedor("Datos visibles con el rol actual",
                                                      subtitulo="Con Gerente Nacional se ven las 6 sucursales"))
    texto(p, "explicacion_rls", X0 + w_t + GAP, y2, XF - X0 - w_t - GAP, h2, [
        [("Cómo funciona la seguridad por filas", 12, TEXTO, True)],
        [("", 6, TEXTO, False)],
        [("Gerente Nacional: ", 9, TEXTO, True), ("ve toda la compañía (sin filtro).", 9, TEXTO_2, False)],
        [("Gerente Regional: ", 9, TEXTO, True),
         ("ve solo su ciudad. Regla sobre Ciudades: [CiudadID] IN CALCULATETABLE(VALUES(Usuarios[CiudadID]), "
          "Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = \"Gerente Regional\").", 9, TEXTO_2, False)],
        [("Gerente Sucursal: ", 9, TEXTO, True),
         ("ve solo su sucursal. Regla sobre Sucursales con la misma lógica, usando Usuarios[SucursalID].", 9,
          TEXTO_2, False)],
        [("", 6, TEXTO, False)],
        [("La tabla Usuarios (11 personas) está oculta y en los roles restringidos cada usuario solo ve su propia fila. "
          "Para asignar personas reales a cada rol: Modelo semántico > Seguridad.", 9, TEXTO_2, False)],
        [("", 8, TEXTO, False)],
        [("Prueba de las reglas", 12, TEXTO, True)],
        [("Simulé con DAX lo que ve cada usuario de la tabla (validacion_rls.dax):", 9, TEXTO_2, False)],
        [("", 4, TEXTO, False)],
        [("valentina.rios", 8.5, TEXTO, True), ("  ·  Gerente Nacional  ·  ve las 6 sucursales  ·  $ 456.491.670.000", 8.5, TEXTO_2, False)],
        [("andres.gomez", 8.5, TEXTO, True), ("  ·  Gerente Regional  ·  ve Bogotá #1 y #2  ·  $ 139.607.510.000", 8.5, TEXTO_2, False)],
        [("camila.torres", 8.5, TEXTO, True), ("  ·  Gerente Regional  ·  ve Cali  ·  $ 56.403.415.000", 8.5, TEXTO_2, False)],
        [("santiago.restrepo", 8.5, TEXTO, True), ("  ·  Gerente Regional  ·  ve Medellín #1 y #2  ·  $ 203.861.345.000", 8.5, TEXTO_2, False)],
        [("laura.ospina", 8.5, TEXTO, True), ("  ·  Gerente Regional  ·  ve Pereira  ·  $ 56.619.400.000", 8.5, TEXTO_2, False)],
        [("juliana.mejia", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Bogotá #1  ·  $ 69.506.580.000", 8.5, TEXTO_2, False)],
        [("felipe.rojas", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Bogotá #2  ·  $ 70.100.930.000", 8.5, TEXTO_2, False)],
        [("daniela.castro", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Cali  ·  $ 56.403.415.000", 8.5, TEXTO_2, False)],
        [("mateo.vargas", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Medellín #1  ·  $ 112.840.990.000", 8.5, TEXTO_2, False)],
        [("sara.londono", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Medellín #2  ·  $ 91.020.355.000", 8.5, TEXTO_2, False)],
        [("tomas.herrera", 8.5, TEXTO, True), ("  ·  Gerente Sucursal  ·  ve Pereira  ·  $ 56.619.400.000", 8.5, TEXTO_2, False)],
        [("", 4, TEXTO, False)],
        [("Las seis sucursales suman exactamente el total nacional: ninguna venta queda sin gerente ni se ve dos veces.",
          9, VERDE, True)],
    ], fondo=BLANCO, padding=8)
    return p



# ---------------------------------------------------------------------------
# Página 7: Conclusiones y KPIs destacados
# ---------------------------------------------------------------------------
def bloque_lista(p, nombre, x, y, w, h, titulo, acento, items):
    """Caja blanca con franja de color arriba y una lista numerada de (titular, detalle)."""
    rectangulo(p, nombre + "_franja", x, y, w, 4, acento, radio=2)
    corridas = [[(titulo, 14, TEXTO, True)], [("", 8, TEXTO, False)]]
    for i, (titular, detalle) in enumerate(items, 1):
        corridas.append([(f"{i}. {titular} ", 11, TEXTO, True), (detalle, 10.5, TEXTO_2, False)])
        corridas.append([("", 8, TEXTO, False)])
    texto(p, nombre, x, y + 4, w, h - 4, corridas, fondo=BLANCO, padding=14)


def pagina_conclusiones():
    p = Pagina("conclusiones", "Conclusiones y KPIs")
    riel(p, "conclusiones")
    encabezado(p, "KPIs destacados (responden a los filtros) y lectura del período completo 2014 a 2025")

    y = 76
    w = (XF - X0 - 4 * GAP) / 5
    kpis = [("kc_ventas", "VentasTotales", "Ventas totales (COP)", AZUL, "MilesMillones", 1),
            ("kc_ticket", "TicketPromedio", "Ticket promedio (COP)", TURQUESA, "Millones", 2),
            ("kc_unidades", "Unidades Vendidas", "Productos vendidos", VIOLETA, "Ninguna", 0),
            ("kc_recurrentes", "% Clientes Recurrentes", "Clientes que volvieron a comprar", AMBAR, "Auto", None),
            ("kc_variacion", "Variación Último Año %", "Último año completo vs. anterior", ROJO, "Auto", None)]
    for i, (n, med, et, ac, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=ac, unidades=u, decimales=d)

    y2 = y + 84 + GAP
    h2 = ALTO - y2 - 12
    w2 = (XF - X0 - GAP) / 2
    bloque_lista(p, "hallazgos", X0, y2, w2, h2, "Lo que muestran los datos", AZUL, [
        ("Medellín es el motor de la compañía.",
         "Concentra el 44,7% de la venta; solo TechCore Medellín #1 aporta el 24,7%. Bogotá suma 30,6% y Cali y "
         "Pereira rondan el 12,4% cada una."),
        ("Las ventas están estancadas.",
         "El promedio mensual se movió entre 3,3 y 3,6 mil millones de 2015 a 2024 y en lo que va de 2025 baja a 3,1. "
         "En 2024 la compañía cayó 2,6% contra 2023 (Bogotá −6,7%) y solo Pereira creció (+6,2%)."),
        ("Pocas marcas explican casi todo.",
         "Lenovo tiene el 25,2% de la venta y las cuatro primeras marcas el 77%. Gaming es la categoría líder con "
         "30,8%."),
        ("Ticket alto y canasta chica.",
         "El ticket promedio es de 15,2 millones con 3,0 unidades por factura. La tarjeta de crédito paga el 40% de "
         "la venta."),
        ("La mitad de los clientes no vuelve.",
         "De 17.453 clientes, el 48,5% compró más de una vez. La edad promedio es 34,5 años."),
        ("El descuento no es el problema del margen.",
         "El descuento promedio es 2,47% y aparece en el 29,9% de las facturas. La demanda es pareja por hora y día "
         "de la semana, sin picos marcados."),
    ])
    bloque_lista(p, "recomendaciones", X0 + w2 + GAP, y2, w2, h2, "Qué recomiendo", VERDE, [
        ("Plan de recuperación para Bogotá.",
         "Es la segunda plaza y la que más cayó. Revisar surtido, vendedores y precios contra Medellín #1, que es "
         "la referencia interna."),
        ("Fidelizar al cliente de una sola compra.",
         "Un programa de puntos o beneficios para la segunda compra ataca al 51,5% que no volvió."),
        ("Negociar con las marcas líderes y empujar Gaming.",
         "Con 77% de la venta en cuatro marcas conviene asegurar condiciones comerciales y revisar la rotación de "
         "las marcas con menos peso."),
        ("Subir unidades por factura.",
         "Combos de accesorios y cuotas sin interés con tarjeta de crédito, el medio de pago dominante."),
        ("Medir el margen real.",
         "Hoy el margen es simulado porque la base no trae costos. Cargar el costo por producto y registrar siempre "
         "el método de pago (4,9% de la venta sin dato)."),
        ("Seguimiento mensual con este tablero.",
         "Cada gerente entra con su rol (RLS) y ve solo su ciudad o sucursal, con la variación contra el año "
         "anterior."),
    ])
    return p

# ---------------------------------------------------------------------------
# Página oculta: Ficha de sucursal (obtener detalles / drillthrough)
# ---------------------------------------------------------------------------
def pagina_ficha():
    p = Pagina("ficha_sucursal", "Ficha de sucursal", oculta=True, tipo="Drillthrough")
    campo_suc = {"Column": {"Expression": {"SourceRef": {"Entity": "Sucursales"}}, "Property": "NombreSucursal"}}
    p.extra = {
        "pageBinding": {"name": "drill_sucursal", "type": "Drillthrough",
                        "parameters": [{"name": "param_sucursal", "boundFilter": "filtro_sucursal",
                                        "fieldExpr": campo_suc}]},
        "filterConfig": {"filters": [{"name": "filtro_sucursal", "field": campo_suc, "type": "Categorical",
                                      "howCreated": "Drillthrough"}]},
    }
    riel(p, "ficha_sucursal", filtros=False)
    boton_volver(p, X0, 14, 96, 30)
    objs = {"labels": props(color=color(TEXTO), fontSize=lit(20), fontFamily=lit(FUENTE_B)),
            "categoryLabels": props(show=lit(False))}
    vco = {"background": props(show=lit(False)), "border": props(show=lit(False)),
           "dropShadow": props(show=lit(False)), "title": props(show=lit(False)),
           "visualHeader": props(show=lit(False))}
    p.agregar("nombre_sucursal", "card", X0 + 110, 0, 560, 50, query={"Values": [C("Sucursales", "NombreSucursal")]},
              objects=objs, vco=vco)
    pr = p.visuales[-1]["visual"]["query"]["queryState"]["Values"]["projections"][0]
    pr["field"] = {"Aggregation": {"Expression": pr["field"], "Function": 3}}
    pr["queryRef"] = "Min(Sucursales.NombreSucursal)"
    pr.pop("active", None)
    texto(p, "subtitulo", X0 + 116, 48, 700, 22, [[("Ficha de la sucursal elegida: resultados, evolución, equipo y mix de productos.", 9, TEXTO_2, False)]])

    y = 76
    w = (XF - X0 - 4 * GAP) / 5
    kpis = [("f_ventas", "Ventas Netas", "Ventas netas (COP)", AZUL, "MilesMillones", 1),
            ("f_part", "% Participación Ciudad", "Peso en la compañía", TURQUESA, "Ninguna", 1),
            ("f_ticket", "Ticket Promedio", "Ticket promedio (COP)", VIOLETA, "Millones", 2),
            ("f_var", "Variación Último Año %", "Último año completo vs. anterior", VERDE, "Ninguna", 1),
            ("f_vend", "Vendedores Activos", "Vendedores", AMBAR, "Ninguna", 0)]
    for i, (n, med, et, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 84, med, et, acento=col, unidades=u, decimales=d)
    # el % de participación de la ficha se mide contra el total de la compañía
    y2 = y + 84 + GAP
    h2 = 250
    w_a = 600
    p.agregar("f_linea", "areaChart", X0, y2, w_a, h2,
              query={"Category": [C("Calendario", "Anio")], "Y": [M("Venta Promedio Mensual")]},
              objects={**ejes_estilo(unidades=1000000000), **leyenda(show=False), **colores_serie(AZUL),
                       "valueAxis": props(show=lit(True), start=lit(0), labelColor=color(TEXTO_2), fontSize=lit(8),
                                          labelDisplayUnits=lit(1000000000), labelPrecision=lit(1),
                                          gridlineColor=color("#E2E8F0"), gridlineStyle=lit("dotted")),
                       "lineStyles": props(strokeWidth=lit(3), showMarker=lit(True), markerSize=lit(5))},
              vco=contenedor("Venta promedio mensual por año", subtitulo="Miles de millones de COP"))
    p.agregar("f_vendedores", "clusteredBarChart", X0 + w_a + GAP, y2, XF - X0 - w_a - GAP, h2 + GAP + (ALTO - y2 - h2 - GAP - 12),
              query={"Category": [C("Vendedores", "NombreVendedor")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(VIOLETA),
                       "valueAxis": props(show=lit(False))},
              vco=contenedor("Vendedores de la sucursal", subtitulo="Venta neta en miles de millones de COP"),
              orden=(M("Ventas Netas"), "Descending"))
    y3 = y2 + h2 + GAP
    h3 = ALTO - y3 - 12
    w3 = (w_a - GAP) / 2
    p.agregar("f_categoria", "clusteredBarChart", X0, y3, w3, h3,
              query={"Category": [C("Productos", "Categoria")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(TURQUESA),
                       "valueAxis": props(show=lit(False))},
              vco=contenedor("Por categoría"), orden=(M("Ventas Netas"), "Descending"))
    p.agregar("f_pago", "clusteredBarChart", X0 + w3 + GAP, y3, w3, h3,
              query={"Category": [C("Facturas", "MetodoPago")], "Y": [M("Ventas Netas")]},
              objects={**ejes_estilo(valores=False), **etiquetas(), **colores_serie(AMBAR),
                       "valueAxis": props(show=lit(False))},
              vco=contenedor("Por método de pago"), orden=(M("Ventas Netas"), "Descending"))
    return p


# ---------------------------------------------------------------------------
# Página oculta: información sobre herramientas personalizada
# ---------------------------------------------------------------------------
def pagina_tooltip():
    p = Pagina("tooltip_detalle", "Tooltip detalle", oculta=True, ancho=320, alto=240, tipo="Tooltip")
    p.extra = {"pageBinding": {"name": "tooltip_detalle_binding", "type": "Tooltip"},
               "objects": {"background": [{"properties": {"color": color(NAVY), "transparency": lit(0)}}],
                           "outspace": [{"properties": {"color": color(NAVY)}}]}}
    texto(p, "tt_titulo", 12, 8, 296, 24, [[("Detalle del elemento", 10, "#94A3B8", True)]])
    vco = {"background": props(show=lit(True), color=color(NAVY_2), transparency=lit(0)),
           "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
           "title": props(show=lit(False)), "visualHeader": props(show=lit(False))}
    datos = [("tt_ventas", "Ventas Netas", "Venta neta", 1000000000, 1),
             ("tt_fact", "Cantidad Facturas", "Facturas", 1, 0),
             ("tt_ticket", "Ticket Promedio", "Ticket promedio", 1000000, 2),
             ("tt_unid", "Unidades Vendidas", "Unidades", 1, 0)]
    for i, (n, med, et, u, d) in enumerate(datos):
        x = 12 + (i % 2) * 152
        y = 38 + (i // 2) * 98
        objs = {"labels": props(color=color(BLANCO), fontSize=lit(14), fontFamily=lit(FUENTE_B),
                                labelDisplayUnits=lit(u), labelPrecision=lit(d)),
                "categoryLabels": props(show=lit(True), color=color("#94A3B8"), fontSize=lit(8))}
        p.agregar(n, "card", x, y, 144, 90, query={"Values": [M(med)]}, objects=objs, vco=dict(vco))
        p.visuales[-1]["visual"]["query"]["queryState"]["Values"]["projections"][0]["displayName"] = et
    return p


# ---------------------------------------------------------------------------
# Tema propio
# ---------------------------------------------------------------------------
TEMA = {
    "name": "TechCore",
    "dataColors": PALETA,
    "foreground": TEXTO,
    "foregroundNeutralSecondary": TEXTO_2,
    "background": BLANCO,
    "backgroundLight": FONDO,
    "tableAccent": AZUL,
    "good": VERDE,
    "neutral": AMBAR,
    "bad": ROJO,
    "maximum": AZUL,
    "center": "#93C5FD",
    "minimum": "#EFF6FF",
    "textClasses": {
        "callout": {"fontSize": 22, "fontFace": FUENTE_B, "color": TEXTO},
        "title": {"fontSize": 11, "fontFace": FUENTE_B, "color": TEXTO},
        "header": {"fontSize": 10, "fontFace": FUENTE_B, "color": TEXTO},
        "label": {"fontSize": 9, "fontFace": FUENTE, "color": TEXTO_2},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": BLANCO}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 10}],
            "visualHeader": [{"show": False}],
        }},
        "page": {"*": {
            "background": [{"color": {"solid": {"color": FONDO}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": FONDO}}}],
        }},
    },
}


# ---------------------------------------------------------------------------
# Escritura de archivos PBIR
# ---------------------------------------------------------------------------
def escribir(paginas):
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    base = SALIDA / "definition"
    (base / "pages").mkdir(parents=True)
    (SALIDA / "StaticResources" / "RegisteredResources").mkdir(parents=True)
    (SALIDA / "StaticResources" / "RegisteredResources" / "TechCoreTema.json").write_text(
        json.dumps(TEMA, ensure_ascii=False, indent=2), encoding="utf-8")

    (base / "version.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"}, indent=2), encoding="utf-8")
    report = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.5.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "Fluent2-CY26SU12",
                          "reportVersionAtImport": {"visual": "2.16.0", "report": "3.5.0", "page": "2.4.0"},
                          "type": "SharedResources"},
            "customTheme": {"name": "TechCoreTema.json",
                            "reportVersionAtImport": {"visual": "2.16.0", "report": "3.5.0", "page": "2.4.0"},
                            "type": "RegisteredResources"},
        },
        "objects": {"section": [{"properties": {"verticalAlignment": lit("Middle")}}],
                    "outspacePane": [{"properties": {"expanded": lit(False)}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "Fluent2-CY26SU12", "path": "BaseThemes/Fluent2-CY26SU12.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "TechCoreTema.json", "path": "TechCoreTema.json", "type": "CustomTheme"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    }
    (base / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (base / "pages" / "pages.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.nombre for p in paginas], "activePageName": paginas[0].nombre}, indent=2), encoding="utf-8")
    for p in paginas:
        d = base / "pages" / p.nombre
        (d / "visuals").mkdir(parents=True)
        page = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.2.0/schema.json",
                "name": p.nombre, "displayName": p.titulo, "displayOption": "FitToPage",
                "height": p.alto, "width": p.ancho,
                "objects": {"background": [{"properties": {"color": color(FONDO), "transparency": lit(0)}}],
                            "outspace": [{"properties": {"color": color(FONDO)}}]}}
        if p.oculta:
            page["visibility"] = "HiddenInViewMode"
        if p.tipo:
            page["type"] = p.tipo
            page["displayOption"] = "ActualSize" if p.tipo == "Tooltip" else "FitToPage"
        page.update(p.extra)
        (d / "page.json").write_text(json.dumps(page, ensure_ascii=False, indent=2), encoding="utf-8")
        for v in p.visuales:
            vd = d / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")


def paquete():
    """Junta todas las partes en un único JSON {ruta: contenido} para publicarlas por la API."""
    partes = {}
    for f in sorted(SALIDA.rglob("*.json")):
        partes[str(f.relative_to(SALIDA))] = f.read_text(encoding="utf-8")
    (AQUI / "partes_informe.json").write_text(json.dumps(partes, ensure_ascii=False), encoding="utf-8")
    return partes


if __name__ == "__main__":
    import sys
    solo = sys.argv[1:]  # permite generar un subconjunto de páginas para pruebas
    todas = {"resumen": pagina_resumen, "productos": pagina_productos, "clientes": pagina_clientes,
             "sucursales": pagina_sucursales, "margen": pagina_margen, "conclusiones": pagina_conclusiones,
             "seguridad": pagina_rls,
             "ficha_sucursal": pagina_ficha, "tooltip_detalle": pagina_tooltip}
    elegidas = [todas[k]() for k in (solo or todas)]
    escribir(elegidas)
    partes = paquete()
    print(f"{len(partes)} partes, {sum(len(v) for v in partes.values()) / 1024:.0f} KB")
