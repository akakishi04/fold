"""C350: full-vocabulary mean CE with a fixed query-swap auxiliary."""
from __future__ import annotations
import hashlib
import importlib
import itertools
import json
import math
import re
import torch
from torch.nn import functional as F

EXPERIMENT_ID = 'C350-v5b-query-swap-aux'
STAGE = 'V5-B-QUERY-SWAP-AUX'
SEEDS = tuple(range(350001,350006))
ORDERS = tuple(range(350101,350106))
ARMS = ('mean_ce','query_swap')
CONTROLS = ('mean_ce',)
CANDIDATE = 'query_swap'
PROFILES = ('repeat','shared_prefix','shared_suffix')
CYCLE, STEPS, FIT_RNG = 1200, 2400, 614000
RATES = {arm:(.005,.0005) for arm in ARMS}
TRAIN_TOKENS = {arm:3168000 for arm in ARMS}
SPLITS = ('TRAIN','HOLDOUT')
LOSS_TOL = 1e-12
TAU = 1.0
LAMBDA_AUX = 1.0
OBJECTIVES = ('mean_ce','pair_max','query_swap_aux','query_swap')
DOMAINS = tuple('original'+str(n) for n in range(2,7))+('interior4',)
OWN = ('fold_lm/v05_benchmarks/model_c350_query_swap_aux.py',
       'tools/c350_execution.py','tests_lm/test_v05_c350_query_swap_aux.py',
       'tests_lm/test_v05_c350_execution.py','tools/run_c350.ps1',
       'tools/invoke_c350.ps1','docs/experiment-ledger-addendum-c350-preregistration.md')
OUTPUTS = ('experiment-plan.json','training-traces.json','trained-models.pt',
           'evaluations.pt','measurements.json','validation-summary.json')
OWN_TESTS, FULL_TESTS, MODULES = 105, 7010, 251
SOURCE_COUNT, INPUT_COUNT = 972, 11219
WORK = dict(training_models=10,evaluation_models=10,checkpoint_states=10,
    optimizer_creations=10,train_steps=24000,gradient_calls=24000,optimizer_steps=24000,
    training_rows=1152000,model_forward_calls=27420,row_presentations=1480320,
    core_forward_calls=109680,query_projection_calls=54840,model_state_loads=20,
    checkpoint_bundle_loads=1,new_checkpoint_writes=1,network_calls=0)
ACCEPTANCE_BASE = '91db3b0019aff5c132bad915f89b327729baf06b'
MANIFEST_SHA = '47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a'



def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


def parent():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c349_saved_smoothmax_localization')


def trainer():
    return parent().parent().trainer()


def diagnostic():
    return trainer().parent()


def prior():
    return trainer().prior()


def previous():
    return prior().previous()


def reference():
    return prior().reference()


def support():
    return prior().support()


def identities():
    return list(itertools.product(SEEDS,ARMS))


def manifest():
    return dict(experiment_id=EXPERIMENT_ID,stage=STAGE,acceptance_base=ACCEPTANCE_BASE,
        parent_execution='83399cf3643c2ba9c69daf2e81934162066f0c79',
        parent_summary='cf58f870cf0448f431f1b5831af413bcea86b5354495579d9f23e3e1bd438c4f',
        parent_envelope='a023a250adaa2dbf4ad7e597593e43beb54bcfedea6f7e38783394530e136a9b',
        parent_roles='immediate accepted diagnostic C349;unchanged training helpers C348/C346/C344;terminal arithmetic C345',
        question='does ordinary full256 mean CE plus fixed query-swap auxiliary improve paired query binding over mean CE alone while preserving all fixed domain gates',
        seeds=list(SEEDS),orders=list(ORDERS),arms=list(ARMS),controls=list(CONTROLS),candidate=CANDIDATE,
        cycle=CYCLE,steps=STEPS,fit_rng=FIT_RNG,rates={k:list(v) for k,v in RATES.items()},tau_nat=TAU,lambda_aux=LAMBDA_AUX,
        changed='add fixedlambda1 mean24softplus of negative ordered-query-pair gap to mean48full256CE;no margin,halfscale,rate compensation or parameter search',
        objective='gap=(z0[y0]-z0[y1])+(z1[y1]-z1[y0]);aux=mean24tau*softplus(-gap/tau);candidate=mean48CE+lambda*aux;control=mean48CE;allfour common reductions computed for both arms',
        query_gap='joint correct-assignment score minus swapped-assignment score;positive gap does not imply two correct argmaxes or support correctness;auxiliary changes gradient scale as well as discrimination',
        pair_semantics='canonical TRAIN metadata before optimizer creation and before every forward;two distinct counterpart queries and targets;terminal pairing reconstructed from exact metadata rather than arbitrary adjacency',
        held='two independent equal fresh states per seed;identical mixed45 tokens/targets,192TRAIN rows,1200events repeated twice,family/length masks,48rows24pairs,architecture,clip1,AdamW betas/eps/decay,scorers',
        input_policy='immutable C342 mixed45 banks/selectors and balanced length mask on fresh C350 order seeds;no parent global mutation or fallback',
        actual_per_row_exposure=dict(original2=200,original3=200,original4=50,original5=50,original6=0,interior4=100),
        per_cycle_exposure=dict(original2=100,original3=100,original4=25,original5=25,original6=0,interior4=50),
        exposure_unit='per canonical logical TRAIN row across profiles;HOLDOUT/masked views never fitted;original6 TRAIN names/prompts never fitted',
        nonpadding_training_tokens_per_model=dict(TRAIN_TOKENS),
        compute_boundary='same2400updates/115200rows/3168000nonpaddingtokens per model;allfour reductions computed in both arms;no extra model forward for auxiliary;not equal measured FLOPs or walltime',
        input_proof='equal canonical-bank/event/family/length/token-and-target-stream/pair-metadata fingerprints and first preupdate common losses in both arms',
        optimizer='one continuous AdamW per model;noncore/core ordered groups;betas.9/.999 eps1e-8 decay0 globalclip1;botharms.005/.0005',
        histories='all2400preupdate ordinaryCE,pairmax,swapaux,CEplusaux,selectedloss,preclipnorm and both group rates per state;no final-checkpoint or exact-clipping interpretation of preupdate traces',
        gate='all5candidate full original2..6+interior4;EACHseed EACH6domain EACHsplit nonnegative normal answer AND pair gains vs meanCE;strict pooled interior TRAIN/HOLDOUT answer AND pair gains vs meanCE',
        contrasts=60,nonnegative_inequalities_per_control=120,
        strict_endpoints=['interior_TRAIN_answers','interior_TRAIN_query_pairs','interior_HOLDOUT_answers','interior_HOLDOUT_query_pairs'],
        saturation='report four primary headroom counts;any strict tie or zero-headroom endpoint remains valid negative;no reseeding,subgroup selection or threshold relaxation',
        terminal='all120state/domain/split full256 CE,pairmax,swapaux,CEplusaux summaries plus60loss contrasts;51840answers25920pairs;canonical pairs/all3profiles/bothlanguages;equal pair weighting within domain/split',
        terminal_gate='descriptive only;no required loss sign,positive-gap gate,loss-based selection or additional forwards;HOLDOUT targets used only for scoring',
        support_counts='all120normal support/collapse/pair summaries and60rescue/regression contrasts across TRAIN/HOLDOUT;unchangedfull256argmax,no supplied-value inference filter',
        limits='C349joint classifications are descriptive;intervention changes gradient scale and direction and cannot isolate a unique causal mechanism;no optimal coefficient,convergence,capacity or external-generalization claim;all5fresh seeds retained',
        thresholds=dict(accuracy=.90,query_pair=.80,evidence_drop=.35,query_drop=.35,both_order=.80),
        parameters=14256,core_parameters=3328,slots=64,precision='cpu float64',threads=2,
        evaluation_policy='native_before;all10fits before full114views/state evaluation and replay;20state reloads;exactargmax plus1e-9 replay;all256classes',
        preflight='Validate once before full regression;all5schedules/pairs/allocations/streams first;discarded native model,2zero-step optimizer configurations;2arms*2cycles*2families*English+Japanese pairs;16forwards64rows8backwards0updates;structured measured receipt reused without native calls in Execute/fresh verification',
        native_preflight_executions_in_validate=1,native_preflight_executions_in_execute=0,
        regression_execution='complete registered regression runs once in Validate;Execute independently verifies and reuses the bound receipt/proofs',
        validation_outputs=['validation-receipt.json','validation.log'],regression_proof_files=505,
        validation_retained_files=507,retained_output_files=515,
        retained_scope='6science+primary+envelope+507validation/proofs;auxiliary process transcripts and outer console log excluded',
        source_count=SOURCE_COUNT,input_count=INPUT_COUNT,parent_files=509,parent_test_proof_files=501,parent_validation_files=503,
        own_tests=OWN_TESTS,full_tests=FULL_TESTS,modules=MODULES,outputs=list(OUTPUTS),
        raw_logit_payload_bytes=672399360,gate_f_candidate=False,production_adoption=False,**WORK)


