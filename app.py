import io, os, re, zipfile, hashlib
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import pandas as pd
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE = Path(__file__).parent
TEMPLATE_PATH = BASE / 'template.webp'
W, H = 1254, 1254
NAVY = (8, 28, 88)
CARD = (246, 248, 252)

# AMC names/domains used to identify the fund house from a scheme name.
AMC_DOMAINS = {
    'invesco': 'invesco.com', 'motilal oswal': 'motilaloswalmf.com',
    'sbi': 'sbimf.com', 'hdfc': 'hdfcfund.com', 'icici prudential': 'icicipruamc.com',
    'nippon': 'nipponindiamf.com', 'kotak': 'kotakmf.com', 'axis': 'axismf.com',
    'dsp': 'dspim.com', 'mirae': 'miraeassetmf.co.in', 'tata': 'tatamutualfund.com',
    'aditya birla': 'mutualfund.adityabirlacapital.com', 'franklin': 'franklintempletonindia.com',
    'hsbc': 'hsbc.co.in', 'uti': 'utimf.com', 'bandhan': 'bandhanmutual.com',
    'canara robeco': 'canararobeco.com', 'quant': 'quantmutual.com', 'union': 'unionmf.com',
    'lic': 'licmf.com', 'edelweiss': 'edelweissmf.com', 'pgim': 'pgimindiamf.com',
    'jm financial': 'jmmutualfund.com', 'mahindra manulife': 'mahindramanulife.com'
}

@st.cache_data(show_spinner=False, ttl=86400)
def fetch_logo(domain: str):
    """Fetch an AMC favicon. It is a best-effort logo source, not a guaranteed official high-res logo."""
    url = f'https://www.google.com/s2/favicons?domain={quote(domain)}&sz=256'
    try:
        r = requests.get(url, timeout=12, headers={'User-Agent': 'Mozilla/5.0'})
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert('RGBA')
        if im.width < 24 or im.height < 24:
            return None
        return im
    except Exception:
        return None

def identify_amc(scheme: str):
    s = (scheme or '').lower()
    # Longest keys first to avoid matching a short name prematurely.
    for key in sorted(AMC_DOMAINS, key=len, reverse=True):
        if key in s:
            return key, AMC_DOMAINS[key]
    return None, None

def load_font(size, bold=True):
    candidates = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def fit_font(draw, text, max_width, start=43, minimum=20, bold=True):
    for size in range(start, minimum - 1, -1):
        f = load_font(size, bold)
        if draw.textbbox((0, 0), text, font=f)[2] <= max_width:
            return f
    return load_font(minimum, bold)

def wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines, current = [], ''
    for word in words:
        trial = f'{current} {word}'.strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_width or not current:
            current = trial
        else:
            lines.append(current); current = word
    if current: lines.append(current)
    return lines

