import requests, io, pandas as pd, json
url='https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv'
r=requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=15)
df=pd.read_csv(io.StringIO(r.text))
# Create mapping symbol cleaned -> sector
mapping={}
for _,row in df.iterrows():
    sym=str(row['Symbol']).replace('.','-').strip()
    sector=str(row['GICS Sector']).strip()
    mapping[sym]=sector

print(f"Loaded {len(mapping)} sector mappings")

# Enrich latest_report
try:
    with open('latest_report.json','r') as f:
        report=json.load(f)
    count=0
    for res in report['results']:
        t=res['ticker']
        if t in mapping:
            res['sector']=mapping[t]
            count+=1
    with open('latest_report.json','w') as jf:
        json.dump(report,jf,indent=2)
    print(f"Enriched {count} tickers with sectors")
except Exception as e:
    print(e)
