"""Genera los scripts TMDL del Avance 3 a partir del modelo que Power BI armó al importar modeloVentas.xlsx.

Entrada: 00_modelo_original.tmdl (script de tablas copiado desde la Vista TMDL del servicio).
Salida:
  01_modelo_tablas_relaciones_roles.tmdl  -> propiedades de columnas, jerarquías, tabla de medidas,
                                             relaciones y roles RLS
  02_parametros.tmdl                       -> parámetro de costo estimado (margen simulado)
Cada script se pega en la Vista TMDL y se aplica con "Aplicar".
"""
import re
from pathlib import Path

AQUI = Path(__file__).parent
original = (AQUI / "00_modelo_original.tmdl").read_text(encoding="utf-8")

MONEDA = r"\$ #,0"
PCT = "0.0%"
ENTERO = "#,0"

# ---------------------------------------------------------------------------
# 1. Propiedades por columna: (tabla, columna) -> cambios
# ---------------------------------------------------------------------------
OCULTA = {"isHidden": True}
SIN_SUMA = {"summarizeBy": "none"}
cambios = {
    ("Calendario", "Fecha"): {"isKey": True, "formatString": "dd/mm/yyyy"},
    ("Calendario", "Anio"): {**SIN_SUMA, "formatString": "0"},
    ("Calendario", "MesNumero"): {**SIN_SUMA, "isHidden": True},
    ("Calendario", "Mes"): {"sortByColumn": "MesNumero"},
    ("Calendario", "Dia"): SIN_SUMA,
    ("Calendario", "DiaSemanaNumero"): {**SIN_SUMA, "isHidden": True},
    ("Calendario", "DiaSemana"): {"sortByColumn": "DiaSemanaNumero"},
    ("Ciudades", "CiudadID"): OCULTA,
    ("Ciudades", "NombreCiudad"): {"dataCategory": "City"},
    ("Ciudades", "Departamento"): {"dataCategory": "StateOrProvince"},
    ("Ciudades", "Pais"): {"dataCategory": "Country"},
    ("Ciudades", "Latitud"): {**SIN_SUMA, "dataCategory": "Latitude"},
    ("Ciudades", "Longitud"): {**SIN_SUMA, "dataCategory": "Longitude"},
    ("Clientes", "ClienteID"): OCULTA,
    ("Clientes", "Edad"): SIN_SUMA,
    ("DetalleFacturas", "DetalleID"): OCULTA,
    ("DetalleFacturas", "FacturaID"): {**OCULTA, **SIN_SUMA},
    ("DetalleFacturas", "ProductoID"): {**OCULTA, **SIN_SUMA},
    ("DetalleFacturas", "Linea"): {**OCULTA, **SIN_SUMA},
    ("DetalleFacturas", "Cantidad"): OCULTA,
    ("DetalleFacturas", "PrecioUnitario"): {**OCULTA, **SIN_SUMA},
    ("DetalleFacturas", "Subtotal"): OCULTA,
    ("DetalleFacturas", "DescuentoPct"): {**OCULTA, **SIN_SUMA},
    ("DetalleFacturas", "MontoDescuento"): OCULTA,
    ("DetalleFacturas", "TotalLinea"): OCULTA,
    ("Facturas", "FacturaID"): SIN_SUMA,
    ("Facturas", "Fecha"): {"isHidden": True, "formatString": "dd/mm/yyyy"},
    ("Facturas", "SucursalID"): {**OCULTA, **SIN_SUMA},
    ("Facturas", "ClienteID"): {**OCULTA, **SIN_SUMA},
    ("Facturas", "VendedorID"): {**OCULTA, **SIN_SUMA},
    ("Facturas", "DescuentoPct"): SIN_SUMA,
    ("Facturas", "VentaBruta"): OCULTA,
    ("Facturas", "MontoDescuento"): OCULTA,
    ("Facturas", "TotalVenta"): OCULTA,
    ("Productos", "ProductoID"): OCULTA,
    ("Productos", "Precio"): SIN_SUMA,
    ("Sucursales", "SucursalID"): OCULTA,
    ("Sucursales", "CiudadID"): {**OCULTA, **SIN_SUMA},
    ("Vendedores", "VendedorID"): OCULTA,
    ("Vendedores", "SucursalID"): {**OCULTA, **SIN_SUMA},
    ("Usuarios", "UsuarioID"): SIN_SUMA,
    ("Usuarios", "CiudadID"): SIN_SUMA,
    ("Usuarios", "SucursalID"): SIN_SUMA,
}

