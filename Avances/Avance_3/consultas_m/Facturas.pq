// Facturas: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Facturas", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"FacturaID", Int64.Type},
        {"Fecha", type date},
        {"Hora", type time},
        {"SucursalID", Int64.Type},
        {"ClienteID", Int64.Type},
        {"VendedorID", Int64.Type},
        {"MetodoPago", type text},
        {"DescuentoPct", Percentage.Type},
        {"VentaBruta", Currency.Type},
        {"MontoDescuento", Currency.Type},
        {"TotalVenta", Currency.Type}}, "en-US")
in
    Tipos