def validate_seal():
    require(digest(manifest()) == MANIFEST_SHA,'C350 manifest seal')


def prepared(data,old,new,cx):
    return prior().prepared(data,old,new,cx)


def make_model(seed, x):
    require(type(seed) is int and seed in SEEDS,'fresh C350 seed')
    c = x.c
    ref = c.c278.MeanFinalDualReadout(c.factory.new_model(seed),seed,c.reader,c.c269.query_span_mask)
    model = x.policy.configure(x.wide.LengthReadout(ref),'core_slow')
    require(type(model) is x.wide.LengthReadout and model.backbone.config.max_tokens == 64
            and model.backbone.core.config.slots == 64,'native architecture')
    require(sum(v.numel() for v in model.parameters()) == 14256
            and sum(v.numel() for v in model.backbone.core.parameters()) == 3328,'capacity')
    require(c.base.fingerprint(model) == c.base.fingerprint(ref) and list(model.state_dict()) == list(ref.state_dict()),'native initialization')
    require(all(v.requires_grad and v.dtype == torch.float64 and v.device.type == 'cpu' for v in model.parameters()),'precision/gradient')
    x.policy.parameter_groups(model,'core_slow')
    return model


def make_models(seed, x):
    models = {arm:make_model(seed,x) for arm in ARMS}; p = previous()
    require(len({p.state_hash(model.state_dict()) for model in models.values()}) == 1,'two equal initial states')
    pointers = [{v.data_ptr() for v in model.parameters() if v.numel()} for model in models.values()]
    require(all(not a&b for a,b in itertools.combinations(pointers,2)),'two independent state storages')
    return models


def schedule(seed, rows, x):
    require(type(seed) is int and seed in SEEDS and len(rows) == 192,'TRAIN schedule identity')
    q = previous().source().curriculum()
    events = x.parent.plan_for_order(ORDERS[SEEDS.index(seed)],'two_to_four',rows,x.p312,x.pairs)
    q.validate_schedule(events)
    return events,q.family_mask(events,'batch4')


def length_mask(events,family):
    return prior().length_mask(events,family)


def actual_exposure(events,family,selected):
    return prior().actual_exposure(events,family,selected)


def select_tokens(tables,event,family,selected):
    return prior().select_tokens(tables,event,family,selected)


def training_fingerprint(tables,y,events,family,selected):
    return prior().training_fingerprint(tables,y,events,family,selected)


def stream_update(value,tokens,y,ids):
    return prior().stream_update(value,tokens,y,ids)


def input_accounting(tables, y, events, family, selected):
    value = hashlib.sha256(b'C350 TRAIN int64le tokens then targets per update\n'); count = 0
    for step in range(STEPS):
        tokens,ids = select_tokens(tables,events[step%CYCLE],family[step%CYCLE],selected[step])
        count += int((tokens != 256).sum()); stream_update(value,tokens,y,ids)
    return count,value.hexdigest()


def validate_batch_pairs(rows,targets,ids):
    return prior().validate_batch_pairs(rows,targets,ids)


def validate_training_pairs(rows,targets,events,x):
    return prior().validate_training_pairs(rows,targets,events,x)


def objective_name(arm):
    require(type(arm) is str and arm in ARMS,'registered objective arm')
    return arm


def query_swap_pair(logits, targets):
    """Fixed correct-versus-swapped assignment gap for complete canonical pairs."""
    require(isinstance(logits,torch.Tensor) and logits.ndim == 2 and logits.shape[1] == 256
            and len(logits) > 0 and len(logits)%2 == 0 and logits.dtype == torch.float64
            and logits.device.type == 'cpu' and bool(torch.isfinite(logits).all()),'finite paired full256 swap logits')
    require(isinstance(targets,torch.Tensor) and targets.shape == (len(logits),) and targets.dtype == torch.int64
            and targets.device.type == 'cpu' and bool(((targets >= 0)&(targets < 256)).all())
            and bool((targets[::2] != targets[1::2]).all()),'distinct paired swap targets')
    indices = torch.arange(len(logits),dtype=torch.int64)
    counterpart = targets.reshape(-1,2).flip(1).reshape(-1)
    differences = logits[indices,targets]-logits[indices,counterpart]
    gap = differences.reshape(-1,2).sum(1)
    require(bool(torch.isfinite(gap).all()),'finite query-swap gaps')
    auxiliary = TAU*F.softplus(-gap/TAU)
    require(bool(torch.isfinite(auxiliary).all()) and bool((auxiliary >= 0).all()),'finite nonnegative query-swap auxiliary')
    return gap,auxiliary


def objective(logits, targets, arm):
    objective_name(arm)
    # The full256 ordinary CE call and descriptive hard maximum remain unchanged.
    _,ce,pair_max = prior().objective(logits,targets,'mean_ce')
    _,per_pair_aux = query_swap_pair(logits,targets)
    auxiliary = per_pair_aux.mean()
    composite = ce+LAMBDA_AUX*auxiliary
    selected = ce if arm == 'mean_ce' else composite
    values = dict(mean_ce=float(ce.detach()),pair_max=float(pair_max.detach()),
                  query_swap_aux=float(auxiliary.detach()),query_swap=float(composite.detach()))
    check_loss_values(values)
    return selected,ce,pair_max,auxiliary,composite


def check_loss_values(value):
    require(type(value) is dict and set(value) == set(OBJECTIVES)
            and all(type(v) is float and math.isfinite(v) and v >= 0 for v in value.values()),'finite common objectives')
    ce,maximum,auxiliary,composite = [value[k] for k in OBJECTIVES]
    tol = LOSS_TOL*max(1.,ce,maximum,auxiliary,composite)
    require(ce-tol <= maximum <= 2*ce+tol and auxiliary <= 2*ce+tol
            and abs(composite-(ce+LAMBDA_AUX*auxiliary)) <= tol,'registered CE bounds and auxiliary composition')


def parameter_groups(model, arm, x):
    require(type(arm) is str and arm in ARMS,'registered rate arm')
    groups = x.policy.parameter_groups(model,'core_slow')
    require(len(groups) == 2 and [g['lr'] for g in groups] == [.005,.0005],'accepted group layout/default rates')
    return [dict(params=list(group['params']),lr=rate) for group,rate in zip(groups,RATES[arm],strict=True)]


