import io
import zipfile

from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import models
from django.core.files.base import ContentFile
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods

from .models import (
    CONTAINER_TYPES,
    INBOUND_PHOTO_SLOTS,
    OUTBOUND_PHOTO_SLOTS,
    PIC,
    PLANTS,
    VEHICLE_TYPES,
    Party,
    Photo,
    Report,
    Transporter,
)
from .pdf import build_pdf

DAYS = [
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
]

MONTHS = [
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]


def get_photo_slots(kind):
    if kind == "OUT":
        return OUTBOUND_PHOTO_SLOTS

    if kind == "IN":
        return INBOUND_PHOTO_SLOTS

    return []

def id_date(d):
    return f"{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}"


def err(msg, status=400):
    return JsonResponse({"error": msg}, status=status)


# ---------------------------------------------------------
# SERIALIZERS
# ---------------------------------------------------------
def transporter_dict(t):
    return {
        "id": t.id,
        "name": t.name,
        "is_active": t.is_active,
    }


def pic_dict(p):
    return {
        "id": p.id,
        "name": p.name,
        "signature": p.signature.url if p.signature else "",
    }


def report_dict(r, detail=False):
    d = {
        "id": r.id,
        "kind": r.kind,
        "status": r.status,
        "party_name": r.party_name,
        "date": r.date.isoformat(),
        "date_label": id_date(r.date),
        "no_document": r.no_document,
        "vehicle_type": r.vehicle_type,
        "vehicle_no": r.vehicle_no,
        "no_container": r.no_container,
        "plant": r.plant,
        "pic_id": r.pic_id,
        "pic_name": r.pic_name,
        "filename": r.filename(),
        "photo_count": r.photos.count(),
        "required_photo_count": sum(
            1
            for _, _, required in get_photo_slots(r.kind)
            if required
        ),
        "transporter_id": r.transporter_id,
        "transporter_name": (
            r.transporter.name
            if r.transporter
            else ""
        ),
    }

    if detail:
        d["photos"] = {
            p.slot: {
                "url": p.image.url,
                "captured_at": (
                    p.captured_at.isoformat()
                    if p.captured_at
                    else ""
                ),
            }
            for p in r.photos.all()
        }

    return d


# ---------------------------------------------------------
# PAGE
# ---------------------------------------------------------

@ensure_csrf_cookie
def index(request):
    config = {
        "vehicle_types": VEHICLE_TYPES,
        "container_types": CONTAINER_TYPES,
        "plants": PLANTS,

        "outbound_slots": [
            {
                "n": n,
                "label": label,
                "required": required,
            }
            for n, label, required in OUTBOUND_PHOTO_SLOTS
        ],

        "inbound_slots": [
            {
                "n": n,
                "label": label,
                "required": required,
            }
            for n, label, required in INBOUND_PHOTO_SLOTS
        ],
    }

    return render(
        request,
        "core/index.html",
        {"config": config},
    )

# ---------------------------------------------------------
# MASTER PIC
# ---------------------------------------------------------


# ---------------------------------------------------------
# MASTER CUSTOMER / SUPPLIER
# ---------------------------------------------------------

def party_dict(p):
    return {
        "id": p.id,
        "name": p.name,
        "kind": p.kind,
        "is_active": p.is_active,
    }


@require_http_methods(["GET", "POST"])
def parties(request):

    if request.method == "GET":

        kind = request.GET.get("kind", "CUSTOMER").upper()

        if kind not in ("CUSTOMER", "SUPPLIER"):
            return err("Jenis party tidak valid.")

        return JsonResponse({
            "items": [
                party_dict(p)
                for p in Party.objects.filter(
                    is_active=True,
                ).filter(
                    models.Q(kind=kind) | models.Q(kind="ALL")
                )
            ]
        })

    name = request.POST.get(
        "name",
        ""
    ).strip().upper()

    kind = request.POST.get(
        "kind",
        "CUSTOMER"
    ).upper()

    if kind not in ("CUSTOMER", "SUPPLIER", "ALL"):
        return err("Jenis party tidak valid.")

    if not name:
        return err(
            "Nama customer/supplier wajib diisi."
        )

    if Party.objects.filter(
        name__iexact=name
    ).exists():

        return err(
            "Customer/Supplier tersebut sudah ada."
        )

    p = Party.objects.create(
        name=name,
        kind=kind,
    )

    return JsonResponse(
        party_dict(p),
        status=201,
    )

