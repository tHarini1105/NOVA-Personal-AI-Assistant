from html import escape
import streamlit as st
from datetime import date, datetime, timedelta
from database import init_db, query, execute, execute_batch
from services.ai_service import ask, chat_reply, generate_quiz
from services.resume_service import extract_pdf

st.set_page_config(page_title="Nova · Personal AI", page_icon="✦", layout="wide")
init_db()
theme_row=query("SELECT value FROM preferences WHERE key='theme'")
theme=theme_row[0][0] if theme_row else "Dark"

palette = ({
    "bg": "#0b1020", "surface": "#121a2e", "surface_alt": "#1b2540",
    "sidebar": "#0e1528", "border": "#2c3754", "text": "#f0f2ff",
    "muted": "#a8b1cb", "accent": "#a78bfa", "accent_text": "#21143f",
    "accent_secondary": "#2dd4bf", "focus": "#c4b5fd", "success_bg": "#102c2a", "success_text": "#b8f3e8",
    "warning_bg": "#33260f", "warning_text": "#f6dda3", "error_bg": "#351b20",
    "error_text": "#ffd0d0", "info_bg": "#18223c", "info_text": "#d8defb",
} if theme == "Dark" else {
    "bg": "#f7f6ff", "surface": "#ffffff", "surface_alt": "#efedff",
    "sidebar": "#f0efff", "border": "#dcd9f2", "text": "#26233d",
    "muted": "#625d7b", "accent": "#6250c5", "accent_text": "#ffffff",
    "accent_secondary": "#0f8179", "focus": "#5544bb", "success_bg": "#e7f7f2", "success_text": "#155c51",
    "warning_bg": "#fff6df", "warning_text": "#713f12", "error_bg": "#fff0f0",
    "error_text": "#7f1d1d", "info_bg": "#edf4fc", "info_text": "#1e3a5f",
})
st.markdown(f'''<style>
:root {{
  color-scheme: {"dark" if theme == "Dark" else "light"};
  --primary-color: {palette["accent"]} !important; --background-color: {palette["bg"]} !important;
  --secondary-background-color: {palette["surface"]} !important; --text-color: {palette["text"]} !important;
  --nova-bg: {palette["bg"]}; --nova-surface: {palette["surface"]};
  --nova-surface-alt: {palette["surface_alt"]}; --nova-sidebar: {palette["sidebar"]};
  --nova-border: {palette["border"]}; --nova-text: {palette["text"]};
  --nova-muted: {palette["muted"]}; --nova-accent: {palette["accent"]};
  --nova-accent-secondary: {palette["accent_secondary"]};
  --nova-accent-text: {palette["accent_text"]}; --nova-focus: {palette["focus"]};
  --nova-success-bg: {palette["success_bg"]}; --nova-success-text: {palette["success_text"]};
  --nova-warning-bg: {palette["warning_bg"]}; --nova-warning-text: {palette["warning_text"]};
  --nova-error-bg: {palette["error_bg"]}; --nova-error-text: {palette["error_text"]};
  --nova-info-bg: {palette["info_bg"]}; --nova-info-text: {palette["info_text"]};
}}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
  background: var(--nova-bg); color: var(--nova-text); font-family: Inter, 'Segoe UI', system-ui, sans-serif;
}}
[data-testid="stAppViewContainer"] {{ background-image: radial-gradient(ellipse at 92% 0%, color-mix(in srgb, var(--nova-accent) 7%, transparent), transparent 34%); }}
[data-testid="stHeader"] {{ background: var(--nova-bg); }}
[data-testid="stAppDeployButton"], [data-testid="stDeployButton"], [data-testid="stMainMenu"],
[data-testid="stHeader"] button[aria-label="Main menu"],
[data-testid="stToolbar"] button[aria-label="Main menu"] {{ display: none !important; }}
[data-testid="stSidebar"] {{ background: var(--nova-sidebar); border-right: 1px solid var(--nova-border); }}
[data-testid="stSidebar"] > div:first-child {{ width: min(18rem, 82vw) !important; }}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{ padding: 1rem .85rem 1.25rem; overflow-x: hidden; }}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] label {{ color: var(--nova-text); min-width: 0; }}
[data-testid="stSidebar"] [data-testid="stRadio"] {{ width: 100%; min-width: 0; }}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {{ width: 100%; min-width: 0; gap: .12rem; }}
[data-testid="stSidebar"] [data-testid="stRadioOption"] {{ width: 100% !important; box-sizing: border-box; }}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] {{
  width: 100%; min-width: 0; max-width: 100%; overflow: hidden; padding: .48rem .62rem; margin: .08rem 0;
  border: 1px solid transparent; border-left: 2px solid transparent; border-radius: 10px;
  transition: background-color .15s ease, border-color .15s ease;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:hover {{ background: var(--nova-surface-alt) !important; }}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] {{
  background: linear-gradient(100deg, color-mix(in srgb, var(--nova-accent) 18%, var(--nova-surface)) 0%, var(--nova-surface-alt) 100%) !important;
  border-color: color-mix(in srgb, var(--nova-accent) 28%, var(--nova-border));
  border-left-color: var(--nova-accent); color: var(--nova-text) !important; font-weight: 650;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {{
  background: linear-gradient(100deg, color-mix(in srgb, var(--nova-accent) 24%, var(--nova-surface)) 0%, color-mix(in srgb, var(--nova-accent) 10%, var(--nova-surface-alt)) 100%) !important;
  border: 1px solid color-mix(in srgb, var(--nova-accent) 45%, var(--nova-border)) !important;
  border-left: 2px solid var(--nova-accent) !important; border-radius: 10px;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {{ display: none !important; }}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] label,
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] p {{ white-space: normal !important; overflow-wrap: anywhere; }}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ min-width: 0; }}
[data-testid="stSidebar"] hr {{ border-color: var(--nova-border); }}
.block-container {{ padding: 2rem 2rem 3rem; max-width: 1240px; }}
h1, h2, h3, h4 {{ color: var(--nova-text); font-family: Inter, 'Segoe UI', system-ui, sans-serif; letter-spacing: -.025em; }}
h1 {{ font-weight: 750; }} h2, h3 {{ font-weight: 700; }}
p, li, label, [data-testid="stCaptionContainer"], .stMarkdown {{ color: var(--nova-text); }}
.muted, [data-testid="stCaptionContainer"] {{ color: var(--nova-muted) !important; }}
a {{ color: var(--nova-accent); }}
.hero {{ padding: 22px 26px; border: 1px solid color-mix(in srgb, var(--nova-accent) 28%, var(--nova-border)); border-left: 3px solid var(--nova-accent-secondary); border-radius: 14px; background: linear-gradient(118deg, color-mix(in srgb, var(--nova-accent) 17%, var(--nova-surface)) 0%, var(--nova-surface) 55%, color-mix(in srgb, var(--nova-accent-secondary) 13%, var(--nova-surface)) 100%); box-shadow: 0 10px 28px rgba(15, 20, 45, .08); margin: 1.2rem 0 1.6rem; }}
.hero h2 {{ margin: .35rem 0 .45rem; }}
.pill {{ color: var(--nova-accent); font-size: .76rem; font-weight: 700; letter-spacing: .08em; }}
div[data-testid="stMetric"] {{ background: linear-gradient(145deg, var(--nova-surface), var(--nova-surface-alt)); border: 1px solid var(--nova-border); border-top: 2px solid var(--nova-accent); padding: 16px 18px; border-radius: 12px; box-shadow: 0 6px 18px rgba(15, 20, 45, .07); }}
div[data-testid="stMetric"]:hover {{ border-color: color-mix(in srgb, var(--nova-accent) 40%, var(--nova-border)); box-shadow: 0 8px 22px rgba(15, 20, 45, .11); }}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {{ color: var(--nova-muted) !important; }}
[data-testid="stMetricValue"] {{ color: var(--nova-text) !important; font-weight: 700; }}
[data-testid="stMetricDelta"] {{ color: var(--nova-muted) !important; }}
.stButton > button, [data-testid="stFormSubmitButton"] button, [data-testid="stDownloadButton"] button {{
  min-height: 2.5rem; border-radius: 9px; border: 1px solid var(--nova-border);
  background: var(--nova-surface-alt); color: var(--nova-text); font-weight: 600;
  transition: background-color .15s ease, border-color .15s ease, transform .15s ease;
}}
.stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover, [data-testid="stDownloadButton"] button:hover {{
  border-color: var(--nova-accent); background: var(--nova-surface); color: var(--nova-text);
}}
.stButton > button[data-testid="baseButton-primary"], [data-testid="stFormSubmitButton"] button[data-testid="baseButton-primary"] {{
  background: linear-gradient(135deg, var(--nova-accent), var(--nova-accent-secondary)) !important;
  border-color: transparent !important; color: #fff !important; box-shadow: 0 4px 12px color-mix(in srgb, var(--nova-accent) 20%, transparent);
}}
.st-key-quick_action_ask button {{ background: linear-gradient(130deg, var(--nova-accent), color-mix(in srgb, var(--nova-accent) 78%, #553db7)) !important; color: #fff !important; border-color: transparent !important; }}
.st-key-quick_action_java button {{ background: linear-gradient(130deg, var(--nova-accent-secondary), color-mix(in srgb, var(--nova-accent-secondary) 78%, #146e72)) !important; color: #062c30 !important; border-color: transparent !important; }}
.st-key-quick_action_resume button {{ background: var(--nova-surface-alt) !important; color: var(--nova-text) !important; border-color: color-mix(in srgb, var(--nova-accent) 45%, var(--nova-border)) !important; }}
.st-key-quick_action_task button {{ background: color-mix(in srgb, var(--nova-accent) 13%, var(--nova-surface)) !important; color: var(--nova-text) !important; border-color: color-mix(in srgb, var(--nova-accent-secondary) 38%, var(--nova-border)) !important; }}
.st-key-quick_action_ask button:hover, .st-key-quick_action_java button:hover,
.st-key-quick_action_resume button:hover, .st-key-quick_action_task button:hover {{ filter: brightness(1.08); transform: translateY(-1px); }}
.stButton > button:focus-visible, [data-testid="stFormSubmitButton"] button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible, input:focus-visible, textarea:focus-visible {{
  outline: 2px solid var(--nova-focus) !important; outline-offset: 2px;
}}
.stButton > button:disabled, [data-testid="stFormSubmitButton"] button:disabled {{ opacity: .55; color: var(--nova-muted); cursor: not-allowed; }}
input, textarea, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {{
  color: var(--nova-text) !important; background: var(--nova-surface) !important;
  border-color: var(--nova-border) !important; caret-color: var(--nova-accent);
}}
[data-baseweb="input"], [data-baseweb="textarea"] {{
  background: var(--nova-surface) !important; border-color: var(--nova-border) !important;
  border-radius: 8px;
}}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within,
[data-baseweb="select"]:focus-within {{ border-color: var(--nova-focus) !important; box-shadow: 0 0 0 1px var(--nova-focus) !important; }}
[data-testid="stDateInput"] input, input[type="date"] {{
  color-scheme: {"dark" if theme == "Dark" else "light"};
  color: var(--nova-text) !important; background-color: var(--nova-surface) !important;
}}
[data-testid="stDateInput"], [data-testid="stDateInput"] > div,
[data-testid="stDateInput"] [role="group"] {{
  color: var(--nova-text) !important; background: var(--nova-surface) !important; border-color: var(--nova-border) !important;
}}
[data-testid="stDateInput"] [role="spinbutton"] {{ color: var(--nova-text) !important; background: transparent !important; }}
[data-testid="stDateInput"] [data-baseweb="input"] {{ background: var(--nova-surface) !important; }}
[data-baseweb="calendar"], [data-baseweb="calendar"] *, [data-baseweb="datepicker"], [data-baseweb="datepicker"] * {{
  color: var(--nova-text) !important; border-color: var(--nova-border) !important;
}}
[data-baseweb="calendar"], [data-baseweb="datepicker"] {{ background: var(--nova-surface) !important; }}
[data-baseweb="calendar"] [role="grid"], [data-baseweb="calendar"] [role="row"],
[data-baseweb="calendar"] [role="gridcell"] {{ background: var(--nova-surface) !important; }}
[data-baseweb="calendar"] button {{ color: var(--nova-text) !important; background: transparent !important; }}
[data-baseweb="calendar"] button:hover {{ background: var(--nova-surface-alt) !important; }}
[data-baseweb="calendar"] [aria-selected="true"], [data-baseweb="calendar"] [aria-pressed="true"] {{
  background: var(--nova-accent) !important; color: var(--nova-accent-text) !important;
}}
[data-baseweb="calendar"] [aria-current="date"] {{ outline: 1px solid var(--nova-accent) !important; }}
[data-baseweb="calendar"] [aria-disabled="true"] {{ color: var(--nova-muted) !important; opacity: .55; }}
[role="dialog"], [data-testid="stPopover"] {{ background: var(--nova-surface) !important; color: var(--nova-text) !important; }}
[role="dialog"] *, [data-testid="stPopover"] * {{ color: var(--nova-text) !important; border-color: var(--nova-border) !important; }}
[role="dialog"] table[aria-label^="Choose date"], [role="dialog"] table[aria-label^="Choose date"] * {{
  background-color: var(--nova-surface) !important; color: var(--nova-text) !important;
}}
[role="dialog"] table[aria-label^="Choose date"] button:hover {{ background: var(--nova-surface-alt) !important; }}
[role="dialog"] table[aria-label^="Choose date"] [aria-pressed="true"],
[role="dialog"] table[aria-label^="Choose date"] [aria-selected="true"] {{
  background: var(--nova-accent) !important; color: var(--nova-accent-text) !important;
}}
[role="dialog"] button[aria-label="Previous month"], [role="dialog"] button[aria-label="Next month"] {{
  color: var(--nova-text) !important; background: var(--nova-surface-alt) !important;
}}
[role="dialog"] button[aria-label="Previous month"]:hover, [role="dialog"] button[aria-label="Next month"]:hover {{
  color: var(--nova-accent) !important; border-color: var(--nova-accent) !important;
}}
[role="dialog"] [aria-current="date"] {{ outline: 1px solid var(--nova-accent) !important; }}
[role="dialog"] [aria-disabled="true"] {{ color: var(--nova-muted) !important; opacity: .78; }}
div:has(> table[aria-label^="Choose date"]), div:has(> div > table[aria-label^="Choose date"]) {{
  background: var(--nova-surface) !important; color: var(--nova-text) !important; border-color: var(--nova-border) !important;
}}
div:has(> div > table[aria-label^="Choose date"]) button {{
  color: var(--nova-text) !important; background: var(--nova-surface) !important; border-color: var(--nova-border) !important;
}}
div:has(> div > table[aria-label^="Choose date"]) button:hover {{ background: var(--nova-surface-alt) !important; }}
button[aria-label="Previous month"], button[aria-label="Next month"] {{
  color: var(--nova-text) !important; background: var(--nova-surface-alt) !important;
}}
table[aria-label^="Choose date"], table[aria-label^="Choose date"] * {{ color: var(--nova-text) !important; }}
table[aria-label^="Choose date"] th, table[aria-label^="Choose date"] td {{ background: var(--nova-surface) !important; }}
table[aria-label^="Choose date"] button {{ background: transparent !important; color: var(--nova-text) !important; border-color: transparent !important; }}
table[aria-label^="Choose date"] button:hover {{ background: var(--nova-surface-alt) !important; }}
table[aria-label^="Choose date"] button[aria-pressed="true"],
table[aria-label^="Choose date"] button[aria-selected="true"] {{ background: var(--nova-accent) !important; color: var(--nova-accent-text) !important; }}
table[aria-label^="Choose date"] [aria-disabled="true"] {{ color: var(--nova-muted) !important; opacity: .78; }}
input:disabled, textarea:disabled, [aria-disabled="true"] {{ opacity: .62; color: var(--nova-muted) !important; }}
input[type="checkbox"], input[type="radio"] {{ accent-color: var(--nova-accent) !important; }}
[role="radio"][aria-checked="true"], [role="checkbox"][aria-checked="true"] {{ accent-color: var(--nova-accent) !important; color: var(--nova-accent) !important; }}
input::placeholder, textarea::placeholder {{ color: var(--nova-muted) !important; opacity: .85; }}
[data-baseweb="select"] > div, [data-baseweb="popover"] > div, [role="listbox"], [role="option"] {{
  color: var(--nova-text) !important; background: var(--nova-surface) !important; border-color: var(--nova-border) !important;
}}
[data-baseweb="select"] [aria-hidden="true"] {{ background: var(--nova-surface) !important; color: var(--nova-muted) !important; }}
[data-baseweb="select"] svg {{ fill: var(--nova-muted) !important; }}
[data-testid="stSelectbox"] button, [data-testid="stMultiSelect"] button,
[data-baseweb="select"] button, [data-baseweb="select"] [role="button"] {{
  background: var(--nova-surface) !important; color: var(--nova-muted) !important;
}}
[data-baseweb="select"] *, [data-baseweb="select"] *::before, [data-baseweb="select"] *::after {{
  background-color: var(--nova-surface) !important; color: var(--nova-text) !important; border-color: var(--nova-border) !important;
}}
[data-testid="stRadioOption"]:has(input:checked) [class*="e1dm8mpf4"],
[data-testid="stRadioOption"]:has(input:checked) > div > div:first-child {{
  background-color: var(--nova-accent) !important; border-color: var(--nova-accent) !important;
}}
[role="option"]:hover, [role="option"][aria-selected="true"] {{ background: var(--nova-surface-alt) !important; color: var(--nova-text) !important; }}
[data-testid="stTabs"] [role="tab"] {{ color: var(--nova-muted); }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ color: var(--nova-accent); }}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{ background: var(--nova-accent); }}
[data-testid="stExpander"] {{ background: var(--nova-surface); border: 1px solid var(--nova-border); border-radius: 10px; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{ color: var(--nova-text); }}
[data-testid="stChatMessage"] {{ background: var(--nova-surface); border: 1px solid var(--nova-border); border-radius: 12px; }}
[data-testid="stChatInput"] {{
  background: var(--nova-surface) !important; border: 1px solid var(--nova-border) !important;
  border-radius: 14px !important; box-shadow: none !important; outline: none !important;
  width: 100%; max-width: 100%; box-sizing: border-box; overflow: hidden;
  transition: border-color .15s ease, box-shadow .15s ease;
}}
[data-testid="stChatInput"]:focus-within {{
  border-color: var(--nova-accent) !important;
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--nova-accent) 28%, transparent) !important;
}}
[data-testid="stChatInput"] > div {{
  display: flex !important; align-items: center !important; gap: .5rem !important;
  min-width: 0; width: 100%; box-sizing: border-box;
  padding: .5rem .75rem !important; margin: 0 !important;
  color: var(--nova-text) !important; background: var(--nova-surface) !important;
  border: 0 !important; border-radius: inherit !important; box-shadow: none !important; outline: none !important;
}}
[data-testid="stChatInput"] [data-testid="stChatInputTextArea"],
[data-testid="stChatInput"] textarea {{
  flex: 1 1 auto; min-width: 0; color: var(--nova-text) !important;
  -webkit-text-fill-color: var(--nova-text) !important;
  background: var(--nova-surface) !important; border: 0 !important;
  border-color: transparent !important; border-radius: 0 !important;
  box-shadow: none !important; outline: none !important;
  caret-color: var(--nova-accent-secondary) !important;
}}
[data-testid="stChatInput"] textarea::placeholder {{ color: var(--nova-muted) !important; -webkit-text-fill-color: var(--nova-muted) !important; opacity: 1 !important; }}
[data-testid="stChatInput"] button {{
  flex: 0 0 auto; align-self: center; color: #fff !important; background: var(--nova-accent) !important;
  border: 1px solid color-mix(in srgb, var(--nova-accent) 72%, var(--nova-border)) !important;
  border-radius: 10px !important; box-shadow: none !important; outline: none !important;
  transition: background-color .15s ease, border-color .15s ease, transform .15s ease, box-shadow .15s ease;
}}
[data-testid="stChatInput"] button:hover:not(:disabled) {{
  background: color-mix(in srgb, var(--nova-accent) 82%, var(--nova-accent-secondary)) !important;
  border-color: var(--nova-accent) !important; color: #fff !important; transform: translateY(-1px);
}}
[data-testid="stChatInput"] button:focus-visible {{
  outline: 2px solid var(--nova-focus) !important; outline-offset: 2px !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--nova-accent) 24%, transparent) !important;
}}
[data-testid="stChatInput"] button:disabled {{
  background: var(--nova-accent) !important; color: #fff !important; opacity: .58;
}}
[data-testid="stChatInput"] button svg {{ fill: currentColor !important; stroke: currentColor !important; }}
.nova-notice {{ padding: .75rem .95rem; margin: .4rem 0; border: 1px solid var(--nova-border); border-radius: 10px; font-weight: 500; }}
.nova-notice p {{ margin: 0; color: inherit !important; }}
.nova-notice-info {{ background: var(--nova-info-bg); color: var(--nova-info-text); }}
.nova-notice-success {{ background: var(--nova-success-bg); color: var(--nova-success-text); }}
.nova-notice-warning {{ background: var(--nova-warning-bg); color: var(--nova-warning-text); }}
.nova-notice-error {{ background: var(--nova-error-bg); color: var(--nova-error-text); }}
.nova-notice-success {{ border-left: 3px solid var(--nova-accent-secondary); }}
[data-testid="stProgressBar"] > div > div {{ background: var(--nova-accent); }}
[data-testid="stVegaLiteChart"], [data-testid="stVegaLiteChart"] .vega-embed,
[data-testid="stVegaLiteChart"] .vega-embed > div, [data-testid="stVegaLiteChart"] svg {{
  background: var(--nova-surface) !important; border-radius: 10px;
}}
[data-testid="stVegaLiteChart"] {{ border: 1px solid var(--nova-border); padding: .35rem; }}
[data-testid="stVegaLiteChart"] .vega-actions {{ background: var(--nova-surface) !important; border: 1px solid var(--nova-border); border-radius: 8px; }}
[data-testid="stVegaLiteChart"] .vega-actions button {{ color: var(--nova-text) !important; background: var(--nova-surface) !important; }}
[data-testid="stVegaLiteChart"] .vega-actions svg {{ fill: var(--nova-text) !important; background: transparent !important; }}
[data-testid="stVegaLiteChart"] button {{ color: var(--nova-text) !important; background: var(--nova-surface) !important; border-color: var(--nova-border) !important; }}
[data-testid="stVegaLiteChart"] button:hover {{ background: var(--nova-surface-alt) !important; }}
[data-testid="stElementToolbar"], [data-testid="stToolbar"] {{ background: var(--nova-surface) !important; border: 1px solid var(--nova-border) !important; border-radius: 8px; }}
[data-testid="stElementToolbar"] button, [data-testid="stToolbar"] button {{ background: var(--nova-surface) !important; color: var(--nova-text) !important; }}
[data-testid="stElementToolbar"] svg, [data-testid="stToolbar"] svg {{ color: var(--nova-text) !important; fill: var(--nova-text) !important; }}
[data-testid="stVegaLiteChart"] svg text {{ fill: var(--nova-muted) !important; }}
[data-testid="stVegaLiteChart"] svg .mark-rule, [data-testid="stVegaLiteChart"] svg .domain {{ stroke: var(--nova-border) !important; }}
pre, code {{ color: var(--nova-text); }}
pre {{ background: var(--nova-surface-alt); border: 1px solid var(--nova-border); border-radius: 9px; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--nova-border); border-radius: 10px; }}
[data-testid="stFileUploader"] section {{ background: var(--nova-surface-alt) !important; border: 1px dashed var(--nova-border) !important; border-radius: 12px; }}
[data-testid="stFileUploader"] section:hover {{ border-color: var(--nova-accent) !important; background: color-mix(in srgb, var(--nova-accent) 7%, var(--nova-surface-alt)) !important; }}
[data-testid="stFileUploader"] section, [data-testid="stFileUploader"] section * {{ color: var(--nova-text) !important; }}
[data-testid="stFileUploader"] button {{ background: var(--nova-surface) !important; color: var(--nova-text) !important; border: 1px solid var(--nova-border) !important; }}
.nova-focus-card {{ display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .72rem .9rem; margin: .42rem 0; background: linear-gradient(105deg, var(--nova-surface), var(--nova-surface-alt)); border: 1px solid var(--nova-border); border-left: 2px solid var(--nova-accent); border-radius: 10px; }}
.nova-focus-title {{ min-width: 0; color: var(--nova-text); font-weight: 600; overflow-wrap: anywhere; }}
.nova-focus-meta {{ display: flex; align-items: center; justify-content: flex-end; gap: .45rem; flex-wrap: wrap; color: var(--nova-muted); font-size: .82rem; }}
.nova-chip {{ display: inline-block; padding: .16rem .48rem; border-radius: 999px; color: var(--nova-text); background: color-mix(in srgb, var(--nova-accent) 13%, var(--nova-surface)); border: 1px solid color-mix(in srgb, var(--nova-accent) 25%, var(--nova-border)); font-weight: 600; }}
@media (max-width: 900px) {{ .block-container {{ padding: 1.4rem 1.2rem 2rem; }} }}
@media (max-width: 640px) {{
  .block-container {{ padding: 1rem .8rem 1.5rem; }} .hero {{ padding: 18px; margin: .8rem 0 1.2rem; }}
  .hero h2 {{ font-size: 1.35rem; }} div[data-testid="stMetric"] {{ padding: 12px; }}
  div[data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; gap: .65rem; }}
  div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {{ min-width: calc(50% - .4rem) !important; flex: 1 1 calc(50% - .4rem) !important; }}
}}
@media (max-width: 380px) {{ div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {{ min-width: 100% !important; flex-basis: 100% !important; }} }}
</style>''',unsafe_allow_html=True)

