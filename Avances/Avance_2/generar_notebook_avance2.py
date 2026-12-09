"""Genera Avance_2_Modelo_Relacional.ipynb (después se ejecuta con nbconvert)."""
import nbformat as nbf
from pathlib import Path

AQUI = Path(__file__).parent
nb = nbf.v4.new_notebook()
celdas = []
md = lambda s: celdas.append(nbf.v4.new_markdown_cell(s.strip()))
py = lambda s: celdas.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Avance 2: Modelo relacional de ventas de TechCore

**Proyecto Integrador M3 · Tomás Babot**

En el Avance 1 limpié la base de facturación en Power Query y exporté el resultado como `ventasTransformed.csv`.
En este notebook tomo ese archivo plano y lo convierto en un modelo relacional:

1. Identifico las entidades del negocio y sus claves.
2. Construyo las tablas con pandas: **Facturas, DetalleFacturas, Productos, Clientes, Sucursales, Ciudades y Vendedores** (más un Calendario y una tabla de Usuarios para la seguridad por fila).
3. Valido la integridad referencial y que los montos concilien con el archivo original.
4. Persisto el modelo en SQLite con claves foráneas reales, para que la propia base rechace registros huérfanos.
5. Hago los reportes rápidos que pide la consigna (ventas por marca y top 10 de productos).
6. Exporto todo a `modeloVentas.xlsx`, que es la base del dashboard del Avance 3.
""")

py("""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Image, display

pd.set_option("display.max_columns", 50)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

RUTA_CSV = Path("../Avance_1/ventasTransformed.csv")
ventas = pd.read_csv(RUTA_CSV, parse_dates=["FechaVenta"])
print(f"Filas: {len(ventas):,} | Columnas: {ventas.shape[1]}")
ventas.head(3)
""")

md("""
## 1. Revisión rápida del archivo limpio

Antes de modelar confirmo lo que dejó el Avance 1: una fila por factura, sin duplicados, y categorías ya normalizadas.
""")

py("""
print("FacturaID único:", ventas["FacturaID"].is_unique)
print("Rango de fechas:", ventas["FechaVenta"].min().date(), "a", ventas["FechaVenta"].max().date())
for col in ["CiudadNombre", "SucursalNombre", "MetodoPago"]:
    print(f"\\n{col}:", ventas[col].value_counts().to_dict())
marcas = pd.unique(ventas[["ProductoMarca1", "ProductoMarca2", "ProductoMarca3"]].values.ravel())
print("\\nMarcas:", sorted(m for m in marcas if isinstance(m, str)))
""")

md("""
## 2. Entidades, claves y relaciones

El archivo tiene una fila por factura con hasta tres productos en columnas (`ProductoNombre1..3`). Ese formato ancho
repite datos y no escala: si mañana una venta tiene cuatro productos hay que agregar columnas. Por eso separo el
encabezado de la factura de sus líneas de detalle y saco a tablas propias todo lo que se repite.

| Tabla | Clave primaria | Claves foráneas | Qué guarda |
|---|---|---|---|
| Ciudades | CiudadID | | Ciudad, departamento y coordenadas (para el mapa) |
| Sucursales | SucursalID | CiudadID → Ciudades | Las 6 tiendas |
| Vendedores | VendedorID | SucursalID → Sucursales | 30 vendedores, cada uno en una sola sucursal |
| Clientes | ClienteID | | Datos del cliente: género, edad, contacto |
| Productos | ProductoID | | 40 modelos con marca, precio, categoría y gama |
| Facturas | FacturaID | SucursalID, ClienteID, VendedorID | Encabezado: fecha, hora, método de pago y descuento |
| DetalleFacturas | DetalleID | FacturaID → Facturas, ProductoID → Productos | Una fila por producto vendido |
| Calendario | Fecha | | Tabla de fechas para la jerarquía Año → Mes → Día |
| Usuarios | UsuarioID | CiudadID, SucursalID | Usuarios simulados para la seguridad por fila (RLS) |

