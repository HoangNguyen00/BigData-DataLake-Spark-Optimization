"""Controlled cache, join and AQE experiments on unchanged Silver data."""
import statistics
import time
from practice_common import *

def main():
    s = session('DataLake-Bai03-Optimization'); records=[]; plans=[]
    d = s.read.parquet(SILVER.as_uri())
    cached = None
    try:
        ref = signature(d); assert ref[0] == 530104 and str(ref[1]) == '10666684.544000'
        s.conf.set('spark.sql.adaptive.enabled', 'false')
        s.conf.set('spark.sql.autoBroadcastJoinThreshold', '-1')
        def stats(frame):
            return frame.groupBy('Country').agg(F.count('*').alias('SalesRows'), F.sum('Revenue').alias('Revenue')).orderBy('Country')
        def pair(title, cases, expected=None):
            print('\n=== '+title+' ===', flush=True)
            local=[]
            for name, factory, marker in cases:
                q=factory(); result=q.collect()
                if expected is None: expected=result
                assert result == expected, name
                plan=q._jdf.queryExecution().executedPlan().toString()
                assert marker in plan, (name, plan)
                plans.append(name+'\n'+plan)
                local.append({'experiment':title,'method':name,'times_seconds':[], 'plan_marker':marker,'result_match':True,
                              'output_partitions':q.rdd.getNumPartitions()})
            for i in range(5):
                for j in range(2):
                    k=(i+j)%2; name,factory,_=cases[k]
                    t=time.perf_counter(); q=factory(); rows=q.collect(); elapsed=time.perf_counter()-t
                    assert rows == expected, name
                    local[k]['times_seconds'].append(elapsed)
            for r in local:
                r['median_seconds']=statistics.median(r['times_seconds'])
                print(r, flush=True)
            records.extend(local)
            return expected
        # Baseline is measured while no cache exists. Alternation uses explicit unpersist/rebuild
        # outside the timed query; cache creation costs are retained separately each time.
        print('\n=== CACHE OPTIMIZATION ===', flush=True)
        cache_cost=[]; cache_rows=[]; expected=stats(d).collect()
        def cache_run(enabled, measured):
            nonlocal cached
            s.catalog.clearCache()
            if enabled:
                cached=d.cache(); t=time.perf_counter(); assert cached.count()==ref[0]
                cache_cost.append(time.perf_counter()-t)
            q=stats(d); t=time.perf_counter(); rows=q.collect(); elapsed=time.perf_counter()-t
            assert rows==expected
            plan=q._jdf.queryExecution().executedPlan().toString()
            assert ('InMemoryTableScan' in plan)==enabled
            if not measured: plans.append(('cache' if enabled else 'no_cache')+'\n'+plan)
            if cached is not None: cached.unpersist(blocking=True); cached=None
            return elapsed
        for enabled in (False,True): cache_run(enabled,False)
        times={False:[],True:[]}
        for i in range(5):
            for enabled in ((False,True) if i%2==0 else (True,False)):
                times[enabled].append(cache_run(enabled,True))
        for enabled in (False,True):
            r={'experiment':'CACHE OPTIMIZATION','method':'cache' if enabled else 'no_cache',
               'times_seconds':times[enabled], 'median_seconds':statistics.median(times[enabled]),'result_match':True}
            records.append(r); print(r,flush=True)
        print('CACHE_MATERIALIZATION_SECONDS='+str(cache_cost),flush=True)
        dim=d.select('Country').distinct().withColumn('CountryLabel',F.col('Country'))
        assert dim.count()==dim.select('Country').distinct().count()
        def joined(hint):
            return d.hint(hint).join(dim.hint(hint),'Country').groupBy('CountryLabel').agg(
                F.count('*').alias('SalesRows'),F.sum('Revenue').alias('Revenue')).orderBy('CountryLabel')
        join_result=pair('BROADCAST JOIN', [('sort_merge',lambda:joined('merge'),'SortMergeJoin'),
                                           ('broadcast',lambda:joined('broadcast'),'BroadcastHashJoin')])
        assert sum(r.SalesRows for r in join_result)==ref[0]
        assert sum(r.Revenue for r in join_result)==ref[1]
        s.conf.set('spark.sql.shuffle.partitions','32')
        s.conf.set('spark.sql.adaptive.coalescePartitions.enabled','true')
        def aqe(on):
            s.conf.set('spark.sql.adaptive.enabled',str(on).lower())
            return d.groupBy('StockCode').agg(F.sum('Revenue').alias('Revenue'),F.sum('Quantity').alias('Units')).orderBy('StockCode')
        pair('ADAPTIVE QUERY EXECUTION',[('aqe_off',lambda:aqe(False),'Exchange'),
                                         ('aqe_on',lambda:aqe(True),'AdaptiveSparkPlan')])
        aqe_plan=plans[-1]
        print('AQE_COALESCED='+str('coalesced' in aqe_plan),flush=True)
        result={'app_id':s.sparkContext.applicationId,'master':s.sparkContext.master,'spark_version':s.version,
                'source_signature':ref,'warmup_per_method':1,'measured_runs':5,
                'timing_scope':'join/AQE: fresh query construction and collect; cache: collect only; cache materialization excluded',
                'cache_materialization_seconds':cache_cost,'cache_cost_includes_warmup':True,
                'cache_rebuilt_outside_each_cached_measurement':True,'os_cache_reset':False,
                'aqe_initial_shuffle_partitions':32,'aqe_coalesced_observed':'coalesced' in aqe_plan,
                'resource_config':{'executor_cores':2,'executor_memory':'1g','cores_max':2},'methods':records,'result':'PASS'}
        save_json(OUT/'03_optimization_metrics.json',result)
        save_csv(OUT/'03_optimization_metrics.csv',[{'experiment':r['experiment'],'method':r['method'],
                 'median_seconds':r['median_seconds'],**{'run'+str(i+1):t for i,t in enumerate(r['times_seconds'])}} for r in records])
        (OUT/'03_execution_plans.txt').write_text('\n\n'.join(plans),encoding='utf-8')
        plt=plot_setup(); fig,axs=plt.subplots(1,3,figsize=(14,5))
        for i,ax in enumerate(axs):
            rs=records[i*2:i*2+2]; bars=ax.bar([r['method'] for r in rs],[r['median_seconds'] for r in rs]); ax.bar_label(bars,fmt='%.3f'); ax.set_ylabel('Seconds'); ax.set_title(rs[0]['experiment']); ax.margins(y=.2)
        fig.tight_layout(); fig.savefig(OUT/'03_optimization_comparison.png',dpi=160); plt.close(fig)
        print('\n=== PERFORMANCE SUMMARY ===',flush=True)
        for r in records: print(r['method'],r['median_seconds'],flush=True)
        print('PRACTICE_03_RESULT=PASS',flush=True)
    except Exception:
        print('PRACTICE_03_RESULT=FAIL',flush=True); raise
    finally:
        s.catalog.clearCache(); s.stop()

if __name__=='__main__': main()