PAGES=["Dashboard","AI Chat","Study Assistant","Coding Assistant","Resume Analyzer","Career Assistant","Productivity","Settings"]
PAGE_ICONS={
    "Dashboard": "⌂", "AI Chat": "✧", "Study Assistant": "◈", "Coding Assistant": "⌘",
    "Resume Analyzer": "▤", "Career Assistant": "↗", "Productivity": "✓", "Settings": "⚙",
}
def sync_page_to_url():
    selected = st.session_state.get("nav_page", "Dashboard")
    if st.query_params.get("page") != selected:
        st.query_params["page"] = selected

url_page = st.query_params.get("page")
if url_page in PAGES:
    st.session_state["nav_page"] = url_page
else:
    if url_page is not None:
        del st.query_params["page"]
    if st.session_state.get("nav_page") not in PAGES:
        st.session_state["nav_page"] = "Dashboard"
    sync_page_to_url()

def navigate_to(target):
    st.session_state["nav_page"] = target
    st.query_params["page"] = target

with st.sidebar:
    st.markdown("# ✦ NOVA")
    st.caption("YOUR PERSONAL AI WORKSPACE")
    page=st.radio("Workspace",PAGES,key="nav_page",label_visibility="collapsed",on_change=sync_page_to_url,format_func=lambda item:f"{PAGE_ICONS[item]}  {item}")
    chosen_theme=st.selectbox("Theme",["Dark","Light"],index=0 if theme=="Dark" else 1)
    if chosen_theme!=theme:
        execute("INSERT OR REPLACE INTO preferences(key,value) VALUES('theme',?)",(chosen_theme,)); st.rerun()
    st.divider()
    st.markdown("👤 **My Workspace**")

