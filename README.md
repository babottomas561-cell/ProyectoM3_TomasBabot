# TechCore · Análisis de ventas en Power BI

Proyecto Integrador del Módulo 3 de Data Science en Henry. TechCore es una cadena de tiendas de computadores con seis sucursales en Colombia (Bogotá, Medellín, Cali y Pereira). Limpié su base de facturación (30.307 filas, 2014 a 2025), la convertí en un modelo relacional y armé un dashboard interactivo en Power BI con seguridad por filas.

![Resumen ejecutivo](Documentacion/img/01_resumen.png)

## Estructura

| Carpeta | Qué hay |
|---|---|
| `Avances/Avance_1` | `ventas.csv` (original), `ventasTransformed.csv` (limpio), `Avance_1_Limpieza_Transformacion.pbix`, código M de la limpieza (`limpieza_ventas.pq`) y su réplica en pandas (`validar_limpieza.py`) |
| `Avances/Avance_2` | `Avance_2_Modelo_Relacional.ipynb`, `modeloVentas.xlsx` (9 tablas), diagrama ER y base SQLite con claves foráneas |
| `Avances/Avance_3` | `Avance_3_Dashboard_PowerBI.pbix`, modelo en TMDL, consultas M, informe en PBIR y validaciones DAX (`tmdl/validacion_*.dax`) |
| `Documentacion` | `README.pdf` (pasos y decisiones), `Conclusiones_Recomendaciones.pdf` y capturas |

## Resumen de cada avance

**Avance 1, limpieza en Power Query.** Eliminé 307 duplicados exactos, unifiqué 20 variantes de sucursal en 6, 13 variantes de ciudad (y 435 vacías) en 4 y 20 variantes de marca en 10. Los descuentos vacíos pasaron a 0 (verifiqué que no hubo descuento) y los métodos de pago vacíos a "No especificado". Resultado: 30.000 facturas.

**Avance 2, modelo relacional.** Pasé el archivo ancho (hasta 3 productos por fila) a 9 tablas: Facturas, DetalleFacturas, Productos, Clientes, Vendedores, Sucursales, Ciudades, Calendario y Usuarios. Validé claves en pandas, en SQLite con `FOREIGN KEY` y otra vez dentro de Power BI: 0 claves huérfanas y el mismo total de venta (456.491.670.000 COP).

**Avance 3, dashboard.** 45 medidas DAX (incluidas `VentasTotales`, `TicketPromedio` y `%ParticipacionCiudad`), 7 páginas con navegación, 5 segmentadores sincronizados, mapa, jerarquías de fecha, geografía y producto, página de detalles por sucursal, tooltip personalizado y un parámetro para simular el margen.

**Extra credit, RLS.** Tabla Usuarios con 11 gerentes simulados y 3 roles dinámicos con `USERPRINCIPALNAME()`: Gerente Nacional (todo), Gerente Regional (su ciudad) y Gerente Sucursal (su sucursal). Probé los 11 usuarios con DAX y las sucursales suman exactamente el total nacional.

## Hallazgos principales

- Medellín concentra el 44,7 % de la venta; solo Medellín #1 aporta el 24,7 %.
- La venta está estancada: en 2024 cayó 2,6 % y Bogotá 6,7 %. Solo Pereira creció (+6,2 %).
- Cuatro marcas (Lenovo, HP, Dell y Apple) explican el 77 % de la venta.
- El 48,5 % de los clientes compró más de una vez; la mitad no vuelve.

El detalle está en [Conclusiones_Recomendaciones.pdf](Documentacion/Conclusiones_Recomendaciones.pdf) y el paso a paso en [README.pdf](Documentacion/README.pdf).

## Cómo lo hice

Trabajo en una Mac, donde Power BI Desktop no corre, así que usé Power BI Service desde el navegador. Definí el modelo en TMDL y el informe en PBIR con scripts de Python (`generar_tmdl.py`, `generar_informe.py`) para tenerlos versionados en este repositorio, y al final exporté los informes como `.pbix`.