def optimizer_for(model, arm, x):
    optimizer = torch.optim.AdamW(parameter_groups(model,arm,x),lr=RATES[arm][0],betas=(.9,.999),eps=1e-8,weight_decay=0.)
    verify_optimizer(optimizer,model,arm,x)
    return optimizer


def verify_optimizer(optimizer, model, arm, x):
    expected = parameter_groups(model,arm,x)
    require(type(optimizer) is torch.optim.AdamW and len(optimizer.param_groups) == 2,'unchanged AdamW/two groups')
    for actual,wanted in zip(optimizer.param_groups,expected,strict=True):
        require([id(p) for p in actual['params']] == [id(p) for p in wanted['params']]
                and type(actual['lr']) is float and actual['lr'] == wanted['lr']
                and actual['betas'] == (.9,.999) and actual['eps'] == 1e-8 and actual['weight_decay'] == 0.
                and actual['amsgrad'] is False and actual['maximize'] is False
                and actual['capturable'] is False and actual['differentiable'] is False
                and actual['foreach'] is None and actual['fused'] is None,'constant arm-specific optimizer policy')


def optimize(model, arm, tables, y, events, family, selected, rows, x):
    require(arm in ARMS and len(events) == len(family) == CYCLE and len(selected) == STEPS == 2*CYCLE, 'registered cycles')
    # This entire metadata check precedes optimizer creation, not merely the first update.
    validate_training_pairs(rows,y,events,x)
    p = previous(); torch.manual_seed(FIT_RNG)
    opt = optimizer_for(model,arm,x); opt_id = id(opt); optimizer_steps = 0
    initial = p.state_hash(model.state_dict()); core_initial = p.state_hash(model.backbone.core.state_dict())
    losses,rates,counts,indices,norms = [],[],[],[],[]; union = {}; boundary = None; continuation = None
    stream = hashlib.sha256(b'C350 TRAIN int64le tokens then targets per update\n'); nonpadding = 0; checked_pairs = 0
    model.train()
    with torch.enable_grad(),p.readouts().readout(model,x.wide,'native_before') as stats:
        for step in range(STEPS):
            if step == CYCLE:
                continuation = dict(weights=p.state_hash(model.state_dict()),optimizer=p.state_hash(opt.state_dict()))
                require(continuation == boundary, 'optimizer/weight reset')
            require(id(opt) == opt_id, 'optimizer replaced'); verify_optimizer(opt,model,arm,x)
            rate = [g['lr'] for g in opt.param_groups]; require(rate == list(RATES[arm]), 'fixed rates'); rates.append(rate)
            index = step%CYCLE; indices.append(index); opt.zero_grad(set_to_none=True)
            tokens,ids = select_tokens(tables,events[index],family[index],selected[step])
            require(len(ids) == 48 and torch.equal(ids,events[index,:,2:].reshape(-1)), 'actual paired TRAIN row order')
            validate_batch_pairs(rows,y,ids); checked_pairs += len(ids)//2
            nonpadding += int((tokens != 256).sum()); stream_update(stream,tokens,y,ids)
            logits = model(tokens,torch.zeros(len(ids),dtype=torch.int64)); x.c.p267.check_logits(logits,len(ids))
            loss,ce,pair_max,auxiliary,composite = objective(logits,y[ids],arm)
            losses.append(dict(mean_ce=float(ce.detach()),pair_max=float(pair_max.detach()),query_swap_aux=float(auxiliary.detach()),query_swap=float(composite.detach()),selected=float(loss.detach())))
            loss.backward()
            got = {name:v.numel() for name,v in model.named_parameters() if v.grad is not None}
            require(got, 'missing gradients'); counts.append(sum(got.values())); union.update(got)
            norm = torch.nn.utils.clip_grad_norm_(list(model.parameters()),1.,error_if_nonfinite=True)
            norms.append(float(norm)); opt.step(); optimizer_steps += 1
            if step+1 == CYCLE: boundary = dict(weights=p.state_hash(model.state_dict()),optimizer=p.state_hash(opt.state_dict()))
            if (step+1)%200 == 0:
                print(f'[C350] arm={arm} step={step+1}/{STEPS} ce={losses[-1]["mean_ce"]:.6f} pairmax={losses[-1]["pair_max"]:.6f} swapaux={losses[-1]["query_swap_aux"]:.6f} composite={losses[-1]["query_swap"]:.6f} selected={losses[-1]["selected"]:.6f}',flush=True)
    model.eval(); require(boundary is not None and boundary == continuation, 'continuous optimizer')
    require(stats == dict(calls=STEPS,query_calls=2*STEPS,rows=48*STEPS,grad_calls=STEPS)
            and checked_pairs == 24*STEPS, 'TRAIN pair/forward receipt')
    state = {k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    require(p.state_hash(state) == p.state_hash(model.state_dict()) and all(v.numel() == 0 or state[k].data_ptr() != v.data_ptr()
            for k,v in model.state_dict().items()), 'deep checkpoint')
    return dict(arm=arm,readout_mode='native_before',length_policy='mixed45',steps=STEPS,
        initial_sha256=initial,final_sha256=p.state_hash(state),core_initial_sha256=core_initial,
        core_final_sha256=p.state_hash(model.backbone.core.state_dict()),loss_history=losses,preclip_norm_history=norms,
        optimizer_group_lrs=rates,gradient_parameter_counts=counts,gradient_union=dict(sorted(union.items())),
        event_indices=indices,policy_receipt=dict(stats),boundary=boundary,continuation=continuation,
        optimizer_creations=1,optimizer_steps=optimizer_steps,intermediate_evaluations=0,checked_training_pairs=checked_pairs,
        pair_metadata_sha256=digest(rows),nonpadding_token_presentations=nonpadding,
        actual_training_stream_sha256=stream.hexdigest()),state


def train_one(seed, arm, model, tables, y, rows, cx, root, pins):
    p = previous(); x = cx[-1]; p.source().base().check_dependencies(root,pins,cx,model)
    events,family = schedule(seed,rows,x); selected = length_mask(events,family)
    before = training_fingerprint(tables,y,events,family,selected); exposure = actual_exposure(events,family,selected)
    print(f'[C350] seed={seed} arm={arm} phase=training',flush=True)
    with x.c.p267.counted(model,x.c.core) as (calls,cores):
        trace,state = optimize(model,arm,tables,y,events,family,selected,rows,x)
    require(calls == [2400,115200] and cores[0] == 9600, 'measured TRAIN work')
    require(training_fingerprint(tables,y,events,family,selected) == before, 'TRAIN input mutation')
    count,stream = input_accounting(tables,y,events,family,selected)
    require(trace['nonpadding_token_presentations'] == count == TRAIN_TOKENS[arm]
            and trace['actual_training_stream_sha256'] == stream, 'measured TRAIN token stream')
    trace.update(seed=seed,measured_training_work=dict(calls=calls[0],rows=calls[1],core_calls=cores[0]),training_input_sha256=before,
        logical_training_sha256=p.state_hash(dict(targets=y,events=events,mask=family)),
        schedule_sha256=digest(events.tolist()),mask_sha256=digest(family.tolist()),length_mask_sha256=digest(selected.tolist()),
        family_exposure_per_cycle=p.source().curriculum().exposure(events,family),actual_exposure_per_cycle=exposure)
    return trace,state


def check_trace(t, rows, x, tables, y):
    p = previous(); require(type(t['seed']) is int and t['seed'] in SEEDS and t['arm'] in ARMS, 'trace identity')
    events,family = schedule(t['seed'],rows,x); selected = length_mask(events,family)
    validate_training_pairs(rows,y,events,x)
    require(t['readout_mode'] == 'native_before' and t['length_policy'] == 'mixed45', 'trace token/readout policy')
    require(type(t['steps']) is int and t['steps'] == STEPS and t['event_indices'] == list(range(CYCLE))*2
            and all(type(v) is int for v in t['event_indices']), 'event budget/order')
    require(t['schedule_sha256'] == digest(events.tolist()) and t['mask_sha256'] == digest(family.tolist())
            and t['length_mask_sha256'] == digest(selected.tolist())
            and t['family_exposure_per_cycle'] == p.source().curriculum().exposure(events,family)
            and t['actual_exposure_per_cycle'] == actual_exposure(events,family,selected), 'actual exposure reconstruction')
    count,stream = input_accounting(tables,y,events,family,selected)
    require(type(t['nonpadding_token_presentations']) is int and t['nonpadding_token_presentations'] == count == TRAIN_TOKENS[t['arm']]
            and t['actual_training_stream_sha256'] == stream, 'reconstructed token stream')
    require(t['training_input_sha256'] == training_fingerprint(tables,y,events,family,selected)
            and t['logical_training_sha256'] == p.state_hash(dict(targets=y,events=events,mask=family))
            and t['pair_metadata_sha256'] == digest(rows) and type(t['checked_training_pairs']) is int
            and t['checked_training_pairs'] == 24*STEPS, 'TRAIN recipe/pair fingerprint')
    require(t['optimizer_group_lrs'] == [list(RATES[t['arm']])]*STEPS and len(t['loss_history']) == len(t['preclip_norm_history']) == STEPS, 'rates/loss history length')
    for row in t['loss_history']:
        require(set(row) == {*OBJECTIVES,'selected'} and all(type(v) is float and math.isfinite(v) and v >= 0 for v in row.values()), 'finite saved losses')
        check_loss_values({k:row[k] for k in OBJECTIVES})
        require(row['selected'] == row[objective_name(t['arm'])], 'registered reduction arithmetic')
    require(all(type(v) is float and math.isfinite(v) and v >= 0 for v in t['preclip_norm_history']), 'preclip gradient norms')
    union,counts = t['gradient_union'],t['gradient_parameter_counts']
    require(union and all(type(k) is str and type(v) is int and v > 0 for k,v in union.items()) and 0 < sum(union.values()) <= 14256
            and len(counts) == STEPS and all(type(v) is int and 0 < v <= sum(union.values()) for v in counts), 'gradient inventory')
    for key in ('initial_sha256','final_sha256','core_initial_sha256','core_final_sha256','training_input_sha256',
                'logical_training_sha256','actual_training_stream_sha256','length_mask_sha256','pair_metadata_sha256'):
        require(type(t[key]) is str and re.fullmatch('[0-9a-f]{64}',t[key]), 'state/input fingerprint')
    require(t['initial_sha256'] != t['final_sha256'] and t['core_initial_sha256'] != t['core_final_sha256'], 'trained state')
    require(t['boundary'] == t['continuation'] and set(t['boundary']) == {'weights','optimizer'}
            and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in t['boundary'].values()), 'continued state')
    require(t['measured_training_work'] == dict(calls=2400,rows=115200,core_calls=9600)
            and all(type(v) is int for v in t['measured_training_work'].values())
            and type(t['optimizer_steps']) is int and t['optimizer_steps'] == STEPS,'measured training/optimizer work')
    require(type(t['optimizer_creations']) is int and t['optimizer_creations'] == 1 and type(t['intermediate_evaluations']) is int
            and t['intermediate_evaluations'] == 0 and t['policy_receipt'] == dict(calls=2400,query_calls=4800,rows=115200,grad_calls=2400), 'no restart/selection')


