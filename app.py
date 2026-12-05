from pathlib import Path
from io import BytesIO
import re
import zipfile

import pandas as pd
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps


# ==========================================
# BENCHMARK INVESTMENT - SIP POSTER GENERATOR
# ==========================================

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

possible_templates = [
    BASE_DIR / "assets" / "template.webp",
    BASE_DIR / "assets" / "template.png",
    BASE_DIR / "assets" / "template.jpg",
    BASE_DIR / "template.webp",
    BASE_DIR / "template.png",
    BASE_DIR / "SIP Registration Investment Infographic.webp"
]

TEMPLATE_PATH = next(
    (path for path in possible_templates if path.exists()),
    None
)

if TEMPLATE_PATH is None:
    st.error(
        "Original poster not found. "
        "Please upload the template image to the assets folder."
    )
    st.stop()
# ==========================================
# AMC LOGO DATABASE
# ==========================================

AMC_DOMAINS = {
    "invesco": "invescomutualfund.com",
    "motilal oswal": "motilaloswalmf.com",
    "nippon": "nipponindiamf.com",
    "hdfc": "hdfcfund.com",
    "icici prudential": "icicipruamc.com",
    "sbi": "sbimf.com",
    "axis": "axismf.com",
    "kotak": "kotakmf.com",
    "quant": "quantmutual.com",
    "dsp": "dspim.com",
    "aditya birla": "mutualfund.adityabirlacapital.com",
    "franklin": "franklintempletonindia.com",
    "tata": "tatamutualfund.com",
    "uti": "utimf.com",
    "bandhan": "bandhanmutual.com",
    "canara robeco": "canararobeco.com",
    "union": "unionmf.com",
    "hsbc": "assetmanagement.hsbc.co.in",
    "edelweiss": "edelweissmf.com",
    "lic": "licmf.com",
    "nj": "njmutualfund.com",
}

# ==========================================
# TEMPLATE COORDINATES
# Original template: 1254 x 1254 pixels
# ==========================================

CLIENT_BOX = (478, 493, 1136, 565)

SCHEME1_LOGO_BOX = (58, 620, 337, 720)
SCHEME1_TEXT_BOX = (374, 625, 660, 716)

SCHEME2_LOGO_BOX = (58, 770, 337, 879)
SCHEME2_TEXT_BOX = (374, 766, 660, 881)

DATE1_BOX = (776, 668, 907, 716)
AMOUNT1_BOX = (1034, 668, 1192, 716)

DATE2_BOX = (776, 818, 907, 866)
AMOUNT2_BOX = (1034, 818, 1192, 866)

NAVY = (8, 24, 76, 255)
WHITE = (247, 249, 253, 255)
CLIENT_BG = (255, 249, 244, 255)


# ==========================================
# FONT FUNCTIONS
# ==========================================

def get_font(size, bold=True):

    fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",

        "C:/Windows/Fonts/arialbd.ttf"
        if bold else
        "C:/Windows/Fonts/arial.ttf"
    ]

    for font_path in fonts:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue

    return ImageFont.load_default()


def fit_font(draw, text, width, height,
             start_size=45, min_size=20, bold=True):

    for size in range(start_size, min_size - 1, -1):

        font = get_font(size, bold)

        box = draw.multiline_textbbox(
            (0, 0),
            text,
            font=font,
            spacing=2
        )

        text_width = box[2] - box[0]
        text_height = box[3] - box[1]

        if text_width <= width and text_height <= height:
            return font

    return get_font(min_size, bold)


def wrap_text(text, max_chars=20, max_lines=3):

    words = str(text).strip().split()

    lines = []
    current = ""

    for word in words:

        test = (current + " " + word).strip()

        if len(test) <= max_chars or not current:
            current = test
        else:
            lines.append(current)
            current = word

    if current:
        lines.append(current)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip() + "..."

    return "\n".join(lines)


# ==========================================
# AMC LOGO FUNCTIONS
# ==========================================

def find_amc_domain(scheme_name):

    name = str(scheme_name).lower()

    for amc, domain in sorted(
        AMC_DOMAINS.items(),
        key=lambda x: len(x[0]),
        reverse=True
    ):

        if amc in name:
            return domain

    return None


@st.cache_data(ttl=86400, show_spinner=False)
def download_logo(domain):

    if not domain:
        return None

    url = (
        "https://www.google.com/s2/favicons"
        f"?domain={domain}&sz=256"
    )

    try:

        response = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        response.raise_for_status()

        return response.content

    except Exception:
        return None


