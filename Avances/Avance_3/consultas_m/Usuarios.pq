// Usuarios: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Usuarios", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"UsuarioID", Int64.Type},
        {"Rol", type text},
        {"NombreUsuario", type text},
        {"Email", type text},
        {"CiudadID", Int64.Type},
        {"SucursalID", Int64.Type}}, "en-US")
in
    Tipos
