"""Generate editable Power BI Project source from the checked sample analytics snapshot."""
import json, uuid
from pathlib import Path
from finance.analytics import ROOT, read_demo, summarize

BASE='https://developer.microsoft.com/json-schemas/fabric/'
NAME='PersonalFinance'
TABLE='Cash Flow'
MEASURES={
 'Income':('DIVIDE(SUM(\'Cash Flow\'[Income Cents]), 100)','$#,0.00;($#,0.00);$0.00'),
 'Expenses':('DIVIDE(SUM(\'Cash Flow\'[Expense Cents]), 100)','$#,0.00;($#,0.00);$0.00'),
 'Budget':('DIVIDE(SUM(\'Cash Flow\'[Budget Cents]), 100)','$#,0.00;($#,0.00);$0.00'),
 'Net Cash Flow':('[Income] - [Expenses]','$#,0.00;($#,0.00);$0.00'),
 'Budget Variance':('[Budget] - [Expenses]','$#,0.00;($#,0.00);$0.00'),
 'Savings Ratio':('DIVIDE([Net Cash Flow], [Income])','0.0%'),
 'Category Expenses':('IF(SELECTEDVALUE(\'Cash Flow\'[Category]) = "Income", BLANK(), [Expenses])','$#,0.00;($#,0.00);$0.00')}

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def schema(family,version):return BASE+family+'/'+version+'/schema.json'
def rs(family,version):return schema('item/report/definition/'+family,version)
def tag(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'personal-finance/'+s))
def platform(kind):return {'$schema':BASE+'platformProperties/2.0.0/schema.json','metadata':{'type':kind,'displayName':NAME},'config':{'version':'2.0','logicalId':tag(kind)}}