Todas las relaciones son **uno a varios** y el modelo queda en **copo de nieve** (una estrella con la geografía
normalizada en Sucursales → Ciudades): DetalleFacturas es la tabla de hechos y el resto son dimensiones. Facturas
conserva VentaBruta, MontoDescuento y TotalVenta solo para validar contra el archivo original; las medidas DAX se
calculan siempre desde DetalleFacturas para no duplicar importes. Uso claves enteras (más livianas para Power BI que relacionar por texto).
""")

md("### 2.1 Ciudades")
py("""
datos_ciudades = {
    "Bogotá":   ("Bogotá D.C.", 4.7110, -74.0721),
    "Medellín": ("Antioquia", 6.2442, -75.5812),
    "Cali":     ("Valle del Cauca", 3.4516, -76.5320),
    "Pereira":  ("Risaralda", 4.8133, -75.6961),
}
ciudades = pd.DataFrame(
    [(i, c, *datos_ciudades[c]) for i, c in enumerate(sorted(ventas["CiudadNombre"].unique()), start=1)],
    columns=["CiudadID", "NombreCiudad", "Departamento", "Latitud", "Longitud"],
)
ciudades["Pais"] = "Colombia"
ciudades
""")

md("### 2.2 Sucursales")
py("""
sucursales = (ventas[["SucursalNombre", "CiudadNombre"]].drop_duplicates()
              .sort_values("SucursalNombre").reset_index(drop=True))
# Cada sucursal tiene que pertenecer a una sola ciudad
assert sucursales["SucursalNombre"].is_unique
sucursales.insert(0, "SucursalID", range(1, len(sucursales) + 1))
sucursales = (sucursales.merge(ciudades[["CiudadID", "NombreCiudad"]], left_on="CiudadNombre", right_on="NombreCiudad")
              .rename(columns={"SucursalNombre": "NombreSucursal"})[["SucursalID", "NombreSucursal", "CiudadID"]])
sucursales
""")

md("### 2.3 Vendedores")
py("""
vend_suc = ventas.groupby("VendedorNombre")["SucursalNombre"].nunique()
print("Vendedores en más de una sucursal:", (vend_suc > 1).sum())

vendedores = (ventas[["VendedorNombre", "SucursalNombre"]].drop_duplicates()
              .sort_values(["SucursalNombre", "VendedorNombre"]).reset_index(drop=True))
vendedores.insert(0, "VendedorID", range(1, len(vendedores) + 1))
vendedores = (vendedores.merge(sucursales, left_on="SucursalNombre", right_on="NombreSucursal")
              .rename(columns={"VendedorNombre": "NombreVendedor"})[["VendedorID", "NombreVendedor", "SucursalID"]])
print(vendedores.groupby("SucursalID").size().rename("vendedores").to_dict())
vendedores.head()
""")

md("""
### 2.4 Clientes

El archivo no trae un identificador de cliente, así que tengo que definir qué es "el mismo cliente". Revisé el nombre
solo y encontré 4 nombres repetidos con edad, teléfono y dirección distintos: son personas diferentes que se llaman
igual (homónimos). La combinación **nombre + dirección** sí identifica a una sola persona, así que uso esa clave natural
y le asigno un `ClienteID` entero.
""")
py("""
attrs = ["ClienteGenero", "ClienteEdad", "ClienteEmail", "ClienteTelefono"]
por_nombre = ventas.groupby("ClienteNombre")[attrs + ["ClienteDireccion"]].nunique()
print("Nombres con más de un valor en algún atributo:", (por_nombre > 1).any(axis=1).sum())

por_clave = ventas.groupby(["ClienteNombre", "ClienteDireccion"])[attrs].nunique()
print("Clientes (nombre + dirección) con atributos contradictorios:", (por_clave > 1).any(axis=1).sum())

clientes = (ventas[["ClienteNombre", "ClienteDireccion"] + attrs + ["RangoEdad"]]
            .drop_duplicates(["ClienteNombre", "ClienteDireccion"])
            .sort_values(["ClienteNombre", "ClienteDireccion"]).reset_index(drop=True))
clientes.insert(0, "ClienteID", range(1, len(clientes) + 1))
clientes = clientes.rename(columns={
    "ClienteNombre": "Nombre", "ClienteGenero": "Genero", "ClienteEdad": "Edad",
    "ClienteEmail": "Email", "ClienteTelefono": "Telefono", "ClienteDireccion": "Direccion"})
clientes = clientes[["ClienteID", "Nombre", "Genero", "Edad", "RangoEdad", "Telefono", "Email", "Direccion"]]
print(f"Clientes únicos: {len(clientes):,}")
clientes.head()
""")

md("""
### 2.5 Detalle en formato largo y Productos