def normal_report(raw,data):
    return prior().normal_report(raw,data)


def compare_normal(control,candidate,data):
    return prior().compare_normal(control,candidate,data)


def contrast_check(row,split):
    return prior().contrast_check(row,split)


def fixed_gate(pairs):
    require(type(pairs) is list and [(r['seed'],r['control_arm']) for r in pairs] == list(itertools.product(SEEDS,CONTROLS))
            and all(type(r['seed']) is int and r['candidate_arm'] == CANDIDATE for r in pairs),'all meanCE paired coordinates')
    nonnegative = []; per_seed = {seed:[] for seed in SEEDS}; full = {}
    for row in pairs:
        seed = row['seed']
        require(type(row['candidate_full_pass']) is bool and set(row['normal_by_domain']) == set(DOMAINS),'candidate full/domain gate')
        full[seed] = row['candidate_full_pass']
        for domain in DOMAINS:
            require(set(row['normal_by_domain'][domain]) == set(SPLITS),'both comparison splits')
            for split in SPLITS:
                z = row['normal_by_domain'][domain][split]; contrast_check(z,split)
                conditions = [z[k] >= 0 for k in ('answer_gain','query_pair_gain')]
                nonnegative.extend(conditions); per_seed[seed].extend(conditions)
    strict = {split:{key:sum(r['normal_by_domain']['interior4'][split][key] for r in pairs)
                     for key in ('answer_gain','query_pair_gain')} for split in SPLITS}
    headroom = {split:dict(answer_headroom=sum(r['normal_by_domain']['interior4'][split]['answers']-
        r['normal_by_domain']['interior4'][split]['control_correct'] for r in pairs),
        query_pair_headroom=sum(r['normal_by_domain']['interior4'][split]['query_pairs']-
        r['normal_by_domain']['interior4'][split]['control_both_correct'] for r in pairs)) for split in SPLITS}
    components = dict(all_candidates_full_pass=all(full.values()),nonnegative_vs_mean_ce=all(nonnegative),
        strict_interior_vs_mean_ce=all(g > 0 for z in strict.values() for g in z.values()),
        candidate_full_pass_count=sum(full.values()),nonnegative_counts={'mean_ce':dict(passed=sum(nonnegative),total=len(nonnegative))})
    require(len(nonnegative) == 120,'all120nonnegative inequalities')
    eligible = [full[seed] and all(per_seed[seed]) for seed in SEEDS]
    gate = all(eligible) and components['strict_interior_vs_mean_ce']
    return gate,eligible,strict,components,headroom


def terminal_report(raw, data, normal, seed, arm):
    result = []; audit = diagnostic(); base = previous().source().base()
    for domain,split in itertools.product(DOMAINS,SPLITS):
        tree = raw['interior'] if domain == 'interior4' else raw['original'][domain[-1]]
        pair_indices = base.query_pairs(data[split]); indices = torch.tensor([i for pair in pair_indices for i in pair],dtype=torch.int64)
        targets = torch.tensor([r['target'] for r in data[split]],dtype=torch.int64)
        pairs = []; auxiliaries = []
        for profile in audit.profiles(domain):
            logits = tree[split][profile]['normal']
            observed = audit.terminal_view(logits,data[split]); pairs.extend(observed)
            _,values = query_swap_pair(logits[indices],targets[indices]); auxiliaries.extend(values.tolist())
        counts = normal[domain][split]
        require(len(pairs) == len(auxiliaries) == counts['query_pairs'] and sum(p['correct_answers'] for p in pairs) == counts['correct']
                and sum(p['both_correct'] for p in pairs) == counts['both_query_correct'],'terminal/normal exact counts')
        mean_losses = [p['mean_ce'] for p in pairs]
        result.append(dict(seed=seed,arm=arm,domain=domain,split=split,normal=counts,
            mean_ce=audit.statistics(mean_losses),pair_max=audit.statistics([p['pair_max'] for p in pairs]),
            query_swap_aux=audit.statistics(auxiliaries),
            query_swap=audit.statistics([ce+LAMBDA_AUX*aux for ce,aux in zip(mean_losses,auxiliaries,strict=True)])))
    return result