def export_powerbi(root=ROOT):
    t,b=read_demo(root);f,_=summarize(t,b)
    out=root/'powerbi'; report=out/(NAME+'.Report'); model=out/(NAME+'.SemanticModel'); definition=report/'definition'
    dump(out/(NAME+'.pbip'),{'$schema':schema('pbip/pbipProperties','1.0.0'),'version':'1.0','artifacts':[{'report':{'path':NAME+'.Report'}}],'settings':{'enableAutoRecovery':True}})
    dump(report/'.platform',platform('Report'));dump(model/'.platform',platform('SemanticModel'))
    dump(report/'definition.pbir',{'$schema':schema('item/report/definitionProperties','2.0.0'),'version':'4.0','datasetReference':{'byPath':{'path':'../'+NAME+'.SemanticModel'}}})
    dump(model/'definition.pbism',{'$schema':schema('item/semanticModel/definitionProperties','1.0.0'),'version':'1.0','settings':{}})
    columns=[]
    for name,typ in [('Month','string'),('Category','string'),('Income Cents','int64'),('Expense Cents','int64'),('Budget Cents','int64')]:
        columns.append({'name':name,'dataType':typ,'sourceColumn':name,'summarizeBy':'none','lineageTag':tag(name),**({'isHidden':True} if typ=='int64' else {})})
    data_rows=[]
    for row in f.itertuples(index=False):
        data_rows.append('    {"%s", "%s", %d, %d, %d}'%(row.month,row.category,row.income_cents,row.expense_cents,row.budget_cents))
    m=['let','    Source = #table(type table [Month = text, Category = text, #"Income Cents" = Int64.Type, #"Expense Cents" = Int64.Type, #"Budget Cents" = Int64.Type], {',',\n'.join(data_rows),'    })','in','    Source']
    measures=[{'name':n,'expression':e,'formatString':fmt,'lineageTag':tag(n)} for n,(e,fmt) in MEASURES.items()]
    dump(model/'model.bim',{'name':NAME,'compatibilityLevel':1600,'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3','sourceQueryCulture':'en-US','tables':[{'name':TABLE,'lineageTag':tag(TABLE),'columns':columns,'measures':measures,'partitions':[{'name':TABLE,'mode':'import','source':{'type':'m','expression':m}}]}],'annotations':[{'name':'PBI_QueryOrder','value':'["Cash Flow"]'},{'name':'__PBI_TimeIntelligenceEnabled','value':'0'}]}})
    # Minimal authored base theme; no external graphics or fonts required.
    theme={'name':'FinanceBase','dataColors':['#166D79','#D77949','#4C83B6','#9B77AA','#669E78','#DBB058','#64748B','#B05B66','#7895A0'],'background':'#FFFFFF','foreground':'#182D40','tableAccent':'#166D79'}
    dump(report/'StaticResources/SharedResources/BaseThemes/FinanceBase.json',theme)
    dump(definition/'report.json',{'$schema':rs('report','3.0.0'),'themeCollection':{'baseTheme':{'name':'FinanceBase','reportVersionAtImport':{'visual':'2.7.0','report':'3.0.0','page':'2.0.0'},'type':'SharedResources'}},'resourcePackages':[{'name':'SharedResources','type':'SharedResources','items':[{'name':'FinanceBase','path':'BaseThemes/FinanceBase.json','type':'BaseTheme'}]}]})
    dump(definition/'version.json',{'$schema':rs('versionMetadata','1.0.0'),'version':'2.0.0'})
    pages=definition/'pages'; pageid='FinanceOverview'
    dump(pages/'pages.json',{'$schema':rs('pagesMetadata','1.0.0'),'pageOrder':[pageid],'activePageName':pageid})
    page=pages/pageid
    dump(page/'page.json',{'$schema':rs('page','2.0.0'),'name':pageid,'displayName':'Personal Finance Overview','displayOption':'FitToPage','height':900,'width':1440})
    def projection(n):
        typ='Measure' if n in MEASURES else 'Column'
        p={'field':{typ:{'Expression':{'SourceRef':{'Entity':TABLE}},'Property':n}},'queryRef':TABLE+'.'+n,'nativeQueryRef':n}
        if typ=='Column':p['active']=True
        return p
    def literal(v):return {'expr':{'Literal':{'Value':v}}}
    def visual(name,typ,pos,roles,title,sort=None):
        x,y,w,h=pos;idx=len(list((page/'visuals').glob('*'))) if (page/'visuals').exists() else 0
        q={'queryState':{role:{'projections':[projection(n) for n in fields]} for role,fields in roles.items()}}
        if sort:
            q['sortDefinition']={'sort':[{'field':projection(sort)['field'],'direction':'Ascending'}],'isDefaultSort':False}
        obj={'visualType':typ,'query':q,'visualContainerObjects':{'title':[{'properties':{'show':literal('true'),'text':literal("'"+title+"'")}}]},'drillFilterOtherVisuals':True}
        dump(page/'visuals'/name/'visual.json',{'$schema':rs('visualContainer','2.7.0'),'name':name,'position':{'x':x,'y':y,'z':idx*1000,'width':w,'height':h,'tabOrder':idx*1000},'visual':obj})
    visual('month','slicer',(20,10,270,140),{'Values':['Month']},'Filter by month')
    for i,measure in enumerate(['Income','Expenses','Net Cash Flow','Savings Ratio']):visual('card'+str(i),'card',(310+i*280,10,265,140),{'Values':[measure]},measure)
    visual('income_trend','lineChart',(20,170,690,350),{'Category':['Month'],'Y':['Income','Expenses','Net Cash Flow']},'Monthly income, expenses and net cash flow','Month')
    visual('expense_breakdown','clusteredBarChart',(730,170,690,350),{'Category':['Category'],'Y':['Category Expenses']},'Expenses by category')
    visual('savings_trend','lineChart',(20,540,690,340),{'Category':['Month'],'Y':['Savings Ratio']},'Monthly savings ratio','Month')
    visual('budget_variance','clusteredColumnChart',(730,540,690,340),{'Category':['Month'],'Y':['Expenses','Budget','Budget Variance']},'Actual vs budget and variance','Month')
    # Explicit alternate query for live PostgreSQL, no passwords in source.
    (out/'PostgreSQL.pq').write_text('''let
    Source = PostgreSQL.Database("localhost:5432", "finance_demo"),
    Fact = Source{[Schema="public",Item="category_cash_flow"]}[Data],
    Selected = Table.SelectColumns(Fact,{"month","category","income_cents","expense_cents","budget_cents"}),
    Renamed = Table.RenameColumns(Selected,{{"month","Month"},{"category","Category"},{"income_cents","Income Cents"},{"expense_cents","Expense Cents"},{"budget_cents","Budget Cents"}}),
    Typed = Table.TransformColumnTypes(Renamed,{{"Month",type text},{"Category",type text},{"Income Cents",Int64.Type},{"Expense Cents",Int64.Type},{"Budget Cents",Int64.Type}})
in
    Typed
''',encoding='utf-8')
    (out/'measures.dax').write_text('\n\n'.join(n+' = '+e for n,(e,_) in MEASURES.items())+'\n',encoding='utf-8')
if __name__=='__main__':export_powerbi()