def get_amc_logo(scheme_name, uploaded_logo=None):

    if uploaded_logo is not None:

        try:
            return Image.open(uploaded_logo).convert("RGBA")
        except Exception:
            pass

    domain = find_amc_domain(scheme_name)

    if not domain:
        return None

    logo_data = download_logo(domain)

    if not logo_data:
        return None

    try:

        return Image.open(
            BytesIO(logo_data)
        ).convert("RGBA")

    except Exception:
        return None


def add_logo(canvas, logo, box):

    if logo is None:
        return

    x1, y1, x2, y2 = box

    logo = ImageOps.contain(
        logo,
        (x2 - x1 - 16, y2 - y1 - 16),
        method=Image.Resampling.LANCZOS
    )

    x = x1 + (x2 - x1 - logo.width) // 2
    y = y1 + (y2 - y1 - logo.height) // 2

    canvas.alpha_composite(logo, (x, y))


# ==========================================
# TEXT DRAWING FUNCTIONS
# ==========================================

def draw_centered_text(draw, text, box,
                       start_size=38, min_size=20):

    x1, y1, x2, y2 = box

    font = fit_font(
        draw,
        str(text),
        x2 - x1 - 8,
        y2 - y1 - 4,
        start_size,
        min_size
    )

    bbox = draw.textbbox(
        (0, 0),
        str(text),
        font=font
    )

    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]

    x = x1 + (x2 - x1 - width) // 2 - bbox[0]
    y = y1 + (y2 - y1 - height) // 2 - bbox[1]

    draw.text(
        (x, y),
        str(text),
        font=font,
        fill=NAVY
    )


def format_amount(amount):

    amount = str(amount).strip()

    if not amount:
        return "₹ 2,500"

    try:

        number = float(
            amount.replace("₹", "").replace(",", "").strip()
        )

        if number.is_integer():
            return f"₹ {int(number):,}"

    except ValueError:
        pass

    if amount.startswith("₹"):
        return amount

    return f"₹ {amount}"


# ==========================================
# POSTER GENERATION FUNCTION
# ==========================================

def generate_poster(
    client_name,
    scheme1,
    scheme2,
    date1,
    amount1,
    date2,
    amount2,
    logo1=None,
    logo2=None
):

    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(
            "Template not found. Upload the image "
            "inside assets/template.webp"
        )

    image = Image.open(
        TEMPLATE_PATH
    ).convert("RGBA")

    image = image.resize(
        (1254, 1254),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(image)

    # --------------------------------------
    # CLIENT NAME
    # --------------------------------------

    draw.rectangle(
        CLIENT_BOX,
        fill=CLIENT_BG
    )

    client_name = str(client_name).strip()

    if len(client_name) > 30:
        client_name = wrap_text(
            client_name,
            max_chars=29,
            max_lines=2
        )

    font = fit_font(
        draw,
        client_name,
        CLIENT_BOX[2] - CLIENT_BOX[0] - 22,
        CLIENT_BOX[3] - CLIENT_BOX[1] - 8,
        start_size=58,
        min_size=36
    )

    bbox = draw.multiline_textbbox(
        (0, 0),
        client_name,
        font=font,
        spacing=1,
        align="center"
    )

    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]

    x = CLIENT_BOX[0] + (
        CLIENT_BOX[2] - CLIENT_BOX[0] - width
    ) // 2 - bbox[0]

    y = CLIENT_BOX[1] + (
        CLIENT_BOX[3] - CLIENT_BOX[1] - height
    ) // 2 - bbox[1]

    draw.multiline_text(
        (x, y),
        client_name,
        font=font,
        fill=NAVY,
        spacing=1,
        align="center"
    )

    # --------------------------------------
    # SCHEME LOGOS AND NAMES
    # --------------------------------------

    for box in [
        SCHEME1_LOGO_BOX,
        SCHEME1_TEXT_BOX,
        SCHEME2_LOGO_BOX,
        SCHEME2_TEXT_BOX
    ]:

        draw.rectangle(
            box,
            fill=WHITE
        )

    add_logo(
        image,
        logo1,
        SCHEME1_LOGO_BOX
    )

    add_logo(
        image,
        logo2,
        SCHEME2_LOGO_BOX
    )

    schemes = [
        (scheme1, SCHEME1_TEXT_BOX),
        (scheme2, SCHEME2_TEXT_BOX)
    ]

    for scheme_name, box in schemes:

        text = wrap_text(
            scheme_name,
            max_chars=19,
            max_lines=3
        )

        font = fit_font(
            draw,
            text,
            box[2] - box[0] - 12,
            box[3] - box[1] - 8,
            start_size=42,
            min_size=27
        )

        bbox = draw.multiline_textbbox(
            (0, 0),
            text,
            font=font,
            spacing=2
        )

        height = bbox[3] - bbox[1]

        y = box[1] + (
            box[3] - box[1] - height
        ) // 2 - bbox[1]

        draw.multiline_text(
            (box[0] + 8, y),
            text,
            font=font,
            fill=NAVY,
            spacing=2
        )

    # --------------------------------------
    # SIP DATES AND AMOUNTS
    # --------------------------------------

    for box in [
        DATE1_BOX,
        AMOUNT1_BOX,
        DATE2_BOX,
        AMOUNT2_BOX
    ]:

        draw.rectangle(
            box,
            fill=WHITE
        )

    draw_centered_text(
        draw,
        date1,
        DATE1_BOX,
        37,
        25
    )

    draw_centered_text(
        draw,
        format_amount(amount1),
        AMOUNT1_BOX,
        48,
        30
    )

    draw_centered_text(
        draw,
        date2,
        DATE2_BOX,
        37,
        25
    )

    draw_centered_text(
        draw,
        format_amount(amount2),
        AMOUNT2_BOX,
        39,
        25
    )

    # --------------------------------------
    # SAVE OUTPUT
    # --------------------------------------

    output = BytesIO()

    image.convert("RGB").save(
        output,
        format="PNG",
        optimize=True
    )

    output.seek(0)

    return output.getvalue()


