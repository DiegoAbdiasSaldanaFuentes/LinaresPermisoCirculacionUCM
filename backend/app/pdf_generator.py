from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


def _fmt_clp(monto: int) -> str:
    return f"${monto:,}".replace(",", ".")


def generar_comprobante_pdf(
    comprobante,
    compra,
    cliente,
    municipalidad,
    detalles_vehiculos: list[dict],
) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    primary = colors.HexColor("#1B365D")
    accent = colors.HexColor("#2E6B9E")
    light_bg = colors.HexColor("#F4F7FA")
    border_gray = colors.HexColor("#CBD5E1")
    text_dark = colors.HexColor("#1E293B")
    text_muted = colors.HexColor("#64748B")

    # Encabezado institucional
    c.setFillColor(primary)
    c.rect(0, height - 1.35 * inch, width, 1.35 * inch, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(0.65 * inch, height - 0.55 * inch, municipalidad.nombre.upper())

    c.setFont("Helvetica", 9.5)
    c.drawString(
        0.65 * inch,
        height - 0.80 * inch,
        f"{municipalidad.direccion}  |  Tel: {municipalidad.telefono}",
    )
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(0.65 * inch, height - 1.02 * inch, f'"{municipalidad.lema}"')

    # Caja de folio y estado
    c.setFillColor(accent)
    c.roundRect(width - 2.55 * inch, height - 1.15 * inch, 1.90 * inch, 0.80 * inch, 6, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(width - 2.42 * inch, height - 0.53 * inch, "COMPROBANTE DE PAGO")
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(width - 2.42 * inch, height - 0.74 * inch, comprobante.folio)
    c.setFont("Helvetica", 8.5)
    c.drawString(width - 2.42 * inch, height - 0.95 * inch, f"Período: {compra.periodo}")

    y = height - 1.65 * inch

    # Título sección contribuyente
    c.setFillColor(text_dark)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.65 * inch, y, "DATOS DEL CONTRIBUYENTE Y COMPRA")
    c.setStrokeColor(border_gray)
    c.line(0.65 * inch, y - 0.08 * inch, width - 0.65 * inch, y - 0.08 * inch)

    y -= 0.30 * inch
    fecha_str = (
        comprobante.fecha_pago.strftime("%d/%m/%Y %H:%M")
        if comprobante.fecha_pago
        else "-"
    )
    cuota_label = (
        "Pago Total"
        if comprobante.numero_cuota == 0
        else f"Cuota {comprobante.numero_cuota} de 2"
    )

    info_pairs = [
        ("Contribuyente:", cliente.nombre, "RUT:", cliente.rut),
        ("Correo:", cliente.correo, "Teléfono:", cliente.telefono or "No registrado"),
        ("Modalidad:", compra.modalidad, "Detalle Pago:", cuota_label),
        ("Fecha Emisión:", fecha_str, "Estado Compra:", compra.estado),
    ]

    for left_k, left_v, right_k, right_v in info_pairs:
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(text_muted)
        c.drawString(0.65 * inch, y, left_k)
        c.setFont("Helvetica", 9.5)
        c.setFillColor(text_dark)
        c.drawString(1.65 * inch, y, str(left_v))

        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(text_muted)
        c.drawString(4.15 * inch, y, right_k)
        c.setFont("Helvetica", 9.5)
        c.setFillColor(text_dark)
        c.drawString(5.20 * inch, y, str(right_v))
        y -= 0.24 * inch

    # Tabla de vehículos incluidos
    y -= 0.20 * inch
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(text_dark)
    c.drawString(0.65 * inch, y, "VEHÍCULOS INCLUIDOS EN EL PERMISO")
    y -= 0.16 * inch

    col_x = [0.65 * inch, 1.55 * inch, 3.35 * inch, 4.55 * inch, 5.60 * inch, 6.65 * inch]
    headers = ["Patente", "Vehículo", "Tipo", "Base", "Cargos", "Total"]

    c.setFillColor(primary)
    c.rect(0.65 * inch, y - 0.22 * inch, width - 1.30 * inch, 0.26 * inch, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    for idx, h_text in enumerate(headers):
        c.drawString(col_x[idx] + 0.05 * inch, y - 0.13 * inch, h_text)

    y -= 0.22 * inch
    c.setFont("Helvetica", 8.5)
    for idx, item in enumerate(detalles_vehiculos):
        y -= 0.24 * inch
        if y < 2.2 * inch:
            c.showPage()
            y = height - 1.0 * inch

        if idx % 2 == 0:
            c.setFillColor(light_bg)
            c.rect(0.65 * inch, y - 0.06 * inch, width - 1.30 * inch, 0.22 * inch, fill=1, stroke=0)

        c.setFillColor(text_dark)
        veh_desc = f"{item.get('marca', '')} {item.get('modelo', '')} ({item.get('anio', '')})".strip()
        row_vals = [
            item.get("patente", ""),
            veh_desc,
            item.get("tipo", ""),
            _fmt_clp(int(item.get("valor_base", 0))),
            _fmt_clp(int(item.get("cargos", 0))),
            _fmt_clp(int(item.get("total", 0))),
        ]
        for c_idx, val in enumerate(row_vals):
            c.drawString(col_x[c_idx] + 0.05 * inch, y, str(val))

    # Resumen financiero
    y -= 0.45 * inch
    c.setStrokeColor(border_gray)
    c.line(0.65 * inch, y + 0.15 * inch, width - 0.65 * inch, y + 0.15 * inch)

    resumen_rows = [
        ("Monto Pagado en este Comprobante:", _fmt_clp(int(comprobante.monto_pagado))),
        ("Total Pagado Acumulado Compra:", _fmt_clp(int(compra.monto_pagado))),
        ("Saldo Pendiente:", _fmt_clp(int(compra.saldo_pendiente))),
        ("Monto Total Permiso:", _fmt_clp(int(compra.monto_total))),
    ]

    for label, val in resumen_rows:
        c.setFont("Helvetica-Bold", 9.5)
        c.setFillColor(text_dark)
        c.drawRightString(6.35 * inch, y, label)
        c.drawRightString(width - 0.65 * inch, y, val)
        y -= 0.24 * inch

    # Pie de página
    c.setStrokeColor(border_gray)
    c.line(0.65 * inch, 0.95 * inch, width - 0.65 * inch, 0.95 * inch)
    c.setFont("Helvetica", 8)
    c.setFillColor(text_muted)
    c.drawString(
        0.65 * inch,
        0.75 * inch,
        f"Registrado por: {comprobante.usuario_registro}  |  Sistema de Permisos de Circulación - Linares",
    )
    c.drawString(
        0.65 * inch,
        0.58 * inch,
        "Documento generado electrónicamente para fines del sistema municipal.",
    )

    c.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
