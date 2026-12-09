# TechCore · Análisis de ventas en Power BI

Proyecto Integrador Módulo 3 · Data Science Henry · Tomás Babot · diciembre 2026
Repositorio: [github.com/babottomas561-cell/ProyectoM3_TomasBabot](https://github.com/babottomas561-cell/ProyectoM3_TomasBabot)

![Resumen ejecutivo](Documentacion/img/01_resumen.png)

## 1. Objetivo y contexto

TechCore es una cadena de tiendas de computadores con seis sucursales en Bogotá, Medellín, Cali y Pereira. Como analista de DataVision Analytics recibí la base de facturación (`ventas.csv`, 30.307 filas de 2014 a 2025) con errores de carga, y el pedido de convertirla en un tablero que ayude a decidir dónde crecer, qué productos empujar y cómo se comportan los clientes.

Trabajé en tres avances: limpieza en Power Query, modelo relacional en Python y dashboard en Power BI, más el crédito extra de seguridad por filas (RLS). Este documento cuenta qué hice en cada paso, por qué tomé cada decisión y dónde está la evidencia.

### Dónde está cada criterio de la rúbrica

| Criterio | Evidencia | Dónde |
|---|---|---|
| Elimina duplicados, trata nulos y normaliza valores | 307 duplicados exactos eliminados; 6.014 descuentos vacíos a 0; 1.447 métodos de pago vacíos a "No especificado"; 20 variantes de sucursal a 6, 13 de ciudad a 4, 20 de marca a 10 | Sección 2 · `limpieza_ventas.pq` · página "Control de calidad" del .pbix del Avance 1 |
| Exporta .pbix y .csv para las etapas siguientes | `Avance_1_Limpieza_Transformacion.pbix` y `ventasTransformed.csv` (30.000 filas, 39 columnas) | `Avances/Avance_1` |
| Crea tablas base y relaciones con claves | 9 tablas con PK y FK, relaciones uno a varios, diagrama ER | Sección 3 · `Avance_2_Modelo_Relacional.ipynb` · `diagrama_ER_modeloVentas.png` |
| Valida integridad referencial y carga el modelo en Power BI | 0 claves huérfanas en pandas, en SQLite (con FOREIGN KEY activas) y otra vez dentro de Power BI con DAX; mismas filas que `modeloVentas.xlsx` y mismo total que el CSV | Sección 3.3 · `validacion_modelo.dax` |
| Calcula al menos 3 KPIs con DAX | 45 medidas en 8 carpetas, incluidas `VentasTotales`, `TicketPromedio` y `%ParticipacionCiudad` con el nombre exacto de la consigna | Sección 4.2 · `generar_tmdl.py` |
| Presenta KPIs en tarjetas bien diseñadas | Fila de 5 tarjetas por página con acento de color, formato COP y variación con color condicional | Capturas de la sección 5 |
| Visualización e interactividad | 7 páginas con navegador, 5 segmentadores sincronizados, mapa, jerarquías, obtener detalles, tooltip personalizado y parámetro de costo | Sección 5 |
| README con pasos y decisiones | Este documento | `Documentacion/README.md` y `README.pdf` |
| Recomendaciones e insights | 6 hallazgos con números, cada uno con la página y la medida DAX que lo respalda, y 6 recomendaciones accionables con su KPI de seguimiento | `Conclusiones_Recomendaciones.pdf` · página "Conclusiones y KPIs" |
| Extra credit: RLS | Tabla Usuarios (11 personas), 3 roles con reglas DAX dinámicas, prueba de los 11 usuarios | Sección 6 · `validacion_rls.dax` · página "Seguridad (RLS)" |

## 2. Avance 1: limpieza y transformación en Power Query

Cargué `ventas.csv` en Power Query y armé una sola consulta con pasos nombrados en español (el código M completo está en `Avances/Avance_1/limpieza_ventas.pq`). Antes de tocar nada perfilé cada columna con la vista de calidad y distribución de columnas. Estos son los problemas que encontré y cómo los resolví:

| Problema | Qué hice | Por qué |
|---|---|---|
| Nombres de columna mezclados (VentaID, Cliente_Nombre, edadcliente) | Renombré las 30 columnas a un estándar en español sin guiones bajos | Un estándar evita errores al escribir DAX y hace legible el modelo |
| 30.307 filas, 307 facturas repetidas exactas | Quité duplicados sobre todas las columnas: quedan 30.000 | Eran la misma venta cargada dos veces; contarlas inflaba la venta |
| Sucursal escrita de 20 formas ("techcore bogota #1", "TechCore Bogota#1") | Clave sin espacios, tildes ni mayúsculas y tabla de equivalencias: 6 sucursales | Sin esto el tablero mostraba 20 sucursales |
| Ciudad con 13 variantes y 435 vacías | La deduje de la sucursal: 4 ciudades, 0 vacías | Cada sucursal pertenece a una sola ciudad, así que no hace falta imputar |
| Marcas con errores (Lenvo, HPP, Del, Aple, Azus, Acr, Samsng, Microsofft, MSY, Razor) | Tabla de reemplazos en los tres bloques de producto: 10 marcas | Corregir, no descartar: son ventas reales |
| Descuento vacío en 6.014 facturas | Lo reemplacé por 0 | Verifiqué que en esas facturas el total ya era igual a la suma de subtotales: no hubo descuento |
| Método de pago vacío en 1.447 facturas | "No especificado" | No se puede deducir; dejarlo visible permite medir el problema (4,9 % de la venta) |
| Tipos de dato como texto | Fecha como date, hora como time, cantidades enteras, precios decimales | Necesario para la jerarquía de fechas y para sumar |

Además agregué columnas derivadas para el análisis: Anio, Mes, AnioMes, Hora, RangoEdad, CantidadProductos, UnidadesTotales, VentaBruta y MontoDescuento. Como control final comprobé que cantidad por precio sea igual al subtotal y que VentaBruta menos MontoDescuento sea igual a TotalVenta en las 30.000 facturas. Repliqué toda la limpieza en pandas (`validar_limpieza.py`) y los dos resultados coinciden en cantidad de filas, totales y en cada columna normalizada.

El resultado se exportó como `ventasTransformed.csv` y el informe del Avance 1 tiene una página de control de calidad que muestra los valores normalizados:

![Control de calidad del Avance 1](Documentacion/img/00_avance1_calidad.png)

## 3. Avance 2: modelo relacional

El CSV limpio tiene una fila por factura con hasta tres productos en columnas. Ese formato ancho repite datos y no escala, así que en el notebook `Avance_2_Modelo_Relacional.ipynb` lo normalicé en un modelo estrella (copo de nieve en la geografía) con DetalleFacturas como tabla de hechos.

### 3.1 Tablas

| Tabla | Filas | Clave primaria | Claves foráneas | Contenido |
|---|---:|---|---|---|
| Ciudades | 4 | CiudadID | | Ciudad, departamento, latitud y longitud para el mapa |
| Sucursales | 6 | SucursalID | CiudadID | Las seis tiendas |
| Vendedores | 30 | VendedorID | SucursalID | Cada vendedor trabaja en una sola sucursal |
| Clientes | 17.453 | ClienteID | | Nombre, género, edad, rango de edad y contacto |
| Productos | 40 | ProductoID | | Modelo, marca, precio de lista, categoría y gama |
| Facturas | 30.000 | FacturaID | SucursalID, ClienteID, VendedorID, Fecha | Encabezado de la venta |
| DetalleFacturas | 60.059 | DetalleID | FacturaID, ProductoID | Una fila por producto vendido |
| Calendario | 4.018 | Fecha | | Un día por fila del 4/9/2014 al 3/9/2025 |
| Usuarios | 11 | UsuarioID | CiudadID, SucursalID | Tabla simulada para RLS: rol, nombre y correo |

### 3.2 Decisiones de modelado

- **Cliente:** el archivo no trae un ID de cliente. Encontré nombres repetidos con edad y dirección distintas (homónimos), así que definí al cliente como nombre más dirección y le asigné un ClienteID.
- **Detalle en formato largo:** pasé los tres bloques de producto a filas y descarté los bloques vacíos. El descuento es de la factura entera, por eso lo guardo en Facturas y lo reparto en cada línea; así la suma del detalle da exactamente el total de la factura.
- **Categoría y gama:** `ventas.csv` no tiene categoría de producto. La creé en el Avance 2 según el uso del equipo (Gaming, Premium ultraliviana, 2 en 1, Empresarial, Uso general, Escritorio) y agregué la gama por precio de lista (entrada hasta 3,5 M, media hasta 6 M, alta más de 6 M).
- **Calendario:** una tabla de fechas continua es necesaria para las funciones de inteligencia de tiempo (SAMEPERIODLASTYEAR, TOTALYTD) y para la jerarquía Año, Trimestre, Mes y Día.

### 3.3 Validación de integridad

Validé en tres lugares. En pandas: claves primarias únicas y sin nulos, y cero claves foráneas huérfanas. En SQLite: creé las tablas con PRIMARY KEY, FOREIGN KEY y `PRAGMA foreign_keys = ON`, cargué todo y probé a propósito insertar una línea con una factura inexistente (la base la rechaza). En Power BI, después de cargar el modelo, corrí las consultas de `validacion_modelo.dax`:

| Control dentro de Power BI | Resultado |
|---|---|
| Filas por tabla contra `modeloVentas.xlsx` | Las 9 tablas coinciden |
| Líneas de detalle sin factura o sin producto; facturas sin cliente, vendedor, sucursal o fecha | 0 en todos los casos |
| Venta neta sumada desde el detalle y desde las facturas | 456.491.670.000 COP en ambos (igual al CSV) |
| Usuarios sin ciudad | Solo el Gerente Nacional, que por diseño ve todo |

Además el notebook arma los dos reportes de control que pide la consigna (ventas por marca y top 10 de productos) y exporta `modeloVentas.xlsx` con una hoja por tabla.

![Diagrama entidad relación](Avances/Avance_2/diagrama_ER_modeloVentas.png)

## 4. Avance 3: modelo y medidas en Power BI

### 4.1 Carga y relaciones

Cargué las nueve hojas de `modeloVentas.xlsx` con Power Query, declarando el tipo de cada columna a mano (las consultas están en `Avances/Avance_3/consultas_m`). El archivo se lee desde mi repositorio público, así el modelo se puede actualizar en el servicio de Power BI sin depender de una ruta de mi computadora. Marqué Calendario como tabla de fechas y todas las medidas de tiempo trabajan sobre ella.

Las relaciones son todas uno a varios con filtro simple: Ciudades a Sucursales, Sucursales a Facturas, Vendedores a Facturas, Clientes a Facturas, Calendario a Facturas, Facturas a DetalleFacturas y Productos a DetalleFacturas. Vendedores a Sucursales queda inactiva para no crear dos caminos entre Sucursales y Facturas. Creé tres jerarquías: Fecha (Año, Trimestre, Mes, Día), Geográfica (Ciudad, Sucursal) y Producto (Categoría, Marca, Producto).

### 4.2 Medidas DAX

Escribí 45 medidas organizadas en carpetas. Todas las medidas base suman el detalle y las demás se construyen sobre ellas, así una corrección se propaga sola. Las principales:

| Medida | DAX | Para qué |
|---|---|---|
| VentasTotales (consigna) | `[Ventas Netas]` | Nombre exacto pedido; apunta a la medida base |
| Ventas Netas | `SUM(DetalleFacturas[TotalLinea])` | Venta después de descuentos |
| TicketPromedio (consigna) | `DIVIDE([Ventas Netas], [Cantidad Facturas])` | Venta media por factura |
| %ParticipacionCiudad (consigna) | `DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], REMOVEFILTERS(Ciudades), REMOVEFILTERS(Sucursales)))` | Peso de cada ciudad en el total |
| % Participación Categoría | `DIVIDE([Ventas Netas], CALCULATE([Ventas Netas], REMOVEFILTERS(Productos)))` | Peso de cada categoría |
| % Descuento | `DIVIDE([Descuentos Otorgados], [Ventas Brutas])` | Cuánto se resigna del precio de lista |
| Margen Bruto Simulado | `[Ventas Netas] - [Ventas Brutas] * [Valor Costo Estimado]` | Margen con un costo supuesto elegido por el usuario |
| Variación Último Año % | Compara el último año completo contra el anterior | Evita comparar 2025 (parcial) contra 2024 |
| Venta Promedio Mensual | `AVERAGEX(VALUES(Calendario[AnioMes]), [Ventas Netas])` | Compara años con distinta cantidad de meses |
| % Clientes Recurrentes | Clientes con más de una factura / clientes únicos | Fidelización |
| Ranking Producto | `SWITCH(TRUE(), ISINSCOPE(...), RANKX(...))` por nivel | Ranking correcto en cada nivel de la matriz |
| Título Dashboard | Texto que cambia con los filtros de ciudad y fecha | Títulos dinámicos |

Ejemplo de una medida con ranking por nivel de jerarquía:

```dax
Ranking Producto =
SWITCH(TRUE(),
    ISBLANK([Ventas Netas]), BLANK(),
    ISINSCOPE(Productos[Nombre]),    RANKX(ALLSELECTED(Productos[Nombre]),    [Ventas Netas], , DESC, Dense),
    ISINSCOPE(Productos[Marca]),     RANKX(ALLSELECTED(Productos[Marca]),     [Ventas Netas], , DESC, Dense),
    ISINSCOPE(Productos[Categoria]), RANKX(ALLSELECTED(Productos[Categoria]), [Ventas Netas], , DESC, Dense))
```

Tres decisiones importantes sobre los KPIs:

- **El dataset no trae costos.** No inventé un margen real: medí el margen contra el precio de lista (97,5 % de la venta bruta queda después de descuentos) y agregué un parámetro "Costo supuesto" de 50 % a 90 % para simular el margen bruto como escenario, aclarado en la página.
- **2014 y 2025 son años parciales** (septiembre a septiembre). Por eso la tendencia usa venta promedio mensual y la variación anual compara el último año completo (2024 contra 2023).
- **Rankings por nivel.** Con `SWITCH(TRUE(), ISINSCOPE(...))` el ranking funciona tanto en el nivel de categoría como en marca y producto de la matriz jerárquica.

## 5. Dashboard

El informe tiene siete páginas visibles con el mismo diseño: panel lateral oscuro con navegación, botón para limpiar filtros y cinco segmentadores sincronizados en todas las páginas (rango de fechas, ciudad, marca, método de pago y rango de edad). El título de cada página cambia según los filtros. Usé una paleta corta con un color por tema y formato de moneda colombiana en miles de millones.

**Resumen ejecutivo:** KPIs, línea de tiempo de ventas, mapa de ventas por ciudad, sucursales, marcas, métodos de pago y categorías. La línea de tiempo usa la jerarquía Fecha: abre por año y con las flechas de exploración (drill down) baja a trimestre y a mes, así se ve la evolución mensual.
![Resumen ejecutivo](Documentacion/img/01_resumen.png)

**Productos y marcas:** matriz jerárquica categoría, marca y producto con ranking, Pareto de productos, treemap de categorías y dispersión precio contra unidades.
![Productos y marcas](Documentacion/img/02_productos.png)

**Clientes y canales:** recurrencia, edad, mezcla por género y rango, método de pago y mapa de calor de facturas por hora y día de la semana.
![Clientes y canales](Documentacion/img/03_clientes.png)

**Sucursales y vendedores:** matriz geográfica Ciudad y Sucursal con ranking, participación y variación, evolución por ciudad y ranking de vendedores.
![Sucursales y vendedores](Documentacion/img/04_sucursales.png)

**Margen y escenarios:** descuentos por año (eje del porcentaje desde 0) y margen simulado por categoría según el costo supuesto elegido.
![Margen y escenarios](Documentacion/img/05_margen.png)

**Conclusiones y KPIs:** tarjetas destacadas, hallazgos y recomendaciones dentro del propio tablero.
![Conclusiones y KPIs](Documentacion/img/06_conclusiones.png)

### Interactividad adicional

- **Obtener detalles:** clic derecho en una sucursal abre su ficha con KPIs, evolución, vendedores y mezcla.
- **Tooltip personalizado:** al pasar el mouse por una marca, categoría, sucursal o ciudad aparece una mini página con venta, facturas, ticket y unidades.
- **Jerarquías con drill down** en las matrices de productos y sucursales.

![Ficha de sucursal](Documentacion/img/08_ficha_sucursal.png)

![Tooltip personalizado](Documentacion/img/09_tooltip.png)

## 6. Extra credit: seguridad por filas (RLS)

Creé la tabla Usuarios con 11 personas simuladas (correos ficticios @techcore.com.co): un Gerente Nacional, cuatro Gerentes Regionales (uno por ciudad) y seis Gerentes de Sucursal. La tabla se relaciona con Ciudades (activa) y con Sucursales (inactiva) y está oculta en el informe. Definí tres roles con reglas dinámicas basadas en `USERPRINCIPALNAME()`, así no hace falta un rol por persona:

| Rol | Regla DAX | Qué ve |
|---|---|---|
| Gerente Nacional | Sin filtro | Toda la compañía |
| Gerente Regional | Ciudades: `[CiudadID] IN CALCULATETABLE(VALUES(Usuarios[CiudadID]), Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = "Gerente Regional")` | Solo su ciudad |
| Gerente Sucursal | Sucursales: `[SucursalID] IN CALCULATETABLE(VALUES(Usuarios[SucursalID]), Usuarios[Email] = USERPRINCIPALNAME(), Usuarios[Rol] = "Gerente Sucursal")` | Solo su sucursal |

En los roles restringidos también filtro Usuarios (`[Email] = USERPRINCIPALNAME()`) y Vendedores, para que nadie vea datos de otras personas. Para probarlo simulé con DAX lo que ve cada uno de los 11 usuarios (`validacion_rls.dax`). Las seis sucursales suman exactamente el total nacional, así que ninguna venta queda sin gerente ni se ve dos veces:

| Usuario | Rol | Ve | Venta visible (COP) |
|---|---|---|---:|
| valentina.rios | Nacional | Las 6 sucursales | 456.491.670.000 |
| andres.gomez | Regional | Bogotá #1 y #2 | 139.607.510.000 |
| camila.torres | Regional | Cali | 56.403.415.000 |
| santiago.restrepo | Regional | Medellín #1 y #2 | 203.861.345.000 |
| laura.ospina | Regional | Pereira | 56.619.400.000 |
| juliana.mejia | Sucursal | Bogotá #1 | 69.506.580.000 |
| felipe.rojas | Sucursal | Bogotá #2 | 70.100.930.000 |
| daniela.castro | Sucursal | Cali | 56.403.415.000 |
| mateo.vargas | Sucursal | Medellín #1 | 112.840.990.000 |
| sara.londono | Sucursal | Medellín #2 | 91.020.355.000 |
| tomas.herrera | Sucursal | Pereira | 56.619.400.000 |

Se puede comprobar en el modelo semántico con Seguridad, Probar como rol, eligiendo el rol y escribiendo uno de estos correos. La página "Seguridad (RLS)" del informe muestra el usuario conectado, su rol y los datos que puede ver (en la captura oculté el correo de la cuenta con la que la tomé).

![Seguridad RLS](Documentacion/img/07_seguridad.png)

## 7. Hallazgos principales

- Medellín concentra el 44,7 % de la venta; solo TechCore Medellín #1 aporta el 24,7 %.
- La venta está estancada: en 2024 cayó 2,6 % contra 2023 y Bogotá 6,7 %. Solo Pereira creció (+6,2 %).
- Cuatro marcas (Lenovo, HP, Dell y Apple) explican el 77 % de la venta y Gaming es la categoría líder (30,8 %).
- Ticket promedio de 15,2 millones con 3,0 unidades por factura; la tarjeta de crédito paga el 40 % de la venta.
- El 48,5 % de los clientes compró más de una vez: la mitad no vuelve.
- El descuento es bajo y estable (2,47 % del precio de lista, en el 29,9 % de las facturas) y la demanda es pareja por hora y día: el problema no está en el precio ni en el horario.

Cada hallazgo de [Conclusiones_Recomendaciones.pdf](Documentacion/Conclusiones_Recomendaciones.pdf) indica de qué página, visual y medida DAX del tablero sale el número, y cada recomendación dice en qué hallazgo se apoya y con qué KPI se sigue.

## 8. Archivos entregados

| Carpeta | Archivo | Contenido |
|---|---|---|
| `Avances/Avance_1` | `ventas.csv` | Base original (30.307 filas) |
| | `ventasTransformed.csv` | Base limpia (30.000 filas) |
| | `Avance_1_Limpieza_Transformacion.pbix` | Consulta de limpieza y página de control de calidad |
| | `limpieza_ventas.pq` · `validar_limpieza.py` | Código M de la limpieza y su réplica en pandas |
| `Avances/Avance_2` | `Avance_2_Modelo_Relacional.ipynb` | Normalización, validación, SQLite y reportes |
| | `modeloVentas.xlsx` | Una hoja por tabla, fuente del Avance 3 |
| | `diagrama_ER_modeloVentas.png` · `techcore.db` | Diagrama ER y base SQLite con claves |
| `Avances/Avance_3` | `Avance_3_Dashboard_PowerBI.pbix` | Modelo, medidas, roles y dashboard |
| | `tmdl/` · `consultas_m/` · `pbir/` | Modelo en TMDL, consultas M, informe en PBIR y validaciones DAX |
| `Documentacion` | `README.md` · `README.pdf` · `Conclusiones_Recomendaciones.pdf` · `img/` | Documentación y capturas |

## 9. Cómo trabajé

Trabajo en una Mac, donde Power BI Desktop no corre, así que hice todo en Power BI Service desde el navegador. Para tener control de versiones definí el modelo en TMDL (tablas, relaciones, medidas y roles) y el informe en formato PBIR, ambos generados con scripts de Python que están en el repositorio, y los publiqué en el área de trabajo. Al final exporté los dos informes como `.pbix`. Cada cambio quedó registrado en el historial de GitHub.

Una nota sobre el mapa: usé las coordenadas de la tabla Ciudades. Las burbujas muestran la venta neta de cada ciudad y el subtítulo indica qué burbuja es cada una (norte Medellín, este Bogotá, centro Pereira, sur Cali), porque las etiquetas automáticas del mapa se superponían.

## 10. Referencias

Material del curso y documentación oficial que usé como base para las decisiones técnicas:

1. Henry. *Proyecto Integrador M3: Análisis y visualización de datos de ventas del sector retail* (consigna, rúbrica y `ventas.csv`).
2. Henry. Lectures del Módulo 3: M3L1 Data Storytelling, visualizaciones y dashboards; M3L2 Power Query; M3L3 Modelo relacional en Power BI; M3L4 DAX y creación de KPIs; M3L5 Parámetros y seguridad por fila.
3. Microsoft Learn. [Uso de las herramientas de generación de perfiles de datos](https://learn.microsoft.com/es-es/power-query/data-profiling-tools) (Power Query).
4. Microsoft Learn. [Trabajar con valores duplicados](https://learn.microsoft.com/es-es/power-query/working-with-duplicates) (Power Query).
5. Microsoft Learn. [Comprender el esquema de estrella y su importancia para Power BI](https://learn.microsoft.com/es-es/power-bi/guidance/star-schema).
6. Microsoft Learn. [Guía sobre relaciones activas e inactivas](https://learn.microsoft.com/es-es/power-bi/guidance/relationships-active-inactive).
7. Microsoft Learn. [Guía de diseño para tablas de fechas](https://learn.microsoft.com/es-es/power-bi/guidance/model-date-tables).
8. Microsoft Learn. Referencia DAX: [DIVIDE](https://learn.microsoft.com/es-es/dax/divide-function-dax), [RANKX](https://learn.microsoft.com/es-es/dax/rankx-function-dax), [ISINSCOPE](https://learn.microsoft.com/es-es/dax/isinscope-function-dax), [SAMEPERIODLASTYEAR](https://learn.microsoft.com/es-es/dax/sameperiodlastyear-function-dax) y [USERPRINCIPALNAME](https://learn.microsoft.com/es-es/dax/userprincipalname-function-dax).
9. Microsoft Learn. [Usar parámetros para visualizar variables](https://learn.microsoft.com/es-es/power-bi/transform-model/desktop-what-if) (parámetro de hipótesis del costo supuesto).
10. Microsoft Learn. [Obtención de detalles en informes](https://learn.microsoft.com/es-es/power-bi/create-reports/desktop-drillthrough) y [tooltips de página de informe](https://learn.microsoft.com/es-es/power-bi/create-reports/desktop-tooltips).
11. Microsoft Learn. [Seguridad de nivel de fila (RLS) con Power BI](https://learn.microsoft.com/es-es/fabric/security/service-admin-row-level-security) y [guía de RLS en Power BI Desktop](https://learn.microsoft.com/es-es/power-bi/guidance/rls-guidance).
12. Microsoft Learn. [Lenguaje de definición de modelos tabulares (TMDL)](https://learn.microsoft.com/es-es/analysis-services/tmdl/tmdl-overview) y [carpeta de informes de proyectos de Power BI (PBIR)](https://learn.microsoft.com/es-es/power-bi/developer/projects/projects-report).
