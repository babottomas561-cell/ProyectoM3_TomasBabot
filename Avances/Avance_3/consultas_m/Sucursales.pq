// Sucursales: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Sucursales", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"SucursalID", Int64.Type},
        {"NombreSucursal", type text},
        {"CiudadID", Int64.Type}}, "en-US")
in
    Tipos
