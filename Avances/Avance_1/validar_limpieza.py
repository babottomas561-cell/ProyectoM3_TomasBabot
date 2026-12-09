"""Réplica en pandas de la limpieza hecha en Power Query (limpieza_ventas.pq).

La uso para validar que el resultado de Power BI es el esperado: mismas filas,
mismas categorías y mismos totales. Uso: python validar_limpieza.py [ventasTransformed.csv]
"""
import sys
import unicodedata
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent

SUCURSALES = {
    "techcorebogota#1": "TechCore Bogotá #1", "techcorebogota#2": "TechCore Bogotá #2",
    "techcoremedellin#1": "TechCore Medellín #1", "techcoremedellin#2": "TechCore Medellín #2",
    "techcorecali": "TechCore Cali", "techcorepereira": "TechCore Pereira",
}
MARCAS = {
    "Lenvo": "Lenovo", "HPP": "HP", "Del": "Dell", "Aple": "Apple", "Azus": "Asus", "Acr": "Acer",
    "Samsng": "Samsung", "Microsofft": "Microsoft", "MSY": "MSI", "Razor": "Razer",
}


def clave(t: str) -> str:
    t = t.lower().replace(" ", "")
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def limpiar(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    df = df.rename(columns={
        "VentaID": "FacturaID", "CiudadSucursal": "CiudadNombre", "Cliente_Nombre": "ClienteNombre",
        "GeneroCliente": "ClienteGenero", "edadcliente": "ClienteEdad", "EmailCliente": "ClienteEmail",
        "TelefonoCliente": "ClienteTelefono", "Direccion_Cliente": "ClienteDireccion",
        "DescuentoVenta": "Descuento",
        **{f"{a}Producto{i}": f"{b}{i}" for i in (1, 2, 3) for a, b in [
            ("Nombre", "ProductoNombre"), ("Marca", "ProductoMarca"), ("Cantidad", "Cantidad"),
            ("PrecioUnitario", "PrecioUnitario"), ("Subtotal", "Subtotal")]},
    })
    df = df.apply(lambda s: s.str.strip()).replace("", None)
    df = df.drop_duplicates()

    df["SucursalNombre"] = df["SucursalNombre"].map(lambda s: SUCURSALES[clave(s)])
    df["CiudadNombre"] = df["SucursalNombre"].str.extract(r"TechCore (\w+)")[0]
    for i in (1, 2, 3):
        df[f"ProductoMarca{i}"] = df[f"ProductoMarca{i}"].map(lambda m: MARCAS.get(m, m) if m else None)

    df["ClienteTelefono"] = df["ClienteTelefono"].str.replace(" ", "", regex=False)
    df["ClienteEmail"] = df["ClienteEmail"].str.lower()
    for c in ["MetodoPago", "ClienteEmail", "ClienteTelefono"]:
        df[c] = df[c].fillna("No especificado")

    df["FechaVenta"] = pd.to_datetime(df["FechaVenta"]).dt.date
    df["ClienteEdad"] = df["ClienteEdad"].astype(int)
    num = [f"{p}{i}" for p in ("Cantidad", "PrecioUnitario", "Subtotal") for i in (1, 2, 3)] + ["Descuento", "TotalVenta"]
    df[num] = df[num].astype(float).fillna(0)
    for i in (1, 2, 3):
        df[f"Cantidad{i}"] = df[f"Cantidad{i}"].astype(int)

    fecha = pd.to_datetime(df["FechaVenta"])
    df["Anio"], df["Mes"] = fecha.dt.year, fecha.dt.month
    df["AnioMes"] = fecha.dt.strftime("%Y-%m")
    df["Hora"] = df["HoraVenta"].str[:2].astype(int)
    df["RangoEdad"] = pd.cut(df["ClienteEdad"], [0, 25, 35, 45, 200], labels=["18-25", "26-35", "36-45", "46-51"]).astype(str)
    df["CantidadProductos"] = df[[f"ProductoNombre{i}" for i in (1, 2, 3)]].notna().sum(axis=1)
    df["UnidadesTotales"] = df[["Cantidad1", "Cantidad2", "Cantidad3"]].sum(axis=1)
    df["VentaBruta"] = df[["Subtotal1", "Subtotal2", "Subtotal3"]].sum(axis=1)
    df["MontoDescuento"] = df["VentaBruta"] - df["TotalVenta"]

    orden = ["FacturaID", "FechaVenta", "HoraVenta", "Anio", "Mes", "AnioMes", "Hora",
             "SucursalNombre", "CiudadNombre", "VendedorNombre",
             "ClienteNombre", "ClienteGenero", "ClienteEdad", "RangoEdad", "ClienteEmail",
             "ClienteTelefono", "ClienteDireccion", "MetodoPago"]
    for i in (1, 2, 3):
        orden += [f"ProductoNombre{i}", f"ProductoMarca{i}", f"Cantidad{i}", f"PrecioUnitario{i}", f"Subtotal{i}"]
    orden += ["CantidadProductos", "UnidadesTotales", "VentaBruta", "Descuento", "MontoDescuento", "TotalVenta"]
    return df[orden].reset_index(drop=True)


def resumen(df: pd.DataFrame) -> None:
    print(f"Filas: {len(df):,} | FacturaID únicos: {df['FacturaID'].nunique():,}")
    print("Sucursales:", df["SucursalNombre"].value_counts().to_dict())
    print("Ciudades:", df["CiudadNombre"].value_counts().to_dict())
    print("Marcas:", sorted(set(df[["ProductoMarca1", "ProductoMarca2", "ProductoMarca3"]].stack())))
    print("Métodos de pago:", df["MetodoPago"].value_counts().to_dict())
    print(f"Venta bruta: {df['VentaBruta'].sum():,.0f} | Venta neta: {df['TotalVenta'].sum():,.0f} | Unidades: {df['UnidadesTotales'].sum():,}")


if __name__ == "__main__":
    esperado = limpiar(AQUI / "ventas.csv")
    resumen(esperado)
    if len(sys.argv) > 1:
        pbi = pd.read_csv(sys.argv[1])
        print("\nComparación con el archivo exportado desde Power BI:")
        print("  filas:", len(pbi), "vs", len(esperado))
        print("  venta neta:", round(pbi["TotalVenta"].sum()), "vs", round(esperado["TotalVenta"].sum()))
        for c in ["SucursalNombre", "CiudadNombre", "MetodoPago", "ProductoMarca1"]:
            print(f"  {c} igual:", pbi[c].value_counts().sort_index().equals(esperado[c].value_counts().sort_index()))
    else:
        esperado.to_csv(AQUI / "ventasTransformed_python.csv", index=False)