# Propiedades a nivel de tabla, columnas calculadas y jerarquías
TABLA_PROPS = {
    "Calendario": ["dataCategory: Time"],
    "Usuarios": ["isHidden"],
}
COLUMNAS_CALCULADAS = {
    "Clientes": ["""		column 'Género' = IF(Clientes[Genero] = "F", "Femenino", "Masculino")
			dataType: string
			summarizeBy: none
"""],
    "Facturas": ["""		column HoraDia = HOUR(Facturas[Hora])
			dataType: int64
			formatString: 0
			summarizeBy: none
"""],
    "Sucursales": ["""		column Ciudad = RELATED(Ciudades[NombreCiudad])
			dataType: string
			summarizeBy: none
			dataCategory: City
"""],
}
JERARQUIAS = {
    "Calendario": [("Jerarquía Fecha", ["Anio:Año", "Trimestre", "Mes", "Dia:Día"])],
    "Sucursales": [("Jerarquía Geográfica", ["Ciudad", "NombreSucursal:Sucursal"])],
    "Productos": [("Jerarquía Producto", ["Categoria:Categoría", "Marca", "Nombre:Producto"])],
}


def bloque_jerarquia(nombre, niveles):
    lineas = [f"\t\thierarchy '{nombre}'"]
    for n in niveles:
        col, _, etiqueta = n.partition(":")
        lineas += [f"\t\t\tlevel '{etiqueta or col}'", f"\t\t\t\tcolumn: {col}", ""]
    return "\n".join(lineas) + "\n"


def aplicar_cambios_columna(tabla, bloque):
    """Recibe el texto de una columna (empieza con '\t\tcolumn X') y lo devuelve modificado."""
    nombre = re.match(r"\t\tcolumn (.+)", bloque).group(1).strip().strip("'")
    lineas = bloque.split("\n")
    # las variaciones de fecha automática (LocalDateTable) se dejan: el servicio no permite
    # quitarlas desde TMDL mientras exista la tabla oculta; se apaga desde las opciones del modelo
    salida, saltar = [], False
    QUITAR_VARIACIONES = False
    for ln in lineas:
        if QUITAR_VARIACIONES and ln.startswith("\t\t\tvariation"):
            saltar = True
            continue
        if saltar:
            if ln.startswith("\t\t\t\t") or ln.strip() == "":
                if ln.strip() == "":
                    saltar = False
                continue
            saltar = False
        salida.append(ln)
    lineas = salida
    props = cambios.get((tabla, nombre), {})
    for clave, valor in props.items():
        if valor is True:
            nueva = f"\t\t\t{clave}"
            patron = re.compile(rf"^\t\t\t{clave}$")
        else:
            nueva = f"\t\t\t{clave}: {valor}"
            patron = re.compile(rf"^\t\t\t{clave}:")
        idx = next((i for i, l in enumerate(lineas) if patron.match(l)), None)
        if idx is not None:
            lineas[idx] = nueva
        else:
            lineas.insert(1, nueva)
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# 2. Recorrer el script original tabla por tabla
# ---------------------------------------------------------------------------
cuerpo = original.split("createOrReplace", 1)[1]
tablas = re.split(r"(?m)^(?=\ttable )", cuerpo)
resultado = ["createOrReplace", ""]
for t in tablas:
    if not t.strip().startswith("table"):
        continue
    nombre_tabla = re.match(r"\ttable (\S+)", t).group(1)
    # separar encabezado, columnas y el resto (partición y anotaciones)
    partes = re.split(r"(?m)^(?=\t\t(?:column|partition|annotation) )", t)
    encabezado, columnas, resto = partes[0], [], []
    for p in partes[1:]:
        (columnas if p.startswith("\t\tcolumn") else resto).append(p)
    enc = encabezado.rstrip("\n").split("\n")
    for prop in TABLA_PROPS.get(nombre_tabla, []):
        enc.insert(2, f"\t\t{prop}")
    bloque = "\n".join(enc) + "\n\n"
    bloque += "".join(aplicar_cambios_columna(nombre_tabla, c) for c in columnas)
    for cc in COLUMNAS_CALCULADAS.get(nombre_tabla, []):
        bloque += cc + "\n"
    for nombre, niveles in JERARQUIAS.get(nombre_tabla, []):
        bloque += bloque_jerarquia(nombre, niveles) + "\n"
    bloque += "".join(resto)
    resultado.append(bloque.rstrip("\n") + "\n")