@require_http_methods(["POST", "DELETE"])
def party_detail(request, pk):

    p = get_object_or_404(
        Party,
        pk=pk,
    )

    if request.method == "DELETE":

        p.is_active = False
        p.save(
            update_fields=["is_active"]
        )

        return JsonResponse({
            "ok": True
        })

    name = request.POST.get(
        "name",
        ""
    ).strip().upper()

    if not name:
        return err(
            "Nama customer/supplier wajib diisi."
        )

    duplicate = Party.objects.filter(
        name__iexact=name
    ).exclude(
        pk=p.pk
    ).exists()

    if duplicate:
        return err(
            "Customer/Supplier tersebut sudah ada."
        )

    p.name = name
    p.save()

    return JsonResponse(
        party_dict(p)
    )

@require_http_methods(["GET", "POST"])
def pics(request):
    if request.method == "GET":
        return JsonResponse({
            "items": [
                pic_dict(p)
                for p in PIC.objects.all()
            ]
        })

    name = request.POST.get("name", "").strip()

    if not name:
        return err("Nama PIC wajib diisi.")

    p = PIC(name=name)

    if request.FILES.get("signature"):
        p.signature = request.FILES["signature"]

    p.save()

    return JsonResponse(
        pic_dict(p),
        status=201,
    )


@require_http_methods(["POST", "DELETE"])
def pic_detail(request, pk):
    p = get_object_or_404(PIC, pk=pk)

    if request.method == "DELETE":
        if p.signature:
            p.signature.delete(save=False)

        p.delete()

        return JsonResponse({"ok": True})

    name = request.POST.get("name", "").strip()

    if not name:
        return err("Nama PIC wajib diisi.")

    p.name = name

    if request.FILES.get("signature"):
        if p.signature:
            p.signature.delete(save=False)

        p.signature = request.FILES["signature"]

    p.save()

    return JsonResponse(pic_dict(p))


# ---------------------------------------------------------
# PDF
# ---------------------------------------------------------

def _regenerate_pdf(r):
    r = (
        Report.objects
        .prefetch_related("photos")
        .select_related(
            "pic",
            "transporter",
        )        .get(pk=r.pk)
         )

    data = build_pdf(r)

    if r.pdf:
        r.pdf.delete(save=False)

    r.pdf.save(
        r.filename(),
        ContentFile(data),
        save=True,
    )


# ---------------------------------------------------------
# SAVE REPORT
# ---------------------------------------------------------

def _save_report(request, r=None):
    f = request.POST

    kind = f.get("kind")
    if kind not in ("OUT", "IN"):
        return err("Jenis transaksi tidak valid.")

    photo_slots = get_photo_slots(kind)

    status = f.get("status", "COMPLETED").upper()

    if status not in ("DRAFT", "COMPLETED"):
        status = "COMPLETED"

    fields = {
        k: f.get(k, "").strip()
        for k in (
            "party_name",
            "date",
            "no_document",
            "vehicle_type",
            "vehicle_no",
            "no_container",
            "plant",
        )
    }

    # Semua data kendaraan uppercase
    fields["vehicle_no"] = (
        fields["vehicle_no"]
        .replace(" ", "")
        .upper()
    )

    fields["no_container"] = (
        fields["no_container"]
        .replace(" ", "")
        .upper()
    )

    # Field transaksi tetap wajib meskipun Draft
    required = [
        "party_name",
        "date",
        "no_document",
        "vehicle_type",
        "vehicle_no",
        "plant",
    ]

    if fields["vehicle_type"] in CONTAINER_TYPES:
        required.append("no_container")
    else:
        fields["no_container"] = ""

    missing = [
        k
        for k in required
        if not fields[k]
    ]

    if missing:
        return err(
            "Field wajib belum lengkap: "
            + ", ".join(missing)
        )

    # Ambil foto existing
    have = set()

    if r:
        have = {
            p.slot
            for p in r.photos.all()
        }

    # Tambahkan foto baru
    for n, _, _ in photo_slots:
        if request.FILES.get(f"photo_{n}"):
            have.add(n)

    # Foto wajib hanya dicek ketika COMPLETED
    if status == "COMPLETED":
        lacking = [
            str(n)
            for n, _, required_photo in photo_slots
            if required_photo and n not in have
        ]

        if lacking:
            return err(
                "Foto wajib belum lengkap "
                "(slot "
                + ", ".join(lacking)
                + ")."
            )

    # Create / update
    r = r or Report()

    r.kind = kind
    r.status = status

    for k, v in fields.items():
        setattr(r, k, v)

    pic = PIC.objects.filter(
        pk=f.get("pic") or 0
    ).first()

    r.pic = pic
    r.pic_name = (
        pic.name
        if pic
        else ""
    )
    transporter = Transporter.objects.filter(
        pk=f.get("transporter") or 0,
        is_active=True,
    ).first()

    if not transporter:
        return err("Jenis transporter wajib dipilih.")

    r.transporter = transporter

    r.save()
    r.refresh_from_db()

    # -----------------------------------------------------
    # SAVE PHOTOS
    # -----------------------------------------------------

    for n, _, _ in photo_slots:
        up = request.FILES.get(
            f"photo_{n}"
        )

        if not up:
            continue

        obj, _ = Photo.objects.get_or_create(
            report=r,
            slot=n,
        )

        if obj.image:
            obj.image.delete(
                save=False
            )

        obj.image = up
        obj.captured_at = timezone.now()

        obj.save()

    # -----------------------------------------------------
    # PDF
    # -----------------------------------------------------

    if r.status == "COMPLETED":
        _regenerate_pdf(r)
    else:
        # Draft tidak perlu PDF final
        if r.pdf:
            r.pdf.delete(save=False)
            r.save(update_fields=["pdf"])

    r.refresh_from_db()

    return JsonResponse(
        report_dict(r)
    )


