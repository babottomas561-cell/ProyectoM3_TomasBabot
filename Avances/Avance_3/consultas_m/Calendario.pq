// Calendario: hoja de modeloVentas.xlsx (Avance 2) con los tipos definidos a mano
let
    Origen = Excel.Workbook(Web.Contents("https://raw.githubusercontent.com/babottomas561-cell/ProyectoM3_TomasBabot/main/Avances/Avance_2/modeloVentas.xlsx"), null, true),
    Hoja = Origen{[Item = "Calendario", Kind = "Sheet"]}[Data],
    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"Fecha", type date},
        {"Anio", Int64.Type},
        {"Trimestre", type text},
        {"MesNumero", Int64.Type},
        {"Mes", type text},
        {"Dia", Int64.Type},
        {"DiaSemanaNumero", Int64.Type},
        {"DiaSemana", type text},
        {"AnioMes", type text}}, "en-US")
in
    Tipos