Paso los tres bloques de producto a filas (una fila por producto vendido) y descarto los bloques vacíos: una factura con
un solo producto tenía los bloques 2 y 3 en blanco, y eso no es una venta.

Después armo el catálogo de productos y verifico que cada modelo tenga **una sola marca y un solo precio**. Agrego dos
atributos que no venían en el archivo y que sirven para el análisis:

- **Categoría**, según el uso del equipo (gaming, empresarial, premium, 2 en 1, uso general, escritorio).
- **Gama**, según el precio de lista: entrada (hasta 3,5 M COP), media (hasta 6 M) y alta (más de 6 M). TechCore vende "computadores de todas las gamas", así que vale la pena poder cortar por ahí.
""")
py("""
bloques = []
for i in (1, 2, 3):
    b = ventas[["FacturaID", f"ProductoNombre{i}", f"ProductoMarca{i}", f"Cantidad{i}",
                f"PrecioUnitario{i}", f"Subtotal{i}", "Descuento"]].copy()
    b.columns = ["FacturaID", "Producto", "Marca", "Cantidad", "PrecioUnitario", "Subtotal", "Descuento"]
    b["Linea"] = i
    bloques.append(b)
lineas = pd.concat(bloques).dropna(subset=["Producto"])
lineas = lineas[lineas["Cantidad"] > 0].sort_values(["FacturaID", "Linea"]).reset_index(drop=True)
print(f"Líneas de detalle: {len(lineas):,}")

chequeo = lineas.groupby("Producto").agg(marcas=("Marca", "nunique"), precios=("PrecioUnitario", "nunique"))
print("Productos con más de una marca o precio:", ((chequeo > 1).any(axis=1)).sum())
print("Subtotal = cantidad x precio en todas las líneas:", (lineas["Subtotal"] == lineas["Cantidad"] * lineas["PrecioUnitario"]).all())
""")
py("""
categorias = {
    "Gaming": ["Lenovo Legion 5 Pro", "HP Omen 16", "Dell Alienware m15", "Asus ROG Strix G15", "Asus TUF Gaming A15",
               "Acer Predator Helios 300", "Acer Nitro 5", "Samsung Galaxy Book Odyssey", "MSI GS66 Stealth",
               "MSI GF65 Thin", "MSI GE76 Raider", "Razer Blade 15", "Razer Blade 17"],
    "Empresarial": ["Lenovo ThinkPad X1 Carbon", "Dell Latitude 7420"],
    "Premium ultraliviana": ["Dell XPS 13", "Apple MacBook Air M1", "Apple MacBook Pro 14", "Apple MacBook Pro 16",
                             "HP Envy 13", "Asus ZenBook 14", "Acer Swift 3", "Samsung Galaxy Book Pro",
                             "Microsoft Surface Laptop 4", "Razer Blade Stealth 13", "Razer Book 13", "MSI Modern 14"],
    "2 en 1": ["HP Spectre x360", "Lenovo Yoga 7i", "Samsung Galaxy Book Flex", "Microsoft Surface Pro 9",
               "Microsoft Surface Book 3", "Microsoft Surface Go 3", "Samsung Galaxy Chromebook 2"],
    "Uso general": ["Lenovo IdeaPad 5", "HP Pavilion 15", "Dell Inspiron 15", "Acer Aspire 5", "Asus VivoBook 15"],
    "Escritorio": ["Apple iMac 24"],
}
categoria_de = {p: c for c, lista in categorias.items() for p in lista}

productos = (lineas.groupby("Producto").agg(Marca=("Marca", "first"), Precio=("PrecioUnitario", "first"))
             .reset_index().sort_values(["Marca", "Producto"]).reset_index(drop=True))
productos.insert(0, "ProductoID", range(1, len(productos) + 1))
productos = productos.rename(columns={"Producto": "Nombre"})
productos["Categoria"] = productos["Nombre"].map(categoria_de)
productos["Gama"] = pd.cut(productos["Precio"], [0, 3_500_000, 6_000_000, np.inf],
                           labels=["Entrada", "Media", "Alta"]).astype(str)
assert productos["Categoria"].notna().all(), "Hay productos sin categoría"
print(productos.groupby(["Categoria", "Gama"]).size().unstack(fill_value=0))
productos.head(10)
""")

md("""
### 2.6 Facturas y DetalleFacturas