def header(title,sub):
    st.title(title)
    st.markdown(f'<p class="muted">{sub}</p>',unsafe_allow_html=True)

def notice(message, kind="info"):
    role = "alert" if kind in {"warning", "error"} else "status"
    live = "assertive" if role == "alert" else "polite"
    content = escape(str(message)).replace("\n", "<br>")
    st.markdown(
        f'<div class="nova-notice nova-notice-{kind}" role="{role}" aria-live="{live}">{content}</div>',
        unsafe_allow_html=True,
    )

def ai_panel(prompt, context="You are Nova, a concise and supportive study and career assistant."):
    with st.spinner("Nova is thinking…"):
        answer=ask(prompt,context)
    st.markdown(answer)
    if not answer.startswith(("**Gemini isn’t configured", "Nova couldn’t reach Gemini")):
        st.caption("AI-generated guidance. Verify important details with reliable sources.")

if page=="Dashboard":
    header("Good morning, welcome to Nova!",date.today().strftime("%A, %B %d, %Y")+" · A little progress adds up.")
    st.markdown('<div class="hero"><div class="pill">YOUR SPACE TO GROW</div><h2>What would you like to work on today?</h2><span class="muted">Learn something new, make progress on a goal, or get unstuck.</span></div>',unsafe_allow_html=True)
    tasks=query("SELECT COUNT(*),SUM(CASE WHEN done=1 THEN 1 ELSE 0 END) FROM tasks")
    conv=query("SELECT COUNT(*) FROM conversations"); quizzes=query("SELECT COUNT(*) FROM quiz_attempts")
    a,b,c,d=st.columns(4)
    a.metric("Open tasks",(tasks[0][0] or 0)-(tasks[0][1] or 0)); b.metric("Completed",tasks[0][1] or 0); c.metric("Conversations",conv[0][0]); d.metric("Quiz attempts",quizzes[0][0])
    st.subheader("Quick actions")
    cols=st.columns(4)
    for col,label,target,key in zip(
        cols,
        ["✧ Ask Nova","⌘ Practice Java","◉ Analyze resume","＋ Add a task"],
        ["AI Chat","Coding Assistant","Resume Analyzer","Productivity"],
        ["quick_action_ask","quick_action_java","quick_action_resume","quick_action_task"],
    ):
        with col:
            st.button(label,use_container_width=True,on_click=navigate_to,args=(target,),key=key)
    st.subheader("Today's focus")
    rows=query("SELECT title,due,priority FROM tasks WHERE done=0 ORDER BY due IS NULL,due LIMIT 5")
    if rows:
        for title,due,priority in rows:
            due_text=f"Due {escape(due)}" if due else "No due date"
            st.markdown(
                f'<div class="nova-focus-card"><div class="nova-focus-title">{escape(title)}</div>'
                f'<div class="nova-focus-meta"><span class="nova-chip">{escape(priority)}</span><span>{due_text}</span></div></div>',
                unsafe_allow_html=True,
            )
    else: notice("No open tasks yet. Add one in Productivity when you’re ready.")
    st.subheader("Task progress")
    total_tasks=tasks[0][0] or 0
    completed_tasks=tasks[0][1] or 0
    open_tasks=total_tasks-completed_tasks
    if total_tasks:
        chart = {
            "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
            "data": {"values": [
                {"Status": "Completed", "Tasks": completed_tasks},
                {"Status": "Open", "Tasks": open_tasks},
            ]},
            "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
            "encoding": {
                "x": {"field": "Status", "type": "nominal", "sort": ["Completed", "Open"], "axis": {"title": None}},
                "y": {"field": "Tasks", "type": "quantitative", "title": "Tasks", "scale": {"domainMin": 0}, "axis": {"tickMinStep": 1}},
                "color": {"field": "Status", "type": "nominal", "scale": {"domain": ["Completed", "Open"], "range": [palette["accent"], palette["accent_secondary"]]}, "legend": None},
                "tooltip": [
                    {"field": "Status", "type": "nominal", "title": "Status"},
                    {"field": "Tasks", "type": "quantitative", "title": "Tasks", "format": "d"},
                ],
            },
            "height": 260,
            "background": palette["surface"],
            "config": {
                "view": {"fill": palette["surface"], "stroke": palette["border"]},
                "axis": {"labelColor": palette["muted"], "titleColor": palette["muted"], "gridColor": palette["border"],
                         "domainColor": palette["border"], "tickColor": palette["border"]},
                "axisX": {"grid": False}, "axisY": {"grid": True},
            },
        }
        st.vega_lite_chart(chart, width="stretch", theme=None)
    else:
        notice("Your task progress will appear here after you add a task.")
    recent=query("SELECT title,updated FROM conversations ORDER BY updated DESC LIMIT 3")
    if recent:
        st.subheader("Recent conversations")
        for title,updated in recent: st.caption(f"✧ {title} · {updated[:16].replace('T',' ')}")
