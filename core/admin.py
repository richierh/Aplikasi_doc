from django import forms
from django.contrib import admin
from django.core.files.base import ContentFile
from django.utils.safestring import mark_safe
import base64
import uuid

from .models import PIC, Party, Photo, Report, Transporter


# =========================================================
# PIC FORM
# =========================================================

class PICAdminForm(forms.ModelForm):

    signature_data = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
    )

    clear_signature = forms.BooleanField(
        required=False,
        label="Hapus tanda tangan",
    )

    class Meta:
        model = PIC
        fields = (
            "name",
            "signature",
            "signature_data",
            "clear_signature",
        )

    def clean(self):
        cleaned_data = super().clean()

        signature_data = cleaned_data.get(
            "signature_data"
        )

        self.signature_file = None

        if signature_data:

            try:
                header, encoded = signature_data.split(
                    ";base64,",
                    1,
                )

                if not header.startswith(
                    "data:image/"
                ):
                    raise ValueError(
                        "Format signature tidak valid."
                    )

                image_data = base64.b64decode(
                    encoded
                )

                self.signature_file = ContentFile(
                    image_data,
                    name=(
                        f"signature_"
                        f"{uuid.uuid4().hex}.png"
                    ),
                )

            except Exception:
                raise forms.ValidationError(
                    "Tanda tangan tidak valid."
                )

        return cleaned_data

    def save(self, commit=True):

        instance = super().save(
            commit=False
        )

        # Hapus signature
        if self.cleaned_data.get(
            "clear_signature"
        ):

            if instance.signature:
                instance.signature.delete(
                    save=False
                )

            instance.signature = None

        # Signature baru dari canvas
        if self.signature_file:

            if instance.signature:
                instance.signature.delete(
                    save=False
                )

            instance.signature.save(
                self.signature_file.name,
                self.signature_file,
                save=False,
            )

        if commit:
            instance.save()

        return instance

# =========================================================
# PIC ADMIN
# =========================================================

