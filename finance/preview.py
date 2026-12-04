"""Create a self-contained interactive HTML preview; not a Power BI runtime."""
import json
from plotly.offline import get_plotlyjs
from finance.analytics import ROOT,read_demo,summarize

def build(root=ROOT):
    t,b=read_demo(root);f,m=summarize(t,b)
    rows=f.to_dict(orient='records')
    head='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Personal Finance | Demo</title><style>
*{box-sizing:border-box}body{font:15px system-ui,Arial,sans-serif;color:#17324a;background:#f3f6f8;margin:0}main{max-width:1400px;margin:auto;padding:28px}header{display:flex;justify-content:space-between;align-items:end;gap:16px;flex-wrap:wrap}h1{margin:6px 0;font-size:30px}p{margin:6px 0;color:#53667a}small{font-weight:bold;text-transform:uppercase;letter-spacing:1px;color:#166d79}select{padding:10px;border:1px solid #ced8e2;border-radius:7px;background:white;color:#17324a}label{display:block;margin-bottom:6px;font-weight:600}.cards,.plots{display:grid;gap:14px;margin-top:18px}.cards{grid-template-columns:repeat(4,minmax(0,1fr))}.plots{grid-template-columns:repeat(2,minmax(0,1fr))}.card,.plot{background:white;border:1px solid #dce5ec;border-radius:12px;padding:16px}.card strong{display:block;font-size:26px;margin-top:8px}.card span{color:#53667a}.plot{height:340px;padding:4px}.note{margin-top:18px;font-size:13px} @media(max-width:800px){.plots{grid-template-columns:1fr}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:14px}}
</style></head><body><main><header><div><small>Portfolio analytics • synthetic data</small><h1>Personal finance & cash flow</h1><p>Income, expenses, savings and budget performance | USD</p></div><div><label for="month">Reporting period</label><select id="month"><option value="all">All months (2025)</option></select></div></header><section class="cards"><div class="card"><span>Income</span><strong id="income"></strong></div><div class="card"><span>Expenses</span><strong id="expense"></strong></div><div class="card"><span>Net cash flow</span><strong id="net"></strong></div><div class="card"><span>Savings ratio</span><strong id="ratio"></strong></div></section><section class="plots"><div class="plot" id="trend"></div><div class="plot" id="categories"></div><div class="plot" id="savings"></div><div class="plot" id="budget"></div></section><p class="note">Budget variance = budget − expenses (positive is under budget). Internal transfers excluded. Savings ratio = net cash flow / income. This is a standalone preview of fictional data, not the Power BI application.</p></main>'''
    js='''
const months=[...new Set(rows.map(r=>r.month))].sort(), money=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});const select=document.getElementById('month');months.forEach(m=>select.add(new Option(m,m)));
const sums=(rs,k)=>rs.reduce((a,r)=>a+r[k],0)/100;
const layout=(title,yaxis={})=>({title:{text:title,font:{size:17}},margin:{l:66,r:18,t:50,b:60},font:{family:'system-ui, Arial',color:'#17324a'},paper_bgcolor:'#fff',plot_bgcolor:'#fff',legend:{orientation:'h',y:-.2},yaxis:{gridcolor:'#e5edf1',...yaxis},xaxis:{automargin:true},autosize:true});
const config={responsive:true,displaylogo:false};
function render(){const rs=rows.filter(r=>select.value==='all'||r.month===select.value), ms=months.filter(m=>select.value==='all'||m===select.value), vals=k=>ms.map(m=>sums(rs.filter(r=>r.month===m),k));const inc=sums(rs,'income_cents'),exp=sums(rs,'expense_cents');
for(const [id,val] of [['income',money.format(inc)],['expense',money.format(exp)],['net',money.format(inc-exp)],['ratio',inc?((inc-exp)/inc*100).toFixed(1)+'%':'N/A']])document.getElementById(id).textContent=val;
const line=(name,y,color)=>({type:'scatter',mode:'lines+markers',name,x:ms,y,line:{color,width:3},hovertemplate:'%{x}: %{y:,.2f}<extra>'+name+'</extra>'});
Plotly.react('trend',[line('Income',vals('income_cents'),'#166d79'),line('Expenses',vals('expense_cents'),'#d77949'),line('Net',vals('net_cents'),'#4c83b6')],layout('Monthly cash flow',{tickprefix:'$'}),config);
const cats=[...new Set(rs.filter(r=>r.category!=='Income').map(r=>r.category))].map(c=>[c,sums(rs.filter(r=>r.category===c),'expense_cents')]).sort((a,b)=>a[1]-b[1]);
Plotly.react('categories',[{type:'bar',orientation:'h',y:cats.map(c=>c[0]),x:cats.map(c=>c[1]),marker:{color:'#166d79'},hovertemplate:'%{y}: $%{x:,.2f}<extra></extra>'}],{...layout('Expense breakdown'),margin:{l:115,r:20,t:50,b:42},xaxis:{tickprefix:'$',gridcolor:'#e5edf1'}},config);
Plotly.react('savings',[line('Savings ratio',ms.map(m=>{const a=rs.filter(r=>r.month===m),i=sums(a,'income_cents');return i?sums(a,'net_cents')/i:null}),'#166d79')],layout('Monthly savings ratio',{tickformat:'.0%'}),config);
const bar=(name,y,color)=>({type:'bar',name,x:ms,y,marker:{color},hovertemplate:'%{x}: $%{y:,.2f}<extra>'+name+'</extra>'});
Plotly.react('budget',[bar('Budget',vals('budget_cents'),'#4c83b6'),bar('Actual',vals('expense_cents'),'#d77949'),bar('Variance',vals('variance_cents'),'#166d79')],{...layout('Actual vs budget',{tickprefix:'$'}),barmode:'group'},config);}
select.addEventListener('change',render);render();
'''
    path=root/'reports/dashboard.html';path.write_text(head+'<script>'+get_plotlyjs()+'</script><script>const rows='+json.dumps(rows,separators=(',',':'))+';'+js+'</script></body></html>',encoding='utf-8');return path
if __name__=='__main__':print(build())