elif page=="AI Chat":
    header("AI Chat","Ask questions, brainstorm, or think something through with Nova.")
    convs=query("SELECT id,title FROM conversations ORDER BY updated DESC")
    if st.button("＋ New conversation") or not convs:
        execute("INSERT INTO conversations(title,updated) VALUES(?,?)",("New conversation",datetime.now().isoformat())); st.rerun()
    convs=query("SELECT id,title FROM conversations ORDER BY updated DESC"); selected=st.selectbox("Conversation",convs,format_func=lambda x:x[1])
    if selected:
        with st.expander("Conversation options"):
            new_title=st.text_input("Rename conversation",selected[1],key=f"rename{selected[0]}")
            c1,c2=st.columns(2)
            if c1.button("Save name",key=f"save{selected[0]}") and new_title.strip(): execute("UPDATE conversations SET title=? WHERE id=?",(new_title.strip(),selected[0])); st.rerun()
            if c2.button("Delete conversation",key=f"delete{selected[0]}"):
                execute("DELETE FROM conversations WHERE id=?",(selected[0],)); st.rerun()
        for role,content in query("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id",(selected[0],)):
            with st.chat_message(role):
                st.markdown(content)
                if role=="assistant" and not content.startswith(("**Gemini isn’t configured", "Nova couldn’t reach Gemini")):
                    st.caption("AI-generated. Verify important claims with reliable sources.")
        if prompt:=st.chat_input("Message Nova…"):
            prompt=prompt.strip()
            if not prompt:
                notice("Enter a message before sending.", "warning")
                st.stop()
            execute("INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)",(selected[0],"user",prompt))
            history=query("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id",(selected[0],))
            if len(history)==1 and selected[1]=="New conversation":
                title=prompt.strip().replace("\n"," ")[:48] or "New conversation"
                execute("UPDATE conversations SET title=? WHERE id=?",(title,selected[0]))
            answer=chat_reply(history)
            execute("INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)",(selected[0],"assistant",answer)); execute("UPDATE conversations SET updated=? WHERE id=?",(datetime.now().isoformat(),selected[0])); st.rerun()
