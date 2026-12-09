// Avance 1 - Limpieza y transformación de ventas.csv (TechCore)
// Tomás Babot - Proyecto Integrador M3
// Consulta de Power Query (M). El origen es el link público de Drive del dataset oficial
// (conector Texto o CSV); desde "Encabezados" en adelante son mis pasos.
let
    Origen = Csv.Document(Web.Contents("https://drive.google.com/uc?export=download&id=1E_xAfE1dc4OqdCrYD8uz03s3PyoQ8HdD"), [Delimiter = ",", Columns = 30, Encoding = 65001, QuoteStyle = QuoteStyle.None]),

    // 1. Encabezados y todo como texto, para controlar yo los tipos al final
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),

    // 2. Nombres de columnas uniformes (PascalCase, sin guiones bajos)
    ColumnasRenombradas = Table.RenameColumns(Encabezados, {
        {"VentaID", "FacturaID"}, {"CiudadSucursal", "CiudadNombre"},
        {"Cliente_Nombre", "ClienteNombre"},
        {"GeneroCliente", "ClienteGenero"}, {"edadcliente", "ClienteEdad"},
        {"EmailCliente", "ClienteEmail"}, {"TelefonoCliente", "ClienteTelefono"},
        {"Direccion_Cliente", "ClienteDireccion"},
        {"NombreProducto1", "ProductoNombre1"}, {"MarcaProducto1", "ProductoMarca1"},
        {"CantidadProducto1", "Cantidad1"}, {"PrecioUnitarioProducto1", "PrecioUnitario1"},
        {"SubtotalProducto1", "Subtotal1"},
        {"NombreProducto2", "ProductoNombre2"}, {"MarcaProducto2", "ProductoMarca2"},
        {"CantidadProducto2", "Cantidad2"}, {"PrecioUnitarioProducto2", "PrecioUnitario2"},
        {"SubtotalProducto2", "Subtotal2"},
        {"NombreProducto3", "ProductoNombre3"}, {"MarcaProducto3", "ProductoMarca3"},
        {"CantidadProducto3", "Cantidad3"}, {"PrecioUnitarioProducto3", "PrecioUnitario3"},
        {"SubtotalProducto3", "Subtotal3"},
        {"DescuentoVenta", "Descuento"}
    }),

    // 3. Quito espacios sobrantes y convierto los textos vacíos en null
    ColumnasTexto = Table.ColumnNames(ColumnasRenombradas),
    TextosRecortados = Table.TransformColumns(ColumnasRenombradas,
        List.Transform(ColumnasTexto, each {_, Text.Trim, type text})),
    VaciosANull = Table.ReplaceValue(TextosRecortados, "", null, Replacer.ReplaceValue, ColumnasTexto),

    // 4. Elimino las facturas repetidas exactamente iguales (307 filas)
    SinDuplicados = Table.Distinct(VaciosANull),

    // 5. Sucursales: 20 formas de escribir 6 sucursales. Armo una clave sin mayúsculas,
    //    sin tildes y sin espacios, y la busco en una tabla de equivalencias.
    Tildes = {{"á", "a"}, {"é", "e"}, {"í", "i"}, {"ó", "o"}, {"ú", "u"}},
    Clave = (t as nullable text) as nullable text =>
        if t = null then null
        else List.Accumulate(Tildes, Text.Remove(Text.Lower(t), {" "}), (s, p) => Text.Replace(s, p{0}, p{1})),
    Sucursales = {
        {"techcorebogota#1", "TechCore Bogotá #1"},
        {"techcorebogota#2", "TechCore Bogotá #2"},
        {"techcoremedellin#1", "TechCore Medellín #1"},
        {"techcoremedellin#2", "TechCore Medellín #2"},
        {"techcorecali", "TechCore Cali"},
        {"techcorepereira", "TechCore Pereira"}
    },
    BuscarSucursal = (t as text) as text =>
        let pos = List.PositionOf(List.Transform(Sucursales, each _{0}), Clave(t))
        in if pos = -1 then "Revisar: " & t else Sucursales{pos}{1},
    SucursalNormalizada = Table.TransformColumns(SinDuplicados,
        {{"SucursalNombre", BuscarSucursal, type text}}),

    // 6. Ciudad: la deduzco de la sucursal. Así unifico "medellin/Medellín/medellín" y
    //    completo las 435 filas sin ciudad (cada sucursal pertenece a una sola ciudad).
    CiudadDesdeSucursal = Table.RemoveColumns(SucursalNormalizada, {"CiudadNombre"}),
    ConCiudad = Table.AddColumn(CiudadDesdeSucursal, "CiudadNombre", each
        if Text.Contains([SucursalNombre], "Bogotá") then "Bogotá"
        else if Text.Contains([SucursalNombre], "Medellín") then "Medellín"
        else if Text.Contains([SucursalNombre], "Cali") then "Cali"
        else if Text.Contains([SucursalNombre], "Pereira") then "Pereira"
        else "No especificado", type text),

    // 7. Marcas: corrijo los errores de tipeo de las 3 columnas de marca
    Marcas = [
        Lenvo = "Lenovo", Lenovo = "Lenovo", HPP = "HP", HP = "HP", Del = "Dell", Dell = "Dell",
        Aple = "Apple", Apple = "Apple", Azus = "Asus", Asus = "Asus", Acr = "Acer", Acer = "Acer",
        Samsng = "Samsung", Samsung = "Samsung", Microsofft = "Microsoft", Microsoft = "Microsoft",
        MSY = "MSI", MSI = "MSI", Razor = "Razer", Razer = "Razer"
    ],
    MarcaCorregida = (m as nullable text) as nullable text =>
        if m = null then null else Record.FieldOrDefault(Marcas, m, "Revisar: " & m),
    MarcasNormalizadas = Table.TransformColumns(ConCiudad, {
        {"ProductoMarca1", MarcaCorregida, type text},
        {"ProductoMarca2", MarcaCorregida, type text},
        {"ProductoMarca3", MarcaCorregida, type text}}),

    // 8. Formatos de contacto: teléfono sin espacios y email en minúsculas
    ContactoNormalizado = Table.TransformColumns(MarcasNormalizadas, {
        {"ClienteTelefono", each if _ = null then null else Text.Remove(_, {" "}), type text},
        {"ClienteEmail", each if _ = null then null else Text.Lower(_), type text}}),

    // 9. Nulos de variables categóricas -> "No especificado"
    CategoricosCompletos = Table.ReplaceValue(ContactoNormalizado, null, "No especificado",
        Replacer.ReplaceValue, {"MetodoPago", "ClienteEmail", "ClienteTelefono"}),

    // 10. Tipos de datos (cultura en-US porque el archivo usa punto decimal)
    Tipos = Table.TransformColumnTypes(CategoricosCompletos, {
        {"FacturaID", type text}, {"FechaVenta", type date}, {"HoraVenta", type time},
        {"ClienteEdad", Int64.Type},
        {"Cantidad1", Int64.Type}, {"Cantidad2", Int64.Type}, {"Cantidad3", Int64.Type},
        {"PrecioUnitario1", type number}, {"PrecioUnitario2", type number}, {"PrecioUnitario3", type number},
        {"Subtotal1", type number}, {"Subtotal2", type number}, {"Subtotal3", type number},
        {"Descuento", type number}, {"TotalVenta", type number}}, "en-US"),

    // 11. Nulos numéricos -> 0. El descuento vacío es 0 (lo comprobé: en esas facturas
    //     TotalVenta = suma de subtotales). En los productos 2 y 3 vacíos no hubo venta.
    NumericosEnCero = Table.ReplaceValue(Tipos, null, 0, Replacer.ReplaceValue, {
        "Descuento", "Cantidad2", "PrecioUnitario2", "Subtotal2",
        "Cantidad3", "PrecioUnitario3", "Subtotal3"}),
    // Table.ReplaceValue pierde el tipo entero: vuelvo a declarar las cantidades como Int64
    CantidadesEnteras = Table.TransformColumnTypes(NumericosEnCero, {
        {"Cantidad2", Int64.Type}, {"Cantidad3", Int64.Type}}),

    // 12. Columnas derivadas para el análisis
    ConAnio = Table.AddColumn(CantidadesEnteras, "Anio", each Date.Year([FechaVenta]), Int64.Type),
    ConMes = Table.AddColumn(ConAnio, "Mes", each Date.Month([FechaVenta]), Int64.Type),
    ConAnioMes = Table.AddColumn(ConMes, "AnioMes", each Date.ToText([FechaVenta], "yyyy-MM"), type text),
    ConHora = Table.AddColumn(ConAnioMes, "Hora", each Time.Hour([HoraVenta]), Int64.Type),
    ConRangoEdad = Table.AddColumn(ConHora, "RangoEdad", each
        if [ClienteEdad] <= 25 then "18-25"
        else if [ClienteEdad] <= 35 then "26-35"
        else if [ClienteEdad] <= 45 then "36-45"
        else "46-51", type text),
    ConCantProductos = Table.AddColumn(ConRangoEdad, "CantidadProductos", each
        List.Count(List.RemoveNulls({[ProductoNombre1], [ProductoNombre2], [ProductoNombre3]})), Int64.Type),
    ConUnidades = Table.AddColumn(ConCantProductos, "UnidadesTotales", each
        [Cantidad1] + [Cantidad2] + [Cantidad3], Int64.Type),
    ConVentaBruta = Table.AddColumn(ConUnidades, "VentaBruta", each
        [Subtotal1] + [Subtotal2] + [Subtotal3], type number),
    ConMontoDescuento = Table.AddColumn(ConVentaBruta, "MontoDescuento", each
        [VentaBruta] - [TotalVenta], type number),

    // 13. Orden final de columnas
    Resultado = Table.ReorderColumns(ConMontoDescuento, {
        "FacturaID", "FechaVenta", "HoraVenta", "Anio", "Mes", "AnioMes", "Hora",
        "SucursalNombre", "CiudadNombre", "VendedorNombre",
        "ClienteNombre", "ClienteGenero", "ClienteEdad", "RangoEdad", "ClienteEmail",
        "ClienteTelefono", "ClienteDireccion", "MetodoPago",
        "ProductoNombre1", "ProductoMarca1", "Cantidad1", "PrecioUnitario1", "Subtotal1",
        "ProductoNombre2", "ProductoMarca2", "Cantidad2", "PrecioUnitario2", "Subtotal2",
        "ProductoNombre3", "ProductoMarca3", "Cantidad3", "PrecioUnitario3", "Subtotal3",
        "CantidadProductos", "UnidadesTotales", "VentaBruta", "Descuento", "MontoDescuento", "TotalVenta"})
in
    Resultado
