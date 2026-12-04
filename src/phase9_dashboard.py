"""Generate a local-path-aware Microsoft Power BI project from Phase 8 outputs."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "powerbi/phase9/project"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
PRODUCT = {"uniq_id":"string","product_name":"string","category":"string","brand":"string","retail_price":"double","discounted_price":"double","discount_pct":"double","product_rating":"double","price_category":"string","performance_score":"double"}
REVIEW = {"product_name":"string","sentiment":"string","rating":"double","reviews":"int64"}
MEASURES = {
    "Catalogue":{
        "Listings":"COUNTROWS(Catalogue)", "Brands":"DISTINCTCOUNTNOBLANK(Catalogue[brand])",
        "Categories":"DISTINCTCOUNTNOBLANK(Catalogue[category])","Mean retail":"AVERAGE(Catalogue[retail_price])",
        "Mean offer":"AVERAGE(Catalogue[discounted_price])","Mean discount":"AVERAGE(Catalogue[discount_pct]) / 100",
        "Mean rating":"AVERAGE(Catalogue[product_rating])","Score":"MAX(Catalogue[performance_score])"},
    "Reviews":{"Review count":"SUM(Reviews[reviews])",
               "Negative share":'DIVIDE(CALCULATE([Review count], Reviews[sentiment]="negative"), CALCULATE([Review count], REMOVEFILTERS(Reviews[sentiment])))',
               "Mean review rating":"DIVIDE(SUMX(Reviews,Reviews[rating]*Reviews[reviews]),[Review count])"}}


def dump(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf-8")


def make_table(name, cols, filename):
    source = ROOT/"reports/insights/intelligence"/filename
    if not source.exists():
        raise FileNotFoundError(f"Run the score command first: {source}")
    mtypes = {"string":"type text","double":"type number","int64":"Int64.Type"}
    fields = ", ".join('{"'+col+'", '+mtypes[t]+'}' for col,t in cols.items())
    expression = ['let',f'    Raw = Csv.Document(File.Contents("{str(source).replace(chr(34),chr(34)*2)}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                  '    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),',
                  f'    Typed = Table.TransformColumnTypes(Headers, {{{fields}}}, "en-US")','in','    Typed']
    numeric_cols = ", ".join('"'+col+'"' for col,t in cols.items() if t != "string")
    expression.insert(3, f'    Blanks = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, {{{numeric_cols}}}),')
    expression[4] = expression[4].replace("TransformColumnTypes(Headers", "TransformColumnTypes(Blanks")
    measures = []
    for key,dax in MEASURES[name].items():
        fmt = "₹#,0.00" if key in ["Mean retail","Mean offer"] else "0.00%" if key in ["Mean discount","Negative share"] else "0.00" if key in ["Score","Mean rating","Mean review rating"] else "#,0"
        measures.append(dict(name=key,expression=dax,formatString=fmt))
    return dict(name=name,columns=[dict(name=c,dataType=t,sourceColumn=c,summarizeBy="none") for c,t in cols.items()],
                measures=measures,partitions=[dict(name=name,mode="import",source=dict(type="m",expression=expression))])


def projection(entity, field):
    kind = "Measure" if field in MEASURES[entity] else "Column"
    return {"field":{kind:{"Expression":{"SourceRef":{"Entity":entity}},"Property":field}},
            "queryRef":entity+"."+field}


def build():
    MEASURES["Complaints"] = {"Mentions":"SUM(Complaints[negative_reviews_mentioning])"}
    for label in ["Positive","Neutral","Negative"]:
        MEASURES["Reviews"][label+" reviews"] = f'CALCULATE([Review count], KEEPFILTERS(Reviews[sentiment]="{label.lower()}"))'
    MEASURES["Catalogue"]["Expensive low-rated"] = 'CALCULATE([Listings], Catalogue[price_category]="Luxury", Catalogue[product_rating] > 0, Catalogue[product_rating] < 3)'
    MEASURES["Catalogue"]["Eligible listings"] = 'COUNT(Catalogue[performance_score])'

    report = BASE/"Flipkart.Report"
    model = BASE/"Flipkart.SemanticModel"
    dump(BASE/"Flipkart.pbip",{"version":"1.0","artifacts":[{"report":{"path":"Flipkart.Report"}}],"settings":{"enableAutoRecovery":True}})
    dump(report/"definition.pbir",{"version":"4.0","datasetReference":{"byPath":{"path":"../Flipkart.SemanticModel"}}})
    dump(model/"definition.pbism",{"version":"1.0","settings":{}})
    tables = [make_table("Catalogue",PRODUCT,"catalogue.csv"),make_table("Reviews",REVIEW,"review_summary.csv")]
    tables.append(make_table("Complaints", {"theme":"string","negative_reviews_mentioning":"int64"}, "complaint_mentions.csv"))
    dump(model/"model.bim",dict(name="Flipkart",compatibilityLevel=1567,model=dict(culture="en-US",defaultPowerBIDataSourceVersion="powerBI_V3",tables=tables)))
    definition = report/"definition"
    dump(definition/"version.json",{"$schema":SCHEMA+"versionMetadata/1.0.0/schema.json","version":"2.0.0"})
    dump(definition/"report.json",{"$schema":SCHEMA+"report/3.0.0/schema.json","themeCollection":{"baseTheme":{"name":"CY24SU06","reportVersionAtImport":{"visual":"2.1.0","report":"3.0.0","page":"2.0.0"},"type":"SharedResources"}},"resourcePackages":[{"name":"SharedResources","type":"SharedResources","items":[{"name":"CY24SU06","path":"BaseThemes/CY24SU06.json","type":"BaseTheme"}]}]})
    pages = [
        ("Product overview","Catalogue",[("card",["Listings"]),("card",["Brands"]),("card",["Categories"]),("card",["Mean retail"]),("card",["Mean discount"]),("card",["Mean rating"]),("barChart",["category","Listings"]),("barChart",["price_category","Listings"])]),
        ("Pricing and discounts","Catalogue",[("barChart",["price_category","Mean offer"]),("barChart",["category","Mean discount"]),("tableEx",["product_name","Mean retail","Mean offer","Mean discount"]),("slicer",["price_category"])]),
        ("Brands and categories","Catalogue",[("barChart",["brand","Listings"]),("barChart",["category","Mean rating"]),("tableEx",["brand","Mean offer","Mean discount","Mean rating"]),("slicer",["category"])]),
        ("Customer reviews","Reviews",[("barChart",["sentiment","Review count"]),("barChart",["rating","Review count"]),("tableEx",["product_name","Review count","Negative share","Mean review rating"]),("slicer",["sentiment"])]),
        ("Product shortlist","Catalogue",[("tableEx",["uniq_id","product_name","Score","Mean rating","Mean discount","Mean offer"]),("barChart",["price_category","Mean rating"]),("slicer",["category"]),("slicer",["price_category"])])]
    pages[0][2].extend([("barChart",["brand","Listings"]),("barChart",["product_rating","Listings"]),("barChart",["category","Mean discount"])])
    pages[1][2].extend([("barChart",["brand","Mean discount"]),("barChart",["price_category","Listings"])])
    pages[2][2].extend([("barChart",["brand","Mean rating"]),("barChart",["category","Listings"])])
    pages[1][2].append(("tableEx",["uniq_id","product_name","Mean retail","Mean offer","Mean discount"]))
    pages[3][2].extend([("card",[key]) for key in ["Review count","Positive reviews","Negative reviews","Neutral reviews"]])
    pages[3][2].append(("barChart",["theme","Mentions"]))
    pages[4][2].extend([("card",["Eligible listings"]),("card",["Expensive low-rated"])])
    ids = []
    for i,(title,entity,visuals) in enumerate(pages,1):
        pid = f"page{i:02d}"
        ids.append(pid)
        folder = definition/"pages"/pid
        dump(folder/"page.json",{"$schema":SCHEMA+"page/2.0.0/schema.json","name":pid,"displayName":title,"displayOption":"FitToPage","height":720,"width":1280})
        for j,(kind,fields) in enumerate(visuals):
            vid = f"visual{i:02d}{j:02d}"
            roles = {"Values":fields} if kind=="tableEx" else {"Category":[fields[0]],"Y":[fields[1]]} if kind=="barChart" else {"Values":fields}
            if kind=="card": roles={"Values":fields}
            qs = {k:{"projections":[projection("Complaints" if fields[0]=="theme" else entity,f) for f in fs]} for k,fs in roles.items()}
            if i==1 and j<6:
                x,y,w,h=12+210*j,16,200,140
            elif i==1:
                rows = math.ceil((len(visuals)-6)/2)
                height = 532 // rows
                x,y,w,h=12+632*((j-6)%2),176+height*((j-6)//2),615,height-12
            else:
                height = 700 // math.ceil(len(visuals)/2)
                x,y,w,h=12+632*(j%2),12+height*(j//2),612,height-18
            visual={"visualType":kind,"query":{"queryState":qs},"drillFilterOtherVisuals":True}
            sort = "Score" if i==5 and j==0 else "Mean discount" if i==2 and j==6 else None
            if sort:
                visual["query"]["sortDefinition"]={"sort":[{"field":projection(entity,sort)["field"],"direction":"Descending"}]}
            dump(folder/"visuals"/vid/"visual.json",{"$schema":SCHEMA+"visualContainer/2.1.0/schema.json","name":vid,"position":dict(x=x,y=y,z=j,height=h,width=w,tabOrder=j),"visual":visual})
    dump(definition/"pages/pages.json",{"$schema":SCHEMA+"pagesMetadata/1.0.0/schema.json","pageOrder":ids,"activePageName":ids[0]})
    print("Open powerbi/phase9/project/Flipkart.pbip in Power BI Desktop and refresh.")

    docs = BASE.parent
    (docs/"dax_measures.md").write_text("\n\n".join(f"### {t['name']} / {m['name']}\n\n```dax\n{m['name']} = {m['expression']}\n```" for t in tables for m in t["measures"]),encoding="utf-8")
    (docs/"power_query_m.md").write_text("\n\n".join("### "+t["name"]+"\n\n```powerquery\n"+"\n".join(t["partitions"][0]["source"]["expression"])+"\n```" for t in tables),encoding="utf-8")


if __name__ == "__main__":
    build()