# ==========================================
# APPLICATION HEADER
# ==========================================

st.title("Benchmark Investment")
st.subheader("Automated SIP Registration Poster Generator")

st.write(
    "Generate professional SIP registration posters "
    "with editable client names, scheme names, logos, "
    "SIP dates and amounts."
)

if not TEMPLATE_PATH.exists():

    st.error(
        "Original poster template is missing. "
        "Please upload it to assets/template.webp"
    )

    st.stop()


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.header("Original Poster")

    st.image(
        str(TEMPLATE_PATH),
        use_container_width=True
    )

    st.caption(
        "The original Benchmark Investment branding "
        "and background are preserved."
    )


# ==========================================
# TABS
# ==========================================

tab1, tab2 = st.tabs([
    "Single Poster Generation",
    "Bulk Excel Generation"
])


# ==========================================
# SINGLE POSTER GENERATION
# ==========================================

with tab1:

    col1, col2 = st.columns(2)

    with col1:

        st.header("Client Information")

        client = st.text_input(
            "Client Name",
            "Satishkumar Dhirubhai Vaghasiya"
        )

        st.divider()

        st.header("First Mutual Fund")

        scheme1 = st.text_input(
            "First Scheme Name",
            "Invesco Consumption Fund"
        )

        date1 = st.text_input(
            "First SIP Date",
            "05"
        )

        amount1 = st.text_input(
            "First SIP Amount",
            "2500"
        )

        logo1_upload = st.file_uploader(
            "Upload First AMC Logo (Optional)",
            type=["png", "jpg", "jpeg", "webp"],
            key="logo1"
        )

        st.divider()

        st.header("Second Mutual Fund")

        scheme2 = st.text_input(
            "Second Scheme Name",
            "Motilal Oswal Innovation Opportunities Fund"
        )

        date2 = st.text_input(
            "Second SIP Date",
            "05"
        )

        amount2 = st.text_input(
            "Second SIP Amount",
            "2500"
        )

        logo2_upload = st.file_uploader(
            "Upload Second AMC Logo (Optional)",
            type=["png", "jpg", "jpeg", "webp"],
            key="logo2"
        )

        generate = st.button(
            "Generate Poster",
            type="primary",
            use_container_width=True
        )

    with col2:

        st.header("Poster Preview")

        if generate:

            if not all([
                client.strip(),
                scheme1.strip(),
                scheme2.strip(),
                date1.strip(),
                amount1.strip(),
                date2.strip(),
                amount2.strip()
            ]):

                st.warning(
                    "Please complete all required fields."
                )

            else:

                with st.spinner(
                    "Generating your poster..."
                ):

                    logo1 = get_amc_logo(
                        scheme1,
                        logo1_upload
                    )

                    logo2 = get_amc_logo(
                        scheme2,
                        logo2_upload
                    )

                    poster = generate_poster(
                        client,
                        scheme1,
                        scheme2,
                        date1,
                        amount1,
                        date2,
                        amount2,
                        logo1,
                        logo2
                    )

                st.image(
                    poster,
                    use_container_width=True
                )

                filename = re.sub(
                    r"[^A-Za-z0-9_-]+",
                    "_",
                    client
                )

                st.download_button(
                    "Download Poster PNG",
                    data=poster,
                    file_name=f"{filename}_SIP_Poster.png",
                    mime="image/png",
                    use_container_width=True
                )

                if logo1 is None or logo2 is None:

                    st.warning(
                        "One or both AMC logos could not be "
                        "retrieved. Please upload the correct logo."
                    )

                else:

                    st.success(
                        "Poster generated. Please verify the "
                        "logos before sharing."
                    )

        else:

            st.info(
                "Enter client and mutual fund details, "
                "then click Generate Poster."
            )


