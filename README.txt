BENCHMARK INVESTMENT – AUTO SIP POSTER GENERATOR

WHAT IT DOES
- Uses the supplied poster as a fixed 1254 x 1254 background.
- Replaces the client name, two mutual-fund scheme names and the two fund-house logos.
- Supports one poster at a time and bulk generation from Excel.
- Exports PNG files; bulk posters are delivered in one ZIP.

RUN ON WINDOWS
1. Install Python 3.10 or newer from https://www.python.org/downloads/
2. Extract this ZIP to a folder.
3. Open Command Prompt in that folder.
4. Run:  py -m pip install -r requirements.txt
5. Run:  py -m streamlit run app.py
6. A browser tab will open with the generator.

BULK EXCEL FORMAT
Required column headings (exact spelling):
client_name | scheme1 | scheme2
Each row produces one PNG poster. Use the Excel template available in the app's “Excel template” tab.

LOGOS
The app tries to identify the AMC (fund house) from the scheme name and retrieve its website favicon. This is best-effort and is not guaranteed to be the exact official logo or a high-resolution logo. For a perfect match, use the optional manual logo upload in Single poster mode. Review logos before sending posters to clients.

TEMPLATE
Keep template.webp in the same folder as app.py. Do not rename it.

CUSTOMIZATION NOTE
The original poster's SIP dates and SIP amounts remain unchanged. The current version edits only the client name, scheme names and logos, as requested.