# ---------------------------------------------------------
# REPORT LIST
# ---------------------------------------------------------

@require_http_methods(["GET", "POST"])
def reports(request):
    if request.method == "POST":
        return _save_report(request)

    qs = Report.objects.all()

    if request.GET.get("kind") in ("OUT", "IN"):
        qs = qs.filter(
            kind=request.GET["kind"]
        )

    return JsonResponse({
        "items": [
            report_dict(r)
            for r in qs
        ],
        "counts": {
            "OUT": Report.objects.filter(
                kind="OUT"
            ).count(),

            "IN": Report.objects.filter(
                kind="IN"
            ).count(),

            "DRAFT": Report.objects.filter(
                status="DRAFT"
            ).count(),

            "COMPLETED": Report.objects.filter(
                status="COMPLETED"
            ).count(),
        },
    })


# ---------------------------------------------------------
# REPORT DETAIL
# ---------------------------------------------------------

@require_http_methods(["GET", "POST", "DELETE"])
def report_detail(request, pk):
    r = get_object_or_404(
        Report,
        pk=pk,
    )

    if request.method == "GET":
        return JsonResponse(
            report_dict(
                r,
                detail=True,
            )
        )

    if request.method == "POST":
        return _save_report(
            request,
            r,
        )

    # DELETE
    for p in r.photos.all():
        p.image.delete(
            save=False
        )

    if r.pdf:
        r.pdf.delete(
            save=False
        )

    r.delete()

    return JsonResponse(
        {"ok": True}
    )


# ---------------------------------------------------------
# PDF
# ---------------------------------------------------------

@require_GET
def report_pdf(request, pk):
    r = get_object_or_404(
        Report,
        pk=pk,
    )

    if r.status != "COMPLETED":
        return err(
            "Dokumen masih berstatus DRAFT.",
            400,
        )

    if not r.pdf:
        _regenerate_pdf(r)
        r.refresh_from_db()

    return FileResponse(
        r.pdf.open("rb"),
        content_type="application/pdf",
        as_attachment=bool(
            request.GET.get("download")
        ),
        filename=r.filename(),
    )


# ---------------------------------------------------------
# ZIP
# ---------------------------------------------------------

