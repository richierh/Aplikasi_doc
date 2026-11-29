"""Generator PDF laporan dokumentasi gudang."""

from django.conf import settings

from io import BytesIO
import os

from PIL import Image as PILImage, ImageOps

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .models import get_photo_slots


# =========================================================
# COLORS
# =========================================================

NAVY = colors.HexColor("#375363")
GREY = colors.HexColor("#4d5b65")


# =========================================================
# LAYOUT
# =========================================================

COLS = 4

CELL_W = 45 * mm

IMG_W = 30 * mm
IMG_H = 40 * mm

# Ukuran logo
LOGO_W = 23 * mm
LOGO_H = 23 * mm


# =========================================================
# STYLES
# =========================================================

st_company = ParagraphStyle(
    "c",
    fontName="Helvetica-Bold",
    fontSize=10,
    textColor=NAVY,
)

st_title = ParagraphStyle(
    "t",
    fontName="Helvetica-Bold",
    fontSize=13,
    textColor=NAVY,
    spaceAfter=0,
)

st_info = ParagraphStyle(
    "i",
    fontName="Helvetica",
    fontSize=8,
    leading=10,
)

st_cap = ParagraphStyle(
    "cap",
    fontName="Helvetica",
    fontSize=6.5,
    leading=8,
    alignment=1,
    textColor=GREY,
)

st_photo_time = ParagraphStyle(
    "photo_time",
    fontName="Helvetica",
    fontSize=5.8,
    leading=7,
    alignment=1,
    textColor=GREY,
)

st_sign = ParagraphStyle(
    "s",
    fontName="Helvetica",
    fontSize=8,
    alignment=1,
)

st_signb = ParagraphStyle(
    "sb",
    fontName="Helvetica-Bold",
    fontSize=8.5,
    alignment=1,
)


# =========================================================
# IMAGE FIT
# =========================================================

def _fit(
    path_or_file,
    max_w,
    max_h,
    flatten_alpha=False,
):
    """
    Resize gambar ke ukuran frame PDF.

    Foto akan dibuat menjadi 900 x 675 sehingga
    sesuai dengan rasio frame 4:3.
    """

    im = PILImage.open(
        path_or_file
    )

    # Koreksi orientasi berdasarkan EXIF
    im = ImageOps.exif_transpose(
        im
    )

    # Jika gambar memiliki alpha/transparency
    if flatten_alpha:
        im = im.convert(
            "RGBA"
        )

        bg = PILImage.new(
            "RGBA",
            im.size,
            (255, 255, 255, 255),
        )

        im = PILImage.alpha_composite(
            bg,
            im,
        )

    # Pastikan RGB
    im = im.convert(
        "RGB"
    )

    # =====================================================
    # RESIZE MENGIKUTI RASIO FRAME
    # =====================================================

    target_w = 900
    target_h = 675

    im = im.resize(
        (
            target_w,
            target_h,
        ),
        PILImage.Resampling.LANCZOS,
    )

    # =====================================================
    # SIMPAN KE MEMORY
    # =====================================================

    buf = BytesIO()

    im.save(
        buf,
        "JPEG",
        quality=85,
        optimize=True,
    )

    buf.seek(0)

    # =====================================================
    # REPORTLAB IMAGE
    # =====================================================

    out = Image(
        buf,
        width=max_w,
        height=max_h,
    )

    out.hAlign = "CENTER"

    return out


# =========================================================
# PHOTO CAPTION
# =========================================================

def _photo_caption(
    slot,
    label,
    captured_at,
):
    items = [
        Paragraph(
            f"<b>{slot}. {label}</b>",
            st_cap,
        )
    ]

    if captured_at:
        time_text = (
            captured_at
            .astimezone()
            .strftime(
                "%d/%m/%Y %H:%M:%S"
            )
        )

        items.append(
            Paragraph(
                time_text,
                st_photo_time,
            )
        )

    return items


# =========================================================
# BUILD PDF
# =========================================================

