from django.db import models


VEHICLE_TYPES = [
    "GRANMAX",
    "CDE",
    "TRUCK BAK TERBUKA",
    "CDD",
    "CDDL",
    "FUSO",
    "WINGBOX",
    "CONTAINER 20FT",
    "CONTAINER 40FT",
]

CONTAINER_TYPES = ["CONTAINER 20FT", "CONTAINER 40FT"]

PLANTS = ["CIKARANG", "CIBITUNG", "GRESIK"]


# # (nomor slot, label, wajib?)
# PHOTO_SLOTS = [
#     (1, "Foto Tampak Depan", True),
#     (2, "Depan Sisi Kiri", True),
#     (3, "Depan Sisi Kanan", True),
#     (4, "Segel", False),
#     (5, "Foto Tampak Belakang Sebelum Dibuka", True),
#     (6, "Foto Tampak Belakang Setelah Dibongkar", True),
#     (7, "Kondisi Lantai / Dalam", False),
#     (8, "Foto Barang 1", False),
#     (9, "Foto Barang 2", False),
#     (10, "Foto Barang 3", False),
#     (11, "Foto Barang 4", False),
#     (12, "Foto Barang 5", False),
# ]

# SLOT_LABELS = {n: label for n, label, _ in PHOTO_SLOTS}

# (nomor slot, label, wajib?)

OUTBOUND_PHOTO_SLOTS = [
    (1, "FOTO TAMPAK DEPAN", True),
    (2, "DEPAN SISI KIRI", True),
    (3, "DEPAN SISI KANAN", True),
    (4, "Foto Tampak Belakang Sebelum Muat", True),
    (5, "Product 1", False),
    (6, "Product 2", False),
    (7, "Product 3", False),
    (8, "Product 4", False),
    (9, "Product 5", False),
    (10, "Product 6", False),
    # (11, "Lantai Truck", False),
    (11, "Foto Setelah Muat", True),
    (12, "Segel (Jika Ada)", False),
]


INBOUND_PHOTO_SLOTS = [
    (1, "FOTO TAMPAK DEPAN", True),
    (2, "DEPAN SISI KIRI", True),
    (3, "DEPAN SISI KANAN", True),
    (4, "Segel (Jika Ada)", False),
    (5, "Tampak Belakang Sebelum Bongkar", True),
    (6, "Product 1", False),
    (7, "Product 2", False),
    (8, "Product 3", False),
    (9, "Product 4", False),
    (10, "Product 5", False),
    (11, "Product 6", False),
    (12, "Setelah Bongkar", True),
]


PHOTO_SLOTS = {
    "OUT": OUTBOUND_PHOTO_SLOTS,
    "IN": INBOUND_PHOTO_SLOTS,
}


def get_photo_slots(kind):
    return PHOTO_SLOTS.get(kind, [])


class Customer(models.Model):
    name = models.CharField(max_length=255, unique=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Transporter(models.Model):
    name = models.CharField(
        max_length=255,
        unique=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Transporter"
        verbose_name_plural = "Transporter"

    def __str__(self):
        return self.name


class Party(models.Model):
    KIND_CHOICES = (
        ("CUSTOMER", "Customer"),
        ("SUPPLIER", "Supplier"),
        ("ALL", "All"),
    )

    name = models.CharField(
        max_length=255,
        unique=True,
    )

    kind = models.CharField(
        max_length=10,
        choices=KIND_CHOICES,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Customer Name"
        verbose_name_plural = "Customer Name"

    def __str__(self):
        return self.name


class PIC(models.Model):
    name = models.CharField(max_length=100)
    signature = models.ImageField(upload_to="signatures/", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Report(models.Model):
    KINDS = [
        ("OUT", "Outbound"),
        ("IN", "Inbound"),
    ]

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("COMPLETED", "Completed"),
    ]

    kind = models.CharField(max_length=3, choices=KINDS)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="DRAFT",
        db_index=True,
    )

    party_name = models.CharField(
        "Customer / Supplier",
        max_length=150,
    )
    transporter = models.ForeignKey(
        Transporter,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    date = models.DateField()

    no_document = models.CharField(
        max_length=60,
    )

    vehicle_type = models.CharField(
        max_length=40,
    )

    vehicle_no = models.CharField(
        max_length=20,
    )

    no_container = models.CharField(
        max_length=30,
        blank=True,
    )

    plant = models.CharField(
        max_length=40,
    )

    pic = models.ForeignKey(
        PIC,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    pic_name = models.CharField(
        max_length=100,
        blank=True,
    )

    pdf = models.FileField(
        upload_to="pdf/",
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

    def filename(self):
        return f"{self.kind}-{self.vehicle_no}-{self.date:%d%m%y}.pdf"

    def __str__(self):
        return self.filename()


class Photo(models.Model):
    report = models.ForeignKey(
        Report,
        related_name="photos",
        on_delete=models.CASCADE,
    )

    slot = models.PositiveSmallIntegerField()

    image = models.ImageField(
        upload_to="photos/",
    )

    captured_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        unique_together = ("report", "slot")
        ordering = ["slot"]

    def __str__(self):
        return f"{self.report_id} - {self.slot}"
