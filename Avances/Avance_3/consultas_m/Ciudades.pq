// Ciudades: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Ciudades", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"CiudadID", Int64.Type},
        {"NombreCiudad", type text},
        {"Departamento", type text},
        {"Latitud", type number},
        {"Longitud", type number},
        {"Pais", type text}}, "en-US")
in
    Tipos
