"""Dibuja el diagrama entidad-relación del modelo (HTML -> PNG con Chrome headless)."""
import os
import subprocess
from pathlib import Path

AQUI = Path(__file__).parent
CHROME = os.getenv("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# tabla: (x, y, tipo, [(columna, marca)])  marca: PK, FK o ""
TABLAS = {
    "Calendario": (40, 40, "dim", [("Fecha", "PK"), ("Anio", ""), ("Trimestre", ""), ("MesNumero", ""), ("Mes", ""),
                                   ("Dia", ""), ("DiaSemana", ""), ("AnioMes", "")]),
    "Clientes": (430, 40, "dim", [("ClienteID", "PK"), ("Nombre", ""), ("Genero", ""), ("Edad", ""), ("RangoEdad", ""),
                                 ("Telefono", ""), ("Email", ""), ("Direccion", "")]),
    "Productos": (1230, 40, "dim", [("ProductoID", "PK"), ("Nombre", ""), ("Marca", ""), ("Precio", ""),
                                   ("Categoria", ""), ("Gama", "")]),
    "Vendedores": (40, 560, "dim", [("VendedorID", "PK"), ("NombreVendedor", ""), ("SucursalID", "FK")]),
    "Facturas": (430, 400, "hecho", [("FacturaID", "PK"), ("Fecha", "FK"), ("Hora", ""), ("SucursalID", "FK"),
                                    ("ClienteID", "FK"), ("VendedorID", "FK"), ("MetodoPago", ""), ("DescuentoPct", ""),
                                    ("VentaBruta", ""), ("MontoDescuento", ""), ("TotalVenta", "")]),
    "DetalleFacturas": (830, 330, "hecho", [("DetalleID", "PK"), ("FacturaID", "FK"), ("ProductoID", "FK"), ("Linea", ""),
                                           ("Cantidad", ""), ("PrecioUnitario", ""), ("Subtotal", ""), ("DescuentoPct", ""),
                                           ("MontoDescuento", ""), ("TotalLinea", "")]),
    "Sucursales": (430, 880, "dim", [("SucursalID", "PK"), ("NombreSucursal", ""), ("CiudadID", "FK")]),
    "Ciudades": (40, 880, "dim", [("CiudadID", "PK"), ("NombreCiudad", ""), ("Departamento", ""), ("Latitud", ""),
                                 ("Longitud", ""), ("Pais", "")]),
    "Usuarios": (830, 880, "rls", [("UsuarioID", "PK"), ("Rol", ""), ("NombreUsuario", ""), ("Email", ""),
                                  ("CiudadID", "FK"), ("SucursalID", "FK")]),
}
# (tabla del lado 1, tabla del lado varios, lados de salida/llegada)
RELACIONES = [
    ("Calendario", "Facturas", "Fecha", "r", "l:0.2"),
    ("Clientes", "Facturas", "ClienteID", "b", "t"),
    ("Vendedores", "Facturas", "VendedorID", "r", "l:0.72"),
    ("Sucursales", "Facturas", "SucursalID", "t", "b"),
    ("Sucursales", "Vendedores", "SucursalID", "l:0.25", "b"),
    ("Ciudades", "Sucursales", "CiudadID", "r:0.3", "l:0.8"),
    ("Facturas", "DetalleFacturas", "FacturaID", "r", "l"),
    ("Productos", "DetalleFacturas", "ProductoID", "b", "r"),
    ("Sucursales", "Usuarios", "SucursalID", "r", "l"),
    ("Ciudades", "Usuarios", "CiudadID", "b:0.6", "b:0.4"),
]


def html() -> str:
    cajas = []
    for nombre, (x, y, tipo, cols) in TABLAS.items():
        filas = "".join(
            f'<div class="col"><span class="k {m.lower()}">{m}</span><span>{c}</span></div>' for c, m in cols)
        sub = {"dim": "Dimensión", "hecho": "Hechos", "rls": "Seguridad (RLS)"}[tipo]
        cajas.append(f'<div class="t {tipo}" id="{nombre}" style="left:{x}px;top:{y}px">'
                     f'<div class="h">{nombre}<small>{sub}</small></div>{filas}</div>')
    rel_js = ",".join(f'["{a}","{b}","{k}","{s1}","{s2}"]' for a, b, k, s1, s2 in RELACIONES)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;font-family:Arial,Helvetica,sans-serif;background:#fff;width:1600px;height:1180px;position:relative}}
h1{{position:absolute;left:770px;top:60px;width:390px;font-size:15px;line-height:1.5;color:#475569;font-weight:normal;margin:0}}
.t{{position:absolute;width:320px;border:1.5px solid #94A3B8;border-radius:8px;background:#fff;overflow:hidden;z-index:2}}
.t .h{{background:#1E293B;color:#fff;font-weight:bold;font-size:17px;padding:9px 12px;display:flex;justify-content:space-between;align-items:center}}
.t.hecho .h{{background:#2563EB}} .t.rls .h{{background:#7C3AED}}
.t .h small{{font-weight:normal;font-size:12px;opacity:.85}}
.col{{display:flex;gap:10px;padding:5px 12px;font-size:14.5px;color:#0F172A;border-top:1px solid #E2E8F0}}
.k{{display:inline-block;width:26px;font-size:11px;font-weight:bold;color:#fff;text-align:center;border-radius:3px;padding:1px 0}}
.k.pk{{background:#D97706}} .k.fk{{background:#0891B2}} .k:empty{{background:transparent}}
svg{{position:absolute;left:0;top:0;z-index:1}}
.lbl{{font-size:16px;font-weight:bold;fill:#334155}}
</style></head><body>
<svg id="s" width="1600" height="1180"></svg>
{''.join(cajas)}
<h1>Modelo relacional de ventas TechCore · PK = clave primaria · FK = clave foránea · todas las relaciones son 1 a varios (1 → *)</h1>
<script>
const R=[{rel_js}];
const s=document.getElementById('s');
function pt(el,sd){{const [side,f0]=sd.split(':');const f=f0?parseFloat(f0):0.5;const r=el.getBoundingClientRect();
 return side=='r'?[r.right,r.top+r.height*f]:side=='l'?[r.left,r.top+r.height*f]:side=='t'?[r.left+r.width*f,r.top]:[r.left+r.width*f,r.bottom];}}
function sd0(x){{return x.split(':')[0];}}
function off(side,d){{return side=='r'?[d,0]:side=='l'?[-d,0]:side=='t'?[0,-d]:[0,d];}}
for(const [a,b,k,s1,s2] of R){{
 const p=pt(document.getElementById(a),s1), q=pt(document.getElementById(b),s2);
 const o1=off(sd0(s1),90), o2=off(sd0(s2),90);
 const path=document.createElementNS('http://www.w3.org/2000/svg','path');
 path.setAttribute('d',`M${{p[0]}},${{p[1]}} C${{p[0]+o1[0]}},${{p[1]+o1[1]}} ${{q[0]+o2[0]}},${{q[1]+o2[1]}} ${{q[0]}},${{q[1]}}`);
 path.setAttribute('fill','none');path.setAttribute('stroke','#64748B');path.setAttribute('stroke-width','2');
 s.appendChild(path);
 for(const [pp,side,txt] of [[p,sd0(s1),'1'],[q,sd0(s2),'*']]){{const t=document.createElementNS('http://www.w3.org/2000/svg','text');
  const o=off(side,16);t.setAttribute('x',pp[0]+o[0]-4);t.setAttribute('y',pp[1]+o[1]+(side=='b'?10:side=='t'?-2:-6));
  t.setAttribute('class','lbl');t.textContent=txt;s.appendChild(t);}}
}}
</script></body></html>"""


if __name__ == "__main__":
    fuente = AQUI / "diagrama_ER_source.html"
    fuente.write_text(html(), encoding="utf-8")
    png = AQUI / "diagrama_ER_modeloVentas.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                    "--window-size=1600,1180", "--force-device-scale-factor=1.5", fuente.as_uri()],
                   check=True, capture_output=True)
    print("Diagrama:", png)
