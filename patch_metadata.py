from pathlib import Path
import re
import streamlit

index = Path(streamlit.__file__).parent / "static" / "index.html"
html = index.read_text(encoding="utf-8")

title = "CampusFlow AI"
description = "Find your space. Study smarter. Smart Library Occupancy Prediction System."

html = re.sub(
    r"<title>.*?</title>",
    f"<title>{title}</title>",
    html,
    flags=re.DOTALL
)

metadata = f"""
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="https://campusflow-ai.com/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{title}">
"""

html = html.replace("</head>", metadata + "</head>")
index.write_text(html, encoding="utf-8")

print("CampusFlow AI metadata updated successfully.")