**Facturas** guarda el encabezado. El descuento es de la factura entera (el mismo porcentaje para todos sus productos),
así que lo dejo ahí y también lo reparto en cada línea del detalle. De esa forma DetalleFacturas tiene el importe neto
de cada producto y la suma de las líneas da exactamente el `TotalVenta` original.
""")
py("""
facturas = (ventas.drop(columns=["Hora"])
    .merge(sucursales, left_on="SucursalNombre", right_on="NombreSucursal")
    .merge(vendedores[["VendedorID", "NombreVendedor"]], left_on="VendedorNombre", right_on="NombreVendedor")
    .merge(clientes[["ClienteID", "Nombre", "Direccion"]], left_on=["ClienteNombre", "ClienteDireccion"],
           right_on=["Nombre", "Direccion"]))
facturas = (facturas.rename(columns={"FechaVenta": "Fecha", "HoraVenta": "Hora", "Descuento": "DescuentoPct"})
            [["FacturaID", "Fecha", "Hora", "SucursalID", "ClienteID", "VendedorID", "MetodoPago",
              "DescuentoPct", "VentaBruta", "MontoDescuento", "TotalVenta"]]
            .sort_values("FacturaID").reset_index(drop=True))
print(f"Facturas: {len(facturas):,} (antes del merge: {len(ventas):,})")
facturas.head()
""")
py("""
detalle = lineas.merge(productos[["ProductoID", "Nombre"]], left_on="Producto", right_on="Nombre")
detalle = detalle.sort_values(["FacturaID", "Linea"]).reset_index(drop=True)
detalle.insert(0, "DetalleID", range(1, len(detalle) + 1))
detalle["MontoDescuento"] = (detalle["Subtotal"] * detalle["Descuento"]).round(2)
detalle["TotalLinea"] = detalle["Subtotal"] - detalle["MontoDescuento"]
detalle_facturas = detalle.rename(columns={"Descuento": "DescuentoPct"})[
    ["DetalleID", "FacturaID", "ProductoID", "Linea", "Cantidad", "PrecioUnitario", "Subtotal",
     "DescuentoPct", "MontoDescuento", "TotalLinea"]]
detalle_facturas.head()
""")

md("""
### 2.7 Calendario y Usuarios (para el Avance 3)

- **Calendario**: una fila por día entre la primera y la última venta. Power BI la usa para la jerarquía Año → Trimestre → Mes → Día.
- **Usuarios**: tabla simulada para el crédito extra de seguridad por fila. Hay un gerente nacional, un gerente regional
  por ciudad y un gerente por sucursal. Los correos son inventados (dominio `techcore.com.co`).
""")
py("""
fechas = pd.date_range(facturas["Fecha"].min(), facturas["Fecha"].max(), freq="D")
meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
         "Octubre", "Noviembre", "Diciembre"]
dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
calendario = pd.DataFrame({"Fecha": fechas})
calendario["Anio"] = calendario["Fecha"].dt.year
calendario["Trimestre"] = "T" + calendario["Fecha"].dt.quarter.astype(str)
calendario["MesNumero"] = calendario["Fecha"].dt.month
calendario["Mes"] = calendario["MesNumero"].map(lambda m: meses[m - 1])
calendario["Dia"] = calendario["Fecha"].dt.day
calendario["DiaSemanaNumero"] = calendario["Fecha"].dt.dayofweek + 1
calendario["DiaSemana"] = calendario["Fecha"].dt.dayofweek.map(lambda d: dias[d])
calendario["AnioMes"] = calendario["Fecha"].dt.strftime("%Y-%m")
print(f"Calendario: {len(calendario):,} días")

import unicodedata
def correo(nombre):
    base = unicodedata.normalize("NFD", nombre.lower()).encode("ascii", "ignore").decode()
    return base.replace(" ", ".") + "@techcore.com.co"

usuarios = [("Gerente Nacional", "Valentina Ríos", correo("Valentina Ríos"), None, None)]
nombres_reg = {"Bogotá": "Andrés Gómez", "Cali": "Camila Torres", "Medellín": "Santiago Restrepo", "Pereira": "Laura Ospina"}
for _, c in ciudades.iterrows():
    n = nombres_reg[c["NombreCiudad"]]
    usuarios.append(("Gerente Regional", n, correo(n), c["CiudadID"], None))