elif page=="Study Assistant":
    header("Study Assistant","Learn concepts clearly and check your understanding.")
    tab1,tab2,tab3=st.tabs(["Learn","Quick quiz","Study goals"])
    with tab1:
        subject=st.selectbox("Subject",["Java Programming","Data Structures and Algorithms","Operating Systems","DBMS","Computer Networks","Aptitude","AI and Machine Learning"]); topic=st.text_input("What topic should we cover?")
        if st.button("Explain topic"):
            if topic.strip(): ai_panel(f"Teach {topic.strip()} in {subject}. Explain step by step, include an example, revision notes, and three interview questions.")
            else: notice("Enter a topic to get an explanation.", "error")
    with tab2:
        topic=st.text_input("Quiz topic",key="quiztopic"); difficulty=st.selectbox("Difficulty",["Easy","Medium","Hard"])
        if st.button("Generate quiz"):
            if topic.strip():
                quiz_topic=topic.strip()
                recent=[row[0] for row in query("SELECT question FROM quiz_question_history WHERE lower(topic)=lower(?) ORDER BY id DESC LIMIT 30",(quiz_topic,))]
                questions,status=generate_quiz(quiz_topic,difficulty,recent_questions=recent)
                if not questions: notice(status or "Nova could not generate a quiz.", "error")
                else:
                    execute_batch(("INSERT INTO quiz_question_history(topic,question,created) VALUES(?,?,?)",(quiz_topic,q["question"],datetime.now().isoformat())) for q in questions)
                    st.session_state.active_quiz={"topic":quiz_topic,"questions":questions,"index":0,"score":0,"answered":False,"selected":None,"source":"fallback" if status else "gemini"}
            else: notice("Enter a topic to generate a quiz.", "error")
        quiz=st.session_state.get("active_quiz")
        if quiz:
            if quiz.get("source")=="fallback":
                st.caption("Fallback question bank. Recent repeats are avoided where possible; uniqueness cannot be guaranteed.")
            else:
                st.caption("Generated with Gemini. Recent repeats are avoided where possible; uniqueness cannot be guaranteed. Review explanations against your course material.")
            i=quiz["index"]; total=len(quiz["questions"])
            if i<total:
                q=quiz["questions"][i]
                st.progress(i/total,text=f"Question {i+1} of {total}")
                st.markdown(f"### {q['question']}")
                picked=st.radio("Choose an answer",list(q["options"]),format_func=lambda k:f"{k}. {q['options'][k]}",key=f"quiz_{id(quiz)}_{i}",disabled=quiz["answered"])
                if not quiz["answered"] and st.button("Check answer",key=f"check_{i}"):
                    quiz["selected"]=picked; quiz["answered"]=True
                    if picked==q["answer"]: quiz["score"]+=1
                    st.rerun()
                if quiz["answered"]:
                    correct=quiz["selected"]==q["answer"]
                    notice("Correct!" if correct else f"Not quite. The answer is {q['answer']}.", "success" if correct else "error")
                    st.write(q["explanation"])
                    if st.button("Next question" if i+1<total else "Finish quiz",key=f"next_{i}"):
                        quiz["index"]+=1; quiz["answered"]=False; quiz["selected"]=None
                        if quiz["index"]==total:
                            execute("INSERT INTO quiz_attempts(topic,score,total,created) VALUES(?,?,?,?)",(quiz["topic"],quiz["score"],total,datetime.now().isoformat()))
                        st.rerun()
            else:
                notice(f"Quiz complete: {quiz['score']} / {total}", "success")
                if st.button("Start another quiz"): del st.session_state.active_quiz; st.rerun()
    with tab3:
        goal=st.text_input("Learning goal"); target=st.date_input("Target date",date.today()+timedelta(days=7))
        if st.button("Save goal"):
            if goal.strip(): execute("INSERT INTO study_progress(topic,status,created) VALUES(?,?,?)",(f"{goal.strip()} (target {target})","In progress",datetime.now().isoformat())); notice("Goal saved.", "success")
            else: notice("Enter a learning goal before saving.", "error")
        for gid,t,s,_ in query("SELECT id,topic,status,created FROM study_progress ORDER BY id DESC"):
            gc1,gc2=st.columns([.8,.2]); gc1.write(f"{'✅' if s=='Complete' else '◯'} {t}")
            if s!="Complete" and gc2.button("Complete",key=f"goal{gid}"): execute("UPDATE study_progress SET status='Complete' WHERE id=?",(gid,)); st.rerun()