# ---------------------------------------------------------------------------
# 3. Tabla de medidas
# ---------------------------------------------------------------------------
MEDIDAS = [
    # carpeta, nombre, DAX, formato, descripción
    # Las tres medidas con el nombre exacto que pide la consigna. Apuntan a las medidas base
    # para no duplicar lógica.
    ("0. Medidas de la consigna", "VentasTotales", "[Ventas Netas]", MONEDA,
     "Nombre pedido en la consigna. Igual a Ventas Netas: venta total después de descuentos."),
    ("0. Medidas de la consigna", "TicketPromedio", "[Ticket Promedio]", MONEDA,
     "Nombre pedido en la consigna. Venta neta promedio por factura."),
    ("0. Medidas de la consigna", "%ParticipacionCiudad", "[% Participación Ciudad]", PCT,
     "Nombre pedido en la consigna. Peso de la ciudad sobre la venta total de la compañía."),
    ("1. Ventas", "Ventas Netas", "SUM(DetalleFacturas[TotalLinea])", MONEDA,
     "Venta neta en pesos colombianos (después de descuentos). Se calcula sobre el detalle para que responda a filtros de producto."),
    ("1. Ventas", "Ventas Brutas", "SUM(DetalleFacturas[Subtotal])", MONEDA,
     "Venta a precio de lista, antes de descuentos."),
    ("1. Ventas", "Descuentos Otorgados", "SUM(DetalleFacturas[MontoDescuento])", MONEDA,
     "Pesos que se dejaron de cobrar por descuentos."),
    ("1. Ventas", "Cantidad Facturas", "DISTINCTCOUNT(DetalleFacturas[FacturaID])", ENTERO,
     "Número de ventas (facturas) distintas."),
    ("1. Ventas", "Ticket Promedio", "DIVIDE([Ventas Netas], [Cantidad Facturas])", MONEDA,
     "Venta neta promedio por factura."),
    ("1. Ventas", "Unidades Vendidas", "SUM(DetalleFacturas[Cantidad])", ENTERO,
     "Cantidad de computadores vendidos."),
    ("1. Ventas", "Unidades por Factura", "DIVIDE([Unidades Vendidas], [Cantidad Facturas])", "0.00",
     "Unidades promedio por venta."),
    ("1. Ventas", "Precio Promedio por Unidad", "DIVIDE([Ventas Netas], [Unidades Vendidas])", MONEDA,
     "Venta neta dividida por unidades: precio efectivo promedio."),

    ("2. Margen y descuentos", "% Descuento", "DIVIDE([Descuentos Otorgados], [Ventas Brutas])", "0.00%",
     "Peso de los descuentos sobre la venta bruta."),
    ("2. Margen y descuentos", "Margen por Descuento %", "DIVIDE([Ventas Netas], [Ventas Brutas])", "0.00%",
     "Porcentaje del precio de lista que efectivamente se cobra (1 - % descuento). El dataset no trae costos, por eso el margen se mide contra el precio de lista."),
    ("2. Margen y descuentos", "Facturas con Descuento",
     "CALCULATE(DISTINCTCOUNT(Facturas[FacturaID]), DetalleFacturas, Facturas[DescuentoPct] > 0)", ENTERO,
     "Ventas que tuvieron algún descuento."),
    ("2. Margen y descuentos", "% Facturas con Descuento", "DIVIDE([Facturas con Descuento], [Cantidad Facturas])", PCT,
     "Proporción de ventas con descuento."),

    ("3. Participación y ranking", "% Participación",
     "DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], ALLSELECTED()))", PCT,
     "Peso del elemento sobre el total visible con los filtros actuales."),
    ("3. Participación y ranking", "% Participación Ciudad",
     "DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], REMOVEFILTERS(Ciudades), REMOVEFILTERS(Sucursales)))", PCT,
     "Peso de la ciudad o sucursal sobre la venta total de la compañía (respeta el resto de los filtros)."),
    ("3. Participación y ranking", "% Participación Categoría",
     "DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], REMOVEFILTERS(Productos)))", PCT,
     "Peso de la categoría, marca o producto sobre la venta de todos los productos."),
    ("3. Participación y ranking", "Ranking Marca",
     "IF(ISINSCOPE(Productos[Marca]) && NOT ISBLANK([Ventas Netas]), RANKX(ALLSELECTED(Productos[Marca]), [Ventas Netas], , DESC, Dense))", "0",
     "Posición de la marca por venta neta."),
    ("3. Participación y ranking", "Ranking Producto",
     """
SWITCH(
    TRUE(),
    ISBLANK([Ventas Netas]), BLANK(),
    ISINSCOPE(Productos[Nombre]), RANKX(ALLSELECTED(Productos[Nombre]), [Ventas Netas], , DESC, Dense),
    ISINSCOPE(Productos[Marca]), RANKX(ALLSELECTED(Productos[Marca]), [Ventas Netas], , DESC, Dense),
    ISINSCOPE(Productos[Categoria]), RANKX(ALLSELECTED(Productos[Categoria]), [Ventas Netas], , DESC, Dense)
)""", "0",
     "Posición por venta neta en el nivel que se esté viendo: categoría, marca dentro de su categoría o producto dentro de su marca."),
    ("3. Participación y ranking", "Ranking Sucursal",
     """
SWITCH(
    TRUE(),
    ISBLANK([Ventas Netas]), BLANK(),
    ISINSCOPE(Sucursales[NombreSucursal]), RANKX(ALLSELECTED(Sucursales), [Ventas Netas], , DESC, Dense),
    ISINSCOPE(Sucursales[Ciudad]), RANKX(ALLSELECTED(Sucursales[Ciudad]), [Ventas Netas], , DESC, Dense)
)""", "0",
     "Posición por venta neta: la ciudad entre las ciudades y la sucursal a nivel nacional (no dentro de su ciudad)."),
    ("3. Participación y ranking", "% Acumulado Pareto",
     """
			VAR VentaProducto = [Ventas Netas]
			VAR Total = CALCULATE([Ventas Netas], ALLSELECTED(Productos[Nombre]))
			VAR Acumulado =
			    SUMX(
			        FILTER(ALLSELECTED(Productos[Nombre]), [Ventas Netas] >= VentaProducto),
			        [Ventas Netas]
			    )
			RETURN IF(ISINSCOPE(Productos[Nombre]), DIVIDE(Acumulado, Total))""", PCT,
     "Venta acumulada de los productos ordenados de mayor a menor (análisis 80/20)."),

    ("4. Tiempo", "Ventas Año Anterior",
     "CALCULATE([Ventas Netas], SAMEPERIODLASTYEAR(Calendario[Fecha]))", MONEDA,
     "Venta neta del mismo período del año anterior."),
    ("4. Tiempo", "Variación Interanual %",
     """
			VAR PrimerDiaConDatos = CALCULATE(MIN(Calendario[Fecha]), ALL(Calendario))
			VAR InicioPeriodoAnterior = EDATE(MIN(Calendario[Fecha]), -12)
			RETURN
			    IF(
			        InicioPeriodoAnterior >= PrimerDiaConDatos && NOT ISBLANK([Ventas Año Anterior]),
			        DIVIDE([Ventas Netas] - [Ventas Año Anterior], [Ventas Año Anterior])
			    )""", "+0.0%;-0.0%;0.0%",
     "Crecimiento contra el mismo período del año anterior. Solo se calcula si el período anterior está completo dentro de los datos (evita comparar 2015 contra 2014, que arranca en septiembre). 2025 llega hasta el 3 de septiembre y se compara contra el mismo tramo de 2024."),
    ("4. Tiempo", "Color Variación",
     'IF([Variación Interanual %] < 0, "#D64550", "#1A7F5A")', None,
     "Color para formato condicional: rojo si cae, verde si crece."),
    ("4. Tiempo", "Variación Último Año %",
     """
			VAR PrimerDia = CALCULATE(MIN(Calendario[Fecha]), ALL(Calendario))
			VAR PrimerAnioCompleto = IF(MONTH(PrimerDia) = 1 && DAY(PrimerDia) = 1, YEAR(PrimerDia), YEAR(PrimerDia) + 1)
			VAR FechaMax = MAX(Calendario[Fecha])
			VAR Anio = IF(FechaMax = DATE(YEAR(FechaMax), 12, 31), YEAR(FechaMax), YEAR(FechaMax) - 1)
			VAR Actual = CALCULATE([Ventas Netas], REMOVEFILTERS(Calendario), Calendario[Anio] = Anio)
			VAR Anterior = CALCULATE([Ventas Netas], REMOVEFILTERS(Calendario), Calendario[Anio] = Anio - 1)
			RETURN
			    IF(Anio - 1 >= PrimerAnioCompleto, DIVIDE(Actual - Anterior, Anterior))""", "+0.0%;-0.0%;0.0%",
     "Crecimiento del último año completo dentro del período elegido contra el año anterior (con todos los datos: 2024 vs. 2023). Sirve para las tarjetas y tablas que no tienen un año en contexto."),
    ("4. Tiempo", "Color Variación Último Año",
     'IF([Variación Último Año %] < 0, "#D64550", "#1A7F5A")', None,
     "Color para formato condicional de la variación del último año completo."),
    ("4. Tiempo", "Etiqueta Último Año",
     """
			VAR FechaMax = MAX(Calendario[Fecha])
			VAR Anio = IF(FechaMax = DATE(YEAR(FechaMax), 12, 31), YEAR(FechaMax), YEAR(FechaMax) - 1)
			RETURN "Variación " & Anio & " vs. " & (Anio - 1)""", None,
     "Texto que acompaña a la variación del último año completo."),
    ("4. Tiempo", "Ventas Acumuladas Año", "TOTALYTD([Ventas Netas], Calendario[Fecha])", MONEDA,
     "Venta neta acumulada desde el 1 de enero (YTD)."),
    ("4. Tiempo", "Ventas Mes Anterior",
     "CALCULATE([Ventas Netas], DATEADD(Calendario[Fecha], -1, MONTH))", MONEDA,
     "Venta neta del mes anterior."),
    ("4. Tiempo", "Variación Mensual %",
     "DIVIDE([Ventas Netas] - [Ventas Mes Anterior], [Ventas Mes Anterior])", "+0.0%;-0.0%;0.0%",
     "Crecimiento contra el mes anterior."),
    ("4. Tiempo", "Venta Promedio Mensual",
     "AVERAGEX(VALUES(Calendario[AnioMes]), [Ventas Netas])", MONEDA,
     "Promedio de venta neta por mes en el período filtrado."),

    ("5. Clientes", "Clientes Únicos",
     "CALCULATE(DISTINCTCOUNT(Facturas[ClienteID]), DetalleFacturas)", ENTERO,
     "Clientes distintos que compraron en el período."),
    ("5. Clientes", "Ventas por Cliente", "DIVIDE([Ventas Netas], [Clientes Únicos])", MONEDA,
     "Venta neta promedio por cliente."),
    ("5. Clientes", "Clientes Recurrentes",
     """
			COUNTROWS(
			    FILTER(
			        CALCULATETABLE(VALUES(Facturas[ClienteID]), DetalleFacturas),
			        CALCULATE(DISTINCTCOUNT(DetalleFacturas[FacturaID])) > 1
			    )
			)""", ENTERO,
     "Clientes con más de una compra en el período."),
    ("5. Clientes", "% Clientes Recurrentes", "DIVIDE([Clientes Recurrentes], [Clientes Únicos])", PCT,
     "Proporción de clientes que repiten compra."),
    ("5. Clientes", "Edad Promedio Cliente",
     "CALCULATE(AVERAGE(Clientes[Edad]), DetalleFacturas)", "0.0",
     "Edad promedio de los clientes que compraron."),

    ("6. Vendedores", "Vendedores Activos",
     "CALCULATE(DISTINCTCOUNT(Facturas[VendedorID]), DetalleFacturas)", ENTERO,
     "Vendedores con al menos una venta."),
    ("6. Vendedores", "Ventas por Vendedor", "DIVIDE([Ventas Netas], [Vendedores Activos])", MONEDA,
     "Venta neta promedio por vendedor."),

    ("7. Textos", "Título Dashboard",
     """
			VAR Lugar =
			    IF(
			        ISFILTERED(Ciudades[NombreCiudad]) || ISFILTERED(Sucursales[NombreSucursal]),
			        CONCATENATEX(VALUES(Sucursales[Ciudad]), Sucursales[Ciudad], ", "),
			        "Todas las ciudades"
			    )
			VAR Desde = YEAR(MIN(Calendario[Fecha]))
			VAR Hasta = YEAR(MAX(Calendario[Fecha]))
			RETURN "Ventas TechCore · " & Lugar & " · " & Desde & IF(Desde <> Hasta, " a " & Hasta)""", None,
     "Título que cambia según la ciudad y el período filtrados."),
    ("7. Textos", "Usuario Actual", "USERPRINCIPALNAME()", None,
     "Correo de quien está viendo el informe (sirve para validar RLS)."),
    ("7. Textos", "Rol Usuario Actual",
     """
			VAR R = MAXX(FILTER(ALL(Usuarios), Usuarios[Email] = USERPRINCIPALNAME()), Usuarios[Rol])
			RETURN COALESCE(R, "Sin rol en la tabla Usuarios")""", None,
     "Rol de la tabla Usuarios que corresponde al usuario actual."),
]


