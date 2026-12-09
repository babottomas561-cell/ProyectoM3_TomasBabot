"""Genera README.pdf y Conclusiones_Recomendaciones.pdf a partir de este script.

Uso: python generar_documentacion.py   (necesita reportlab)
Los números salen del modelo publicado (consultas DAX guardadas en Avances/Avance_3/tmdl/*.dax).
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

AQUI = Path(__file__).parent
IMG = AQUI / "img"
RAIZ = AQUI.parent

FUENTES = Path("/System/Library/Fonts/Supplemental")
pdfmetrics.registerFont(TTFont("Arial", str(FUENTES / "Arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FUENTES / "Arial Bold.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FUENTES / "Arial Italic.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-Bold")

NAVY = colors.HexColor("#0F172A")
AZUL = colors.HexColor("#2563EB")
GRIS = colors.HexColor("#475569")
LINEA = colors.HexColor("#CBD5E1")
FONDO = colors.HexColor("#F1F5F9")

E = {
    "titulo": ParagraphStyle("titulo", fontName="Arial-Bold", fontSize=20, leading=24, textColor=NAVY, spaceAfter=4),
    "sub": ParagraphStyle("sub", fontName="Arial", fontSize=10.5, leading=14, textColor=GRIS, spaceAfter=14),
    "h1": ParagraphStyle("h1", fontName="Arial-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=12,
                         spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11.5, leading=15, textColor=AZUL, spaceBefore=8,
                         spaceAfter=4),
    "p": ParagraphStyle("p", fontName="Arial", fontSize=9.8, leading=13.6, textColor=colors.black, spaceAfter=6,
                        alignment=TA_LEFT),
    "li": ParagraphStyle("li", fontName="Arial", fontSize=9.8, leading=13.4, leftIndent=12, bulletIndent=2,
                         spaceAfter=3),
    "celda": ParagraphStyle("celda", fontName="Arial", fontSize=8.4, leading=10.8),
    "celda_b": ParagraphStyle("celda_b", fontName="Arial-Bold", fontSize=8.4, leading=10.8, textColor=colors.white),
    "pie": ParagraphStyle("pie", fontName="Arial-Italic", fontSize=8.2, leading=10.5, textColor=GRIS, spaceAfter=10),
    "base": ParagraphStyle("base", fontName="Arial", fontSize=8.4, leading=11, textColor=GRIS, leftIndent=12,
                           spaceBefore=-3, spaceAfter=8),
    "ref": ParagraphStyle("ref", fontName="Arial", fontSize=8.6, leading=11.6, leftIndent=12, bulletIndent=2,
                          spaceAfter=3),
    "codigo": ParagraphStyle("codigo", fontName="Courier", fontSize=7.9, leading=10, textColor=NAVY,
                             backColor=FONDO, borderPadding=5, spaceBefore=2, spaceAfter=8),
}

ANCHO_UTIL = A4[0] - 4 * cm


def p(texto, estilo="p"):
    return Paragraph(texto, E[estilo])


def lista(items):
    return [Paragraph(t, E["li"], bulletText="•") for t in items]


def tabla(filas, anchos, cabecera=True):
    datos = [[Paragraph(str(c), E["celda_b"] if (cabecera and i == 0) else E["celda"]) for c in fila]
             for i, fila in enumerate(filas)]
    t = Table(datos, colWidths=[a * ANCHO_UTIL for a in anchos], repeatRows=1 if cabecera else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
              ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO])]
    if cabecera:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    t.setStyle(TableStyle(estilo))
    return t


def imagen(nombre, pie, ancho=1.0):
    ruta = IMG / nombre
    if not ruta.exists():
        ruta = RAIZ / nombre
    from PIL import Image as PILImage
    w, h = PILImage.open(ruta).size
    ancho_pt = ANCHO_UTIL * ancho
    return KeepTogether([Image(str(ruta), width=ancho_pt, height=ancho_pt * h / w), Spacer(1, 3), p(pie, "pie")])


MS = "https://learn.microsoft.com/es-es/"
REFERENCIAS = [
    ("Henry. <i>Proyecto Integrador M3: Análisis y visualización de datos de ventas del sector retail</i> "
     "(consigna, rúbrica y ventas.csv)."),
    ("Henry. Lectures del Módulo 3: M3L1 Data Storytelling, visualizaciones y dashboards; M3L2 Power Query; "
     "M3L3 Modelo relacional en Power BI; M3L4 DAX y creación de KPIs; M3L5 Parámetros y seguridad por fila."),
    f"Microsoft Learn. Uso de las herramientas de generación de perfiles de datos. {MS}power-query/data-profiling-tools",
    f"Microsoft Learn. Trabajar con valores duplicados. {MS}power-query/working-with-duplicates",
    f"Microsoft Learn. Comprender el esquema de estrella y su importancia para Power BI. {MS}power-bi/guidance/star-schema",
    f"Microsoft Learn. Guía sobre relaciones activas e inactivas. {MS}power-bi/guidance/relationships-active-inactive",
    f"Microsoft Learn. Guía de diseño para tablas de fechas. {MS}power-bi/guidance/model-date-tables",
    (f"Microsoft Learn. Referencia DAX: DIVIDE, RANKX, ISINSCOPE, SAMEPERIODLASTYEAR y USERPRINCIPALNAME. "
     f"{MS}dax/rankx-function-dax"),
    f"Microsoft Learn. Usar parámetros para visualizar variables (parámetro de hipótesis). {MS}power-bi/transform-model/desktop-what-if",
    f"Microsoft Learn. Obtención de detalles en informes. {MS}power-bi/create-reports/desktop-drillthrough",
    f"Microsoft Learn. Información sobre herramientas de informe (tooltips). {MS}power-bi/create-reports/desktop-tooltips",
    f"Microsoft Learn. Seguridad de nivel de fila (RLS) con Power BI. {MS}fabric/security/service-admin-row-level-security",
    f"Microsoft Learn. Instrucciones de seguridad de nivel de fila en Power BI Desktop. {MS}power-bi/guidance/rls-guidance",
    f"Microsoft Learn. Lenguaje de definición de modelos tabulares (TMDL). {MS}analysis-services/tmdl/tmdl-overview",
    f"Microsoft Learn. Carpeta de informes de proyectos de Power BI (PBIR). {MS}power-bi/developer/projects/projects-report",
]


def referencias():
    return [Paragraph(f"[{i}] {t}", E["ref"]) for i, t in enumerate(REFERENCIAS, 1)]


def codigo(texto):
    return Paragraph(texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
                     .replace("  ", "&nbsp;&nbsp;"), E["codigo"])


def pie_pagina(titulo):
    def dibujar(canvas, doc):
        canvas.saveState()
        canvas.setFont("Arial", 7.5)
        canvas.setFillColor(GRIS)
        canvas.drawString(2 * cm, 1.2 * cm, f"Proyecto Integrador M3 · TechCore · Tomás Babot · {titulo}")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
        canvas.restoreState()
    return dibujar


def construir(nombre, titulo, historia):
    doc = SimpleDocTemplate(str(AQUI / nombre), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm, title=titulo, author="Tomás Babot")
    doc.build(historia, onFirstPage=pie_pagina(titulo), onLaterPages=pie_pagina(titulo))
    print("ok", nombre)


# ---------------------------------------------------------------------------
# README
# ---------------------------------------------------------------------------
def readme():
    h = []
    h += [p("TechCore · Análisis de ventas en Power BI", "titulo"),
          p("Proyecto Integrador Módulo 3 · Data Science Henry · Tomás Babot · diciembre 2026<br/>"
            "Repositorio: github.com/babottomas561-cell/ProyectoM3_TomasBabot", "sub")]

    h += [p("1. Objetivo y contexto", "h1"),
          p("TechCore es una cadena de tiendas de computadores con seis sucursales en Bogotá, Medellín, Cali y Pereira. "
            "Como analista de DataVision Analytics recibí la base de facturación (ventas.csv, 30.307 filas de 2014 a "
            "2025) con errores de carga, y el pedido de convertirla en un tablero que ayude a decidir dónde crecer, "
            "qué productos empujar y cómo se comportan los clientes."),
          p("Trabajé en tres avances: limpieza en Power Query, modelo relacional en Python y dashboard en Power BI, "
            "más el crédito extra de seguridad por filas (RLS). Este documento cuenta qué hice en cada paso, por qué "
            "tomé cada decisión y dónde está la evidencia.")]

    h += [p("2. Dónde está cada criterio de la rúbrica", "h2"),
          p("Para que la corrección sea directa, ubiqué cada requerimiento de la rúbrica con la evidencia concreta:"),
          tabla([
              ["Criterio", "Evidencia", "Dónde"],
              ["Elimina duplicados, trata nulos y normaliza valores",
               "307 duplicados exactos eliminados; 6.014 descuentos vacíos a 0; 1.447 métodos de pago vacíos a "
               "\"No especificado\"; 20 variantes de sucursal a 6, 13 de ciudad a 4, 20 de marca a 10",
               "Sección 3 · limpieza_ventas.pq · página \"Control de calidad\" del .pbix del Avance 1"],
              ["Exporta .pbix y .csv para las etapas siguientes",
               "Avance_1_Limpieza_Transformacion.pbix y ventasTransformed.csv (30.000 filas, 39 columnas)",
               "Avances/Avance_1"],
              ["Crea tablas base y relaciones con claves",
               "9 tablas con PK y FK, 9 relaciones uno a varios; diagrama ER",
               "Sección 4 · Avance_2_Modelo_Relacional.ipynb · diagrama_ER_modeloVentas.png"],
              ["Valida integridad referencial y carga el modelo en Power BI",
               "0 claves huérfanas en pandas, en SQLite (con FOREIGN KEY activas) y otra vez dentro de Power BI "
               "con DAX; mismas filas que modeloVentas.xlsx y mismo total que el CSV",
               "Sección 4.3 · validacion_modelo.dax"],
              ["Calcula al menos 3 KPIs con DAX",
               "45 medidas en 8 carpetas, incluidas VentasTotales, TicketPromedio y %ParticipacionCiudad con el "
               "nombre exacto de la consigna", "Sección 5.2 · generar_tmdl.py"],
              ["Presenta KPIs en tarjetas bien diseñadas",
               "Fila de 5 tarjetas por página con acento de color, formato COP y variación con color condicional",
               "Capturas de la sección 6"],
              ["Visualización e interactividad",
               "7 páginas con navegador, 5 segmentadores sincronizados (fechas, ciudad, marca, método de pago, "
               "rango de edad), mapa, jerarquías, obtener detalles, tooltip personalizado y parámetro de costo",
               "Sección 6"],
              ["README con pasos y decisiones", "Este documento", "Documentacion/README.pdf"],
              ["Recomendaciones e insights", "6 hallazgos con números, cada uno con la página y la medida DAX que lo respalda, y 6 recomendaciones con su KPI de seguimiento",
               "Conclusiones_Recomendaciones.pdf · página \"Conclusiones y KPIs\""],
              ["Extra credit: RLS", "Tabla Usuarios (11 personas), 3 roles con reglas DAX dinámicas, prueba de los 11 "
               "usuarios", "Sección 7 · validacion_rls.dax · página \"Seguridad (RLS)\""],
          ], [0.27, 0.46, 0.27])]

    # 3. Avance 1
    h += [PageBreak(), p("3. Avance 1: limpieza y transformación en Power Query", "h1"),
          p("Cargué ventas.csv en Power Query y armé una sola consulta con pasos nombrados en español "
            "(el código M completo está en Avances/Avance_1/limpieza_ventas.pq). Antes de tocar nada perfilé cada "
            "columna con la vista de calidad y distribución de columnas. Estos son los problemas que encontré y cómo "
            "los resolví:"),
          tabla([
              ["Problema", "Qué hice", "Por qué"],
              ["Nombres de columna mezclados (VentaID, Cliente_Nombre, edadcliente)",
               "Renombré las 30 columnas a un estándar en español sin guiones bajos",
               "Un estándar evita errores al escribir DAX y hace legible el modelo"],
              ["30.307 filas, 307 facturas repetidas exactas", "Quité duplicados sobre todas las columnas: quedan 30.000",
               "Eran la misma venta cargada dos veces; contarlas inflaba la venta"],
              ["Sucursal escrita de 20 formas (\"techcore bogota #1\", \"TechCore Bogota#1\")",
               "Clave sin espacios, tildes ni mayúsculas y tabla de equivalencias: 6 sucursales",
               "Sin esto el tablero mostraba 20 sucursales"],
              ["Ciudad con 13 variantes y 435 vacías", "La deduje de la sucursal: 4 ciudades, 0 vacías",
               "Cada sucursal pertenece a una sola ciudad, así que no hace falta imputar"],
              ["Marcas con errores (Lenvo, HPP, Del, Aple, Azus, Acr, Samsng, Microsofft, MSY, Razor)",
               "Tabla de reemplazos en los tres bloques de producto: 10 marcas", "Corregir, no descartar: son ventas reales"],
              ["Descuento vacío en 6.014 facturas", "Lo reemplacé por 0",
               "Verifiqué que en esas facturas el total ya era igual a la suma de subtotales: no hubo descuento"],
              ["Método de pago vacío en 1.447 facturas", "\"No especificado\"",
               "No se puede deducir; dejarlo visible permite medir el problema (4,9 % de la venta)"],
              ["Tipos de dato como texto", "Fecha como date, hora como time, cantidades enteras, precios decimales",
               "Necesario para la jerarquía de fechas y para sumar"],
          ], [0.33, 0.35, 0.32]),
          Spacer(1, 6),
          p("Además agregué columnas derivadas para el análisis: Anio, Mes, AnioMes, Hora, RangoEdad, "
            "CantidadProductos, UnidadesTotales, VentaBruta y MontoDescuento. Como control final comprobé que "
            "cantidad por precio sea igual al subtotal y que VentaBruta menos MontoDescuento sea igual a TotalVenta "
            "en las 30.000 facturas. Repliqué toda la limpieza en pandas (validar_limpieza.py) y los dos resultados "
            "coinciden en cantidad de filas, totales y en cada columna normalizada."),
          p("El resultado se exportó como ventasTransformed.csv y el informe del Avance 1 tiene una página de control "
            "de calidad que muestra los valores normalizados:"),
          imagen("00_avance1_calidad.png", "Página \"Control de calidad\" del Avance 1: conteos finales, pasos y "
                 "valores únicos de cada campo normalizado.", ancho=0.72)]

    # 4. Avance 2
    h += [PageBreak(), p("4. Avance 2: modelo relacional", "h1"),
          p("El CSV limpio tiene una fila por factura con hasta tres productos en columnas. Ese formato ancho repite "
            "datos y no escala, así que en el notebook Avance_2_Modelo_Relacional.ipynb lo normalicé en un modelo "
            "estrella (copo de nieve en la geografía) con DetalleFacturas como tabla de hechos."),
          p("4.1 Tablas", "h2"),
          tabla([
              ["Tabla", "Filas", "Clave primaria", "Claves foráneas", "Contenido"],
              ["Ciudades", "4", "CiudadID", "", "Ciudad, departamento, latitud y longitud para el mapa"],
              ["Sucursales", "6", "SucursalID", "CiudadID", "Las seis tiendas"],
              ["Vendedores", "30", "VendedorID", "SucursalID", "Cada vendedor trabaja en una sola sucursal"],
              ["Clientes", "17.453", "ClienteID", "", "Nombre, género, edad, rango de edad y contacto"],
              ["Productos", "40", "ProductoID", "", "Modelo, marca, precio de lista, categoría y gama"],
              ["Facturas", "30.000", "FacturaID", "SucursalID, ClienteID, VendedorID, Fecha", "Encabezado de la venta"],
              ["DetalleFacturas", "60.059", "DetalleID", "FacturaID, ProductoID", "Una fila por producto vendido"],
              ["Calendario", "4.018", "Fecha", "", "Un día por fila del 4/9/2014 al 3/9/2025"],
              ["Usuarios", "11", "UsuarioID", "CiudadID, SucursalID", "Tabla simulada para RLS: rol, nombre y correo"],
          ], [0.16, 0.09, 0.15, 0.25, 0.35]),
          Spacer(1, 6),
          p("4.2 Decisiones de modelado", "h2")]
    h += lista([
        "<b>Cliente:</b> el archivo no trae un ID de cliente. Encontré nombres repetidos con edad y dirección "
        "distintas (homónimos), así que definí al cliente como nombre más dirección y le asigné un ClienteID.",
        "<b>Detalle en formato largo:</b> pasé los tres bloques de producto a filas y descarté los bloques vacíos. "
        "El descuento es de la factura entera, por eso lo guardo en Facturas y lo reparto en cada línea; así la suma "
        "del detalle da exactamente el total de la factura.",
        "<b>Categoría y gama:</b> ventas.csv no tiene categoría de producto. La creé en el Avance 2 según el uso del "
        "equipo (Gaming, Premium ultraliviana, 2 en 1, Empresarial, Uso general, Escritorio) y agregué la gama por "
        "precio de lista (entrada hasta 3,5 M, media hasta 6 M, alta más de 6 M).",
        "<b>Calendario:</b> una tabla de fechas continua es necesaria para las funciones de inteligencia de tiempo "
        "(SAMEPERIODLASTYEAR, TOTALYTD) y para la jerarquía Año, Trimestre, Mes y Día.",
    ])
    h += [p("4.3 Validación de integridad", "h2"),
          p("Validé en tres lugares. En pandas: claves primarias únicas y sin nulos, y cero claves foráneas huérfanas. "
            "En SQLite: creé las tablas con PRIMARY KEY, FOREIGN KEY y PRAGMA foreign_keys = ON, cargué todo y probé a "
            "propósito insertar una línea con una factura inexistente (la base la rechaza). En Power BI, después de "
            "cargar el modelo, corrí las consultas de validacion_modelo.dax:"),
          tabla([
              ["Control dentro de Power BI", "Resultado"],
              ["Filas por tabla contra modeloVentas.xlsx", "Las 9 tablas coinciden"],
              ["Líneas de detalle sin factura, sin producto; facturas sin cliente, vendedor, sucursal o fecha", "0 en todos los casos"],
              ["Venta neta sumada desde el detalle y desde las facturas", "456.491.670.000 COP en ambos (igual al CSV)"],
              ["Usuarios sin ciudad", "Solo el Gerente Nacional, que por diseño ve todo"],
          ], [0.62, 0.38]),
          Spacer(1, 6),
          p("Además el notebook arma los dos reportes de control que pide la consigna (ventas por marca y top 10 de "
            "productos) y exporta modeloVentas.xlsx con una hoja por tabla."),
          imagen("Avances/Avance_2/diagrama_ER_modeloVentas.png", "Diagrama entidad relación: todas las relaciones son "
                 "uno a varios y filtran desde la dimensión hacia los hechos.", ancho=0.95)]

    # 5. Avance 3
    h += [PageBreak(), p("5. Avance 3: modelo y medidas en Power BI", "h1"),
          p("5.1 Carga y relaciones", "h2"),
          p("Cargué las nueve hojas de modeloVentas.xlsx con Power Query, declarando el tipo de cada columna a mano "
            "(las consultas están en Avances/Avance_3/consultas_m). El archivo se lee desde mi repositorio público, "
            "así el modelo se puede actualizar en el servicio de Power BI sin depender de una ruta de mi computadora. "
            "Marqué Calendario como tabla de fechas y todas las medidas de tiempo trabajan sobre ella."),
          p("Las relaciones son todas uno a varios con filtro simple: Ciudades a Sucursales, Sucursales a Facturas, "
            "Vendedores a Facturas, Clientes a Facturas, Calendario a Facturas, Facturas a DetalleFacturas y "
            "Productos a DetalleFacturas. Vendedores a Sucursales queda inactiva para no crear dos caminos entre "
            "Sucursales y Facturas. Creé tres jerarquías: Fecha (Año, Trimestre, Mes, Día), Geográfica (Ciudad, "
            "Sucursal) y Producto (Categoría, Marca, Producto)."),
          p("5.2 Medidas DAX", "h2"),
          p("Escribí 45 medidas organizadas en carpetas. Todas las medidas base suman el detalle y las demás se "
            "construyen sobre ellas, así una corrección se propaga sola. Las principales:"),
          tabla([
              ["Medida", "DAX", "Para qué"],
              ["VentasTotales (consigna)", "[Ventas Netas]", "Nombre exacto pedido; apunta a la medida base"],
              ["Ventas Netas", "SUM(DetalleFacturas[TotalLinea])", "Venta después de descuentos"],
              ["TicketPromedio (consigna)", "DIVIDE([Ventas Netas], [Cantidad Facturas])", "Venta media por factura"],
              ["%ParticipacionCiudad (consigna)", "DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], "
               "REMOVEFILTERS(Ciudades), REMOVEFILTERS(Sucursales)))", "Peso de cada ciudad en el total"],
              ["% Participación Categoría", "DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], REMOVEFILTERS(Productos)))",
               "Peso de cada categoría"],
              ["% Descuento", "DIVIDE([Descuentos Otorgados], [Ventas Brutas])", "Cuánto se resigna del precio de lista"],
              ["Margen Bruto Simulado", "[Ventas Netas] - [Ventas Brutas] * [Valor Costo Estimado]",
               "Margen con un costo supuesto elegido por el usuario"],
              ["Variación Último Año %", "Compara el último año completo contra el anterior",
               "Evita comparar 2025 (parcial) contra 2024"],
              ["Venta Promedio Mensual", "AVERAGEX(VALUES(Calendario[AnioMes]), [Ventas Netas])",
               "Compara años con distinta cantidad de meses"],
              ["% Clientes Recurrentes", "Clientes con más de una factura / clientes únicos", "Fidelización"],
              ["Ranking Producto", "SWITCH con ISINSCOPE y RANKX por nivel", "Ranking correcto en cada nivel de la matriz"],
              ["Título Dashboard", "Texto que cambia con los filtros de ciudad y fecha", "Títulos dinámicos"],
          ], [0.24, 0.46, 0.30]),
          Spacer(1, 6),
          p("Tres decisiones importantes sobre los KPIs:"),
          ]
    h += lista([
        "<b>El dataset no trae costos.</b> No inventé un margen real: medí el margen contra el precio de lista "
        "(97,5 % de la venta bruta queda después de descuentos) y agregué un parámetro \"Costo supuesto\" de 50 % a 90 % "
        "para simular el margen bruto como escenario, aclarado en la página.",
        "<b>2014 y 2025 son años parciales</b> (septiembre a septiembre). Por eso la tendencia usa venta promedio mensual "
        "y la variación anual compara el último año completo (2024 contra 2023).",
        "<b>Rankings por nivel.</b> Con SWITCH(TRUE(), ISINSCOPE(...)) el ranking funciona tanto en el nivel de "
        "categoría como en marca y producto de la matriz jerárquica.",
    ])

    # 6. Dashboard
    h += [PageBreak(), p("6. Dashboard", "h1"),
          p("El informe tiene siete páginas visibles con el mismo diseño: panel lateral oscuro con navegación, "
            "botón para limpiar filtros y cinco segmentadores sincronizados en todas las páginas (rango de fechas, "
            "ciudad, marca, método de pago y rango de edad). El título de cada página cambia según los filtros. "
            "Usé una paleta corta con un color por tema y formato de moneda colombiana en miles de millones."),
          imagen("01_resumen.png", "Resumen ejecutivo: KPIs, línea de tiempo (abre por año y con drill down baja a "
                 "trimestre y mes), mapa por ciudad, sucursales, marcas, métodos de pago y categorías."),
          imagen("02_productos.png", "Productos y marcas: matriz jerárquica categoría, marca y producto con ranking, "
                 "Pareto de productos, treemap de categorías y dispersión precio contra unidades."),
          imagen("03_clientes.png", "Clientes y canales: recurrencia, edad, mezcla por género y rango, método de pago "
                 "y mapa de calor de facturas por hora y día de la semana."),
          imagen("04_sucursales.png", "Sucursales y vendedores: matriz geográfica Ciudad y Sucursal con ranking, "
                 "participación y variación, evolución por ciudad y ranking de vendedores."),
          imagen("05_margen.png", "Margen y escenarios: descuentos por año (eje del porcentaje desde 0) y margen "
                 "simulado por categoría según el costo supuesto elegido."),
          imagen("06_conclusiones.png", "Conclusiones y KPIs: tarjetas destacadas, hallazgos y recomendaciones dentro "
                 "del propio tablero."),
          p("Interactividad adicional", "h2")]
    h += lista([
        "<b>Obtener detalles:</b> clic derecho en una sucursal abre su ficha con KPIs, evolución, vendedores y mezcla.",
        "<b>Tooltip personalizado:</b> al pasar el mouse por una marca, categoría, sucursal o ciudad aparece una mini "
        "página con venta, facturas, ticket y unidades.",
        "<b>Jerarquías con drill down</b> en las matrices de productos y sucursales.",
    ])
    h += [imagen("08_ficha_sucursal.png", "Página de obtención de detalles para TechCore Medellín #1."),
          imagen("09_tooltip.png", "Tooltip personalizado sobre la marca Lenovo.", ancho=0.7)]

    # 7. RLS
    h += [PageBreak(), p("7. Extra credit: seguridad por filas (RLS)", "h1"),
          p("Creé la tabla Usuarios con 11 personas simuladas (correos ficticios @techcore.com.co): un Gerente "
            "Nacional, cuatro Gerentes Regionales (uno por ciudad) y seis Gerentes de Sucursal. La tabla se relaciona "
            "con Ciudades (activa) y con Sucursales (inactiva) y está oculta en el informe. Definí tres roles con "
            "reglas dinámicas basadas en USERPRINCIPALNAME(), así no hace falta un rol por persona:"),
          tabla([
              ["Rol", "Regla DAX", "Qué ve"],
              ["Gerente Nacional", "Sin filtro", "Toda la compañía"],
              ["Gerente Regional", "Ciudades: [CiudadID] IN CALCULATETABLE(VALUES(Usuarios[CiudadID]), "
               "Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = \"Gerente Regional\")", "Solo su ciudad"],
              ["Gerente Sucursal", "Sucursales: [SucursalID] IN CALCULATETABLE(VALUES(Usuarios[SucursalID]), "
               "Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = \"Gerente Sucursal\")", "Solo su sucursal"],
          ], [0.2, 0.6, 0.2]),
          Spacer(1, 6),
          p("En los roles restringidos también filtro Usuarios ([Email] = USERPRINCIPALNAME()) y Vendedores, para que "
            "nadie vea datos de otras personas. Para probarlo simulé con DAX lo que ve cada uno de los 11 usuarios "
            "(validacion_rls.dax). Las seis sucursales suman exactamente el total nacional, así que ninguna venta "
            "queda sin gerente ni se ve dos veces:"),
          tabla([
              ["Usuario", "Rol", "Ve", "Venta visible (COP)"],
              ["valentina.rios", "Nacional", "Las 6 sucursales", "456.491.670.000"],
              ["andres.gomez", "Regional", "Bogotá #1 y #2", "139.607.510.000"],
              ["camila.torres", "Regional", "Cali", "56.403.415.000"],
              ["santiago.restrepo", "Regional", "Medellín #1 y #2", "203.861.345.000"],
              ["laura.ospina", "Regional", "Pereira", "56.619.400.000"],
              ["juliana.mejia", "Sucursal", "Bogotá #1", "69.506.580.000"],
              ["felipe.rojas", "Sucursal", "Bogotá #2", "70.100.930.000"],
              ["daniela.castro", "Sucursal", "Cali", "56.403.415.000"],
              ["mateo.vargas", "Sucursal", "Medellín #1", "112.840.990.000"],
              ["sara.londono", "Sucursal", "Medellín #2", "91.020.355.000"],
              ["tomas.herrera", "Sucursal", "Pereira", "56.619.400.000"],
          ], [0.28, 0.17, 0.27, 0.28]),
          Spacer(1, 6),
          p("Se puede comprobar en el modelo semántico con Seguridad, Probar como rol, eligiendo el rol y escribiendo "
            "uno de estos correos. La página \"Seguridad (RLS)\" del informe muestra el usuario conectado, su rol y "
            "los datos que puede ver."),
          imagen("07_seguridad.png", "Página Seguridad (RLS). Oculté el correo de la cuenta con la que tomé la captura.", ancho=0.72)]

    # 8. Archivos y cómo trabajé
    h += [PageBreak(), p("8. Archivos entregados", "h1"),
          tabla([
              ["Carpeta", "Archivo", "Contenido"],
              ["Avances/Avance_1", "ventas.csv", "Base original (30.307 filas)"],
              ["", "ventasTransformed.csv", "Base limpia (30.000 filas)"],
              ["", "Avance_1_Limpieza_Transformacion.pbix", "Consulta de limpieza y página de control de calidad"],
              ["", "limpieza_ventas.pq · validar_limpieza.py", "Código M de la limpieza y su réplica en pandas"],
              ["Avances/Avance_2", "Avance_2_Modelo_Relacional.ipynb", "Normalización, validación, SQLite y reportes"],
              ["", "modeloVentas.xlsx", "Una hoja por tabla, fuente del Avance 3"],
              ["", "diagrama_ER_modeloVentas.png · techcore.db", "Diagrama ER y base SQLite con claves"],
              ["Avances/Avance_3", "Avance_3_Dashboard_PowerBI.pbix", "Modelo, medidas, roles y dashboard"],
              ["", "tmdl/ · consultas_m/ · pbir/", "Modelo en TMDL, consultas M, informe en PBIR y validaciones DAX"],
              ["Documentacion", "README.pdf · Conclusiones_Recomendaciones.pdf · img/", "Documentación y capturas"],
          ], [0.2, 0.4, 0.4]),
          p("9. Cómo trabajé", "h1"),
          p("Trabajo en una Mac, donde Power BI Desktop no corre, así que hice todo en Power BI Service desde el "
            "navegador. Para tener control de versiones definí el modelo en TMDL (tablas, relaciones, medidas y roles) "
            "y el informe en formato PBIR, ambos generados con scripts de Python que están en el repositorio, y los "
            "publiqué en el área de trabajo. Al final exporté los dos informes como .pbix. Cada cambio quedó "
            "registrado en el historial de GitHub."),
          p("Una nota sobre el mapa: usé las coordenadas de la tabla Ciudades. Las burbujas muestran la venta neta de "
            "cada ciudad y el subtítulo indica qué burbuja es cada una (norte Medellín, este Bogotá, centro Pereira, "
            "sur Cali), porque las etiquetas automáticas del mapa se superponían."),
          PageBreak(), p("10. Referencias", "h1"),
          p("Material del curso y documentación oficial que usé como base para las decisiones técnicas:")]
    h += referencias()
    construir("README.pdf", "README", h)


# ---------------------------------------------------------------------------
# Conclusiones y recomendaciones
# ---------------------------------------------------------------------------
def conclusiones():
    h = [p("Conclusiones y recomendaciones", "titulo"),
         p("TechCore · ventas 2014 a 2025 · Proyecto Integrador M3 · Tomás Babot", "sub"),
         p("Resumen", "h1"),
         p("TechCore vendió 456,5 mil millones de pesos en 30.000 facturas entre septiembre de 2014 y septiembre de "
           "2025. La venta es estable pero no crece: el promedio mensual se movió entre 3,3 y 3,6 mil millones durante "
           "diez años y el último año completo (2024) cayó 2,6 % contra 2023. La compañía depende de Medellín, de "
           "cuatro marcas y de clientes que compran una sola vez. Las oportunidades más claras están en recuperar "
           "Bogotá, fidelizar y aumentar la cantidad de productos por factura."),
         tabla([
             ["KPI", "Valor", "KPI", "Valor"],
             ["Ventas totales", "$ 456,5 mil M", "Ticket promedio", "$ 15,2 M"],
             ["Facturas", "30.000", "Unidades por factura", "3,0"],
             ["Clientes únicos", "17.453", "Clientes recurrentes", "48,5 %"],
             ["Descuento sobre precio de lista", "2,47 %", "Facturas con descuento", "29,9 %"],
             ["Variación 2024 contra 2023", "-2,6 %", "Venta sin método de pago registrado", "4,9 %"],
         ], [0.3, 0.2, 0.3, 0.2]),
         p("Hallazgos", "h1")]

    hallazgos = [
        ("1. Medellín es el motor de la compañía.",
         "Concentra el 44,7 % de la venta y solo TechCore Medellín #1 aporta el 24,7 %, casi lo mismo que Cali y "
         "Pereira juntas. Bogotá suma 30,6 % y Cali y Pereira rondan el 12,4 % cada una. Esto es una fortaleza y un "
         "riesgo: un problema en una sola tienda mueve el resultado de toda la empresa."),
        ("2. Las ventas están estancadas y Bogotá es la que más cae.",
         "En 2024 la compañía bajó 2,6 %. Por ciudad: Bogotá -6,7 % (de 13,4 a 12,5 mil millones), Medellín -2,4 %, "
         "Cali -1,1 % y Pereira, la única que crece, +6,2 %. En lo que va de 2025 el promedio mensual es 3,1 mil "
         "millones, el más bajo de la serie."),
        ("3. Pocas marcas y pocos modelos explican casi toda la venta.",
         "Lenovo tiene el 25,2 % y las cuatro primeras marcas (Lenovo, HP, Dell y Apple) el 77 %. Los tres modelos más "
         "vendidos son Lenovo Legion 5 Pro (41,2 mil M), HP Spectre x360 (39,2 mil M) y Lenovo ThinkPad X1 Carbon "
         "(38,5 mil M). Por categoría lidera Gaming con 30,8 %, seguida de Premium ultraliviana."),
        ("4. Ticket alto, canasta chica y gama media.",
         "El ticket promedio es de 15,2 millones con 3,0 unidades por factura, y un tercio de las facturas (9.988) "
         "lleva un solo modelo. La gama media explica el 45 % de la venta y la alta el 42 %. La tarjeta de crédito "
         "paga el 40 % de la venta, el doble que la tarjeta débito."),
        ("5. La mitad de los clientes no vuelve.",
         "De 17.453 clientes, el 48,5 % compró más de una vez. La edad promedio es 34,5 años; los rangos 26 a 35 y "
         "36 a 45 suman el 58 % de la venta y el ticket es casi igual en todas las edades (15,2 M). El 65 % de la "
         "venta corresponde a clientes hombres."),
        ("6. El descuento no es el problema del margen.",
         "El descuento promedio es 2,47 % del precio de lista y aparece en el 29,9 % de las facturas; se mantuvo "
         "estable todos los años. La demanda también es pareja por hora del día y día de la semana, sin picos que "
         "justifiquen cambiar horarios."),
    ]
    bases_h = [
        "Base: página Sucursales y vendedores, matriz Ciudad y sucursal (medida %ParticipacionCiudad) y barras de "
        "venta por sucursal del Resumen ejecutivo. Figuras 1 y 2.",
        "Base: columna Var. último año de la matriz de sucursales (medida Variación Último Año %, compara 2024 contra "
        "2023 porque 2014 y 2025 son parciales) y líneas de Venta Promedio Mensual por año y por ciudad. Figuras 1 y 2.",
        "Base: barras por marca y por categoría del Resumen ejecutivo; Pareto y matriz Categoría, Marca y Producto "
        "(medidas % Participación Categoría y Ranking Producto) en Productos y marcas. Figuras 1 y 3.",
        "Base: tarjetas TicketPromedio y Unidades por Factura; barras de método de pago (Figura 1). Las facturas de un "
        "solo modelo y la venta por gama salen de DetalleFacturas y Productos; las recalculé en SQL sobre techcore.db "
        "del Avance 2 y coinciden con el modelo. Figuras 1 y 3.",
        "Base: tarjetas Clientes Únicos, % Clientes Recurrentes y Edad Promedio Cliente; barras de venta por rango de "
        "edad y género en Clientes y canales. Figura 4.",
        "Base: tarjetas % Descuento y % Facturas con Descuento y gráfico Descuentos por año en Margen y escenarios; "
        "mapa de calor de facturas por hora y día en Clientes y canales. Figuras 4 y 5.",
    ]
    for (titulo, texto), base in zip(hallazgos, bases_h):
        h.append(p(f"<b>{titulo}</b> {texto}"))
        h.append(p(base, "base"))

    h += [p("Recomendaciones", "h1")]
    recomendaciones = [
        ("1. Plan de recuperación para Bogotá.",
         "Es la segunda plaza y la que más cayó. Propongo comparar surtido, desempeño de vendedores y precios de las "
         "dos tiendas de Bogotá contra Medellín #1, que es la referencia interna, y fijar una meta de volver al nivel "
         "de 2023 (13,4 mil millones anuales). La ficha de sucursal del tablero sirve para ese seguimiento."),
        ("2. Fidelizar al cliente de una sola compra.",
         "Un programa de puntos o un beneficio en la segunda compra apunta al 51,5 % que no volvió. Como el ticket es "
         "alto, aunque una fracción menor vuelva el impacto es grande. Lo mediría con el KPI de clientes recurrentes."),
        ("3. Negociar con las marcas líderes y empujar Gaming.",
         "Con el 77 % de la venta en cuatro marcas conviene asegurar condiciones comerciales (precio, stock y "
         "garantías) con Lenovo, HP, Dell y Apple, y revisar la rotación de las marcas con menos peso (MSI, Microsoft, "
         "Razer) antes de ampliar su surtido."),
        ("4. Subir unidades por factura.",
         "Un tercio de las facturas lleva un solo modelo. Combos con accesorios y cuotas sin interés con tarjeta de "
         "crédito, el medio dominante, pueden aumentar la canasta sin tocar el precio."),
        ("5. Medir el margen real.",
         "Hoy el margen es un escenario porque la base no trae costos. Cargar el costo por producto en el sistema y "
         "registrar siempre el método de pago (4,9 % de la venta sin dato) permitiría decidir descuentos y surtido con "
         "rentabilidad real y no solo con ventas."),
        ("6. Seguimiento mensual con este tablero.",
         "Cada gerente entra con su rol de seguridad y ve solo su ciudad o sucursal, con la variación contra el año "
         "anterior. Propongo revisar cada mes la variación por sucursal, la recurrencia y las unidades por factura."),
    ]
    bases_r = [
        "Se apoya en los hallazgos 1 y 2. Seguimiento: Variación Último Año % de Bogotá #1 y #2 en la ficha de "
        "sucursal (obtener detalles).",
        "Se apoya en el hallazgo 5. Seguimiento: % Clientes Recurrentes, hoy 48,5 %.",
        "Se apoya en el hallazgo 3. Seguimiento: % Participación Categoría y Ranking Marca en Productos y marcas.",
        "Se apoya en el hallazgo 4. Seguimiento: Unidades por Factura (hoy 3,0) y TicketPromedio (hoy 15,2 M).",
        "Se apoya en el hallazgo 6 y en la limitación de costos. Seguimiento: Margen Bruto Simulado hasta tener el "
        "costo real; participación de \"No especificado\" en método de pago.",
        "Se apoya en todos los hallazgos y usa el crédito extra de RLS (roles Gerente Nacional, Regional y Sucursal).",
    ]
    for (titulo, texto), base in zip(recomendaciones, bases_r):
        h.append(p(f"<b>{titulo}</b> {texto}"))
        h.append(p(base, "base"))

    h += [p("Fuentes y método", "h1"),
          p("Todos los números salen del modelo publicado en Power BI: ventas.csv limpio en Power Query "
            "(ventasTransformed.csv, 30.000 facturas), normalizado en modeloVentas.xlsx y calculado con las medidas "
            "DAX de Avances/Avance_3/tmdl. Antes de escribir este documento validé el modelo con "
            "validacion_modelo.dax y validacion_medidas.dax (mismas filas que el Excel, cero claves huérfanas y "
            "venta neta de 456.491.670.000 COP igual al CSV) y repetí los cálculos que no están en una tarjeta con "
            "SQL sobre techcore.db. Las figuras del anexo son capturas del tablero sin filtros (2014 a 2025, todas "
            "las ciudades). Las referencias metodológicas están al final.")]
    h += [p("Limitaciones", "h1")]
    h += lista([
        "2014 y 2025 son años parciales; por eso comparé años completos y promedios mensuales.",
        "No hay costos: el margen bruto es una simulación con un costo supuesto, no un dato.",
        "Las categorías de producto las definí yo en el Avance 2 según el uso de cada modelo.",
        "Los usuarios de la tabla de seguridad son simulados.",
    ])
    h += [p("Referencias", "h1")]
    h += referencias()
    h += [PageBreak(), p("Anexo: evidencia en el tablero", "h1"),
          imagen("01_resumen.png", "Figura 1. Resumen ejecutivo: venta promedio mensual por año, venta por sucursal, "
                 "marca, método de pago y categoría (hallazgos 1 a 4)."),
          imagen("04_sucursales.png", "Figura 2. Sucursales y vendedores: participación por ciudad, variación del "
                 "último año completo y evolución por ciudad (hallazgos 1 y 2)."),
          imagen("02_productos.png", "Figura 3. Productos y marcas: Pareto, mapa de árbol, unidades por factura y "
                 "matriz con ranking (hallazgos 3 y 4)."),
          imagen("03_clientes.png", "Figura 4. Clientes y canales: clientes únicos, recurrencia, edad y género, "
                 "método de pago y mapa de calor por hora y día (hallazgos 5 y 6)."),
          imagen("05_margen.png", "Figura 5. Margen y escenarios: descuento sobre precio de lista estable en todos los "
                 "años y margen simulado con costo supuesto de 75 % (hallazgo 6 y recomendación 5)."),
          imagen("06_conclusiones.png", "Figura 6. Página Conclusiones y KPIs del tablero: los mismos hallazgos y "
                 "recomendaciones, con tarjetas que responden a los filtros.")]
    construir("Conclusiones_Recomendaciones.pdf", "Conclusiones y recomendaciones", h)


if __name__ == "__main__":
    readme()
    conclusiones()