elif page=="Coding Assistant":
    header("Coding Assistant","Explain, debug, or improve code. Nova does not execute code.")
    mode=st.selectbox("I want to…",["Explain code","Debug code","Optimize code","Practice a problem"]); language=st.selectbox("Language",["Java","Python","JavaScript","Other"])
    code=st.text_area("Code or problem details",height=240,placeholder="Paste code or describe a problem…")
    if st.button("Get help"):
        if code.strip(): ai_panel(f"{mode} for {language}:\n```\n{code.strip()}\n```",f"You are an expert programming tutor. For {mode}, be accurate, explain reasoning, and never claim to execute code.")
        else: notice("Paste code or describe a problem first.", "error")
elif page=="Resume Analyzer":
    header("Resume Analyzer","Extract your resume and get specific, honest feedback.")
    file=st.file_uploader("Upload PDF resume",type=["pdf"]); jd=st.text_area("Optional job description",height=150)
    if st.button("Analyze resume"):
        if not file:
            notice("Upload a PDF resume to analyze.", "error")
        elif file.size>10*1024*1024:
            notice("Please upload a PDF smaller than 10 MB.", "error")
        else:
            text=extract_pdf(file.getvalue())
            if text is None: notice("PDF extraction needs PyMuPDF. Install dependencies with pip install -r requirements.txt.", "error")
            elif not text: notice("Could not extract readable text. This may be a scanned PDF.", "error")
            else:
                with st.spinner("Reviewing your resume…"):
                    report=ask(f"Analyze this resume. Identify skills, education, projects, internships, certifications, strengths, weaknesses, missing sections, and concrete improvements. Compare to this job description if provided. Never invent qualifications.\n\nJOB DESCRIPTION:\n{jd}\n\nRESUME:\n{text[:16000]}","You are a careful career coach. Distinguish facts in the resume from recommendations.")
                st.session_state.resume_report=report
    if st.session_state.get("resume_report"):
        st.caption("AI-generated feedback based on the extracted resume text. Review recommendations before using them.")
        st.markdown(st.session_state.resume_report)
        st.download_button("Download analysis report",st.session_state.resume_report,file_name="nova_resume_analysis.md",mime="text/markdown")