# ==========================================
# BULK EXCEL GENERATION
# ==========================================

with tab2:

    st.header("Bulk Poster Generation")

    st.write(
        "Upload an Excel file containing multiple clients. "
        "The application will generate one poster per row."
    )

    sample = pd.DataFrame({

        "client_name": [
            "Rahul Patel",
            "Amit Shah"
        ],

        "scheme1_name": [
            "Invesco Consumption Fund",
            "HDFC Flexi Cap Fund"
        ],

        "scheme2_name": [
            "Motilal Oswal Innovation Opportunities Fund",
            "SBI Small Cap Fund"
        ],

        "sip_date1": [
            "05",
            "10"
        ],

        "sip_amount1": [
            2500,
            3000
        ],

        "sip_date2": [
            "05",
            "15"
        ],

        "sip_amount2": [
            2500,
            5000
        ]

    })

    excel_buffer = BytesIO()

    sample.to_excel(
        excel_buffer,
        index=False
    )

    st.download_button(
        "Download Sample Excel",
        excel_buffer.getvalue(),
        "Benchmark_Investment_Sample.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    uploaded_excel = st.file_uploader(
        "Upload Client Excel File",
        type=["xlsx", "xls"]
    )

    if uploaded_excel:

        try:

            df = pd.read_excel(
                uploaded_excel
            ).fillna("")

            required_columns = [
                "client_name",
                "scheme1_name",
                "scheme2_name"
            ]

            missing = [
                col for col in required_columns
                if col not in df.columns
            ]

            if missing:

                st.error(
                    "Missing columns: " + ", ".join(missing)
                )

            else:

                defaults = {
                    "sip_date1": "05",
                    "sip_amount1": 2500,
                    "sip_date2": "05",
                    "sip_amount2": 2500
                }

                for column, default in defaults.items():

                    if column not in df.columns:
                        df[column] = default

                st.success(
                    f"{len(df)} client records found."
                )

                st.dataframe(
                    df,
                    use_container_width=True
                )

                if st.button(
                    "Generate All Posters",
                    type="primary",
                    use_container_width=True
                ):

                    zip_buffer = BytesIO()

                    failures = []
                    generated = 0

                    progress = st.progress(0)

                    with zipfile.ZipFile(
                        zip_buffer,
                        "w",
                        compression=zipfile.ZIP_DEFLATED
                    ) as archive:

                        for index, row in df.iterrows():

                            try:

                                client = str(
                                    row["client_name"]
                                ).strip()

                                scheme1 = str(
                                    row["scheme1_name"]
                                ).strip()

                                scheme2 = str(
                                    row["scheme2_name"]
                                ).strip()

                                if not all([
                                    client,
                                    scheme1,
                                    scheme2
                                ]):

                                    raise ValueError(
                                        "Missing client or scheme name"
                                    )

                                logo1 = get_amc_logo(
                                    scheme1
                                )

                                logo2 = get_amc_logo(
                                    scheme2
                                )

                                poster = generate_poster(

                                    client,

                                    scheme1,
                                    scheme2,

                                    row["sip_date1"],
                                    row["sip_amount1"],

                                    row["sip_date2"],
                                    row["sip_amount2"],

                                    logo1,
                                    logo2
                                )

                                filename = (
                                    f"{index + 1:04d}_"
                                    f"{re.sub(r'[^A-Za-z0-9_-]+', '_', client)}"
                                    f"_SIP_Poster.png"
                                )

                                archive.writestr(
                                    filename,
                                    poster
                                )

                                generated += 1

                            except Exception as error:

                                failures.append(
                                    f"Row {index + 2}: {error}"
                                )

                            progress.progress(
                                (index + 1) / len(df)
                            )

                    zip_buffer.seek(0)

                    st.success(
                        f"{generated} posters generated successfully."
                    )

                    st.download_button(
                        "Download All Posters ZIP",
                        zip_buffer.getvalue(),
                        "Benchmark_Investment_Posters.zip",
                        mime="application/zip",
                        use_container_width=True
                    )

                    if failures:

                        st.warning(
                            "Some rows could not be generated:\n\n"
                            + "\n".join(failures[:30])
                        )

        except Exception as error:

            st.error(
                f"Unable to process Excel file: {error}"
            )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Benchmark Investment | SIP Registration Poster Generator"
)