nombres_suc = ["Juliana Mejía", "Felipe Rojas", "Daniela Castro", "Mateo Vargas", "Sara Londoño", "Tomás Herrera"]
for (_, s), n in zip(sucursales.iterrows(), nombres_suc):
    usuarios.append(("Gerente Sucursal", n, correo(n),
                     s["CiudadID"], s["SucursalID"]))
usuarios = pd.DataFrame(usuarios, columns=["Rol", "NombreUsuario", "Email", "CiudadID", "SucursalID"])
usuarios.insert(0, "UsuarioID", range(1, len(usuarios) + 1))
usuarios[["CiudadID", "SucursalID"]] = usuarios[["CiudadID", "SucursalID"]].astype("Int64")
usuarios
""")

md("""
## 3. Validación de integridad

Primero valido con pandas: claves primarias únicas y sin nulos, y ninguna clave foránea huérfana (por ejemplo, un
`FacturaID` del detalle que no exista en Facturas). Después concilio los montos contra el archivo del Avance 1.
""")
py("""
tablas = {"Ciudades": (ciudades, "CiudadID"), "Sucursales": (sucursales, "SucursalID"),
          "Vendedores": (vendedores, "VendedorID"), "Clientes": (clientes, "ClienteID"),
          "Productos": (productos, "ProductoID"), "Facturas": (facturas, "FacturaID"),
          "DetalleFacturas": (detalle_facturas, "DetalleID"), "Calendario": (calendario, "Fecha"),
          "Usuarios": (usuarios, "UsuarioID")}

filas = []
for nombre, (df, pk) in tablas.items():
    filas.append({"Tabla": nombre, "Filas": len(df), "Clave primaria": pk,
                  "PK única": df[pk].is_unique, "PK sin nulos": df[pk].notna().all()})
resumen_pk = pd.DataFrame(filas)
assert resumen_pk[["PK única", "PK sin nulos"]].all().all()
resumen_pk
""")
py("""
relaciones = [
    ("Sucursales", "CiudadID", "Ciudades", "CiudadID"),
    ("Vendedores", "SucursalID", "Sucursales", "SucursalID"),
    ("Facturas", "SucursalID", "Sucursales", "SucursalID"),
    ("Facturas", "ClienteID", "Clientes", "ClienteID"),
    ("Facturas", "VendedorID", "Vendedores", "VendedorID"),
    ("Facturas", "Fecha", "Calendario", "Fecha"),
    ("DetalleFacturas", "FacturaID", "Facturas", "FacturaID"),
    ("DetalleFacturas", "ProductoID", "Productos", "ProductoID"),
    ("Usuarios", "CiudadID", "Ciudades", "CiudadID"),
    ("Usuarios", "SucursalID", "Sucursales", "SucursalID"),
]
filas = []
for hija, fk, madre, pk in relaciones:
    valores = tablas[hija][0][fk].dropna()
    huerfanos = (~valores.isin(tablas[madre][0][pk])).sum()
    filas.append({"Relación": f"{hija}.{fk} → {madre}.{pk}", "Cardinalidad": "Varios a uno",
                  "Registros": len(valores), "Huérfanos": huerfanos})
resumen_fk = pd.DataFrame(filas)
assert resumen_fk["Huérfanos"].sum() == 0, "Hay claves foráneas huérfanas"
resumen_fk
""")
py("""
# Conciliación: el modelo tiene que dar exactamente los mismos montos que el archivo limpio
neto_por_factura = detalle_facturas.groupby("FacturaID")["TotalLinea"].sum()
dif = (facturas.set_index("FacturaID")["TotalVenta"] - neto_por_factura).abs()
print("Facturas sin detalle:", (~facturas["FacturaID"].isin(detalle_facturas["FacturaID"])).sum())
print(f"Diferencia máxima por factura: {dif.max():,.2f}")
print(f"Venta neta en el CSV:    {ventas['TotalVenta'].sum():>22,.0f}")
print(f"Venta neta en el modelo: {detalle_facturas['TotalLinea'].sum():>22,.0f}")
print(f"Unidades CSV / modelo:   {ventas['UnidadesTotales'].sum():,} / {detalle_facturas['Cantidad'].sum():,}")
assert dif.max() < 1
""")

md("""
## 4. Persistencia en SQLite con claves foráneas

