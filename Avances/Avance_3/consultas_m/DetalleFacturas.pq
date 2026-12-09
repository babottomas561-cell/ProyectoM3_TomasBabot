// DetalleFacturas: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "DetalleFacturas", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"DetalleID", Int64.Type},
        {"FacturaID", Int64.Type},
        {"ProductoID", Int64.Type},
        {"Linea", Int64.Type},
        {"Cantidad", Int64.Type},
        {"PrecioUnitario", Currency.Type},
        {"Subtotal", Currency.Type},
        {"DescuentoPct", Percentage.Type},
        {"MontoDescuento", Currency.Type},
        {"TotalLinea", Currency.Type}}, "en-US")
in
    Tipos
