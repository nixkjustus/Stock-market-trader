import json, os, datetime

def build_dashboard_with_embedded_data():
    # Load report
    report_path = "latest_report.json"
    status_path = "dashboard_status.json"
    
    report = {}
    status = {}
    
    if os.path.exists(report_path):
        with open(report_path, 'r') as f:
            report = json.load(f)
    else:
        report = {"generated_at": datetime.datetime.now().isoformat(), "universe":"sp500", "results":[], "market_context": {"regime":"UNKNOWN", "market_data":{}, "reasons":[]}}
    
    if os.path.exists(status_path):
        with open(status_path, 'r') as f:
            status = json.load(f)
    
    # Build HTML with embedded data
    with open("dashboard/template.html", "r") as f:
        template = f.read()
    
    # Inject embedded JSON as script tag
    embedded_js = f"""
    <script id="embedded-data">
    window.__EMBEDDED_REPORT__ = {json.dumps(report)};
    window.__EMBEDDED_STATUS__ = {json.dumps(status)};
    console.log('Embedded report loaded', window.__EMBEDDED_REPORT__.results?.length || 0, 'stocks');
    </script>
    """
    
    # Insert before </head> or after <body>
    if "</head>" in template:
        final_html = template.replace("</head>", embedded_js + "\n</head>")
    else:
        final_html = embedded_js + "\n" + template
    
    # Write to index.html (main) and standalone mobile
    with open("dashboard/index.html", "w") as f:
        f.write(final_html)
    
    with open("dashboard/mobile.html", "w") as f:
        # Mobile version same but with note
        mobile_note = embedded_js + "\n"
        f.write(final_html)
    
    # Also create fully standalone single file that works even without fetch
    # Create standalone with data baked and fetch bypassed
    standalone_path = "dashboard/standalone.html"
    with open(standalone_path, "w") as f:
        f.write(final_html)
    
    print(f"Dashboard built with {len(report.get('results',[]))} stocks embedded")
    print(f"Generated: dashboard/index.html, dashboard/mobile.html, dashboard/standalone.html")
    return report

if __name__ == "__main__":
    os.makedirs("dashboard", exist_ok=True)
    # If template.html doesn't exist, copy from index if exists, but we will create template first
    if not os.path.exists("dashboard/template.html"):
        print("No template.html, using existing index.html as template source")
        # copy current index as template if exists
        if os.path.exists("dashboard/index.html"):
            import shutil
            shutil.copy("dashboard/index.html", "dashboard/template.html")
    build_dashboard_with_embedded_data()