Para no depender solo de mis `assert`, creo las tablas en SQLite con `PRIMARY KEY` y `FOREIGN KEY` declaradas y
`PRAGMA foreign_keys = ON`. Si hubiera un huérfano, la inserción fallaría. Al final hago una prueba a propósito: intento
cargar una línea de detalle con una factura que no existe y la base la rechaza.
""")
py("""
ddl = '''
CREATE TABLE Ciudades (CiudadID INTEGER PRIMARY KEY, NombreCiudad TEXT NOT NULL, Departamento TEXT,
    Latitud REAL, Longitud REAL, Pais TEXT);
CREATE TABLE Sucursales (SucursalID INTEGER PRIMARY KEY, NombreSucursal TEXT NOT NULL,
    CiudadID INTEGER NOT NULL REFERENCES Ciudades(CiudadID));
CREATE TABLE Vendedores (VendedorID INTEGER PRIMARY KEY, NombreVendedor TEXT NOT NULL,
    SucursalID INTEGER NOT NULL REFERENCES Sucursales(SucursalID));
CREATE TABLE Clientes (ClienteID INTEGER PRIMARY KEY, Nombre TEXT NOT NULL, Genero TEXT, Edad INTEGER,
    RangoEdad TEXT, Telefono TEXT, Email TEXT, Direccion TEXT);
CREATE TABLE Productos (ProductoID INTEGER PRIMARY KEY, Nombre TEXT NOT NULL, Marca TEXT NOT NULL,
    Precio REAL NOT NULL, Categoria TEXT, Gama TEXT);
CREATE TABLE Facturas (FacturaID INTEGER PRIMARY KEY, Fecha TEXT NOT NULL, Hora TEXT,
    SucursalID INTEGER NOT NULL REFERENCES Sucursales(SucursalID),
    ClienteID INTEGER NOT NULL REFERENCES Clientes(ClienteID),
    VendedorID INTEGER NOT NULL REFERENCES Vendedores(VendedorID),
    MetodoPago TEXT, DescuentoPct REAL, VentaBruta REAL, MontoDescuento REAL, TotalVenta REAL);
CREATE TABLE DetalleFacturas (DetalleID INTEGER PRIMARY KEY,
    FacturaID INTEGER NOT NULL REFERENCES Facturas(FacturaID),
    ProductoID INTEGER NOT NULL REFERENCES Productos(ProductoID),
    Linea INTEGER, Cantidad INTEGER NOT NULL, PrecioUnitario REAL, Subtotal REAL,
    DescuentoPct REAL, MontoDescuento REAL, TotalLinea REAL);
'''
Path("techcore.db").unlink(missing_ok=True)
con = sqlite3.connect("techcore.db")
con.execute("PRAGMA foreign_keys = ON")
con.executescript(ddl)
orden_carga = ["Ciudades", "Sucursales", "Vendedores", "Clientes", "Productos", "Facturas", "DetalleFacturas"]
for nombre in orden_carga:
    df = tablas[nombre][0].copy()
    for c in df.select_dtypes("datetime").columns:
        df[c] = df[c].dt.strftime("%Y-%m-%d")
    df.to_sql(nombre, con, if_exists="append", index=False)
print("Violaciones de clave foránea:", con.execute("PRAGMA foreign_key_check").fetchall())
print({n: con.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in orden_carga})
""")
py("""
try:
    con.execute("INSERT INTO DetalleFacturas (DetalleID, FacturaID, ProductoID, Cantidad) VALUES (999999, 999999, 1, 1)")
    print("Se insertó (no debería)")
except sqlite3.IntegrityError as e:
    print("Rechazado por la base:", e)
""")
py("""
# Una consulta que cruza todo el modelo: venta neta por ciudad (tiene que sumar lo mismo que el CSV)
consulta = '''
SELECT c.NombreCiudad, COUNT(DISTINCT f.FacturaID) AS Facturas, SUM(d.TotalLinea) AS VentaNeta
FROM DetalleFacturas d
JOIN Facturas f   ON f.FacturaID = d.FacturaID
JOIN Sucursales s ON s.SucursalID = f.SucursalID
JOIN Ciudades c   ON c.CiudadID = s.CiudadID
GROUP BY c.NombreCiudad ORDER BY VentaNeta DESC
'''
por_ciudad = pd.read_sql(consulta, con)
print("Total SQL igual al CSV:", round(por_ciudad["VentaNeta"].sum()) == round(ventas["TotalVenta"].sum()))
por_ciudad
""")

md("""
## 5. Reportes rápidos de verificación