def terminal_comparisons(terminal, pairs):
    lookup = {(row['seed'],row['arm'],row['domain'],row['split']):row for row in terminal}; result = []
    for pair in pairs:
        for domain,split in itertools.product(DOMAINS,SPLITS):
            a,b = [lookup[pair['seed'],arm,domain,split] for arm in (pair['control_arm'],CANDIDATE)]
            result.append(dict(seed=pair['seed'],control_arm=pair['control_arm'],candidate_arm=CANDIDATE,domain=domain,split=split,
                **{key+'_delta':b[key]['mean']-a[key]['mean'] for key in OBJECTIVES},
                normal_contrast=pair['normal_by_domain'][domain][split]))
    return result


def observed_work(traces, records, states):
    training = [trace['policy_receipt'] for trace in traces]
    evaluation = [row for record in records for row in record['receipts'].values()]
    require(all(trace['measured_training_work'] == dict(calls=receipt['calls'],rows=receipt['rows'],core_calls=4*receipt['calls'])
                for trace,receipt in zip(traces,training,strict=True)),'measured training/core receipt binding')
    train_calls = sum(r['calls'] for r in training); eval_calls = sum(r['calls'] for r in evaluation)
    return dict(training_models=len(traces),evaluation_models=len(records),checkpoint_states=len(states),
        optimizer_creations=sum(t['optimizer_creations'] for t in traces),train_steps=sum(t['steps'] for t in traces),
        gradient_calls=sum(r['grad_calls'] for r in training+evaluation),optimizer_steps=sum(t['optimizer_steps'] for t in traces),
        training_rows=sum(r['rows'] for r in training),model_forward_calls=train_calls+eval_calls,
        row_presentations=sum(r['rows'] for r in training+evaluation),
        core_forward_calls=sum(t['measured_training_work']['core_calls'] for t in traces)+4*eval_calls,
        query_projection_calls=sum(r['query_calls'] for r in training+evaluation),model_state_loads=len(evaluation),
        checkpoint_bundle_loads=1,new_checkpoint_writes=1,network_calls=0)


def check_normal_report(value,domain,split):
    return prior().check_normal_report(value,domain,split)


def check_summary(value):
    require(type(value) is dict and set(value) == {*WORK,'candidate_gate','eligible_seed_count','strict_interior_gains','gate_components',
        'strict_interior_headroom','strict_interior_ceiling','paired_conditions_valid','all_replays','evaluation_policy',
        'seed_results','paired_comparisons','terminal','terminal_contrasts'},'summary writer schema')
    require(all(type(value[k]) is int and value[k] == n for k,n in WORK.items()) and value['paired_conditions_valid'] is True
            and value['all_replays'] is True and value['evaluation_policy'] == 'native_before','work/integrity')
    require([(r['seed'],r['arm']) for r in value['seed_results']] == identities(),'complete two-arm cohort')
    state_lookup = {}; state_keys = {'seed','arm','original_pass','interior_pass','retention_pass','failures','support','normal_by_domain','training_nonpadding_tokens'}
    for state in value['seed_results']:
        require(set(state) == state_keys and type(state['seed']) is int and set(state['original_pass']) == set(map(str,range(2,7)))
                and all(type(flag) is bool for flag in state['original_pass'].values()) and type(state['interior_pass']) is bool
                and state['retention_pass'] is all(state['original_pass'].values()),'state gate fields')
        require(type(state['training_nonpadding_tokens']) is int and state['training_nonpadding_tokens'] == TRAIN_TOKENS[state['arm']]
                and set(state['normal_by_domain']) == set(state['support']) == set(state['failures']) == set(DOMAINS),'state accounting domains')
        for domain in DOMAINS:
            require(set(state['normal_by_domain'][domain]) == set(SPLITS),'state split coverage')
            for split in SPLITS: check_normal_report(state['normal_by_domain'][domain][split],domain,split)
            require(state['support'][domain] == {k:state['normal_by_domain'][domain]['HOLDOUT'][k] for k in ('answers',*support().audit().KINDS)},'legacy HOLDOUT support binding')
            failures = state['failures'][domain]
            require(set(failures) == {'local','order'} and all(type(failures[k]) is int and 0 <= failures[k] <= limit
                    for k,limit in (('local',72),('order',36))),'state failure counts')
            passed = state['interior_pass'] if domain == 'interior4' else state['original_pass'][domain[-1]]
            require(passed is (failures == dict(local=0,order=0)),'state failure/pass binding')
        state_lookup[state['seed'],state['arm']] = state
    pairs = value['paired_comparisons']; gain_keys = ('interior_train_answer_gain','interior_train_pair_gain','interior_holdout_answer_gain','interior_holdout_pair_gain')
    require([(r['seed'],r['control_arm']) for r in pairs] == list(itertools.product(SEEDS,CONTROLS)),'complete meanCE contrasts')
    for row in pairs:
        require(set(row) == {'seed','control_arm','candidate_arm','control_full_pass','candidate_full_pass','normal_by_domain',*gain_keys}
                and row['candidate_arm'] == CANDIDATE,'paired writer schema')
        left,right = [state_lookup[row['seed'],arm] for arm in (row['control_arm'],CANDIDATE)]
        for state,name in ((left,'control_full_pass'),(right,'candidate_full_pass')):
            require(type(row[name]) is bool and row[name] is (state['retention_pass'] and state['interior_pass']),'paired full flags')
        require(set(row['normal_by_domain']) == set(DOMAINS),'paired domain coverage')
        for domain in DOMAINS:
            require(set(row['normal_by_domain'][domain]) == set(SPLITS),'paired split coverage')
            for split in SPLITS:
                contrast = row['normal_by_domain'][domain][split]; contrast_check(contrast,split)
                a,b = [state['normal_by_domain'][domain][split] for state in (left,right)]
                require([contrast[k] for k in ('control_correct','candidate_correct','control_both_correct','candidate_both_correct')] ==
                        [a['correct'],b['correct'],a['both_query_correct'],b['both_query_correct']],'normal/paired count binding')
        expected = [row['normal_by_domain']['interior4'][split][key] for split in SPLITS for key in ('answer_gain','query_pair_gain')]
        require(all(type(row[k]) is int for k in gain_keys) and [row[k] for k in gain_keys] == expected,'four interior endpoints')
    gate,eligible,strict,components,headroom = fixed_gate(pairs)
    require(value['candidate_gate'] is gate and type(value['eligible_seed_count']) is int and value['eligible_seed_count'] == sum(eligible)
            and blob(value['strict_interior_gains']) == blob(strict) and blob(value['gate_components']) == blob(components)
            and blob(value['strict_interior_headroom']) == blob(headroom)
            and value['strict_interior_ceiling'] is any(n == 0 for row in headroom.values() for n in row.values()),'fixed gate/subgates/headroom')
    terminal = value['terminal']; fields = ('seed','arm','domain','split'); audit = diagnostic()
    require([tuple(row[k] for k in fields) for row in terminal] == list(itertools.product(SEEDS,ARMS,DOMAINS,SPLITS)),'all120terminal coordinates')
    for row in terminal:
        require(set(row) == {*fields,'normal',*OBJECTIVES},'terminal summary schema')
        normal = state_lookup[row['seed'],row['arm']]['normal_by_domain'][row['domain']][row['split']]
        require(blob(row['normal']) == blob(normal),'terminal normal binding')
        for key in OBJECTIVES: audit.check_statistics(row[key],normal['query_pairs'],True)
        check_loss_values({key:row[key]['mean'] for key in OBJECTIVES})
    contrasts = value['terminal_contrasts']
    require(blob(contrasts) == blob(terminal_comparisons(terminal,pairs)),'all60terminal comparison arithmetic/binding')
    for row in contrasts:
        for key in OBJECTIVES: audit.finite(row[key+'_delta'])