def bloque_medida(carpeta, nombre, dax, fmt, desc):
    lineas = [f"\t\t/// {desc}"]
    if dax.startswith("\n"):
        lineas.append(f"\t\tmeasure '{nombre}' = ```{dax}\n\t\t\t\t```")
    else:
        lineas.append(f"\t\tmeasure '{nombre}' = {dax}")
    if fmt:
        lineas.append(f"\t\t\tformatString: {fmt}")
    lineas.append(f"\t\t\tdisplayFolder: {carpeta}")
    return "\n".join(lineas) + "\n"


medidas_txt = "\t/// Tabla vacía que solo agrupa las medidas DAX del informe\n\ttable Medidas\n\n"
medidas_txt += "\n".join(bloque_medida(*m) for m in MEDIDAS)
medidas_txt += """
		column Value
			isHidden
			summarizeBy: none
			isNameInferred
			sourceColumn: [Value]

		partition Medidas = calculated
			mode: import
			source = {BLANK()}
"""
resultado.append(medidas_txt)

# ---------------------------------------------------------------------------
# 4. Relaciones: se mantienen las autodetectadas (mismo nombre) y se ajusta cuál queda activa
# ---------------------------------------------------------------------------
RELACIONES = [
    ("AutoDetected_5d4e0806-d3f4-4083-b55c-a799cf4a8dd3", "Sucursales.CiudadID", "Ciudades.CiudadID", True),
    ("AutoDetected_f92c9b8c-ac58-4736-970f-1df575459d0f", "Usuarios.CiudadID", "Ciudades.CiudadID", True),
    # Vendedores -> Sucursales queda inactiva: el camino activo es Facturas -> Vendedores (esquema estrella)
    ("AutoDetected_2dd1aae4-cc61-4ce1-9d35-eac27bc144fe", "Vendedores.SucursalID", "Sucursales.SucursalID", False),
    ("AutoDetected_59673947-c2f7-4354-b261-b6d693a61b7b", "Facturas.SucursalID", "Sucursales.SucursalID", True),
    ("AutoDetected_d15cdf7f-1bd9-4b55-b39e-9494b2063683", "Usuarios.SucursalID", "Sucursales.SucursalID", False),
    ("AutoDetected_82183650-81bd-435b-8bd0-eb404f690820", "Facturas.VendedorID", "Vendedores.VendedorID", True),
    ("AutoDetected_0243efa4-7bab-4df8-af9a-1cbbcb2a4456", "Facturas.ClienteID", "Clientes.ClienteID", True),
    ("AutoDetected_54ec66ba-a4ee-45bc-8c30-cbca3d00dc9a", "DetalleFacturas.ProductoID", "Productos.ProductoID", True),
    ("AutoDetected_429f4868-2427-4916-9e32-d8aba5761cd2", "DetalleFacturas.FacturaID", "Facturas.FacturaID", True),
    ("Facturas_Fecha_Calendario", "Facturas.Fecha", "Calendario.Fecha", True),
]
rel_txt = ""
for nombre, desde, hacia, activa in RELACIONES:
    rel_txt += f"\trelationship {nombre}\n"
    if not activa:
        rel_txt += "\t\tisActive: false\n"
    rel_txt += f"\t\tfromColumn: {desde}\n\t\ttoColumn: {hacia}\n\n"
