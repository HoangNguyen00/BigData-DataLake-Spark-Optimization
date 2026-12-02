"""Real named workload, REST metrics and persistent Spark event logs."""
import argparse
import time
import urllib.request
from practice_common import *

def main():
    p=argparse.ArgumentParser(); p.add_argument('--hold-ui',action='store_true'); args=p.parse_args()
    s=session('DataLake-Bai04-Monitoring',event=True); sc=s.sparkContext; cached=None
    started=time.perf_counter()
    try:
        d=s.read.parquet(SILVER.as_uri())
        sc.setJobGroup('04-cache','Materialize November 2011 positive sales')
        cached=d.filter((F.col('year')==2011)&(F.col('month')==11)).cache()
        assert cached.count()==83369
        sc.setJobGroup('04-country','Revenue by country with broadcast country dimension')
        dim=d.select('Country').distinct().withColumn('CountryLabel',F.col('Country'))
        q=cached.join(F.broadcast(dim),'Country').groupBy('CountryLabel').agg(F.sum('Revenue').alias('Revenue')).orderBy(F.desc('Revenue'))
        rows=q.collect(); assert str(sum(r.Revenue for r in rows))=='1509496.330000'
        sc.setJobGroup('04-products','Reuse cached sales: product quantity and revenue ranking')
        cached.groupBy('StockCode').agg(F.sum('Quantity').alias('Units'),F.sum('Revenue').alias('Revenue')).orderBy(F.desc('Revenue')).collect()
        sc.setLocalProperty('spark.jobGroup.id',None)
        base=sc.uiWebUrl+'/api/v1/applications/'+sc.applicationId
        def rest(endpoint):
            with urllib.request.urlopen(base+endpoint,timeout=20) as response: return json.load(response)
        # Completed-stage attempts only; choose highest successful attempt per stage ID.
        stages=rest('/stages'); chosen={}
        for stage in stages:
            if stage['status']=='COMPLETE' and stage['attemptId']>=chosen.get(stage['stageId'],{}).get('attemptId',-1): chosen[stage['stageId']]=stage
        tasks={}
        for stage in chosen.values():
            offset=0
            while True:
                page=rest(f"/stages/{stage['stageId']}/{stage['attemptId']}/taskList?offset={offset}&length=1000")
                for task in page:
                    if task['status']=='SUCCESS':
                        key=(stage['stageId'],task['index'])
                        if task['attempt']>=tasks.get(key,{}).get('attempt',-1): tasks[key]=task
                if len(page)<1000: break
                offset+=len(page)
        executors=rest('/executors'); workers=[e for e in executors if e['id']!='driver' and e['isActive']]
        jobs=rest('/jobs')
        unavailable={}
        def metric(path):
            values=[]
            for task in tasks.values():
                value=task.get('taskMetrics',{})
                for key in path:
                    if not isinstance(value,dict) or key not in value:
                        unavailable['.'.join(path)]='REST omitted this metric for at least one selected successful task'
                        return None
                    value=value[key]
                values.append(value)
            return sum(values)
        total=lambda key:metric([key])
        nested=lambda group,key:metric([group,key])
        remote=nested('shuffleReadMetrics','remoteBytesRead'); local=nested('shuffleReadMetrics','localBytesRead')
        metrics={'application_id':sc.applicationId,'spark_master':sc.master,'ui_url':sc.uiWebUrl,
            'application_duration_seconds_at_snapshot':(time.time()*1000-sc.startTime)/1000,
            'workload_and_collection_seconds':time.perf_counter()-started,
            'jobs':len(jobs),'completed_stage_ids':len(chosen),'successful_logical_tasks':len(tasks),
            'active_worker_executors':len(workers),'total_worker_cores':sum(e['totalCores'] for e in workers),
            'executor_run_time_ms':total('executorRunTime'),'input_records':nested('inputMetrics','recordsRead'),
            'input_bytes':nested('inputMetrics','bytesRead'),
            'shuffle_read_bytes':None if remote is None or local is None else remote+local,
            'shuffle_write_bytes':nested('shuffleWriteMetrics','bytesWritten'),'jvm_gc_time_ms':total('jvmGcTime'),
            'memory_bytes_spilled':total('memoryBytesSpilled'),'disk_bytes_spilled':total('diskBytesSpilled'),
            'scope':'All completed workload stages at snapshot. Highest successful stage attempt; highest successful task attempt per stage/index. Failed/speculative duplicates excluded. Driver excluded from executor/core counts. Duration excludes subsequent UI hold.',
            'event_log_directory':'logs/events04','cached_rows':83369,'unavailable_metric_reasons':unavailable,'result':'PASS'}
        assert workers and tasks and all(j['status']=='SUCCEEDED' for j in jobs)
        save_json(OUT/'04_rest_snapshot.json',{'jobs':jobs,'stages':stages,'executors':executors,'selected_tasks':list(tasks.values())})
        save_json(OUT/'04_performance_metrics.json',metrics)
        save_csv(OUT/'04_performance_metrics.csv',[{'metric':k,'value':v} for k,v in metrics.items()])
        summary='\n'.join(f'{k}: {"N/A (see unavailable_metric_reasons)" if v is None else v}' for k,v in metrics.items())
        (OUT/'04_monitoring_summary.txt').write_text(summary,encoding='utf-8')
        print('\n=== PERFORMANCE MONITORING ===\n'+summary,flush=True)
        print('PRACTICE_04_RESULT=PASS',flush=True)
        if args.hold_ui:
            print('HOLD_UI_READY | Cache retained | '+sc.uiWebUrl+' | '+sc.applicationId,flush=True)
            input('Press Enter after manual screenshots to stop this application: ')
            print('HOLD_UI_RELEASED',flush=True)
    except Exception:
        print('PRACTICE_04_RESULT=FAIL',flush=True); raise
    finally:
        if cached is not None: cached.unpersist(blocking=True)
        s.stop()

if __name__=='__main__': main()
