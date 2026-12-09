"""Independent, deterministic demo data. No production inputs or network access."""
import csv, random, math, sqlite3, datetime as dt, json
from pathlib import Path
R=Path(__file__).resolve().parents[1]; D=R/'Demo_Data'; D.mkdir(exist_ok=True)
r=random.Random(20261208)
def write(name, cols, rows):
    with (D/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(cols.split('|')); w.writerows(rows)
start=dt.date(2016,3,20); end=dt.date(2026,12,8); split=dt.date(2024,3,20); days=(end-start).days
cc=['Pharmacy','Physiotherapy','Hospital','Retailer','Distributor','Clinic','Sports Club','Rehabilitation Center','Online Retailer','Gym','Medical Center','Wholesaler','University','Home Care','Other']
pc=['Resistance Bands','Kinesiology Tapes','Medical Supplies','Orthopedic Supports','Sports Equipment','Exercise Mats','Balance Equipment','Massage Tools','Recovery Equipment','Therapy Balls','Hand Therapy','Mobility Aids','Cold Therapy','Heat Therapy','Fitness Accessories','Compression Supports','Braces','Rehabilitation Tools','Training Equipment','Other Products']
customers=[(i,f'Customer{i:04}',cc[(i-1)%15],'Auto','Auto') for i in range(1,2001)]
products=[(i,f'P{i:04}',f'Product{i:04}') for i in range(1,501)]
metadata=[(p,pc[(i-1)%20],f'Brand{(i-1)%15+1:03}',i%3) for i,p,n in products]
write('DimCustomer','CanonicalCustomerID|CanonicalCustomerName|FinalCategory|NameStatus|CategoryStatus',customers)
write('CustomerGroup','دسته|دسته سطح 2',[(c,f'CustomerSegment{i//3+1:02}') for i,c in enumerate(cc)])
write('CustomerGroupRoot','دسته سطح دو|دسته سطح یک',[(f'CustomerSegment{i:02}', 'Institutional' if i<=3 else 'Commercial') for i in range(1,6)])
write('ProductS','ItemID|ProductId|Title',products)
write('ProductCategory','ProductCode|CategoryLevel2|Brand|ProfitabilityLevel',metadata)
write('ProductCategoryRoot','گروه سطح 2|گروه سطح 1',[(c,['Therapy','Medical','Fitness','Recovery'][i//5]) for i,c in enumerate(pc)])
fx=[(y,m,round(33000*1.024**((y-1395)*12+m-1)*r.uniform(.97,1.03)),f'{y}/{m:02}') for y in range(1395,1407) for m in range(1,13)]
write('ExchangeRate','JalaliYear|JalaliMonth|USD_IRR|JalaliYearMonth',fx)
weights=[(1+d/days*1.8)*(1+.25*math.sin(d/365.25*2*math.pi)) for d in range(days+1)]
dates=sorted(r.choices(range(days+1),weights,k=29999)+[days]); sales=[]; lines=[]; returns=[]; rl=[]; links=[]
prices=[r.randrange(15,401)*10000 for _ in products]; custw=[1/(i**.55) for i in range(1,2001)]; prodw=[1/(i**.65) for i in range(1,481)]
for j,d in enumerate(dates,1):
    date=start+dt.timedelta(days=d); src='H' if date<split else 'S'; key=f'{src}:SALE:{j+1000}'; maxc=min(2000,800+int(d/days*1200)); eligible=[i for i in range(1,maxc+1) if not (i%11==0 and d>days-380)]; c=r.choices(eligible,[custw[i-1] for i in eligible])[0]; sales.append((key,j+1000,date.isoformat(),'Retail' if c%3 else 'Wholesale',c,src))
    pp=r.choices(range(1,481),prodw,k=10); pp=list(dict.fromkeys(pp));
    while len(pp)<5:
        x=r.randrange(1,481)
        if x not in pp: pp.append(x)
    for i in pp[:5]:
        q=r.randint(1,12) if c%3 else r.randint(5,35); price=round(prices[i-1]*(1+d/days*9)*r.uniform(.94,1.06)); disc=round(q*price*r.choice([0,.02,.05,.08,.12])); lines.append((key,f'P{i:04}',q,price,disc,0,round((q*price-disc)*.09)))
for j,idx in enumerate(r.sample([i for i,s in enumerate(sales) if dt.date.fromisoformat(s[2])<end-dt.timedelta(days=30)],1500),1):
    s=sales[idx]; date=dt.date.fromisoformat(s[2])+dt.timedelta(days=r.randint(1,30)); src='H' if date<split else 'S'; key=f'{src}:RETURN:{j}'; returns.append((key,j,date.isoformat(),s[3],s[4],src)); a=lines[idx*5+r.randrange(5)]; q=r.randint(1,a[2]); disc=round(a[4]*q/a[2]); rl.append((key,a[1],q,a[3],disc,0,round((q*a[3]-disc)*.09))); links.append((key,s[0],a[1],q))
write('SalesFinal','InvoiceKey|InvoiceNumber|InvoiceDate|InvoiceType|CanonicalCustomerID|DataSource',sales)
write('SalesItemFinal','InvoiceKey|ProductId|Quantity|UnitPrice|DiscountAmount|ShippingAmount|VATAmount',lines)
write('ReturnsFinal','ReturnKey|ReturnNumber|ReturnDate|ReturnType|CanonicalCustomerID|DataSource',returns)
write('ReturnsItemFinal','ReturnKey|ProductId|Quantity|UnitPrice|DiscountAmount|ShippingAmount|VATAmount',rl)
write('ReturnAudit','ReturnKey|InvoiceKey|ProductId|Quantity',links)
stock=[((i-1)*3+w,i,n,p,0 if i%17==0 else r.randint(0,200),10,w) for i,p,n in products for w in range(1,4)]
write('Stock','ItemStockSummaryID|ItemRef|ItemTitle|ItemCode|Quantity|FiscalYearRef|StockRef',stock)
# Check every fact reference and every return against its original sale.
sm={s[0]:s for s in sales}; lm={(a[0],a[1]):a for a in lines}; rm={a[0]:a for a in returns}; cm={a[0] for a in customers}; pm={a[1] for a in products}
assert len(sm)==30000 and len(lm)==150000 and len(rm)==1500
assert all(a[4] in cm for a in sales+returns)
assert all(a[0] in sm and a[1] in pm and 0<=a[4]<=a[2]*a[3] for a in lines)
for (rk,sk,p,q),a in zip(links,rl):
    orig=lm[sk,p]; assert q<=orig[2] and rm[rk][4]==sm[sk][4] and rm[rk][2]>=sm[sk][2] and a[3]==orig[3]
# Optional independent SQLite app demo; refuses overwrite, never connects to ERP.
for name, schema in [('customer_resolution','customer_schema'),('product_management','product_schema')]:
    path=R/'SQL'/(name+'.db')
    if path.exists(): continue
    with sqlite3.connect(path) as db:
        db.executescript((R/'SQL'/(schema+'.sql')).read_text())
        if name=='customer_resolution':
            db.executemany('INSERT INTO canonical_customer(canonical_customer_id,canonical_name,final_category) VALUES(?,?,?)',[a[:3] for a in customers])
            db.executemany('INSERT INTO customer_join(customer_row_id,CustomerHKey,CustomerH,CatH,TafzilS,CustomerS,CatS,MatchStatus) VALUES(?,?,?,?,?,?,?,?)',[(i,str(i),n,c,str(10000+i),n,c,'Both') for i,n,c,*_ in customers]); db.executemany('INSERT INTO customer_identity(customer_row_id,canonical_customer_id) VALUES(?,?)',[(i,i) for i,*_ in customers])
            # Standalone candidates with synthetic name variations for review.
            for i in range(1,21):
                k=2000+i; n=f'Customer{i:04} Demo'; db.execute('INSERT INTO canonical_customer(canonical_customer_id,canonical_name,final_category) VALUES(?,?,?)',(k,n,cc[(i-1)%15])); db.execute('INSERT INTO customer_join(customer_row_id,CustomerHKey,CustomerH,CatH,MatchStatus) VALUES(?,?,?,?,?)',(k,str(k),n,cc[(i-1)%15],'HistoricalOnly')); db.execute('INSERT INTO customer_identity(customer_row_id,canonical_customer_id) VALUES(?,?)',(k,k)); db.execute('INSERT INTO match_decision(source_row_id,candidate_row_id,fuzzy_score,algorithm_version) VALUES(?,?,?,?)',(i,k,92,'synthetic-demo'))
        else:
            db.executemany('INSERT INTO product_s VALUES(?,?)',[(p,n) for _,p,n in products]); db.executemany('INSERT INTO product_category VALUES(?,?,?,?)',metadata); db.executemany('INSERT INTO exchange_rates(JalaliYear,JalaliMonth,USD_IRR) VALUES(?,?,?)',[a[:3] for a in fx])
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
print('Validated: 2000 customers, 500 products, 30000 invoices, 150000 sales lines, 1500 returns, 1500 stock rows.')