@require_GET
def reports_zip(request):
    ids = [
        int(i)
        for i in request.GET.get(
            "ids",
            ""
        ).split(",")
        if i.isdigit()
    ]

    buf = io.BytesIO()

    with zipfile.ZipFile(
        buf,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as z:

        for r in Report.objects.filter(
            pk__in=ids,
            status="COMPLETED",
        ):
            if r.pdf:
                z.write(
                    r.pdf.path,
                    r.filename(),
                )

    resp = HttpResponse(
        buf.getvalue(),
        content_type="application/zip",
    )

    resp["Content-Disposition"] = (
        'attachment; filename="pasukan-reports.zip"'
    )

    return resp


@require_http_methods(["GET", "POST"])
def transporters(request):
    if request.method == "GET":
        return JsonResponse({
            "items": [
                transporter_dict(t)
                for t in Transporter.objects.filter(
                    is_active=True
                )
            ]
        })

    name = request.POST.get("name", "").strip().upper()

    if not name:
        return err("Jenis transporter wajib diisi.")

    if Transporter.objects.filter(
        name__iexact=name
    ).exists():
        return err("Jenis transporter tersebut sudah ada.")

    t = Transporter.objects.create(
        name=name,
    )

    return JsonResponse(
        transporter_dict(t),
        status=201,
    )
@require_http_methods(["POST", "DELETE"])
def transporter_detail(request, pk):
    t = get_object_or_404(
        Transporter,
        pk=pk,
    )

    if request.method == "DELETE":
        t.is_active = False
        t.save(update_fields=["is_active"])

        return JsonResponse({
            "ok": True
        })

    name = request.POST.get(
        "name",
        "",
    ).strip().upper()

    if not name:
        return err(
            "Jenis transporter wajib diisi."
        )

    duplicate = Transporter.objects.filter(
        name__iexact=name
    ).exclude(
        pk=t.pk
    ).exists()

    if duplicate:
        return err(
            "Jenis transporter tersebut sudah ada."
        )

    t.name = name
    t.save()

    return JsonResponse(
        transporter_dict(t)
    )



@require_http_methods(["POST"])
def send_reports_email(request):
    """
    Kirim satu atau beberapa Report COMPLETED
    melalui email dengan PDF sebagai attachment.
    """

    try:
        import json

        data = json.loads(request.body or "{}")

        ids = data.get("ids", [])
        to_email = (data.get("to_email") or "").strip()

    except Exception:
        return JsonResponse(
            {"error": "Data request tidak valid."},
            status=400,
        )

    if not ids:
        return JsonResponse(
            {"error": "Tidak ada dokumen yang dipilih."},
            status=400,
        )

    if not to_email:
        return JsonResponse(
            {"error": "Alamat email tujuan wajib diisi."},
            status=400,
        )

    # Validasi email
    try:
        validate_email(to_email)
    except ValidationError:
        return JsonResponse(
            {"error": "Format alamat email tidak valid."},
            status=400,
        )

    # Pastikan ID berupa integer
    try:
        ids = [int(x) for x in ids]
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "ID dokumen tidak valid."},
            status=400,
        )

    reports = list(
        Report.objects
        .select_related("transporter", "pic")
        .filter(
            id__in=ids,
            status="COMPLETED",
        )
        .order_by("-created_at")
    )

    if not reports:
        return JsonResponse(
            {
                "error": (
                    "Tidak ada dokumen COMPLETED "
                    "yang dapat dikirim."
                )
            },
            status=400,
        )

    # -------------------------------------------------
    # SUBJECT
    # -------------------------------------------------

    first = reports[0]

    transaction_name = (
        "OUTBOUND"
        if first.kind == "OUT"
        else "INBOUND"
    )

    subject = (
        f"{transaction_name} - "
        f"{first.party_name}"
    )

    # -------------------------------------------------
    # BODY EMAIL
    # -------------------------------------------------

    lines = [
        "Hi Team Warehouse,",
        "",
        (
            "Berikut dokumentasi "
            f"{'pengiriman' if first.kind == 'OUT' else 'penerimaan'} "
            f"{first.date.strftime('%d/%m/%Y')} :"
        ),
        "",
    ]

    for report in reports:

        if report.kind == "OUT":
            party_label = "Customer Name"
        else:
            party_label = "Supplier Name"

    lines.extend(
        [
            f"{party_label} : {report.party_name}",
            f"Nopol : {report.vehicle_no}",
            f"No Container : {report.no_container or '-'}",
            f"No Document : {report.no_document}",
            f"Transporter : {report.transporter.name if report.transporter else '-'}",
            "",
        ]
    )
    pic_names = [
        r.pic_name
        for r in reports
        if r.pic_name
    ]

    pic_name = (
        pic_names[0].upper()
        if pic_names
        else ""
    )

    lines.extend(
        [
            "Demikian informasi yang dapat kami sampaikan.",
            "",
            pic_name,
            "",
            "Thank you",
        ]
    )

    body = "\n".join(lines)

    # -------------------------------------------------
    # EMAIL
    # -------------------------------------------------

    email = EmailMessage(
        subject=subject,
        body=body,
        from_email=None,
        to=[to_email],
    )

    attached_count = 0

    for report in reports:

        if not report.pdf:
            continue

        try:
            report.pdf.open("rb")

            pdf_data = report.pdf.read()

            report.pdf.close()

        except Exception:
            continue

        filename = report.filename()

        email.attach(
            filename,
            pdf_data,
            "application/pdf",
        )

        attached_count += 1

    if attached_count == 0:
        return JsonResponse(
            {
                "error": (
                    "Tidak ada PDF yang dapat "
                    "dilampirkan."
                )
            },
            status=400,
        )

    try:

        email.send(
            fail_silently=False
        )

    except Exception as e:

        return JsonResponse(
            {
                "error": (
                    "Email gagal dikirim: "
                    f"{str(e)}"
                )
            },
            status=500,
        )

    return JsonResponse(
        {
            "ok": True,
            "message": (
                f"Email berhasil dikirim ke "
                f"{to_email}."
            ),
            "to": to_email,
            "attachments": attached_count,
        }
    )