elif page=="Career Assistant":
    header("Career Assistant","Prepare for interviews and understand the roles you’re targeting.")
    tab1,tab2=st.tabs(["Interview practice","Job description"])
    with tab1:
        role=st.text_input("Target role",value="Java Developer"); level=st.selectbox("Question type",["Technical","DSA","HR","Behavioral"]); answer=st.text_area("Your answer or ask for a question")
        if st.button("Practice"):
            ai_panel((f"Evaluate this interview answer for a {role} role. Give feedback on correctness, clarity, completeness, then suggest an improved answer:\n{answer.strip()}" if answer.strip() else f"Give one realistic {level} interview question for a {role} role, a hint, and what a strong answer should cover."))
    with tab2:
        jd=st.text_area("Paste a job description",height=220)
        if st.button("Analyze role"):
            if jd.strip(): ai_panel(f"Summarize required and preferred skills, responsibilities, eligibility, and preparation topics. Identify skill gaps only by asking the user to compare against this description.\n\n{jd.strip()}")
            else: notice("Paste a job description to analyze.", "error")
    st.subheader("Job application tracker")
    with st.form("job_application"):
        j1,j2=st.columns(2); company=j1.text_input("Company"); job_role=j2.text_input("Role")
        applied=j1.date_input("Application date",date.today()); status=j2.selectbox("Status",["Applied","Assessment","Interview","Selected","Rejected"])
        notes=st.text_input("Notes"); save_app=st.form_submit_button("Add application")
    if save_app:
        if company.strip() and job_role.strip():
            execute("INSERT INTO job_applications(company,role,applied,status,notes) VALUES(?,?,?,?,?)",(company.strip(),job_role.strip(),str(applied),status,notes.strip())); st.rerun()
        else:
            notice("Enter both a company and a role to save the application.", "error")
    applications=query("SELECT id,company,role,applied,status,notes FROM job_applications ORDER BY applied DESC,id DESC")
    for aid,company,job_role,applied,status,notes in applications:
        with st.expander(f"{company} · {job_role} · {status}"):
            st.caption(f"Applied {applied}"+(f" · {notes}" if notes else ""))
            ac1,ac2=st.columns([.75,.25]); new_status=ac1.selectbox("Update status",["Applied","Assessment","Interview","Selected","Rejected"],index=["Applied","Assessment","Interview","Selected","Rejected"].index(status),key=f"jobstatus{aid}")
            if new_status!=status: execute("UPDATE job_applications SET status=? WHERE id=?",(new_status,aid)); st.rerun()
            if ac2.button("Delete",key=f"jobdelete{aid}"): execute("DELETE FROM job_applications WHERE id=?",(aid,)); st.rerun()
