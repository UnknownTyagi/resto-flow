from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def receipt_pdf(order):
    """Return the order as PDF bytes."""
    shop = order.restaurant
    styles = getSampleStyleSheet()
    text = lambda value, style='Normal': Paragraph(escape(str(value)), styles[style])

    info = [f'Order RF{order.number}',
            f'Placed: {timezone.localtime(order.created):%d %b %Y, %I:%M %p}',
            f'Type: {order.order_type.replace("_", " ").title()}']
    if order.table_numbers():
        info.append(f'Table: {order.table_numbers()} ({order.pax} people)')
    if order.address:
        info.append(f'Address: {order.address}')
    if order.note:
        info.append(f'Note: {order.note}')
    info.append(f'Payment: {order.payment_status.title()}')

    rows = [['Item', 'Qty', 'Price', 'Amount']]
    for item in order.items.all():
        rows.append([text(item.name_snapshot), item.qty, item.price_snapshot, item.price_snapshot * item.qty])
    rows += [['', '', 'Subtotal', order.subtotal], ['', '', 'Tax', order.tax]]
    if order.discount:
        rows.append(['', '', 'Discount', f'-{order.discount}'])
    rows.append(['', '', f'Total ({shop.currency})', order.total])
    table = Table(rows, colWidths=[240, 50, 100, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (2, -1), (-1, -1), 'Helvetica-Bold'),
        ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
        ('LINEABOVE', (2, -1), (-1, -1), 1, colors.black),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    story = [text(shop.name, 'Title')]
    story += [text(line) for line in (shop.address, shop.phone) if line]
    story += [Spacer(1, 14)] + [text(line) for line in info] + [Spacer(1, 18), table]
    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title=f'Order RF{order.number}').build(story)
    return buffer.getvalue()