def analyze(traces, records, states, data, cx, tables, y):
    p = previous(); q = p.readouts(); reference().reference().validate_tables(tables,y)
    require(type(traces) is list and type(records) is list and type(states) is list
            and [(t['seed'],t['arm']) for t in traces] == [(r['seed'],r['arm']) for r in records] == identities()
            and len(states) == len(identities()),'complete trained cohort')
    metrics,flags,terminal = [],[],[]
    for trace,record,state in zip(traces,records,states,strict=True):
        check_trace(trace,data['TRAIN'],cx[-1],tables,y)
        require(set(record) == {'seed','arm','state_sha256','evaluation_policy','raw','receipts'}
                and record['state_sha256'] == trace['final_sha256'] == p.state_hash(state) and record['evaluation_policy'] == 'native_before'
                and set(record['raw']) == set(record['receipts']) == {'evaluation','replay'},'state binding')
        for mode in ('evaluation','replay'):
            p.source().base().validate_raw(record['raw'][mode],data,cx)
            require(blob(record['receipts'][mode]) == blob(dict(calls=171,query_calls=342,rows=16416,grad_calls=0)),'evaluation receipt')
        require(p.source().base().replay_error(record['raw']['evaluation'],record['raw']['replay'],data,cx) <= 1e-9,'saved replay')
        score,f = q.summarize_mode(record['raw']['evaluation'],data,cx); normal = normal_report(record['raw']['evaluation'],data)
        metrics.append(dict(seed=trace['seed'],arm=trace['arm'],score=score))
        terminal.extend(terminal_report(record['raw']['evaluation'],data,normal,trace['seed'],trace['arm']))
        legacy = {domain:{k:normal[domain]['HOLDOUT'][k] for k in ('answers',*support().audit().KINDS)} for domain in DOMAINS}
        flags.append(dict(seed=trace['seed'],arm=trace['arm'],training_nonpadding_tokens=trace['nonpadding_token_presentations'],
            support=legacy,normal_by_domain=normal,**f))
    trace_lookup = {(r['seed'],r['arm']):r for r in traces}; raw_lookup = {(r['seed'],r['arm']):r['raw']['evaluation'] for r in records}
    flag_lookup = {(r['seed'],r['arm']):r for r in flags}; pairs = []
    equal_keys = ('initial_sha256','core_initial_sha256','logical_training_sha256','schedule_sha256','mask_sha256',
        'family_exposure_per_cycle','actual_exposure_per_cycle','event_indices','training_input_sha256',
        'actual_training_stream_sha256','length_mask_sha256','pair_metadata_sha256','nonpadding_token_presentations')
    for seed in SEEDS:
        a = trace_lookup[seed,ARMS[0]]
        for arm in ARMS[1:]:
            b = trace_lookup[seed,arm]
            require(all(a[k] == b[k] for k in equal_keys),'two-arm identical conditions/input stream')
            require(all(a['loss_history'][0][k] == b['loss_history'][0][k] for k in OBJECTIVES),'equal first preupdate common objectives')
        for control in CONTROLS:
            a,b = [flag_lookup[seed,arm] for arm in (control,CANDIDATE)]
            normal = compare_normal(raw_lookup[seed,control],raw_lookup[seed,CANDIDATE],data); inside = normal['interior4']
            pairs.append(dict(seed=seed,control_arm=control,candidate_arm=CANDIDATE,
                control_full_pass=a['retention_pass'] and a['interior_pass'],candidate_full_pass=b['retention_pass'] and b['interior_pass'],
                normal_by_domain=normal,interior_train_answer_gain=inside['TRAIN']['answer_gain'],interior_train_pair_gain=inside['TRAIN']['query_pair_gain'],
                interior_holdout_answer_gain=inside['HOLDOUT']['answer_gain'],interior_holdout_pair_gain=inside['HOLDOUT']['query_pair_gain']))
    gate,eligible,strict,components,headroom = fixed_gate(pairs)
    terminal_contrasts = terminal_comparisons(terminal,pairs); work = observed_work(traces,records,states)
    require(work == WORK,'measured complete scientific work')
    value = dict(candidate_gate=gate,eligible_seed_count=sum(eligible),strict_interior_gains=strict,gate_components=components,
        strict_interior_headroom=headroom,strict_interior_ceiling=any(n == 0 for row in headroom.values() for n in row.values()),
        paired_conditions_valid=True,all_replays=True,evaluation_policy='native_before',seed_results=flags,paired_comparisons=pairs,
        terminal=terminal,terminal_contrasts=terminal_contrasts,**work)
    check_summary(value)
    return dict(scores=metrics,terminal=terminal,terminal_contrasts=terminal_contrasts),value


def report_results(value, emit):
    check_summary(value)
    for row in value['seed_results']:
        emit('C350 seed result',{k:v for k,v in row.items() if k != 'normal_by_domain'})
        for domain,split in itertools.product(DOMAINS,SPLITS):
            emit('C350 normal result',dict(seed=row['seed'],arm=row['arm'],domain=domain,split=split,**row['normal_by_domain'][domain][split]))
    for row in value['paired_comparisons']:
        emit('C350 paired comparison',{k:v for k,v in row.items() if k != 'normal_by_domain'})
        for domain,split in itertools.product(DOMAINS,SPLITS):
            emit('C350 normal contrast',dict(seed=row['seed'],control_arm=row['control_arm'],candidate_arm=CANDIDATE,
                domain=domain,split=split,**row['normal_by_domain'][domain][split]))
    for row in value['terminal']: emit('C350 terminal objective',row)
    for row in value['terminal_contrasts']: emit('C350 terminal contrast',row)
    emit('C350 strict interior gains',value['strict_interior_gains'])
    emit('C350 gate components',value['gate_components'])
    emit('C350 primary headroom',dict(by_split=value['strict_interior_headroom'],ceiling=value['strict_interior_ceiling']))
    emit('C350 measured work',{k:value[k] for k in WORK})




def load_states(path):
    value = torch.load(path,map_location='cpu',weights_only=True)
    require(set(value) == {'schema','identities','states'} and value['schema'] == 'fold-c350-trained-models-v1'
            and value['identities'] == [list(z) for z in identities()] and len(value['states']) == len(identities()),'model bundle')
    return value['states']


def run_training(out, data_out, cx, root, pins, read):
    p = previous(); data,old,new = p.load_data(data_out,read); before = digest((data,old,new))
    tables,y = prepared(data,old,new,cx); traces,states = [],[]
    for seed in SEEDS:
        models = make_models(seed,cx[-1])
        for arm in ARMS:
            trace,state = train_one(seed,arm,models[arm],tables,y,data['TRAIN'],cx,root,pins)
            traces.append(trace); states.append(state)
        del models
    with (out/'trained-models.pt').open('xb') as stream:
        torch.save(dict(schema='fold-c350-trained-models-v1',identities=[list(z) for z in identities()],states=states),stream)
    saved = load_states(out/'trained-models.pt')
    require([p.state_hash(v) for v in saved] == [p.state_hash(v) for v in states],'checkpoint roundtrip')
    records = []
    for (seed,arm),state in zip(identities(),saved,strict=True):
        model = make_model(seed,cx[-1]); p.source().base().check_dependencies(root,pins,cx,model)
        model.eval(); model.requires_grad_(False); raw,receipts = {},{}
        for kind in ('evaluation','replay'):
            model.load_state_dict(state,strict=True); require(p.state_hash(model.state_dict()) == p.state_hash(state),'loaded state')
            raw[kind],receipts[kind] = p.readouts().measure(model,'native_before',data,old,new,cx)
            require(p.state_hash(model.state_dict()) == p.state_hash(state),'evaluation weight mutation')
        records.append(dict(seed=seed,arm=arm,state_sha256=p.state_hash(state),evaluation_policy='native_before',raw=raw,receipts=receipts))
        print(f'[C350] seed={seed} arm={arm} native_saved_evaluation_and_replay=COMPLETE',flush=True)
    metrics,value = analyze(traces,records,saved,data,cx,tables,y)
    require(digest((data,old,new)) == before,'data/prompt mutation')
    with (out/'evaluations.pt').open('xb') as stream:
        torch.save(dict(schema='fold-c350-evaluations-v1',records=records),stream)
    for name,item in (('experiment-plan.json',manifest()),('training-traces.json',traces),('measurements.json',metrics),('validation-summary.json',value)):
        with (out/name).open('xb') as stream: stream.write(blob(item))
    return value