elif page=="Productivity":
    header("Productivity","Keep your priorities visible and move them forward.")
    with st.form("newtask"):
        title=st.text_input("Task"); due=st.date_input("Due date",value=None); priority=st.selectbox("Priority",["High","Medium","Low"]); add=st.form_submit_button("Add task")
    if add:
        if title.strip():
            task_title=title.strip(); due_value=str(due) if due else None
            duplicate=query("SELECT id FROM tasks WHERE lower(trim(title))=lower(trim(?)) AND due IS ? AND priority=? AND done=0 LIMIT 1",(task_title,due_value,priority))
            if duplicate:
                notice("An open task with the same title, date, and priority already exists. Review it in the task list before adding another.", "warning")
            else:
                execute("INSERT INTO tasks(title,due,priority,done) VALUES(?,?,?,0)",(task_title,due_value,priority)); st.rerun()
        else: notice("Enter a task name before adding it.", "error")
    c1,c2=st.columns([.62,.38]); search=c1.text_input("Search tasks",placeholder="Find a task…"); filter=c2.selectbox("Show",["All","Open","Completed","Overdue"])
    all_tasks=query("SELECT id,title,due,priority,done FROM tasks ORDER BY done,due IS NULL,due")
    today=str(date.today())
    visible=[r for r in all_tasks if (not search or search.casefold() in r[1].casefold()) and (filter=="All" or filter=="Open" and not r[4] or filter=="Completed" and bool(r[4]) or filter=="Overdue" and not r[4] and r[2] and r[2]<today)]
    st.caption(f"{len(visible)} task(s) · {sum(1 for r in all_tasks if not r[4] and r[2] and r[2]<today)} overdue")
    if not visible: notice("No matching tasks.")
    for ident,title,due,priority,done in visible:
        cols=st.columns([.08,.55,.18,.12,.12]); checked=cols[0].checkbox("Done",value=bool(done),key=f"d{ident}",label_visibility="collapsed")
        cols[1].write(title); cols[2].write(("⚠ " if due and due<today and not done else "")+(due or "No date")); cols[3].write(priority)
        if checked!=bool(done): execute("UPDATE tasks SET done=? WHERE id=?",(int(checked),ident)); st.rerun()
        with st.expander("Edit task",expanded=False):
            edit_title=st.text_input("Task name",title,key=f"title{ident}")
            edit_due=st.date_input("Due date",value=date.fromisoformat(due) if due else None,key=f"due{ident}")
            edit_priority=st.selectbox("Priority",["High","Medium","Low"],index=["High","Medium","Low"].index(priority),key=f"priority{ident}")
            ec1,ec2=st.columns(2)
            if ec1.button("Save changes",key=f"edit{ident}"):
                if edit_title.strip(): execute("UPDATE tasks SET title=?,due=?,priority=? WHERE id=?",(edit_title.strip(),str(edit_due) if edit_due else None,edit_priority,ident)); st.rerun()
                else: notice("A task name is required.", "error")
            if ec2.button("Delete",key=f"x{ident}"): execute("DELETE FROM tasks WHERE id=?",(ident,)); st.rerun()
elif page=="Settings":
    header("Settings","Manage Nova and your local data.")
    from services.ai_service import configured
    if configured():
        notice("Gemini API is configured. AI features are ready.", "success")
    else:
        notice("Gemini API key is missing. Add GEMINI_API_KEY to your .env file.", "warning")
    st.caption("Task and study data remains local in SQLite.")
    if st.button("Clear chat history",type="secondary"):
        execute("DELETE FROM conversations")
        notice("Chat history cleared.", "success")
    st.divider(); st.subheader("Data management")
    st.caption("Clear all locally stored conversations, tasks, study progress, quiz attempts and question history, and job applications.")
    if st.button("Clear all application data",type="secondary"):
        execute_batch((f"DELETE FROM {table}", ()) for table in ("conversations","tasks","study_progress","quiz_attempts","quiz_question_history","job_applications","preferences"))
        st.session_state.pop("active_quiz",None); st.session_state.pop("resume_report",None)
        notice("Application data cleared.", "success")
