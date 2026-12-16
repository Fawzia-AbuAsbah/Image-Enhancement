"""Dispatch only: mathematics and timing remain in the production modules."""
import math
import time
import evaluation as ev
import spatial_filters as sf
from src.intensity import gamma_correction, contrast_stretching
from src.histogram import histogram_equalization
from src.frequency_filters import frequency_filter
from .inputs import digest

FUNCTIONS={'gamma':gamma_correction,'contrast_stretching':contrast_stretching,
           'histogram_equalization':histogram_equalization,
           'mean':sf.mean_filter,'median':sf.median_filter,'gaussian':sf.gaussian_filter,
           'ideal_lowpass':frequency_filter,'gaussian_lowpass':frequency_filter}
QUALITY=('mse','psnr_db','ssim','edge_f1_t0','edge_f1_t1')

def pixels(image):
    # CE2-compatible pixel hash includes dtype, shape, and byte layout.
    return digest(f'uint8:{image.shape[0]}x{image.shape[1]}:C:'.encode()+image.tobytes('C'))

def scores(reference,reference_edges,image):
    result=ev.evaluate_image(reference,image)
    result['psnr_db']=result.pop('psnr')
    edges=ev.sobel_edges(image,threshold=50.)
    for tolerance in (0,1):
        record=ev.compare_edge_maps(reference_edges,edges,tolerance=tolerance)
        result.update({f'{k}_t{tolerance}':v for k,v in record.items()})
    return result

def number(x): return float(x) if x in ('inf','-inf') else x

def delta(x,y):
    x,y=number(x),number(y)
    return None if x is None or y is None or (x==y and math.isinf(x)) else x-y

def measure(case,reference,reference_edges,image,baseline,env_id,attempt, inherited=None):
    start=time.perf_counter()
    durations=[]
    stats={f'runtime_{k}_ms':None for k in ('median','mean','min','max','std')}
    output=image
    if case.method!='baseline':
        timing=ev.measure_runtime(FUNCTIONS[case.method],image,**case.parameters,warmup=1,repetitions=5)
        output,durations,*values=timing
        stats.update(zip(stats,values))
    filter_wall=time.perf_counter()-start
    quality_start=time.perf_counter()
    score=inherited.copy() if inherited is not None else scores(reference,reference_edges,output)
    quality_seconds=time.perf_counter()-quality_start
    hash_start=time.perf_counter(); ph=pixels(output); hash_seconds=time.perf_counter()-hash_start
    row=dict(case_id=case.case_id,case=case.record(),study=case.study,mode=case.mode,
             source_image_id=case.source_id,input_variant_id=case.variant_id,degradation_type=case.degradation,
             severity=case.severity,config_id=case.config_id,processing_method=case.method,
             parameters_json=case.parameters_json,c=case.c,resolved_cutoff=case.resolved_cutoff,
             cutoff_units='FFT-bin distance' if case.c is not None else None,
             width=case.width,height=case.height,dtype='uint8',record_type='baseline' if case.method=='baseline' else 'restoration',
             case_status='success',quality_origin='historical' if inherited is not None else 'new',
             timing_origin='new' if durations else 'not_applicable',timing_environment_id=env_id,
             attempt_id=attempt,output_pixel_sha256=ph,**score,**stats,
             filter_wall_seconds=filter_wall,quality_seconds=quality_seconds,hash_seconds=hash_seconds)
    for k in QUALITY: row['delta_'+k]=delta(row[k],baseline[k]) if baseline else None
    times=[dict(case_id=case.case_id,attempt_id=attempt,environment_id=env_id,measurement_origin='new',
                repetition_index=i,runtime_ms=d) for i,d in enumerate(durations,1)]
    if case.method=='gamma' and case.parameters['gamma']==1 and ph!=pixels(image):
        raise ValueError('Gamma identity control failed')
    return row,times,output