def semantic_recheck(out, data_out, cx, read):
    data,old,new = previous().load_data(data_out,read); tables,y = prepared(data,old,new,cx)
    archive = torch.load(out/'evaluations.pt',map_location='cpu',weights_only=True)
    require(set(archive) == {'schema','records'} and archive['schema'] == 'fold-c350-evaluations-v1','evaluation schema')
    metrics,value = analyze(read(out/'training-traces.json'),archive['records'],load_states(out/'trained-models.pt'),data,cx,tables,y)
    for name,item in (('experiment-plan.json',manifest()),('measurements.json',metrics),('validation-summary.json',value)):
        require(blob(read(out/name)) == blob(item),'saved training reconstruction:'+name)
    return value


PREFLIGHT_WORK = dict(schedule_validations=5,models=1,optimizer_configurations=2,
    model_forward_calls=16,row_presentations=64,core_forward_calls=64,
    query_projection_calls=32,gradient_calls=8,optimizer_steps=0,holdout_fit_rows=0)
PREFLIGHT_PROBE_WORK = dict(model_forward_calls=2,row_presentations=8,
    core_forward_calls=8,query_projection_calls=4,gradient_calls=1)
SCHEDULE_HASH_FIELDS = ('schedule_sha256','family_mask_sha256','length_mask_sha256',
    'training_input_sha256','training_stream_sha256','pair_metadata_sha256')


def preflight_configuration():
    """Pure contract shared by native validation and saved receipt verification."""
    return dict(experiment_id=EXPERIMENT_ID,stage=STAGE,seeds=list(SEEDS),orders=list(ORDERS),
        arms=list(ARMS),controls=list(CONTROLS),candidate=CANDIDATE,tau_nat=TAU,lambda_aux=LAMBDA_AUX,
        rates={k:list(v) for k,v in RATES.items()},cycle=CYCLE,steps=STEPS,fit_rng=FIT_RNG,
        objectives=list(OBJECTIVES),evaluation_policy='native_before',device='cpu',precision='float64',threads=2,
        optimizer=dict(name='AdamW',betas=[.9,.999],eps=1e-8,weight_decay=0.,clip=1.))


def check_native_preflight(value):
    """Verify only saved JSON values: never instantiate a model or run a tensor op."""
    require(type(value) is dict and set(value) == {'schema','status','configuration','identities','identities_sha256',
        'schedules','probes','optimizers','model','work','dependencies'},'native preflight receipt schema')
    require(value['schema'] == 'fold-c350-native-preflight-v1' and value['status'] == 'PASS'
            and blob(value['configuration']) == blob(preflight_configuration()),'native preflight configuration/status')
    expected_identities = [list(z) for z in identities()]
    require(blob(value['identities']) == blob(expected_identities)
            and value['identities_sha256'] == digest(expected_identities),'native preflight identities')
    def hashed(v):
        return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
    schedules = value['schedules']
    require(type(schedules) is list and len(schedules) == len(SEEDS),'native preflight five schedules')
    for row,seed,order in zip(schedules,SEEDS,ORDERS,strict=True):
        require(type(row) is dict and set(row) == {'seed','order','events','checked_pairs','nonpadding_tokens',*SCHEDULE_HASH_FIELDS},
                'native preflight schedule fields')
        require(blob({k:row[k] for k in ('seed','order','events','checked_pairs','nonpadding_tokens')}) ==
                blob(dict(seed=seed,order=order,events=CYCLE,checked_pairs=24*CYCLE,nonpadding_tokens=TRAIN_TOKENS[CANDIDATE]))
                and all(hashed(row[k]) for k in SCHEDULE_HASH_FIELDS),'native preflight schedule identity/accounting')
    require(len({r['schedule_sha256'] for r in schedules}) == len(SEEDS)
            and len({r['pair_metadata_sha256'] for r in schedules}) == 1,'native preflight fresh schedules/canonical pairs')
    optimizers = value['optimizers']
    require(type(optimizers) is list and len(optimizers) == len(ARMS),'native preflight optimizer coverage')
    for row,arm in zip(optimizers,ARMS,strict=True):
        require(blob(row) == blob(dict(arm=arm,rates=list(RATES[arm]),parameter_counts=[10928,3328],state_entries=0,optimizer_steps=0)),
                'native preflight zero-step optimizer configuration')
    probes = value['probes']; coordinates = list(itertools.product(ARMS,range(2),('original','interior4')))
    require(type(probes) is list and len(probes) == len(coordinates),'native preflight probe coverage')
    lookup = {}
    for row,(arm,cycle,family) in zip(probes,coordinates,strict=True):
        require(type(row) is dict and set(row) == {'arm','cycle','family','languages','row_indices','targets','sample_sha256',
            'objectives','selected','readout_receipt','measured_work','finite_gradients','query_gradient_nonzero','native_readout_equal'},
            'native preflight probe fields')
        require(blob({k:row[k] for k in ('arm','cycle','family','languages')}) ==
                blob(dict(arm=arm,cycle=cycle,family=family,languages=['en','ja'])),'native preflight probe coordinates')
        ids,targets = row['row_indices'],row['targets']
        require(type(ids) is list and len(ids) == 4 and all(type(i) is int and 0 <= i < 192 for i in ids)
                and len(set(ids)) == 4 and type(targets) is list and len(targets) == 4
                and all(type(i) is int and 48 <= i <= 51 for i in targets)
                and targets[0] != targets[1] and targets[2] != targets[3] and hashed(row['sample_sha256']),
                'native preflight complete TRAIN pair samples')
        check_loss_values(row['objectives'])
        require(type(row['selected']) is float and row['selected'] == row['objectives'][arm]
                and row['objectives']['mean_ce'] > 0.,'native preflight nontrivial selected objective')
        require(blob(row['readout_receipt']) == blob(dict(calls=1,query_calls=2,rows=4,grad_calls=1))
                and blob(row['measured_work']) == blob(PREFLIGHT_PROBE_WORK)
                and row['finite_gradients'] is True and row['query_gradient_nonzero'] is True
                and row['native_readout_equal'] is True,'native preflight finite native backward/readout/work')
        paired = {k:row[k] for k in ('row_indices','targets','sample_sha256','objectives')}
        if (cycle,family) in lookup:
            require(blob(paired) == blob(lookup[cycle,family]),'native preflight common inputs/objectives across arms')
        else: lookup[cycle,family] = paired
    model = value['model']
    require(type(model) is dict and set(model) == {'seed','initial_sha256','final_sha256','parameters','core_parameters'}
            and type(model['seed']) is int and model['seed'] == SEEDS[0]
            and type(model['parameters']) is int and model['parameters'] == 14256
            and type(model['core_parameters']) is int and model['core_parameters'] == 3328
            and hashed(model['initial_sha256']) and model['initial_sha256'] == model['final_sha256'],
            'native preflight discarded model unchanged')
    work = dict(schedule_validations=len(schedules),models=1,optimizer_configurations=len(optimizers),
        **{k:sum(row['measured_work'][k] for row in probes) for k in PREFLIGHT_PROBE_WORK},
        optimizer_steps=sum(row['optimizer_steps'] for row in optimizers),holdout_fit_rows=0)
    require(blob(value['work']) == blob(work) == blob(PREFLIGHT_WORK),'native preflight measured work binding')
    dependencies = value['dependencies']
    require(type(dependencies) is dict and set(dependencies) == {'checked','source_count','source_pins_sha256'}
            and dependencies['checked'] is True and type(dependencies['source_count']) is int
            and dependencies['source_count'] == manifest()['source_count'] and hashed(dependencies['source_pins_sha256']),
            'native preflight dependency coverage')


