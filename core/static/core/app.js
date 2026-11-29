(() => {

const CFG = JSON.parse(
    document.getElementById("config").textContent
);

CFG.slots = CFG.outbound_slots;

const $ = (s, r = document) =>
    r.querySelector(s);

const $$ = (s, r = document) =>
    [...r.querySelectorAll(s)];

const csrf = () =>
    (
        document.cookie.match(
            /csrftoken=([^;]+)/
        ) || []
    )[1] || "";


const S = {
    kind: "OUT",
    histKind: "OUT",
    transporterId: null,
    transporters: [],

    files: {},
    existing: {},

    editingId: null,

    pics: [],
    selected: new Set(),
    reports: [],

    cameraStream: null,
    cameraFacing: "environment",
    cameraSlot: null,
    sourceSlot: null,
};


// =====================================================
// UTIL
// =====================================================

function toast(msg, bad = false) {

    const t = $("#toast");

    t.textContent = msg;

    t.className = bad
        ? "err"
        : "";

    t.hidden = false;

    clearTimeout(
        toast.t
    );

    toast.t = setTimeout(
        () => (
            t.hidden = true
        ),
        3200
    );
}


function busy(on, txt) {

    $("#loading").hidden = !on;

    if (txt) {
        $("#loadingText").textContent =
            txt;
    }
}


async function api(url, opts = {}) {

    opts.headers = {
        "X-CSRFToken": csrf(),
        ...(opts.headers || {}),
    };

    const r = await fetch(
        url,
        opts
    );

    const j = await r
        .json()
        .catch(() => ({}));

    if (!r.ok) {
        throw new Error(
            j.error ||
            "Terjadi kesalahan (" +
            r.status +
            ")"
        );
    }

    return j;
}


async function compress(
    file,
    max = 1600,
    q = 0.78
) {

    try {

        const bmp =
            await createImageBitmap(
                file,
                {
                    imageOrientation:
                        "from-image",
                }
            );

        const s = Math.min(
            1,
            max /
                Math.max(
                    bmp.width,
                    bmp.height
                )
        );

        const c =
            document.createElement(
                "canvas"
            );

        c.width =
            Math.round(
                bmp.width * s
            );

        c.height =
            Math.round(
                bmp.height * s
            );

        c.getContext("2d")
            .drawImage(
                bmp,
                0,
                0,
                c.width,
                c.height
            );

        const blob =
            await new Promise(
                resolve =>
                    c.toBlob(
                        resolve,
                        "image/jpeg",
                        q
                    )
            );

        return new File(
            [blob],
            "foto.jpg",
            {
                type:
                    "image/jpeg",
            }
        );

    } catch {

        return file;

    }
}


const esc = s =>
    String(s ?? "")
        .replace(
            /[&<>"']/g,
            c =>
                ({
                    "&": "&amp;",
                    "<": "&lt;",
                    ">": "&gt;",
                    '"': "&quot;",
                    "'": "&#39;",
                }[c])
        );


const today = () => {

    const d = new Date();

    d.setMinutes(
        d.getMinutes() -
        d.getTimezoneOffset()
    );

    return d
        .toISOString()
        .slice(0, 10);
};


function formatDateTime(date = new Date()) {

    const pad = n =>
        String(n).padStart(2, "0");

    return (
        pad(date.getDate()) +
        "/" +
        pad(date.getMonth() + 1) +
        "/" +
        date.getFullYear() +
        " " +
        pad(date.getHours()) +
        ":" +
        pad(date.getMinutes()) +
        ":" +
        pad(date.getSeconds())
    );
}


// =====================================================
// AUTO DRAFT LOCAL STORAGE
// =====================================================

const LOCAL_DRAFT_KEY = "pasukan_apps_auto_draft";

let restoringLocalDraft = false;


function fileToDataURL(file) {

    return new Promise(
        (resolve, reject) => {

            const reader =
                new FileReader();

            reader.onload =
                () => resolve(
                    reader.result
                );

            reader.onerror =
                () =>
                    reject(
                        new Error(
                            "Gagal menyimpan foto."
                        )
                    );

            reader.readAsDataURL(file);

        }
    );

}


function dataURLToFile(
    dataURL,
    filename = "foto.jpg"
) {

    const parts =
        dataURL.split(",");

    const mime =
        parts[0]
            .match(
                /:(.*?);/
            )?.[1] ||
        "image/jpeg";

    const binary =
        atob(parts[1]);

    const bytes =
        new Uint8Array(
            binary.length
        );

    for (
        let i = 0;
        i < binary.length;
        i++
    ) {
        bytes[i] =
            binary.charCodeAt(i);
    }

    return new File(
        [bytes],
        filename,
        {
            type: mime
        }
    );

}


async function saveLocalDraft() {

    if (restoringLocalDraft)
        return;


    try {

        const photos = {};


        for (
            const [slot, file]
            of Object.entries(S.files)
        ) {

            if (!file)
                continue;


            photos[slot] =
                await fileToDataURL(
                    file
                );

        }


        const draft = {

            version: 1,

            savedAt:
                new Date().toISOString(),

            kind:
                S.kind,

            form: {

                party_name:
                    $("#party_name").value,

                date:
                    $("#date").value,

                no_document:
                    $("#no_document").value,

                vehicle_type:
                    $("#vehicle_type").value,

                vehicle_no:
                    $("#vehicle_no").value,

                no_container:
                    $("#no_container").value,

                plant:
                    $("#plant").value,

                pic:
                    $("#pic").value,

                transporter:
                    $("#transporter").value,

            },

            transporterId:
                S.transporterId,

            photos:

                photos,

        };


        localStorage.setItem(
            LOCAL_DRAFT_KEY,
            JSON.stringify(
                draft
            )
        );


    } catch (e) {

        console.warn(
            "Gagal menyimpan auto draft:",
            e
        );

    }

}


async function restoreLocalDraft() {

    const raw =
        localStorage.getItem(
            LOCAL_DRAFT_KEY
        );


    if (!raw)
        return false;


    try {

        const draft =
            JSON.parse(
                raw
            );


        if (
            !draft ||
            !draft.form
        ) {
            return false;
        }


        restoringLocalDraft = true;


        // ---------------------------------------------
        // KIND
        // ---------------------------------------------

        if (
            draft.kind === "IN" ||
            draft.kind === "OUT"
        ) {

            setKind(
                draft.kind
            );

        }


        // ---------------------------------------------
        // FORM
        // ---------------------------------------------

        const form =
            draft.form;


        $("#party_name")
            .value =
            form.party_name ||
            "";

        $("#date")
            .value =
            form.date ||
            today();

        $("#no_document")
            .value =
            form.no_document ||
            "";

        $("#vehicle_type")
            .value =
            form.vehicle_type ||
            CFG.vehicle_types[0];

        $("#vehicle_type")
            .onchange();

        $("#vehicle_no")
            .value =
            form.vehicle_no ||
            "";

        $("#no_container")
            .value =
            form.no_container ||
            "";

        $("#plant")
            .value =
            form.plant ||
            CFG.plants[0];

        $("#pic")
            .value =
            form.pic ||
            "";

        $("#transporter")
            .value =
            form.transporter ||
            "";


        S.transporterId =
            draft.transporterId ||
            null;


        // ---------------------------------------------
        // PHOTOS
        // ---------------------------------------------

        S.files = {};


        if (
            draft.photos &&
            typeof draft.photos ===
                "object"
        ) {

            for (
                const [slot, dataURL]
                of Object.entries(
                    draft.photos
                )
            ) {

                if (!dataURL)
                    continue;


                try {

                    S.files[slot] =
                        dataURLToFile(
                            dataURL,
                            `foto-${slot}.jpg`
                        );

                } catch (e) {

                    console.warn(
                        "Foto draft gagal dipulihkan:",
                        slot,
                        e
                    );

                }

            }

        }


        renderPhotos();


        restoringLocalDraft = false;


        return true;


    } catch (e) {

        restoringLocalDraft = false;


        console.warn(
            "Draft lokal rusak:",
            e
        );


        localStorage.removeItem(
            LOCAL_DRAFT_KEY
        );


        return false;

    }

}


function clearLocalDraft() {

    localStorage.removeItem(
        LOCAL_DRAFT_KEY
    );

}

// =====================================================
// UPPERCASE SEMUA INPUT TEXT
// =====================================================

document.addEventListener(
    "input",
    e => {

        const el = e.target;

        if (
            el.tagName === "INPUT" &&
            el.type === "text"
        ) {
            const pos =
                el.selectionStart;

            el.value =
                el.value.toUpperCase();

            try {
                el.setSelectionRange(
                    pos,
                    pos
                );
            } catch {}
        }

    }
);

// =====================================================
// AUTO SAVE DRAFT SAAT FORM BERUBAH
// =====================================================

let autoDraftTimer = null;


function scheduleAutoDraft() {

    clearTimeout(
        autoDraftTimer
    );


    autoDraftTimer =
        setTimeout(
            () => {

                saveLocalDraft();

            },
            500
        );

}


document.addEventListener(
    "input",
    e => {

        if (
            e.target.matches(
                "#party_name, #date, #no_document, #vehicle_type, #vehicle_no, #no_container, #plant, #pic, #transporter"
            )
        ) {

            scheduleAutoDraft();

        }

    }
);


document.addEventListener(
    "change",
    e => {

        if (
            e.target.matches(
                "#date, #vehicle_type, #plant, #pic"
            )
        ) {

            scheduleAutoDraft();

        }

    }
);
// =====================================================
// TABS
// =====================================================

function showTab(name) {

    $$(".tab").forEach(
        b =>
            b.classList.toggle(
                "on",
                b.dataset.tab === name
            )
    );

    [
        "form",
        "pic",
        "hist",
    ].forEach(
        t =>
            (
                $("#tab-" + t).hidden =
                    t !== name
            )
    );

    $("#selBar").hidden =
        name !== "hist" ||
        !S.selected.size;

    if (name === "hist")
        loadHistory();

    if (name === "pic")
        loadPics();

    window.scrollTo(
        0,
        0
    );
}


$$(".tab").forEach(
    b =>
        b.onclick = () =>
            showTab(
                b.dataset.tab
            )
);


// =====================================================
// FORM
// =====================================================

function fillSelect(
    el,
    items,
    ph
) {

    el.innerHTML =
        (ph
            ? `<option value="">${ph}</option>`
            : "") +
        items
            .map(
                i =>
                    `<option value="${esc(
                        i.v ?? i
                    )}">${esc(
                        i.t ?? i
                    )}</option>`
            )
            .join("");
}


function setKind(k) {

    S.kind = k;

    // Ganti konfigurasi foto sesuai jenis transaksi
    CFG.slots =
        k === "OUT"
            ? CFG.outbound_slots
            : CFG.inbound_slots;

    $$("#kindSeg button")
        .forEach(
            b =>
                b.classList.toggle(
                    "on",
                    b.dataset.kind === k
                )
        );

    $("#partyLabel")
        .textContent =
        k === "OUT"
            ? "CUSTOMER NAME *"
            : "SUPPLIER NAME *";

    $("#party_name")
        .placeholder =
        k === "OUT"
            ? "PT. NAMA CUSTOMER"
            : "PT. NAMA SUPPLIER";

    // Render ulang foto karena slot OUT dan IN berbeda
    renderPhotos();

    loadParties();
}


$$("#kindSeg button")
    .forEach(
        b =>
            b.onclick =
                () =>
                    setKind(
                        b.dataset.kind
                    )
    );


$("#vehicle_type").onchange =
    () => {

        $(
            "#containerWrap"
        ).hidden =
            !CFG.container_types.includes(
                $("#vehicle_type").value
            );

    };


$("#vehicle_no").oninput =
    e =>
        e.target.value =
            e.target.value
                .toUpperCase();


$("#no_container").oninput =
    e =>
        e.target.value =
            e.target.value
                .toUpperCase();


// =====================================================
// PHOTO GRID
// =====================================================

function renderPhotos() {

    $("#photoGrid").innerHTML = "";

    CFG.slots.forEach(
        s => {

            const el =
                document.createElement(
                    "div"
                );

            const src =
                S.files[s.n]
                    ? URL.createObjectURL(
                        S.files[s.n]
                    )
                    : (
                        S.existing[s.n]
                            ? S.existing[s.n].url
                            : ""
                    );

            el.className =
                "slot" +
                (
                    s.required
                        ? " req"
                        : ""
                ) +
                (
                    src
                        ? ""
                        : " empty"
                );

            if (src) {

                el.innerHTML = `
                    <span class="n">
                        ${s.n}
                    </span>

                    <img
                        src="${src}"
                        alt="${esc(s.label)}"
                    >

                    <div class="slot-overlay">
                        <span>
                            ${esc(
                                s.label
                                    .toUpperCase()
                            )}
                        </span>

                        <small>
                            ${S.files[s.n]
                                ? "FOTO BARU"
                                : "SUDAH TERSIMPAN"}
                        </small>
                    </div>
                `;

            } else {

                el.innerHTML = `
                    <span class="n">
                        ${s.n}
                    </span>

                    <span class="ic">
                        📷
                    </span>

                    <strong>
                        ${esc(
                            s.label
                                .toUpperCase()
                        )}
                    </strong>

                    ${
                        s.required
                            ? `<span class="w">
                                * WAJIB
                               </span>`
                            : ""
                    }
                `;

            }

            el.onclick = () =>
                openPhotoSource(
                    s.n,
                    s.label
                );

            $("#photoGrid")
                .appendChild(el);

        }
    );
}


// =====================================================
// PHOTO SOURCE
// =====================================================

function openPhotoSource(
    slot,
    label
) {

    S.sourceSlot = slot;

    $("#photoSourceLabel")
        .textContent =
        label.toUpperCase();

    $("#photoSourceModal")
        .hidden = false;
}


$("#photoSourceCancel")
    .onclick = () => {

        $("#photoSourceModal")
            .hidden = true;

        S.sourceSlot = null;

    };


// CAMERA
$("#openCameraBtn")
    .onclick = async () => {

        const slot =
            S.sourceSlot;

        if (!slot)
            return;

        $("#photoSourceModal")
            .hidden = true;

        await openCamera(slot);

    };


// GALLERY
$("#openGalleryBtn")
    .onclick = () => {

        const slot =
            S.sourceSlot;

        if (!slot)
            return;

        $("#photoSourceModal")
            .hidden = true;

        S.sourceSlot =
            slot;

        $("#galleryInput")
            .value = "";

        $("#galleryInput")
            .click();

    };


$("#galleryInput").onchange =
    async e => {

        const file =
            e.target.files[0];

        const slot =
            S.sourceSlot;

        if (!file || !slot)
            return;

        busy(
            true,
            "MEMPROSES FOTO..."
        );

        try {

            const compressed =
                await compress(
                    file
                );

            const slotInfo =
                CFG.slots.find(
                    s => s.n === slot
                );

            const stamped =
                await addPhotoWatermark(
                    compressed,
                    slotInfo.label,
                    new Date()
                );

            S.files[slot] =
                stamped;

            renderPhotos();

            await saveLocalDraft();

            toast(
                "Foto berhasil ditambahkan."
            );

        } catch (e) {

            toast(
                e.message,
                true
            );

        }

        busy(false);

        S.sourceSlot = null;

    };


// =====================================================
// PHOTO WATERMARK
// =====================================================

async function addPhotoWatermark(
    file,
    label,
    capturedAt
) {

    const bmp =
        await createImageBitmap(
            file
        );

    const max =
        1600;

    const scale =
        Math.min(
            1,
            max /
                Math.max(
                    bmp.width,
                    bmp.height
                )
        );

    const canvas =
        document.createElement(
            "canvas"
        );

    canvas.width =
        Math.round(
            bmp.width * scale
        );

    canvas.height =
        Math.round(
            bmp.height * scale
        );

    const ctx =
        canvas.getContext(
            "2d"
        );

    ctx.drawImage(
        bmp,
        0,
        0,
        canvas.width,
        canvas.height
    );

    const W =
        canvas.width;

    const H =
        canvas.height;

    const boxH =
        Math.max(
            95,
            H * 0.105
        );

    const gradient =
        ctx.createLinearGradient(
            0,
            H - boxH,
            0,
            H
        );

    gradient.addColorStop(
        0,
        "rgba(0,0,0,0)"
    );

    gradient.addColorStop(
        0.35,
        "rgba(0,0,0,.45)"
    );

    gradient.addColorStop(
        1,
        "rgba(0,0,0,.82)"
    );

    ctx.fillStyle =
        gradient;

    ctx.fillRect(
        0,
        H - boxH,
        W,
        boxH
    );

    const pad =
        Math.max(
            20,
            W * 0.025
        );

    ctx.fillStyle =
        "#ffffff";

    ctx.textAlign =
        "left";

    ctx.textBaseline =
        "bottom";

    ctx.font =
        `700 ${Math.max(
            22,
            W * 0.027
        )}px Arial`;

    ctx.fillText(
        label.toUpperCase(),
        pad,
        H - pad - 38
    );

    ctx.font =
        `500 ${Math.max(
            18,
            W * 0.021
        )}px Arial`;

    ctx.fillText(
        formatDateTime(
            capturedAt
        ),
        pad,
        H - pad
    );

    const blob =
        await new Promise(
            resolve =>
                canvas.toBlob(
                    resolve,
                    "image/jpeg",
                    0.86
                )
        );

    return new File(
        [blob],
        "foto.jpg",
        {
            type:
                "image/jpeg",
        }
    );
}


// =====================================================
// CAMERA
// =====================================================

async function openCamera(
    slot
) {

    const slotInfo =
        CFG.slots.find(
            s => s.n === slot
        );

    S.cameraSlot =
        slot;

    $("#cameraSlotLabel")
        .textContent =
        `FOTO ${slot}`;

    $("#cameraPhotoLabel")
        .textContent =
        slotInfo.label.toUpperCase();

    $("#cameraModal")
        .hidden = false;

    try {

        await startCamera();

        updateCameraClock();

        clearInterval(
            S.cameraClock
        );

        S.cameraClock =
            setInterval(
                updateCameraClock,
                1000
            );

    } catch (e) {

        $("#cameraModal")
            .hidden = true;

        toast(
            "Kamera tidak dapat dibuka. Pastikan izin kamera diberikan.",
            true
        );

    }
}


async function startCamera() {

    stopCamera();

    const video =
        $("#cameraVideo");

    const constraints = {
        audio: false,
        video: {
            facingMode:
                S.cameraFacing,

            width: {
                ideal: 1920
            },

            height: {
                ideal: 1080
            }
        }
    };

    S.cameraStream =
        await navigator.mediaDevices
            .getUserMedia(
                constraints
            );

    video.srcObject =
        S.cameraStream;

    await video.play();
}


function stopCamera() {

    if (
        S.cameraStream
    ) {

        S.cameraStream
            .getTracks()
            .forEach(
                track =>
                    track.stop()
            );

        S.cameraStream = null;
    }
}


function updateCameraClock() {

    $("#cameraDateTime")
        .textContent =
        formatDateTime(
            new Date()
        );
}


$("#cameraClose")
    .onclick = () => {

        stopCamera();

        clearInterval(
            S.cameraClock
        );

        $("#cameraModal")
            .hidden = true;

        S.cameraSlot = null;
    };


$("#switchCamera")
    .onclick = async () => {

        S.cameraFacing =
            S.cameraFacing ===
            "environment"
                ? "user"
                : "environment";

        try {

            await startCamera();

        } catch {

            toast(
                "Kamera tersebut tidak tersedia.",
                true
            );

        }
    };


$("#takePhoto")
    .onclick = async () => {

        const video =
            $("#cameraVideo");

        const slot =
            S.cameraSlot;

        if (
            !video.videoWidth ||
            !video.videoHeight ||
            !slot
        ) {

            toast(
                "Kamera belum siap.",
                true
            );

            return;
        }

        busy(
            true,
            "MENYIMPAN FOTO..."
        );

        try {

            const canvas =
                $("#cameraCanvas");

            canvas.width =
                video.videoWidth;

            canvas.height =
                video.videoHeight;

            const ctx =
                canvas.getContext(
                    "2d"
                );

            // Mirror hanya untuk kamera depan
            if (
                S.cameraFacing ===
                "user"
            ) {

                ctx.translate(
                    canvas.width,
                    0
                );

                ctx.scale(
                    -1,
                    1
                );
            }

            ctx.drawImage(
                video,
                0,
                0,
                canvas.width,
                canvas.height
            );

            const raw =
                await new Promise(
                    resolve =>
                        canvas.toBlob(
                            resolve,
                            "image/jpeg",
                            0.90
                        )
                );

            const file =
                new File(
                    [raw],
                    "camera.jpg",
                    {
                        type:
                            "image/jpeg",
                    }
                );

            const slotInfo =
                CFG.slots.find(
                    s => s.n === slot
                );

            const stamped =
                await addPhotoWatermark(
                    file,
                    slotInfo.label,
                    new Date()
                );

            S.files[slot] =
                stamped;

            await saveLocalDraft();

            stopCamera();

            clearInterval(
                S.cameraClock
            );

            $("#cameraModal")
                .hidden = true;

            S.cameraSlot = null;

            renderPhotos();

            toast(
                "Foto berhasil diambil."
            );

        } catch (e) {

            toast(
                e.message,
                true
            );

        }

        busy(false);
    };


// =====================================================
// RESET FORM
// =====================================================

function resetForm(
    keepKind = false
) {

    S.files = {};
    S.existing = {};
    S.editingId = null;
    S.transporterId = null;
    [
        "party_name",
        "no_document",
        "vehicle_no",
        "no_container",
        "transporter",
    ].forEach(
        id =>
            $("#" + id).value =
                ""
    );
    $("#date").value =
        today();

    $("#vehicle_type").value =
        CFG.vehicle_types[0];

    $("#vehicle_type")
        .onchange();

    $("#plant").value =
        CFG.plants[0];

    $("#pic").value =
        "";

    $("#editBanner")
        .hidden = true;

    $("#draftBtn")
        .textContent =
        "💾 SIMPAN DRAFT";

    $("#saveBtn")
        .textContent =
        "SIMPAN & SELESAI";

    if (!keepKind)
        setKind("OUT");

    $$(".bad")
        .forEach(
            e =>
                e.classList.remove(
                    "bad"
                )
        );

    renderPhotos();
}


$("#resetForm")
    .onclick = () => {

        if (
            confirm(
                "Reset semua isian form?"
            )
        ) {
            resetForm();
        }

    };


$("#cancelEdit")
    .onclick = () =>
        resetForm();


// =====================================================
// SAVE REPORT
// =====================================================

async function saveReport(
    status
) {

    const v = id =>
        $("#" + id)
            .value
            .trim();

    const need = [
        "party_name",
        "date",
        "no_document",
        "vehicle_type",
        "vehicle_no",
        "plant",
        "pic",
    ];

    if (
        CFG.container_types.includes(
            v("vehicle_type")
        )
    ) {
        need.push(
            "no_container"
        );
    }

    let bad = false;

    [
        "party_name",
        "date",
        "no_document",
        "vehicle_type",
        "vehicle_no",
        "no_container",
        "plant",
        "pic",
    ].forEach(
        id => {

            const miss =
                need.includes(id) &&
                !v(id);

            $("#" + id)
                .classList.toggle(
                    "bad",
                    miss
                );

            bad ||= miss;

        }
    );

    if (bad) {

        return toast(
            "Lengkapi field bertanda * dulu.",
            true
        );

    }


    // COMPLETED wajib foto lengkap
    if (
        status ===
        "COMPLETED"
    ) {

        const lack =
            CFG.slots.filter(
                s =>
                    s.required &&
                    !S.files[s.n] &&
                    !S.existing[s.n]
            );

        if (lack.length) {

            return toast(
                "Foto wajib belum lengkap: slot " +
                lack
                    .map(
                        s => s.n
                    )
                    .join(", "),
                true
            );

        }

    }


    const fd =
        new FormData();

    fd.append(
        "kind",
        S.kind
    );

    fd.append(
        "status",
        status
    );
    [
        "party_name",
        "date",
        "no_document",
        "vehicle_type",
        "vehicle_no",
        "no_container",
        "plant",
        "pic",
    ].forEach(
        id =>
            fd.append(
                id,
                v(id)
            )
    );

    fd.append(
        "transporter",
        S.transporterId || ""
    );

    Object.entries(
        S.files
    ).forEach(
        ([n, f]) =>
            fd.append(
                "photo_" + n,
                f
            )
    );


    busy(
        true,
        status === "DRAFT"
            ? "MENYIMPAN DRAFT..."
            : "MEMPROSES DOKUMEN..."
    );


    try {

        const url =
            S.editingId
                ? `/api/reports/${S.editingId}/`
                : "/api/reports/";


        const r =
            await api(
                url,
                {
                    method:
                        "POST",
                    body:
                        fd,
                }
            );

        toast(
            status === "DRAFT"
                ? "Draft berhasil disimpan."
                : "Dokumen berhasil diselesaikan."
        );


        // Jika sudah COMPLETED,
        // hapus draft lokal karena sudah tersimpan
        // sebagai dokumen di server.
        if (
            status === "COMPLETED"
        ) {

            clearLocalDraft();

        }


        S.histKind =
            S.kind;

        resetForm();

        await refreshBadge();

        showTab(
            "hist"
        );

    } catch (e) {

        toast(
            e.message,
            true
        );

    }

    busy(false);
}


$("#draftBtn")
    .onclick = () =>
        saveReport(
            "DRAFT"
        );


$("#saveBtn")
    .onclick = () =>
        saveReport(
            "COMPLETED"
        );


// =====================================================
// EDIT REPORT / DRAFT
// =====================================================

async function editReport(
    id
) {

    busy(
        true,
        "MEMUAT DATA..."
    );

    try {

        const r =
            await api(
                `/api/reports/${id}/`
            );

        resetForm(true);

        setKind(
            r.kind
        );

        S.editingId =
            id;

        $("#party_name")
            .value =
            r.party_name;

        $("#date")
            .value =
            r.date;

        $("#no_document")
            .value =
            r.no_document;

        $("#vehicle_type")
            .value =
            r.vehicle_type;

        $("#vehicle_type")
            .onchange();

        $("#vehicle_no")
            .value =
            r.vehicle_no;

        $("#no_container")
            .value =
            r.no_container;

        $("#plant")
            .value =
            r.plant;

        if (r.pic_id)
            $("#pic").value =
                r.pic_id;

                
        $("#transporter").value =
            r.transporter_name || "";

        S.transporterId =
            r.transporter_id || null;

        S.existing =
            r.photos || {};

        renderPhotos();


        $("#editName")
            .textContent =
            (
                r.status ===
                "DRAFT"
                    ? "Melanjutkan Draft: "
                    : "Mengedit: "
            ) +
            r.filename;


        $("#editBanner")
            .hidden = false;


        $("#draftBtn")
            .textContent =
            "💾 UPDATE DRAFT";


        $("#saveBtn")
            .textContent =
            "SIMPAN & SELESAI";


        showTab(
            "form"
        );

    } catch (e) {

        toast(
            e.message,
            true
        );

    }

    busy(false);
}

// =====================================================
// MASTER CUSTOMER / SUPPLIER
// =====================================================



S.parties = [];


async function loadParties() {

    const kind =
        S.kind === "OUT"
            ? "CUSTOMER"
            : "SUPPLIER";

    try {

        const j =
            await api(
                "/api/parties/?kind=" +
                kind
            );

        S.parties =
            j.items || [];

        // Jangan tampilkan dropdown otomatis
        $("#partySuggestions")
            .hidden = true;

    } catch (e) {

        toast(
            e.message,
            true
        );

    }
}

function renderPartySuggestions(
    keyword = ""
) {

    const box =
        $("#partySuggestions");


    const search =
        keyword
            .trim()
            .toUpperCase();


    const items =
        S.parties.filter(
            p =>
                p.name
                    .toUpperCase()
                    .includes(search)
        );


    if (!items.length) {

        box.innerHTML = "";

        box.hidden = true;

        return;

    }


    box.innerHTML =
        items
            .map(
                p =>
                    `
                    <button
                        type="button"
                        class="customer-option"
                        data-party-id="${p.id}"
                    >
                        ${esc(p.name)}
                    </button>
                    `
            )
            .join("");


    box.hidden = false;


    $$(".customer-option", box)
        .forEach(
            button =>
                button.onclick =
                    () => {

                        const p =
                            S.parties.find(
                                x =>
                                    x.id ==
                                    button.dataset.partyId
                            );


                        if (!p)
                            return;


                        $("#party_name")
                            .value =
                            p.name;


                        box.hidden =
                            true;

                    }
        );
}


$("#party_name")
    .addEventListener(
        "focus",
        () => {

            loadParties();

            renderPartySuggestions(
                $("#party_name").value
            );

        }
    );


$("#party_name")
    .addEventListener(
        "input",
        () => {

            renderPartySuggestions(
                $("#party_name").value
            );

        }
    );


document.addEventListener(
    "click",
    e => {

        if (
            !e.target.closest(
                ".customer-field"
            )
        ) {

            $("#partySuggestions")
                .hidden = true;

        }

    }
);

// =====================================================
// MASTER TRANSPORTER
// =====================================================

async function loadTransporters() {

    try {

        const j =
            await api(
                "/api/transporters/"
            );

        S.transporters =
            j.items || [];

        renderTransporterSuggestions(
            $("#transporter").value
        );

    } catch (e) {

        toast(
            e.message,
            true
        );

    }
}


function renderTransporterSuggestions(
    keyword = ""
) {

    const box =
        $("#transporterSuggestions");

    const search =
        keyword
            .trim()
            .toUpperCase();

    const items =
        S.transporters.filter(
            t =>
                t.name
                    .toUpperCase()
                    .includes(search)
        );

    if (!items.length) {

        box.innerHTML = "";

        box.hidden = true;

        return;
    }

    box.innerHTML =
        items
            .map(
                t =>
                    `
                    <button
                        type="button"
                        class="customer-option"
                        data-transporter-id="${t.id}"
                    >
                        ${esc(t.name)}
                    </button>
                    `
            )
            .join("");

    box.hidden = false;


    $$(".customer-option", box)
        .forEach(
            button => {

                button.onclick =
                    () => {

                        const t =
                            S.transporters.find(
                                x =>
                                    x.id ==
                                    button.dataset
                                        .transporterId
                            );

                        if (!t)
                            return;

                        $("#transporter")
                            .value =
                            t.name;

                        S.transporterId =
                            t.id;

                        box.hidden =
                            true;
                    };

            }
        );
}


$("#transporter")
    .addEventListener(
        "focus",
        () => {

            loadTransporters();

            renderTransporterSuggestions(
                $("#transporter").value
            );

        }
    );


$("#transporter")
    .addEventListener(
        "input",
        () => {

            S.transporterId = null;

            renderTransporterSuggestions(
                $("#transporter").value
            );

        }
    );


// -----------------------------------------------------
// ADD TRANSPORTER
// -----------------------------------------------------

$("#addTransporterBtn")
    .onclick =
        () => {

            $("#transporterNameInput")
                .value = "";

            $("#transporterModal")
                .hidden = false;

            setTimeout(
                () =>
                    $("#transporterNameInput")
                        .focus(),
                100
            );

        };


$("#transporterCancel")
    .onclick =
        () => {

            $("#transporterModal")
                .hidden = true;

        };


$("#transporterSave")
    .onclick =
        async () => {

            const name =
                $("#transporterNameInput")
                    .value
                    .trim()
                    .toUpperCase();

            if (!name) {

                return toast(
                    "Jenis transporter wajib diisi.",
                    true
                );

            }

            const fd =
                new FormData();

            fd.append(
                "name",
                name
            );

            try {

                const t =
                    await api(
                        "/api/transporters/",
                        {
                            method: "POST",
                            body: fd,
                        }
                    );

                $("#transporterModal")
                    .hidden = true;

                $("#transporter")
                    .value =
                    t.name;

                S.transporterId =
                    t.id;

                await loadTransporters();

                $("#transporterSuggestions")
                    .hidden = true;

                toast(
                    "Jenis transporter berhasil ditambahkan."
                );

            } catch (e) {

                toast(
                    e.message,
                    true
                );

            }

        };
// -----------------------------------------------------
// ADD CUSTOMER / SUPPLIER
// -----------------------------------------------------

$("#addPartyBtn")
    .onclick =
        () => {

            const customer =
                S.kind === "OUT";


            $("#partyModalTitle")
                .textContent =
                customer
                    ? "Tambah Customer"
                    : "Tambah Supplier";


            $("#partyModalLabel")
                .textContent =
                customer
                    ? "CUSTOMER NAME"
                    : "SUPPLIER NAME";


            $("#partyNameInput")
                .value = "";


            $("#partyModal")
                .hidden = false;


            setTimeout(
                () =>
                    $("#partyNameInput")
                        .focus(),
                100
            );

        };


$("#partyCancel")
    .onclick =
        () => {

            $("#partyModal")
                .hidden = true;

        };


$("#partySave")
    .onclick =
        async () => {

            const name =
                $("#partyNameInput")
                    .value
                    .trim()
                    .toUpperCase();


            if (!name) {

                return toast(
                    S.kind === "OUT"
                        ? "Nama customer wajib diisi."
                        : "Nama supplier wajib diisi.",
                    true
                );

            }


            const kind =
                S.kind === "OUT"
                    ? "CUSTOMER"
                    : "SUPPLIER";


            const fd =
                new FormData();


            fd.append(
                "name",
                name
            );


            fd.append(
                "kind",
                kind
            );


            try {

                const p =
                    await api(
                        "/api/parties/",
                        {
                            method:
                                "POST",
                            body:
                                fd,
                        }
                    );


                $("#partyModal")
                    .hidden = true;


                $("#party_name")
                    .value =
                    p.name;


                await loadParties();


                $("#partySuggestions")
                    .hidden = true;


                toast(
                    (
                        kind ===
                        "CUSTOMER"
                            ? "Customer"
                            : "Supplier"
                    ) +
                    " berhasil ditambahkan."
                );


            } catch (e) {

                toast(
                    e.message,
                    true
                );

            }

        };




// =====================================================
// MASTER PIC
// =====================================================

async function loadPics() {

    S.pics =
        (
            await api(
                "/api/pics/"
            )
        ).items;


    const cur =
        $("#pic").value;


    $("#pic").innerHTML =
        `<option value="">
            Pilih PIC
        </option>` +
        S.pics
            .map(
                p =>
                    `<option value="${p.id}">
                        ${esc(
                            p.name
                                .toUpperCase()
                        )}
                    </option>`
            )
            .join("");


    if (cur)
        $("#pic").value =
            cur;


    $("#picList")
        .innerHTML =
        S.pics.length
            ? S.pics
                .map(
                    p =>
                        `
                        <div class="pic">

                            <div class="sig">
                                ${
                                    p.signature
                                        ? `<img src="${p.signature}">`
                                        : "Belum ada TTD"
                                }
                            </div>

                            <b>
                                ${esc(
                                    p.name
                                        .toUpperCase()
                                )}
                            </b>

                            <div class="bt">

                                <button
                                    data-e="${p.id}"
                                >
                                    EDIT
                                </button>

                                <button
                                    class="del"
                                    data-d="${p.id}"
                                >
                                    HAPUS
                                </button>

                            </div>

                        </div>
                        `
                )
                .join("")
            : `
                <div
                    class="empty-msg"
                    style="grid-column:1/-1"
                >
                    Belum ada PIC.
                    Tambahkan PIC dan
                    tanda tangannya.
                </div>
            `;


    $$("[data-e]")
        .forEach(
            b =>
                b.onclick =
                    () =>
                        openPicModal(
                            S.pics.find(
                                p =>
                                    p.id ==
                                    b.dataset.e
                            )
                        )
        );


    $$("[data-d]")
        .forEach(
            b =>
                b.onclick =
                    async () => {

                        if (
                            !confirm(
                                "Hapus PIC ini?"
                            )
                        )
                            return;

                        try {

                            await api(
                                `/api/pics/${b.dataset.d}/`,
                                {
                                    method:
                                        "DELETE",
                                }
                            );

                            loadPics();

                        } catch (e) {

                            toast(
                                e.message,
                                true
                            );

                        }

                    }
        );
}


// =====================================================
// SIGNATURE
// =====================================================

const pad =
    $("#sigPad");

const ctx =
    pad.getContext(
        "2d"
    );

let drawing = false;
let dirty = false;
let picEditing = null;


function clearPad() {

    ctx.clearRect(
        0,
        0,
        pad.width,
        pad.height
    );

    dirty = false;
}


function pos(e) {

    const r =
        pad.getBoundingClientRect();

    return [
        (
            e.clientX -
            r.left
        ) *
            pad.width /
            r.width,

        (
            e.clientY -
            r.top
        ) *
            pad.height /
            r.height,
    ];
}


pad.onpointerdown =
    e => {

        drawing = true;
        dirty = true;

        pad.setPointerCapture(
            e.pointerId
        );

        const [
            x,
            y
        ] = pos(e);

        ctx.beginPath();

        ctx.moveTo(
            x,
            y
        );

        ctx.lineWidth = 4;
        ctx.lineCap =
            "round";
        ctx.lineJoin =
            "round";
        ctx.strokeStyle =
            "#111";

    };


pad.onpointermove =
    e => {

        if (!drawing)
            return;

        const [
            x,
            y
        ] = pos(e);

        ctx.lineTo(
            x,
            y
        );

        ctx.stroke();

    };


pad.onpointerup =
pad.onpointercancel =
    () =>
        drawing = false;


$("#sigClear")
    .onclick =
        clearPad;


function openPicModal(p) {

    picEditing =
        p || null;

    clearPad();

    $("#picModalTitle")
        .textContent =
        p
            ? "Edit PIC"
            : "Tambah PIC";

    $("#picName")
        .value =
        p
            ? p.name
            : "";

    $("#sigHint")
        .textContent =
        p &&
        p.signature
            ? "(kosongkan bila tidak diganti)"
            : "";

    $("#picModal")
        .hidden = false;
}


$("#addPic")
    .onclick =
        () =>
            openPicModal();


$("#picCancel")
    .onclick =
        () =>
            (
                $("#picModal")
                    .hidden = true
            );


$("#picSave")
    .onclick =
        async () => {

            const name =
                $("#picName")
                    .value
                    .trim();

            if (!name)
                return toast(
                    "Nama PIC wajib diisi.",
                    true
                );

            if (
                !picEditing &&
                !dirty
            )
                return toast(
                    "Tanda tangan wajib digambar.",
                    true
                );


            const fd =
                new FormData();

            fd.append(
                "name",
                name
            );


            if (dirty) {

                fd.append(
                    "signature",
                    await new Promise(
                        r =>
                            pad.toBlob(
                                r,
                                "image/png"
                            )
                    ),
                    "ttd.png"
                );

            }


            try {

                await api(
                    picEditing
                        ? `/api/pics/${picEditing.id}/`
                        : "/api/pics/",
                    {
                        method:
                            "POST",
                        body:
                            fd,
                    }
                );

                $("#picModal")
                    .hidden = true;

                loadPics();

            } catch (e) {

                toast(
                    e.message,
                    true
                );

            }

        };


// =====================================================
// HISTORY
// =====================================================

async function refreshBadge() {

    const c =
        (
            await api(
                "/api/reports/"
            )
        ).counts;


    const n =
        c.IN +
        c.OUT;


    $("#badge")
        .hidden =
        !n;


    $("#badge")
        .textContent =
        n;
}


async function loadHistory() {

    const j =
        await api(
            "/api/reports/?kind=" +
            S.histKind
        );


    S.reports =
        j.items;


    S.selected =
        new Set(
            [
                ...S.selected,
            ].filter(
                id =>
                    S.reports.some(
                        r =>
                            r.id === id
                    )
            )
        );


    $$("#histSeg button")
        .forEach(
            b =>
                b.classList.toggle(
                    "on",
                    b.dataset.kind ===
                    S.histKind
                )
        );


    $("#histList")
        .innerHTML =
        S.reports.length
            ? S.reports
                .map(
                    r => {

                        const draft =
                            r.status ===
                            "DRAFT";

                        return `
                            <div
                                class="hi ${
                                    draft
                                        ? "draft-card"
                                        : ""
                                }"
                            >

                                <div class="hi-top">

                                    <input
                                        type="checkbox"
                                        data-c="${r.id}"
                                        ${
                                            S.selected.has(
                                                r.id
                                            )
                                                ? "checked"
                                                : ""
                                        }
                                    >

                                    <div class="t">

                                        <b>
                                            ${esc(
                                                r.filename
                                            )}
                                        </b>

                                        <small>
                                            ${esc(
                                                r.date_label
                                            )}
                                            •
                                            ${esc(
                                                r.pic_name ||
                                                "-"
                                            )}
                                        </small>

                                        <div
                                            class="history-status ${
                                                draft
                                                    ? "is-draft"
                                                    : "is-completed"
                                            }"
                                        >
                                            ${
                                                draft
                                                    ? "DRAFT"
                                                    : "COMPLETED"
                                            }

                                            ${
                                                draft
                                                    ? ` • ${r.photo_count}/${r.required_photo_count} FOTO WAJIB`
                                                    : ""
                                            }
                                        </div>

                                    </div>

                                    <button
                                        class="x"
                                        data-x="${r.id}"
                                        title="Hapus"
                                    >
                                        X
                                    </button>

                                </div>


                                <div class="hi-bt">

                                    <button
                                        data-ed="${r.id}"
                                    >
                                        ${
                                            draft
                                                ? "▶ LANJUTKAN"
                                                : "✏️ EDIT"
                                        }
                                    </button>


                                    ${
                                        draft
                                            ? ""
                                            : `
                                                <a
                                                    href="/reports/${r.id}/pdf/"
                                                    target="_blank"
                                                >
                                                    👁 Lihat PDF
                                                </a>

                                                <a
                                                    class="dl"
                                                    href="/reports/${r.id}/pdf/?download=1"
                                                >
                                                    ⬇️ Download
                                                </a>
                                            `
                                    }

                                </div>

                            </div>
                        `;

                    }
                )
                .join("")
            : `
                <div class="empty-msg">
                    Belum ada dokumen
                    ${
                        S.histKind === "OUT"
                            ? "outbound"
                            : "inbound"
                    }.
                </div>
            `;


    $$("[data-c]")
        .forEach(
            c =>
                c.onchange =
                    () => {

                        c.checked
                            ? S.selected.add(
                                +c.dataset.c
                            )
                            : S.selected.delete(
                                +c.dataset.c
                            );

                        updateSel();

                    }
        );


    $$("[data-ed]")
        .forEach(
            b =>
                b.onclick =
                    () =>
                        editReport(
                            +b.dataset.ed
                        )
        );


    $$("[data-x]")
        .forEach(
            b =>
                b.onclick =
                    async () => {

                        if (
                            !confirm(
                                "Hapus dokumen ini beserta foto & PDF-nya?"
                            )
                        )
                            return;

                        try {

                            await api(
                                `/api/reports/${b.dataset.x}/`,
                                {
                                    method:
                                        "DELETE",
                                }
                            );

                            await refreshBadge();

                            loadHistory();

                        } catch (e) {

                            toast(
                                e.message,
                                true
                            );

                        }

                    }
        );


    updateSel();
}


function updateSel() {

    $("#selBar").hidden =
        !S.selected.size ||
        $("#tab-hist").hidden;

    $("#selCount")
        .textContent =
        S.selected.size +
        " dipilih";
}


$$("#histSeg button")
    .forEach(
        b =>
            b.onclick =
                () => {

                    S.histKind =
                        b.dataset.kind;

                    loadHistory();

                }
    );


$("#zipBtn")
    .onclick =
        () =>
            (
                location.href =
                "/reports/zip/?ids=" +
                [
                    ...S.selected,
                ].join(",")
            );


// =====================================================
// SHARE
// =====================================================

async function sharePDFs(items) {

    const first = items[0];

    const subject =
        `${first.kind === "OUT" ? "OUTBOUND" : "INBOUND"} - ${first.party_name}`;


console.log("ITEMS EMAIL:", items);

console.log(
    "TRANSPORTER EMAIL:",
    items.map(r => ({
        id: r.id,
        transporter_id: r.transporter_id,
        transporter_name: r.transporter_name
    }))
);

    const text =
`Hi Team Warehouse

Berikut dokumentasi ${first.kind === "OUT" ? "pengiriman" : "penerimaan"} ${first.date_label}.

${items.map(r => `
${r.kind === "OUT" ? "Customer Name" : "Supplier Name"} : ${r.party_name}
Nopol : ${r.vehicle_no}
No Container : ${r.no_container || "-"}
No Document : ${r.no_document}
Transporter : ${r.transporter_name || "-"}
`).join("\n")}

Demikian informasi yang dapat kami sampaikan.

${(first.pic_name || "").toUpperCase()}

Thank you`;


    // ==========================================
    // 1. DOWNLOAD SEMUA PDF DARI SERVER
    // ==========================================

    const files = [];

    for (const r of items) {

        const response = await fetch(
            `/reports/${r.id}/pdf/`
        );

        if (!response.ok) {

            throw new Error(
                `Gagal mengambil PDF ${r.filename}`
            );

        }

        const blob =
            await response.blob();

        const file =
            new File(
                [blob],
                `${r.filename}.pdf`,
                {
                    type: "application/pdf"
                }
            );

        files.push(file);
    }


    // ==========================================
    // 2. CEK WEB SHARE
    // ==========================================

    if (
        typeof navigator.share === "function"
    ) {

        // --------------------------------------
        // Coba share SEMUA PDF
        // --------------------------------------

        if (
            typeof navigator.canShare === "function" &&
            navigator.canShare({
                files: files
            })
        ) {

            await navigator.share({
                title: subject,
                text: text,
                files: files
            });

            return;
        }


        // --------------------------------------
        // Kalau multiple PDF tidak didukung,
        // coba 1 PDF jika memang hanya satu
        // --------------------------------------

        if (
            files.length === 1
        ) {

            try {

                await navigator.share({
                    title: subject,
                    text: text,
                    files: [files[0]]
                });

                return;

            } catch (e) {

                if (
                    e.name === "AbortError"
                ) {
                    throw e;
                }

                console.warn(
                    "Share 1 PDF gagal:",
                    e
                );

            }

        }

    }


    // ==========================================
    // 3. FALLBACK → ZIP
    // ==========================================

    busy(
        true,
        "MENYIAPKAN ZIP..."
    );


    const ids =
        items
            .map(r => r.id)
            .join(",");


    const zipResponse =
        await fetch(
            `/reports/zip/?ids=${encodeURIComponent(ids)}`
        );


    if (!zipResponse.ok) {

        throw new Error(
            "Gagal membuat ZIP."
        );

    }


    const zipBlob =
        await zipResponse.blob();


    const zipFile =
        new File(
            [zipBlob],
            "Dokumentasi.zip",
            {
                type: "application/zip"
            }
        );


    // ==========================================
    // 4. SHARE ZIP
    // ==========================================

    if (
        typeof navigator.share === "function"
    ) {

        if (
            typeof navigator.canShare === "function" &&
            navigator.canShare({
                files: [zipFile]
            })
        ) {

            await navigator.share({
                title: subject,
                text: text,
                files: [zipFile]
            });

            return;
        }

    }


    // ==========================================
    // 5. FALLBACK TERAKHIR → DOWNLOAD ZIP
    // ==========================================

    const url =
        URL.createObjectURL(
            zipBlob
        );


    const a =
        document.createElement(
            "a"
        );


    a.href = url;

    a.download =
        "Dokumentasi.zip";


    document.body.appendChild(a);

    a.click();

    a.remove();


    setTimeout(
        () => URL.revokeObjectURL(url),
        1000
    );


    throw new Error(
        "Browser tidak mendukung share file. ZIP sudah diunduh."
    );
}


// =====================================================
// SHARE BUTTON
// =====================================================

$("#shareBtn").onclick = async () => {

    const items =
        S.reports.filter(
            r =>
                S.selected.has(r.id) &&
                r.status === "COMPLETED"
        );


    if (!items.length) {

        return toast(
            "Pilih dokumen COMPLETED terlebih dahulu.",
            true
        );

    }


    busy(
        true,
        "MENYIAPKAN FILE..."
    );


    try {

        await sharePDFs(
            items
        );


        toast(
            "File siap dibagikan."
        );


    } catch (e) {

        if (
            e.name !== "AbortError"
        ) {

            console.error(
                "SHARE ERROR:",
                e
            );


            toast(
                e.message ||
                "Gagal membagikan file.",
                true
            );

        }

    } finally {

        busy(false);

    }

};


// =====================================================
// INIT
// =====================================================

(async function initApp() {

    try {

        // ---------------------------------------------
        // 1. Isi dropdown master
        // ---------------------------------------------

        fillSelect(
            $("#vehicle_type"),
            CFG.vehicle_types
        );

        fillSelect(
            $("#plant"),
            CFG.plants
        );


        // ---------------------------------------------
        // 2. Reset form awal
        // ---------------------------------------------

        resetForm();


        // ---------------------------------------------
        // 3. Load master PIC
        // ---------------------------------------------

        try {

            await loadPics();

        } catch (e) {

            console.error(
                "Gagal load PIC:",
                e
            );

        }


        // ---------------------------------------------
        // 4. Load badge
        // ---------------------------------------------

        try {

            await refreshBadge();

        } catch (e) {

            console.error(
                "Gagal refresh badge:",
                e
            );

        }


        // ---------------------------------------------
        // 5. Restore draft lokal
        // ---------------------------------------------

        try {

            const restored =
                await restoreLocalDraft();


            if (restored) {

                toast(
                    "Draft terakhir berhasil dipulihkan."
                );

            }

        } catch (e) {

            console.error(
                "Gagal restore draft:",
                e
            );

        }


        // ---------------------------------------------
        // 6. Pastikan kondisi vehicle/container benar
        // ---------------------------------------------

        if (
            $("#vehicle_type") &&
            typeof $("#vehicle_type").onchange ===
                "function"
        ) {

            $("#vehicle_type")
                .onchange();

        }


        // ---------------------------------------------
        // 7. Render foto terakhir
        // ---------------------------------------------

        renderPhotos();


        console.log(
            "PASUKAN APPS berhasil diinisialisasi."
        );


    } catch (e) {

        console.error(
            "INIT APP ERROR:",
            e
        );

        toast(
            "Aplikasi gagal dimuat. Silakan reload halaman.",
            true
        );

    }

setTimeout(
    () =>
        $("#splash")
            .classList.add(
                "out"
            ),
    1400
);


if (
    "serviceWorker" in
    navigator
) {
    // PWA optional
}

})();


})();