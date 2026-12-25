$('controls').innerHTML=options('year','Period',['2025','2024'])+options('region','Region',['All regions',...uniq(rows,'region')])+
 options('plan','Plan',['All plans',...uniq(rows,'plan')])+options('detailType','Table',['Billing exceptions','Monthly results']);
function update(){
 const offset=+$('year').value===2025?12:0;
 const select=r=>r.period>offset&&r.period<=offset+12&&(!$('region').selectedIndex||$('region').value===r.region)&&(!$('plan').selectedIndex||$('plan').value===r.plan);
 const data=rows.filter(select),exceptions=d.exceptions.filter(select);
 const monthly=Array.from({length:12},(_,i)=>data.filter(r=>r.period===i+1+offset));
 const labels=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
 const sales=sum(data,'revenue')/100,profit=sum(data,'profit')/100;
 const active=sum(monthly.at(-1),'active'),last=sum(monthly.at(-1),'prior_active');
 const retention=ratio(sum(monthly.at(-1),'retained'),last);
 cards([['Net billed revenue',usd(sales),usd(sum(data,'credits')/100)+' approved credits'],['Gross profit',usd(profit),pct(ratio(profit,sales))+' margin'],
 ['Active accounts',n(active),`${n(sum(data,'acquired'))} first-time customers`],['December retention',pct(retention),'Share of November accounts']]);
 $('primary').innerHTML=heading('Revenue and gross profit','Monthly totals in US dollars. Costs are direct delivery costs.')+
 plot(labels,[['Net billings',monthly.map(a=>sum(a,'revenue')/100)],['Gross profit',monthly.map(a=>sum(a,'profit')/100)]],v=>usd(v/1000)+'k')+
 chips([pct(ratio(sum(data,'retained'),sum(data,'prior_active')))+' weighted retention',n(sum(data,'reactivated'))+' returns after gaps']);
 const by=uniq(data.map(x=>({key:x.region+' / '+x.plan})),'key').map(k=>[k,sum(data.filter(r=>r.region+' / '+r.plan===k),'leakage')/100]).sort((a,b)=>b[1]-a[1]);
 const issue=sum(data,'leakage')/100;
 $('secondary').innerHTML=heading('Billing leakage',`${usd(issue,2)} in unapproved shortfalls across ${n(exceptions.length)} invoices.`)+bars(by.slice(0,5),x=>usd(x))+
 note(issue?`Check ${by[0][0]} renewals first. They account for ${pct(by[0][1]/issue)} of the selected gap. Verify exceptions before any rebilling.`:'No unapproved gaps in the current selection.');
 if(!$('detailType').selectedIndex)table('Exceptions to investigate','Largest gaps first. Expected billing already excludes approved credits.',
 ['Account','Month','Region','Plan','Expected','Billed','Gap'],exceptions.map(a=>[a.account_id,labels[a.period-offset-1],a.region,a.plan,usd(a.contracted_cents/100,2),usd(a.billed_cents/100,2),usd(a.leakage_cents/100,2)]));
 else table('Monthly results','The first observed month has no retention denominator.',
 ['Month','Revenue','Gross profit','New accounts','Returns','Active','Retention','Leakage'],monthly.map((a,j)=>[labels[j],usd(sum(a,'revenue')/100),usd(sum(a,'profit')/100),sum(a,'acquired'),sum(a,'reactivated'),sum(a,'active'),pct(ratio(sum(a,'retained'),sum(a,'prior_active'))),usd(sum(a,'leakage')/100,2)]));
}
$('controls').onchange=update;update();
