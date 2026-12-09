"""Genera la página de control de calidad del Avance 1 (formato PBIR) sobre la tabla Ventas limpia.

Reutiliza los bloques visuales del generador del Avance 3 (mismo tema y estilo) y escribe
partes_informe_avance1.json, que después se publica con la API de Fabric sobre el informe
Avance_1_Limpieza_Transformacion.
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "Avance_3" / "pbir"))
import generar_informe as g  # noqa: E402

ANCHO, ALTO = 1280, 720
X0, XF, GAP = 24, 1256, 12

# Funciones de agregación de las consultas PBIR
SUMA, CONTEO_DISTINTO, CONTEO = 0, 2, 5


def agregado(tabla, columna, funcion, nombre):
    expr = {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": columna}}
    etiqueta = {SUMA: "Sum", CONTEO_DISTINTO: "CountDistinct", CONTEO: "Count"}[funcion]
    return {"field": {"Aggregation": {"Expression": expr, "Function": funcion}},
            "queryRef": f"{etiqueta}({tabla}.{columna})", "nativeQueryRef": nombre, "displayName": nombre}


def columna(tabla, col, nombre=None):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": col}},
            "queryRef": f"{tabla}.{col}", "nativeQueryRef": nombre or col, "displayName": nombre or col,
            "active": True}


def visual(p, nombre, tipo, x, y, w, h, roles, objects, vco, orden=None):
    p.agregar(nombre, tipo, x, y, w, h, objects=objects, vco=vco)
    v = p.visuales[-1]["visual"]
    v["query"] = {"queryState": {rol: {"projections": proy} for rol, proy in roles.items()}}
    if orden:
        v["query"]["sortDefinition"] = {"sort": [{"field": orden[0]["field"], "direction": orden[1]}],
                                        "isDefaultSort": True}


def tarjeta(p, nombre, x, y, w, h, proy, acento, unidades=1, decimales=0):
    objs = {"labels": g.props(color=g.color(g.TEXTO), fontSize=g.lit(20), fontFamily=g.lit(g.FUENTE_B),
                              labelDisplayUnits=g.lit(unidades), labelPrecision=g.lit(decimales)),
            "categoryLabels": g.props(show=g.lit(True), color=g.color(g.TEXTO_2), fontSize=g.lit(9))}
    g.rectangulo(p, nombre + "_acento", x, y + 14, 4, h - 28, acento, radio=2)
    visual(p, nombre, "card", x, y, w, h, {"Values": [proy]}, objs, {**g.contenedor(padding=6),
                                                                     "title": g.props(show=g.lit(False))})


def pagina_calidad():
    p = g.Pagina("calidad", "Control de calidad")
    g.rectangulo(p, "banda", 0, 0, ANCHO, 64, g.NAVY)
    g.texto(p, "titulo", X0, 8, 900, 50, [
        [("TechCore · Avance 1: limpieza y transformación de ventas.csv", 17, g.BLANCO, True)],
        [("Control de calidad del resultado de Power Query (tabla Ventas = ventasTransformed.csv)", 9, "#94A3B8", False)],
    ])

    y = 80
    w = (XF - X0 - 4 * GAP) / 5
    kpis = [
        ("k_filas", agregado("Ventas", "FacturaID", CONTEO, "Facturas después de limpiar"), g.AZUL, 1, 0),
        ("k_ventas", agregado("Ventas", "TotalVenta", SUMA, "Venta neta total (COP)"), g.TURQUESA, 1e9, 1),
        ("k_ciudades", agregado("Ventas", "CiudadNombre", CONTEO_DISTINTO, "Ciudades"), g.VIOLETA, 1, 0),
        ("k_sucursales", agregado("Ventas", "SucursalNombre", CONTEO_DISTINTO, "Sucursales"), g.AMBAR, 1, 0),
        ("k_marcas", agregado("Ventas", "ProductoMarca1", CONTEO_DISTINTO, "Marcas"), g.VERDE, 1, 0),
    ]
    for i, (n, proy, col, u, d) in enumerate(kpis):
        tarjeta(p, n, X0 + i * (w + GAP), y, w, 80, proy, col, u, d)

    # Texto con los pasos y los números de la limpieza
    y2 = y + 80 + GAP
    w_txt = 420
    h2 = ALTO - y2 - 16
    g.texto(p, "pasos", X0, y2, w_txt, h2, [
        [("Qué hice en Power Query", 13, g.TEXTO, True)],
        [("", 5, g.TEXTO, False)],
        [("1. Renombré las 30 columnas a un estándar en español sin guiones bajos (VentaID → FacturaID, "
          "Cliente_Nombre → ClienteNombre, NombreProducto1 → ProductoNombre1).", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("2. Tipos: fecha como date, hora como time, cantidades enteras, precios y montos decimales.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("3. Duplicados: 30.307 filas → 307 facturas repetidas exactas eliminadas → 30.000.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("4. Sucursales: 20 variantes de escritura → 6 sucursales.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("5. Ciudades: 13 variantes y 435 vacías → 4 ciudades (la ciudad vacía se deduce de la sucursal).", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("6. Marcas: 20 variantes con errores (Lenvo, HPP, Aple, Samsng, Microsofft...) → 10 marcas.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("7. Método de pago vacío (1.447) → \"No especificado\". Textos vacíos de cliente → \"No especificado\".", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("8. Descuento vacío (6.014) → 0: en esas facturas el total ya era igual a la suma de subtotales.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("9. Columnas derivadas: Anio, Mes, AnioMes, Hora, RangoEdad, CantidadProductos, UnidadesTotales, "
          "VentaBruta y MontoDescuento.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
        [("10. Controles: cantidad × precio = subtotal y VentaBruta − MontoDescuento = TotalVenta en las 30.000 facturas.", 9.5, g.TEXTO_2, False)],
        [("", 2, g.TEXTO, False)],
    ], fondo=g.BLANCO, padding=10)

    # Tablas de valores normalizados
    x = X0 + w_txt + GAP
    w_t = (XF - x - 2 * GAP) / 3
    h_t = 330  # alto para que las 10 marcas entren sin desplazamiento
    cuenta = agregado("Ventas", "FacturaID", CONTEO, "Facturas")
    tablas = [
        ("t_ciudad", [columna("Ventas", "CiudadNombre", "Ciudad"), columna("Ventas", "SucursalNombre", "Sucursal")],
         "Ciudad y sucursal"),
        ("t_marca", [columna("Ventas", "ProductoMarca1", "Marca (producto 1)")], "Marcas"),
        ("t_pago", [columna("Ventas", "MetodoPago", "Método de pago")], "Métodos de pago"),
    ]
    for i, (n, cols, titulo) in enumerate(tablas):
        visual(p, n, "tableEx", x + i * (w_t + GAP), y2, w_t, h_t, {"Values": cols},
               {**g.estilo_matriz(), "total": g.props(totals=g.lit(False))},
               g.contenedor(titulo))

    # Facturas por año, para mostrar el rango de fechas que quedó
    y3 = y2 + h_t + GAP
    visual(p, "c_anio", "clusteredColumnChart", x, y3, XF - x, ALTO - y3 - 16,
           {"Category": [columna("Ventas", "Anio", "Año")], "Y": [dict(cuenta)]},
           {**g.ejes_estilo(valores=False), **g.etiquetas(unidades=1, decimales=0), **g.colores_serie(g.AZUL),
            "valueAxis": g.props(show=g.lit(False))},
           g.contenedor("Facturas por año", subtitulo="Los datos van del 4/9/2014 al 3/9/2025: 2014 y 2025 son años parciales"))
    return p


def escribir(paginas):
    partes = {}
    report = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.5.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "Fluent2-CY26SU12",
                          "reportVersionAtImport": {"visual": "2.16.0", "report": "3.5.0", "page": "2.4.0"},
                          "type": "SharedResources"},
            "customTheme": {"name": "TechCoreTema.json",
                            "reportVersionAtImport": {"visual": "2.16.0", "report": "3.5.0", "page": "2.4.0"},
                            "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "Fluent2-CY26SU12", "path": "BaseThemes/Fluent2-CY26SU12.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "TechCoreTema.json", "path": "TechCoreTema.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    }
    partes["StaticResources/RegisteredResources/TechCoreTema.json"] = json.dumps(g.TEMA, ensure_ascii=False, indent=2)
    partes["definition/version.json"] = json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    partes["definition/report.json"] = json.dumps(report, ensure_ascii=False, indent=2)
    partes["definition/pages/pages.json"] = json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.nombre for p in paginas], "activePageName": paginas[0].nombre})
    for p in paginas:
        page = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.2.0/schema.json",
                "name": p.nombre, "displayName": p.titulo, "displayOption": "FitToPage", "height": ALTO, "width": ANCHO,
                "objects": {"background": [{"properties": {"color": g.color(g.FONDO), "transparency": g.lit(0)}}]}}
        partes[f"definition/pages/{p.nombre}/page.json"] = json.dumps(page, ensure_ascii=False, indent=2)
        for v in p.visuales:
            partes[f"definition/pages/{p.nombre}/visuals/{v['name']}/visual.json"] = json.dumps(v, ensure_ascii=False, indent=2)
    (AQUI / "partes_informe_avance1.json").write_text(json.dumps(partes, ensure_ascii=False), encoding="utf-8")
    return partes


if __name__ == "__main__":
    partes = escribir([pagina_calidad()])
    print(f"{len(partes)} partes")
