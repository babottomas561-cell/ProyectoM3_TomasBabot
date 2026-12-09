// Clientes: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Clientes", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"ClienteID", Int64.Type},
        {"Nombre", type text},
        {"Genero", type text},
        {"Edad", Int64.Type},
        {"RangoEdad", type text},
        {"Telefono", type text},
        {"Email", type text},
        {"Direccion", type text}}, "en-US")
in
    Tipos
