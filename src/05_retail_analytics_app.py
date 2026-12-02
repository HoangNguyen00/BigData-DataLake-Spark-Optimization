"""CLI positive-sales analytics; exact reconciliation with existing Gold."""
import argparse
import time
import uuid
from decimal import Decimal
from practice_common import *

def main():
    p=argparse.ArgumentParser(); p.add_argument('--year',type=int); p.add_argument('--month',type=int)
    p.add_argument('--country'); p.add_argument('--output-dir'); a=p.parse_args()
    if a.month is not None and not 1<=a.month<=12: p.error('month must be 1..12')
    filtered = any(value is not None for value in (a.year,a.month,a.country))
    default_dir = 'results/filtered/'+time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:12] if filtered else 'results'
    out=(ROOT/(a.output_dir if a.output_dir is not None else default_dir)).resolve()
    if not out.is_relative_to(OUT.resolve()): p.error('output-dir must be within results')
    print('OUTPUT_DIRECTORY='+str(out),flush=True)
    s=session('DataLake-Bai05-Retail-Analytics'); d=None
    try:
        base=s.read.parquet(SILVER.as_uri()); ref=signature(base)
        assert ref[0]==530104 and ref[1]==Decimal('10666684.544000')
        save_json(out/'05_data_manifest.json',{'source':'UCI Online Retail','source_url':'https://archive.ics.uci.edu/dataset/352/online+retail',
                  'schema':base.schema.jsonValue(),'signature':ref,'raw_checksum':json.loads((OUT/'01_datalake_summary.json').read_text())['bronze_sha256']})
        d=base
        for key,value in [('year',a.year),('month',a.month),('Country',a.country)]:
            if value is not None: d=d.filter(F.col(key)==value)
        d=d.cache(); d.count()
        k=d.agg(F.count('*').alias('sales_rows'),F.sum('Revenue').alias('positive_sales_revenue_gbp'),
                F.countDistinct('InvoiceNo').alias('distinct_invoices'),
                F.countDistinct(F.when(F.col('CustomerID').isNotNull()&(F.trim('CustomerID')!=''),F.col('CustomerID'))).alias('known_customers'),
                F.sum('Quantity').alias('units')).first().asDict()
        k['positive_sales_revenue_gbp']=k['positive_sales_revenue_gbp'] or Decimal('0.000000'); k['units']=k['units'] or 0
        def tables(frame):
            return [frame.groupBy('year','month').agg(F.count('*').alias('SalesRows'),F.sum('Revenue').alias('Revenue')),
                    frame.groupBy('Country').agg(F.count('*').alias('SalesRows'),F.sum('Revenue').alias('Revenue')),
                    frame.groupBy('StockCode').agg(F.sum('Quantity').alias('Units'),F.sum('Revenue').alias('Revenue'))]
        keys=[['year','month'],['Country'],['StockCode']]; names=['monthly_sales','country_sales','product_sales']
        # Full-input comparison with all Gold tables, even during filtered invocations.
        for name,computed in zip(names,tables(base)):
            gold=s.read.parquet((ROOT/'datalake/gold'/name).as_uri()).select(*computed.columns)
            assert not computed.exceptAll(gold).limit(1).count() and not gold.exceptAll(computed).limit(1).count(),name
        frames=tables(d); output=[]
        for name,frame,key in zip(names,frames,keys):
            rows=collect(frame.orderBy(*key) if name=='monthly_sales' else frame.orderBy(F.desc('Revenue'),*key))
            assert sum((r['Revenue'] for r in rows),Decimal(0))==k['positive_sales_revenue_gbp']
            output.append(rows); save_csv(out/('05_'+name+'.csv'),rows,fieldnames=frame.columns)
        # Independent filtered aggregate from uncached source validates exact filter scope.
        scoped=base
        for key,value in [('year',a.year),('month',a.month),('Country',a.country)]:
            if value is not None: scoped=scoped.filter(F.col(key)==value)
        assert signature(scoped)==signature(d)
        summary={'app_id':s.sparkContext.applicationId,'master':s.sparkContext.master,'filters':{'year':a.year,'month':a.month,'country':a.country},
                 'kpi':k,'gold_full_reconciliation':'PASS','filtered_scope_reconciliation':'PASS',
                 'revenue_definition':'Positive valid sales, GBP; not net revenue or profit',
                 'optimizations':'Partitioned Snappy Silver; partition filters; cache reused aggregates; AQE enabled',
                 'monthly_sales':output[0],'top_countries':output[1][:10],'top_products':output[2][:10],'result':'PASS'}
        save_json(out/'05_retail_summary.json',summary)
        print('\n=== RETAIL ANALYTICS - APPLICATION ===\n=== KEY PERFORMANCE INDICATORS ===',flush=True)
        for key,value in k.items(): print(key,value,flush=True)
        for title,rows in zip(['MONTHLY SALES','TOP COUNTRIES','TOP PRODUCTS'],output):
            print('\n=== '+title+' ===',flush=True)
            for row in (rows if title=='MONTHLY SALES' else rows[:10]): print(row,flush=True)
        plt=plot_setup(); fig,axs=plt.subplots(3,1,figsize=(13,14))
        for ax,rows,title,key in zip(axs,output,['Monthly positive sales','Top 10 countries','Top 10 products'],['month','Country','StockCode']):
            rs=rows if key=='month' else rows[:10]
            labels=[f"{r['year']}-{r['month']:02d}" if key=='month' else r[key] for r in rs]
            ax.bar(labels,[float(r['Revenue']) for r in rs]); ax.set_title(title); ax.set_ylabel('GBP'); ax.tick_params(axis='x',rotation=35)
            if not rs: ax.text(.5,.5,'No sales match filters',transform=ax.transAxes,ha='center')
        fig.suptitle('Online Retail: positive sales (not net revenue)'); fig.tight_layout(); fig.savefig(out/'05_retail_dashboard.png',dpi=160); plt.close(fig)
        print('\n=== DATA RECONCILIATION ===\nGold full tables: PASS | Filter scope: PASS\nPRACTICE_05_RESULT=PASS',flush=True)
    except Exception:
        print('PRACTICE_05_RESULT=FAIL',flush=True); raise
    finally:
        if d is not None: d.unpersist(blocking=True)
        s.stop()

if __name__=='__main__': main()