resultado.append(rel_txt)

# ---------------------------------------------------------------------------
# 5. Roles RLS (extra credit): filtros dinámicos con USERPRINCIPALNAME() sobre la tabla Usuarios
# ---------------------------------------------------------------------------
REGLA_CIUDAD = ('CALCULATETABLE(VALUES(Usuarios[CiudadID]), Usuarios[Email] = USERPRINCIPALNAME(), '
                'Usuarios[Rol] = "Gerente Regional")')
REGLA_SUCURSAL = ('CALCULATETABLE(VALUES(Usuarios[SucursalID]), Usuarios[Email] = USERPRINCIPALNAME(), '
                  'Usuarios[Rol] = "Gerente Sucursal")')
roles_txt = f"""\t/// Ve toda la compañía
\trole 'Gerente Nacional'
\t\tmodelPermission: read

\t/// Ve solo la ciudad que tiene asignada en la tabla Usuarios
\trole 'Gerente Regional'
\t\tmodelPermission: read

\t\ttablePermission Ciudades = [CiudadID] IN {REGLA_CIUDAD}

\t\ttablePermission Vendedores = [SucursalID] IN CALCULATETABLE(VALUES(Sucursales[SucursalID]), Sucursales[CiudadID] IN {REGLA_CIUDAD})

\t\ttablePermission Usuarios = [Email] = USERPRINCIPALNAME()

\t/// Ve solo la sucursal que tiene asignada en la tabla Usuarios
\trole 'Gerente Sucursal'
\t\tmodelPermission: read

\t\ttablePermission Ciudades = [CiudadID] IN CALCULATETABLE(VALUES(Usuarios[CiudadID]), Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = "Gerente Sucursal")

\t\ttablePermission Sucursales = [SucursalID] IN {REGLA_SUCURSAL}

\t\ttablePermission Vendedores = [SucursalID] IN {REGLA_SUCURSAL}

\t\ttablePermission Usuarios = [Email] = USERPRINCIPALNAME()
"""
resultado.append(roles_txt)