def native_preflight(data_out, cx, root, pins, read):
    """Validate the actual native objective once; return its measured JSON receipt."""
    p = previous(); x = cx[-1]; data,old,new = p.load_data(data_out,read); before = digest((data,old,new))
    require(type(pins) is dict and len(pins) == manifest()['source_count'],'native preflight protected source inventory')
    require(torch.get_num_threads() == 2,'native preflight registered threads')
    tables,y = prepared(data,old,new,cx); schedules = []
    for seed,order in zip(SEEDS,ORDERS,strict=True):
        events,family = schedule(seed,data['TRAIN'],x); validate_training_pairs(data['TRAIN'],y,events,x)
        chosen = length_mask(events,family); actual_exposure(events,family,chosen)
        tokens,stream = input_accounting(tables,y,events,family,chosen)
        require(tokens == TRAIN_TOKENS[CANDIDATE],'preflight identical mixed45 tokens')
        schedules.append(dict(seed=seed,order=order,events=len(events),checked_pairs=24*len(events),nonpadding_tokens=tokens,
            schedule_sha256=digest(events.tolist()),family_mask_sha256=digest(family.tolist()),
            length_mask_sha256=digest(chosen.tolist()),training_input_sha256=training_fingerprint(tables,y,events,family,chosen),
            training_stream_sha256=stream,pair_metadata_sha256=digest(data['TRAIN'])))
    events,family = schedule(SEEDS[0],data['TRAIN'],x); selected = length_mask(events,family)
    model = make_model(SEEDS[0],x); p.source().base().check_dependencies(root,pins,cx,model)
    with torch.no_grad():
        # Only the discarded diagnostic model is perturbed, before its immutable
        # baseline; this avoids an initially zero query gradient in the probe.
        w = model.read.output.weight; w.copy_(torch.sin(torch.arange(w.numel(),dtype=torch.float64).reshape_as(w))*.03)
    initial = p.state_hash(model.state_dict()); configurations = []; optimizers = []
    for arm in ARMS:
        optimizer = optimizer_for(model,arm,x); verify_optimizer(optimizer,model,arm,x)
        require(not optimizer.state,'zero-step preflight optimizer'); optimizers.append(optimizer)
        configurations.append(dict(arm=arm,rates=[group['lr'] for group in optimizer.param_groups],
            parameter_counts=[sum(v.numel() for v in group['params']) for group in optimizer.param_groups],
            state_entries=len(optimizer.state),optimizer_steps=0))
    probes = []
    for arm,cycle,kind in itertools.product(ARMS,range(2),('original','interior4')):
        chosen_tokens = []; chosen_ids = []
        for language in ('en','ja'):
            found = None
            for i,event in enumerate(events):
                if int(event[0,0]) != 4: continue
                tokens,ids = select_tokens(tables,event,family[i],selected[cycle*CYCLE+i])
                for j in range(24):
                    a,b = ids[2*j:2*j+2].tolist()
                    if data['TRAIN'][a]['language'] == language and bool(family[i,j]) == (kind == 'interior4'):
                        found = tokens[2*j:2*j+2],(a,b); break
                if found is not None: break
            require(found is not None,'native preflight language/family pair coverage')
            chosen_tokens.append(found[0]); chosen_ids.extend(found[1])
        tokens = torch.cat(chosen_tokens); ids = torch.tensor(chosen_ids,dtype=torch.int64)
        validate_batch_pairs(data['TRAIN'],y,ids); target = y[ids]
        require(tokens.shape == (4,64),'native complete-pair frame'); tasks = torch.zeros(4,dtype=torch.int64); model.train()
        measured_queries = [0]; measured_backwards = [0]
        def query_hook(module,args,output): measured_queries[0] += 1
        def gradient_hook(grad): measured_backwards[0] += 1
        query_handle = model.read.query.register_forward_hook(query_hook)
        gradient_handle = model.read.query.weight.register_hook(gradient_hook)
        try:
            with x.c.p267.counted(model,x.c.core) as (calls,cores):
                with torch.no_grad(): expected = model(tokens,tasks)
                model.zero_grad(set_to_none=True)
                with torch.enable_grad(),p.readouts().readout(model,x.wide,'native_before') as stats:
                    logits = model(tokens,tasks); p.readouts().same(expected,logits.detach())
                    loss,ce,pair_max,auxiliary,composite = objective(logits,target,arm); loss.backward()
        finally:
            query_handle.remove(); gradient_handle.remove()
        query_gradient = model.read.query.weight.grad
        finite = all(v.grad is None or bool(torch.isfinite(v.grad).all()) for v in model.parameters())
        nonzero = query_gradient is not None and bool((query_gradient != 0).any())
        measured = dict(model_forward_calls=calls[0],row_presentations=calls[1],core_forward_calls=cores[0],
            query_projection_calls=measured_queries[0],gradient_calls=measured_backwards[0])
        require(finite and nonzero and measured == PREFLIGHT_PROBE_WORK
                and stats == dict(calls=1,query_calls=2,rows=4,grad_calls=1),'native finite objective backward/readout measurement')
        probes.append(dict(arm=arm,cycle=cycle,family=kind,languages=['en','ja'],row_indices=ids.tolist(),targets=target.tolist(),
            sample_sha256=p.state_hash(dict(tokens=tokens,targets=target,ids=ids)),
            objectives=dict(mean_ce=float(ce.detach()),pair_max=float(pair_max.detach()),query_swap_aux=float(auxiliary.detach()),query_swap=float(composite.detach())),
            selected=float(loss.detach()),readout_receipt=dict(stats),measured_work=measured,
            finite_gradients=finite,query_gradient_nonzero=nonzero,native_readout_equal=True))
    require(all(not opt.state for opt in optimizers),'preflight performed an optimizer update')
    require(p.state_hash(model.state_dict()) == initial and digest((data,old,new)) == before,'preflight model/data mutation')
    work = dict(schedule_validations=len(schedules),models=1,optimizer_configurations=len(configurations),
        **{k:sum(row['measured_work'][k] for row in probes) for k in PREFLIGHT_PROBE_WORK},
        optimizer_steps=sum(row['optimizer_steps'] for row in configurations),holdout_fit_rows=0)
    value = dict(schema='fold-c350-native-preflight-v1',status='PASS',configuration=preflight_configuration(),
        identities=[list(z) for z in identities()],identities_sha256=digest([list(z) for z in identities()]),
        schedules=schedules,probes=probes,optimizers=configurations,
        model=dict(seed=SEEDS[0],initial_sha256=initial,final_sha256=p.state_hash(model.state_dict()),
            parameters=sum(v.numel() for v in model.parameters()),core_parameters=sum(v.numel() for v in model.backbone.core.parameters())),
        work=work,dependencies=dict(checked=True,source_count=len(pins),source_pins_sha256=digest(pins)))
    check_native_preflight(value)
    print('C350_native_preflight=PASS;schedules=5;forwards=16;rows=64;backward=8;updates=0;optimizer_configurations=2',flush=True)
    return value