@admin.register(PIC)
class PICAdmin(admin.ModelAdmin):

    form = PICAdminForm

    list_display = (
        "name",
        "signature_preview",
    )

    search_fields = (
        "name",
    )

    ordering = (
        "name",
    )

    fields = (
        "name",
        "signature_canvas",
        "signature_preview",
        "clear_signature",
        "signature_data",
    )

    readonly_fields = (
        "signature_canvas",
        "signature_preview",
    )

    def signature_canvas(self, obj):

        existing_url = ""

        if obj and obj.signature:
            try:
                existing_url = obj.signature.url
            except Exception:
                existing_url = ""

        html = """
        <div style="max-width:520px;">

            <canvas
                id="signature-canvas"
                width="500"
                height="180"
                style="
                    width:500px;
                    max-width:100%;
                    height:180px;
                    border:1px solid #bbb;
                    border-radius:6px;
                    background:#fff;
                    cursor:crosshair;
                    touch-action:none;
                    display:block;
                "
            ></canvas>

            <div style="margin-top:10px;">

                <button
                    type="button"
                    id="signature-clear"
                    class="button"
                >
                    Bersihkan
                </button>

            </div>

            <p
                style="
                    color:#666;
                    font-size:12px;
                    margin-top:8px;
                "
            >
                Tanda tangan dapat dibuat menggunakan
                mouse, touchscreen, atau stylus.
            </p>

        </div>

        <script>
        (function() {

            function initSignatureCanvas() {

                const canvas =
                    document.getElementById(
                        "signature-canvas"
                    );

                const clearButton =
                    document.getElementById(
                        "signature-clear"
                    );

                const hidden =
                    document.getElementById(
                        "id_signature_data"
                    );

                if (!canvas || !hidden) {
                    return;
                }

                const ctx =
                    canvas.getContext("2d");

                ctx.lineWidth = 2;
                ctx.lineCap = "round";
                ctx.lineJoin = "round";
                ctx.strokeStyle = "#000";

                let drawing = false;
                let hasDrawing = false;

                function getPosition(event) {

                    const rect =
                        canvas.getBoundingClientRect();

                    return {
                        x:
                            (event.clientX - rect.left)
                            *
                            (canvas.width / rect.width),

                        y:
                            (event.clientY - rect.top)
                            *
                            (canvas.height / rect.height)
                    };
                }

                canvas.addEventListener(
                    "pointerdown",
                    function(event) {

                        event.preventDefault();

                        drawing = true;
                        hasDrawing = true;

                        const point =
                            getPosition(event);

                        ctx.beginPath();

                        ctx.moveTo(
                            point.x,
                            point.y
                        );

                        canvas.setPointerCapture(
                            event.pointerId
                        );
                    }
                );

                canvas.addEventListener(
                    "pointermove",
                    function(event) {

                        if (!drawing) {
                            return;
                        }

                        event.preventDefault();

                        const point =
                            getPosition(event);

                        ctx.lineTo(
                            point.x,
                            point.y
                        );

                        ctx.stroke();
                    }
                );

                function stopDrawing(event) {

                    drawing = false;

                    try {
                        canvas.releasePointerCapture(
                            event.pointerId
                        );
                    } catch (error) {}
                }

                canvas.addEventListener(
                    "pointerup",
                    stopDrawing
                );

                canvas.addEventListener(
                    "pointercancel",
                    stopDrawing
                );

                clearButton.addEventListener(
                    "click",
                    function() {

                        ctx.clearRect(
                            0,
                            0,
                            canvas.width,
                            canvas.height
                        );

                        hidden.value = "";

                        hasDrawing = false;
                    }
                );

                const existingUrl =
                    "__EXISTING_SIGNATURE__";

                if (existingUrl) {

                    const image =
                        new Image();

                    image.onload =
                        function() {

                            ctx.clearRect(
                                0,
                                0,
                                canvas.width,
                                canvas.height
                            );

                            const scale =
                                Math.min(
                                    canvas.width /
                                        image.width,
                                    canvas.height /
                                        image.height
                                );

                            const width =
                                image.width * scale;

                            const height =
                                image.height * scale;

                            const x =
                                (canvas.width - width) / 2;

                            const y =
                                (canvas.height - height) / 2;

                            ctx.drawImage(
                                image,
                                x,
                                y,
                                width,
                                height
                            );

                            hasDrawing = true;
                        };

                    image.src = existingUrl;
                }

                const form =
                    canvas.closest("form");

                if (form) {

                    form.addEventListener(
                        "submit",
                        function() {

                            if (
                                hasDrawing &&
                                !hidden.value
                            ) {

                                hidden.value =
                                    canvas.toDataURL(
                                        "image/png"
                                    );
                            }
                        }
                    );
                }
            }

            if (
                document.readyState ===
                "loading"
            ) {

                document.addEventListener(
                    "DOMContentLoaded",
                    initSignatureCanvas
                );

            } else {

                initSignatureCanvas();
            }

        })();
        </script>
        """

        # Masukkan URL signature setelah string dibuat.
        html = html.replace(
            "__EXISTING_SIGNATURE__",
            existing_url,
        )

        return mark_safe(html)

    signature_canvas.short_description = (
        "Tanda Tangan"
    )

    def signature_preview(self, obj):

        if not obj.signature:
            return "-"

        return mark_safe(
            f"""
            <img
                src="{obj.signature.url}"
                style="
                    max-width:250px;
                    max-height:100px;
                    border:1px solid #ddd;
                    background:white;
                    padding:5px;
                "
            >
            """
        )

    signature_preview.short_description = (
        "Preview Signature"
    )


# =========================================================
# PHOTO INLINE
# =========================================================

class PhotoInline(admin.TabularInline):

    model = Photo
    extra = 0


# =========================================================
# REPORT
# =========================================================

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "kind",
        "party_name",
        "vehicle_no",
        "date",
        "pic_name",
        "transporter",
        "status",
    )

    list_filter = (
        "kind",
        "plant",
        "status",
    )

    search_fields = (
        "party_name",
        "vehicle_no",
        "no_document",
        "pic_name",
        "transporter__name",
    )

    inlines = [
        PhotoInline,
    ]


# =========================================================
# PARTY
# =========================================================

@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "kind",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "kind",
        "is_active",
    )

    search_fields = (
        "name",
    )

    ordering = (
        "kind",
        "name",
    )

    list_editable = (
        "is_active",
    )


# =========================================================
# TRANSPORTER
# =========================================================

@admin.register(Transporter)
class TransporterAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
    )

    ordering = (
        "name",
    )

    list_editable = (
        "is_active",
    )