Con el modelo armado hago los dos reportes que pide la consigna. Además de servir de control, ya adelantan hallazgos
para el dashboard.
""")
py("""
ventas_marca = (detalle_facturas.merge(productos[["ProductoID", "Marca"]], on="ProductoID")
                .groupby("Marca").agg(VentaNeta=("TotalLinea", "sum"), Unidades=("Cantidad", "sum"))
                .sort_values("VentaNeta", ascending=False))
ventas_marca["Participacion"] = ventas_marca["VentaNeta"] / ventas_marca["VentaNeta"].sum()

fig, ax = plt.subplots(figsize=(9, 4.5))
(ventas_marca["VentaNeta"] / 1e9).sort_values().plot.barh(ax=ax, color="#2563EB")
ax.set_title("Venta neta por marca (miles de millones de COP)", loc="left", fontsize=12)
ax.set_xlabel(""); ax.set_ylabel("")
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
plt.tight_layout(); plt.show()

ventas_marca.style.format({"VentaNeta": "{:,.0f}", "Unidades": "{:,}", "Participacion": "{:.1%}"})
""")
py("""
top10 = (detalle_facturas.merge(productos, on="ProductoID")
         .groupby(["Nombre", "Marca", "Categoria"]).agg(Unidades=("Cantidad", "sum"), VentaNeta=("TotalLinea", "sum"))
         .sort_values("Unidades", ascending=False).head(10).reset_index())
top10.index = range(1, 11)
top10.style.format({"Unidades": "{:,}", "VentaNeta": "{:,.0f}"})
""")
py("""
cat = (detalle_facturas.merge(productos, on="ProductoID").groupby("Categoria")
       .agg(VentaNeta=("TotalLinea", "sum"), Unidades=("Cantidad", "sum")).sort_values("VentaNeta", ascending=False))
cat["Participacion"] = cat["VentaNeta"] / cat["VentaNeta"].sum()
cat.style.format({"VentaNeta": "{:,.0f}", "Unidades": "{:,}", "Participacion": "{:.1%}"})
""")

md("""
## 6. Diagrama entidad-relación

El diagrama muestra cada tabla con su clave primaria (PK) y sus claves foráneas (FK). Todas las relaciones son de
uno a varios (1 → *), con el filtro yendo desde la dimensión hacia los hechos, que es como las configuro en Power BI.
""")
py("""
display(Image("diagrama_ER_modeloVentas.png"))
""")

md("""
## 7. Exportación a `modeloVentas.xlsx`

Una hoja por tabla. Este archivo es el que importo en Power BI en el Avance 3.
""")
py("""
with pd.ExcelWriter("modeloVentas.xlsx", engine="openpyxl") as xl:
    for nombre, (df, _) in tablas.items():
        df.to_excel(xl, sheet_name=nombre, index=False)

control = pd.read_excel("modeloVentas.xlsx", sheet_name=None)
pd.DataFrame({"Hoja": list(control), "Filas": [len(t) for t in control.values()],
              "Columnas": [t.shape[1] for t in control.values()]})
""")

md("""
## Conclusiones del avance

- Pasé de un archivo plano de 39 columnas a un **modelo en copo de nieve de 9 tablas** (estrella con la geografía normalizada), con DetalleFacturas como tabla de hechos.
- **Integridad**: todas las claves primarias son únicas y no tienen nulos, hay 0 claves foráneas huérfanas y SQLite confirma
  las mismas restricciones (incluso rechaza una inserción inválida).
- **Conciliación**: la venta neta y las unidades del modelo son idénticas a las del archivo limpio, factura por factura.
- **Decisiones de modelado**: el cliente se identifica por nombre + dirección (hay homónimos); el descuento se guarda en la
  factura y se reparte en cada línea; agregué categoría y gama de producto, un calendario y una tabla de usuarios para RLS.
- **Primeros hallazgos**: Lenovo y HP lideran la venta, y Medellín concentra la mayor parte de la facturación. Lo profundizo
  en el dashboard del Avance 3.
""")

nb["cells"] = celdas
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, AQUI / "Avance_2_Modelo_Relacional.ipynb")
print("Notebook generado")