def build_pdf(report):

    buf = BytesIO()

    # =====================================================
    # DOCUMENT
    # =====================================================

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,

        leftMargin=15 * mm,
        rightMargin=15 * mm,

        topMargin=14 * mm,
        bottomMargin=14 * mm,

        title=report.filename(),
    )

    # =====================================================
    # TRANSACTION TYPE
    # =====================================================

    is_out = (
        report.kind == "OUT"
    )

    label_party = (
        "Customer Name"
        if is_out
        else "Supplier Name"
    )

    trx = (
        "Outbound"
        if is_out
        else "Inbound"
    )

    # Helper Paragraph
    P = lambda t: Paragraph(
        t,
        st_info,
    )

    # =====================================================
    # LOGO
    # =====================================================

    logo_path = os.path.join(
        settings.BASE_DIR,
        "media",
        "logo.png",
    )

    logo = None

    if os.path.exists(
        logo_path
    ):
        try:
            logo = Image(
                logo_path,
                width=LOGO_W,
                height=LOGO_H,
            )

            logo.hAlign = "RIGHT"

        except Exception:
            logo = None

    # =====================================================
    # REPORT TITLE
    # =====================================================

 # =====================================================
# REPORT TITLE
# =====================================================

    title = Paragraph(
        f"Report Documentation Warehouse "
        f"{trx} Activity",
        st_title,
    )


    # =====================================================
    # HEADER
    # =====================================================

    header_left = [
        Paragraph(
            "PT. DUNIA KIMIA JAYA",
            st_company,
        ),

        Spacer(
            1,
            2 * mm,
        ),

        title,
    ]


    header = Table(
        [
            [
                header_left,
                logo or "",
            ]
        ],

        colWidths=[
            150 * mm,
            22 * mm,
        ],
    )


    header.setStyle(
        TableStyle(
            [

                # =================================================
                # KIRI
                # =================================================

                (
                    "VALIGN",
                    (0, 0),
                    (0, 0),
                    "TOP",
                ),

                (
                    "ALIGN",
                    (0, 0),
                    (0, 0),
                    "LEFT",
                ),

                # =================================================
                # KANAN / LOGO
                # =================================================

                (
                    "VALIGN",
                    (1, 0),
                    (1, 0),
                    "TOP",
                ),

                (
                    "ALIGN",
                    (1, 0),
                    (1, 0),
                    "RIGHT",
                ),

                # =================================================
                # PADDING
                # =================================================

                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    0,
                ),

                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    0,
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    0,
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    0,
                ),
            ]
        )
    )


    # =====================================================
    # STORY
    # =====================================================


    story = [
        header,

        Spacer(
            1,
            .5 * mm,
        ),
    ]

    # =====================================================
    # REPORT INFORMATION
    # =====================================================

    rows = [

        (
            label_party,
            report.party_name,
            "Transaction",
            trx,
        ),

        (
            "Receipt Date",
            f"{report.date:%d %b %Y}",
            "Vehicle Type",
            report.vehicle_type,
        ),

        (
            "No Document",
            report.no_document,
            "Vehicle No",
            report.vehicle_no,
        ),

        (
            "Plant",
            report.plant,
            "Container No",
            report.no_container or "-",
        ),

        (
            "Jenis Transporter",
            (
                report.transporter.name
                if report.transporter
                else "-"
            ),
            "PIC Warehouse",
            report.pic_name or "-",
        ),
    ]

    # =====================================================
    # INFO TABLE
    # =====================================================

    info = Table(
        [
            [
                P(a),
                P(f": {b}"),
                P(c),
                P(f": {d}"),
            ]

            for a, b, c, d in rows
        ],

        colWidths=[
            28 * mm,
            62 * mm,
            26 * mm,
            64 * mm,
        ],
    )

    info.setStyle(
        TableStyle(
            [

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    1.5,
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    1.5,
                ),

                (
                    "LINEABOVE",
                    (0, 0),
                    (-1, 0),
                    0.6,
                    colors.black,
                ),

                (
                    "LINEBELOW",
                    (0, -1),
                    (-1, -1),
                    0.6,
                    colors.black,
                ),
            ]
        )
    )

    story += [
        info,

        Spacer(
            1,
            5 * mm,
        ),
    ]

    # =====================================================
    # PHOTOS
    # =====================================================

    photos = {
        p.slot: p
        for p in report.photos.all()
    }

    cells = []

    photo_slots = get_photo_slots(
        report.kind
    )

    for slot, label, required in photo_slots:

        p = photos.get(
            slot
        )

        content = []

        # =================================================
        # FOTO
        # =================================================

        if p:

            try:

                body = _fit(
                    p.image.path,
                    IMG_W,
                    IMG_H,
                )

                content.append(
                    body
                )

            except Exception:

                content.append(
                    Paragraph(
                        "(foto rusak)",
                        st_cap,
                    )
                )

        else:

            content.append(
                Paragraph(
                    "-",
                    st_cap,
                )
            )

        # =================================================
        # JARAK FOTO KE CAPTION
        # =================================================

        content.append(
            Spacer(
                1,
                1.5 * mm,
            )
        )

        # =================================================
        # CAPTION + TIMESTAMP
        # =================================================

        content.extend(
            _photo_caption(
                slot,
                label,
                (
                    p.captured_at
                    if p
                    else None
                ),
            )
        )

        cells.append(
            content
        )

    # =====================================================
    # PHOTO GRID
    # =====================================================

    grid = [
        cells[i:i + COLS]
        for i in range(
            0,
            len(cells),
            COLS,
        )
    ]

    # Isi cell kosong pada baris terakhir
    for row in grid:

        row += [""] * (
            COLS - len(row)
        )

    # =====================================================
    # PHOTO TABLE
    # =====================================================

    t = Table(
        grid,

        colWidths=[
            CELL_W
        ] * COLS,
    )

    t.setStyle(
        TableStyle(
            [

                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor(
                        "#d0d7dc"
                    ),
                ),

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),

                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER",
                ),

                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    3,
                ),

                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    3,
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    3,
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    3,
                ),
            ]
        )
    )

    story += [
        t,

        Spacer(
            1,
            8 * mm,
        ),
    ]

    # =====================================================
    # SIGNATURE
    # =====================================================

    sign_cells = []

    sig = None

    if (
        report.pic
        and report.pic.signature
    ):

        try:

            sig = _fit(
                report.pic.signature.path,
                40 * mm,
                18 * mm,
                flatten_alpha=True,
            )

        except Exception:

            sig = None

    # =====================================================
    # PREPARED BY
    # =====================================================

    sign_cells.append(
        [
            Paragraph(
                "Prepared by,",
                st_sign,
            )
        ]
    )

    # =====================================================
    # SIGNATURE IMAGE
    # =====================================================

    sign_cells.append(
        [
            sig or Spacer(
                1,
                18 * mm,
            )
        ]
    )

    # =====================================================
    # NAME
    # =====================================================

    sign_cells.append(
        [
            Paragraph(
                (
                    f"<u>"
                    f"{report.pic_name or '..............'}"
                    f"</u>"
                ),
                st_signb,
            )
        ]
    )

    # =====================================================
    # POSITION
    # =====================================================

    sign_cells.append(
        [
            Paragraph(
                "PIC Warehouse",
                st_sign,
            )
        ]
    )

    # =====================================================
    # SIGNATURE TABLE
    # =====================================================

    sign = Table(
        sign_cells,

        colWidths=[
            55 * mm
        ],
    )

    # =====================================================
    # OUTER SIGNATURE POSITION
    # =====================================================

    outer = Table(
        [
            [
                "",
                sign,
            ]
        ],

        colWidths=[
            125 * mm,
            55 * mm,
        ],
    )

    story.append(
        outer
    )

    # =====================================================
    # BUILD
    # =====================================================

    doc.build(
        story
    )

    return buf.getvalue()