def make_monogram(scheme):
    amc, _ = identify_amc(scheme)
    display = {
        'invesco':'INVESCO', 'motilal oswal':'motilal oswal', 'aditya birla':'ADITYA BIRLA',
        'icici prudential':'ICICI Prudential', 'nippon':'NIPPON INDIA', 'canara robeco':'Canara Robeco',
        'mahindra manulife':'Mahindra Manulife'
    }.get(amc, (amc or str(scheme).split()[0]).upper())
    im = Image.new('RGBA', (260, 90), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    size = 28 if len(display) < 14 else 21
    f = load_font(size, True)
    bb = d.textbbox((0,0), display, font=f)
    d.text(((260-(bb[2]-bb[0]))/2, 17), display, font=f, fill=(18,55,125,255))
    sub = load_font(16, True)
    sb = d.textbbox((0,0), 'Mutual Fund', font=sub)
    d.text(((260-(sb[2]-sb[0]))/2, 53), 'Mutual Fund', font=sub, fill=(18,55,125,255))
    return im

def get_logo(scheme, uploaded=None):
    if uploaded is not None:
        try: return Image.open(uploaded).convert('RGBA')
        except Exception: pass
    _, domain = identify_amc(scheme)
    if domain:
        logo = fetch_logo(domain)
        if logo: return logo
    return make_monogram(scheme)

def paste_logo(canvas, logo, box):
    x1,y1,x2,y2 = box
    # Contain the logo, preserving its proportions and transparent background.
    logo = logo.copy()
    logo.thumbnail((x2-x1, y2-y1), Image.Resampling.LANCZOS)
    x = x1 + (x2-x1-logo.width)//2
    y = y1 + (y2-y1-logo.height)//2
    canvas.alpha_composite(logo, (x,y))

def render_poster(client, scheme1, scheme2, logo1=None, logo2=None):
    base = Image.open(TEMPLATE_PATH).convert('RGBA')
    d = ImageDraw.Draw(base)
    # Clear only the variable text/logo zones. Borders, dividers, dates, amounts and artwork remain.
    d.rounded_rectangle((478, 496, 1125, 563), radius=5, fill=(255, 248, 242, 255))
    d.rectangle((377, 631, 666, 715), fill=(247, 249, 252, 255))
    d.rectangle((377, 766, 666, 875), fill=(247, 249, 252, 255))
    d.rectangle((62, 625, 342, 715), fill=(247, 249, 252, 255))
    d.rectangle((62, 766, 342, 876), fill=(247, 249, 252, 255))

    # Client name
    client = str(client or '').strip() or 'Client Name'
    cf = fit_font(d, client, 625, start=43, minimum=23, bold=True)
    bb = d.textbbox((0,0), client, font=cf)
    cy = 528 - (bb[3]-bb[1])/2 - bb[1]
    d.text((488, cy), client, font=cf, fill=NAVY)

    # Scheme names, aligned within their original name columns.
    for text, top, bottom in [(scheme1, 635, 712), (scheme2, 770, 872)]:
        text = str(text or '').strip() or 'Mutual Fund Scheme'
        maxw = 278
        chosen = None
        for size in range(34, 20, -1):
            f = load_font(size, True)
            lines = wrap_text(d, text, f, maxw)
            if len(lines) <= (2 if bottom-top < 90 else 3):
                chosen = (f, lines); break
        if chosen is None:
            f = load_font(21, True); lines = wrap_text(d, text, f, maxw)[:3]
        else: f, lines = chosen
        line_h = f.size + 5
        total_h = len(lines)*line_h - 5
        y = top + ((bottom-top-total_h)//2)
        for line in lines:
            d.text((382, y), line, font=f, fill=(13, 24, 75, 255))
            y += line_h

    paste_logo(base, get_logo(scheme1, logo1), (69, 638, 337, 704))
    paste_logo(base, get_logo(scheme2, logo2), (69, 778, 337, 864))
    out = io.BytesIO()
    base.convert('RGB').save(out, format='PNG', optimize=True)
    out.seek(0)
    return out.getvalue()

st.set_page_config(page_title='Benchmark Investment | Auto Poster Generator', page_icon='📈', layout='wide')
st.title('Benchmark Investment – SIP Registration Poster Generator')
st.caption('Keep the original poster design; replace the client name, two scheme names and their AMC logos.')

with st.sidebar:
    st.header('Fixed template')
    st.image(str(TEMPLATE_PATH), use_container_width=True)
    st.caption('The supplied 1254 × 1254 poster is used as the fixed background.')
    st.info('Logo lookup is best-effort and uses the AMC name detected in the scheme name. Upload a logo if the automatic match is incorrect.')

tab1, tab2, tab3 = st.tabs(['Single poster', 'Bulk from Excel', 'Excel template'])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        client = st.text_input('Client name', 'Satishkumar Dhirubhai Vaghasiya')
        scheme1 = st.text_input('First mutual fund scheme', 'Invesco Consumption Fund')
        up1 = st.file_uploader('Optional: upload first AMC logo (PNG/JPG)', type=['png','jpg','jpeg'], key='single_logo1')
    with c2:
        scheme2 = st.text_input('Second mutual fund scheme', 'Motilal Oswal Innovation Opportunities Fund')
        up2 = st.file_uploader('Optional: upload second AMC logo (PNG/JPG)', type=['png','jpg','jpeg'], key='single_logo2')
        st.caption('SIP dates and amounts remain as shown in the original template.')
    if st.button('Generate poster', type='primary', key='single_generate'):
        if not client.strip() or not scheme1.strip() or not scheme2.strip():
            st.error('Please enter the client name and both scheme names.')
        else:
            with st.spinner('Preparing poster and looking up AMC logos…'):
                result = render_poster(client, scheme1, scheme2, up1, up2)
            st.image(result, caption='Generated SIP registration poster', use_container_width=True)
            safe = re.sub(r'[^A-Za-z0-9_-]+','_',client.strip())[:50] or 'client'
            st.download_button('Download PNG', result, file_name=f'{safe}_SIP_Registration.png', mime='image/png')

with tab2:
    st.markdown('Upload an Excel file with columns: **client_name, scheme1, scheme2**. Each row creates one poster.')
    st.caption('Optional columns: logo1_path and logo2_path are not required; the app tries automatic AMC-logo lookup for each scheme.')
    excel = st.file_uploader('Upload client Excel file (.xlsx)', type=['xlsx'], key='bulk_excel')
    if excel is not None:
        try:
            df = pd.read_excel(excel).fillna('')
            required = {'client_name','scheme1','scheme2'}
            missing = required - set(df.columns)
            if missing:
                st.error('Missing required columns: ' + ', '.join(sorted(missing)))
            else:
                st.dataframe(df.head(10), use_container_width=True)
                st.write(f'{len(df)} client row(s) found.')
                if st.button('Generate all posters', type='primary'):
                    zip_buffer = io.BytesIO()
                    progress = st.progress(0)
                    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                        for i, row in df.iterrows():
                            client_name = str(row['client_name']).strip()
                            s1, s2 = str(row['scheme1']).strip(), str(row['scheme2']).strip()
                            if not client_name or not s1 or not s2:
                                continue
                            png = render_poster(client_name, s1, s2)
                            safe = re.sub(r'[^A-Za-z0-9_-]+','_',client_name)[:50] or f'client_{i+1}'
                            zf.writestr(f'{i+1:03d}_{safe}.png', png)
                            progress.progress((i+1)/len(df))
                    zip_buffer.seek(0)
                    st.success('Posters generated. Download the ZIP file below.')
                    st.download_button('Download all posters (ZIP)', zip_buffer.getvalue(), file_name='Benchmark_Investment_Posters.zip', mime='application/zip')
        except Exception as e:
            st.error(f'Could not read this Excel file: {e}')

with tab3:
    sample = pd.DataFrame([
        {'client_name':'Satishkumar Dhirubhai Vaghasiya','scheme1':'Invesco Consumption Fund','scheme2':'Motilal Oswal Innovation Opportunities Fund'},
        {'client_name':'Example Client Two','scheme1':'SBI Small Cap Fund','scheme2':'HDFC Flexi Cap Fund'}
    ])
    x = io.BytesIO()
    with pd.ExcelWriter(x, engine='openpyxl') as writer:
        sample.to_excel(writer, index=False, sheet_name='Clients')
    st.download_button('Download sample Excel template', x.getvalue(), file_name='Benchmark_Bulk_Input_Template.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    st.dataframe(sample, use_container_width=True)

st.divider()
st.caption('Important: This tool changes only the requested fields. Automatic logos are fetched from website favicons and may be low-resolution or mismatched; verify each logo before sharing a poster. No client data is uploaded to a third-party service by this app, but logo lookups contact Google favicon service.')