(AQUI / "01_modelo_tablas_relaciones_roles.tmdl").write_text("\n".join(resultado), encoding="utf-8")

# ---------------------------------------------------------------------------
# 6. Parámetro de costo estimado (para un margen simulado, ya que no hay costos en los datos)
# ---------------------------------------------------------------------------
parametros = f"""createOrReplace

\t/// Parámetro de hipótesis: costo del producto como % del precio de lista (dato no disponible en las ventas)
\ttable 'Costo Estimado'

\t\tcolumn 'Costo Estimado'
\t\t\tformatString: 0%
\t\t\tsummarizeBy: none
\t\t\tsourceColumn: [Value]

\t\t\textendedProperty ParameterMetadata =
\t\t\t\t\t{{
\t\t\t\t\t  "version": 0
\t\t\t\t\t}}

\t\t/// Costo elegido en el segmentador (75 % si no se elige ninguno)
\t\tmeasure 'Valor Costo Estimado' = SELECTEDVALUE('Costo Estimado'[Costo Estimado], 0.75)
\t\t\tformatString: 0%
\t\t\tdisplayFolder: 2. Margen y descuentos

\t\t/// Margen simulado: venta neta menos el costo supuesto sobre el precio de lista
\t\tmeasure 'Margen Bruto Simulado' = [Ventas Netas] - [Ventas Brutas] * [Valor Costo Estimado]
\t\t\tformatString: {MONEDA}
\t\t\tdisplayFolder: 2. Margen y descuentos

\t\t/// Margen simulado sobre la venta neta
\t\tmeasure 'Margen Bruto Simulado %' = DIVIDE([Margen Bruto Simulado], [Ventas Netas])
\t\t\tformatString: {PCT}
\t\t\tdisplayFolder: 2. Margen y descuentos

\t\tpartition 'Costo Estimado' = calculated
\t\t\tmode: import
\t\t\tsource = GENERATESERIES(0.50, 0.90, 0.05)
"""
(AQUI / "02_parametros.tmdl").write_text(parametros, encoding="utf-8")
print("ok")
