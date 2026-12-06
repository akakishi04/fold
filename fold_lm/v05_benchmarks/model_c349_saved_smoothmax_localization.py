"""C349: exact saved gate and joint correctness/collapse/support localization."""
from __future__ import annotations
import hashlib
import importlib
import itertools
import json
import math
import re
import torch

EXPERIMENT_ID = 'C349-v5b-saved-smoothmax-localization'
STAGE = 'V5-B-SAVED-SMOOTHMAX-LOCALIZATION'
SEEDS = tuple(range(348001,348006))
ARMS = ('mean_ce','pair_max','pair_smoothmax')
CONTROLS = ('pair_max','mean_ce')
CANDIDATE = 'pair_smoothmax'
DOMAINS = tuple('original'+str(n) for n in range(2,7))+('interior4',)
SPLITS = ('TRAIN','HOLDOUT')
OBJECTIVES = ('mean_ce','pair_max','pair_smoothmax')
KINDS = ('correct','wrong_observed','absent_digit','outside_catalog')
PAIR_TRANSITIONS = ('CC','CW','WC','WW')
COLLAPSE_TRANSITIONS = ('distinct_to_distinct','distinct_to_same','same_to_distinct','same_to_same')
STATE_KEYS = ('seed','arm','original_pass','interior_pass','retention_pass','failures')
PAIR_METADATA = ('seed','domain','split','profile','row_ids','targets','language','entities','values','permutation')
EXPOSURES = {arm:dict(original2=200,original3=200,original4=50,original5=50,original6=0,interior4=100) for arm in ARMS}
OWN = ('fold_lm/v05_benchmarks/model_c349_saved_smoothmax_localization.py',
       'tools/c349_execution.py','tests_lm/test_v05_c349_saved_smoothmax_localization.py',
       'tests_lm/test_v05_c349_execution.py','tools/run_c349.ps1','tools/invoke_c349.ps1',
       'docs/experiment-ledger-addendum-c349-preregistration.md')
OUTPUTS = ('diagnostic-plan.json','gate-localization.json','normal-joint-transitions.json','validation-summary.json')
OWN_TESTS, FULL_TESTS, MODULES = 80, 6905, 249
SOURCE_COUNT, INPUT_COUNT = 965, 10703
WORK = dict(checkpoint_records=15,domain_records=90,local_cells=6480,order_cells=3240,
    local_transitions=4320,order_transitions=2160,normal_answers=77760,query_pairs=38880,
    answer_transitions=51840,query_pair_transitions=25920,normal_support_summaries=180,
    comparison_groups=120,joint_cells=1920,terminal_summaries=180,terminal_contrast_count=120,
    evaluation_bundle_loads=1,training_trace_loads=1,measurement_loads=1,
    train_steps=0,model_forward_calls=0,gradient_calls=0,optimizer_steps=0,
    model_state_loads=0,new_checkpoint_writes=0,network_calls=0)
ACCEPTANCE_BASE = '8978ac70ca95ad7c04699de6064caf2cfbb22c58'
MANIFEST_SHA = '7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186'


def parent():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c348_pair_smoothmax')


def localizer():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c330_saved_gate_localization')


def arithmetic():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c347_saved_loss_transition')


def identities():
    return list(itertools.product(SEEDS,ARMS))


def coordinates():
    return list(itertools.product(SEEDS,CONTROLS,DOMAINS,SPLITS))


def manifest():
    return dict(experiment_id=EXPERIMENT_ID,stage=STAGE,acceptance_base=ACCEPTANCE_BASE,
        parent_execution='4743cb7ff4a40b0266043aaabbbbed205b7403b8',
        parent_summary='013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91',
        parent_envelope='6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f',
        question='which jointly classified correctness,collapse and answer-support transitions account for saved C348 smoothmax gains against hardmax and regressions against ordinary meanCE',
        seeds=list(SEEDS),arms=list(ARMS),controls=list(CONTROLS),candidate=CANDIDATE,domains=list(DOMAINS),
        source_schema='fold-c348-evaluations-v1;C348 measurements dict scores/terminal/terminal_contrasts;all15trace/record/state identities;validated complete parent summary',
        parent_state_keys=[*STATE_KEYS,'support','normal_by_domain','training_nonpadding_tokens'],
        matching='all5seeds3arms6domains2splits3profiles2languages;canonical metadata pairs;all successes/failures;no seed exclusions or selected cases',
        scorer='unchanged C330 numeric adapted_score/counts/transition;replace historical exposure annotations with identical C348 mixed45 exposure',
        exposures={arm:dict(value) for arm,value in EXPOSURES.items()},
        exposure_unit='per canonical logical TRAIN row across allprofiles;original6 TRAIN value partition has no fitted names/prompts;every masked/HOLDOUT view unfitted',
        thresholds=dict(accuracy=.90,query_pair_accuracy=.80,evidence_drop=.35,query_drop=.35,both_order=.80),
        normal='unchanged full256 first-index argmax and C337 support classifier;canonical C345 per-query CE;all180normal and3objective terminal summaries exactly reproduce parent',
        joint='all120candidate-vs-control comparisons;each complete4pair-correctness by4collapse grid has16cells including zeros;each cell contains full4x4per-query support-kind transition matrix',
        loss='each joint cell retains matched meanCE,pairmax,smoothmax signed loss sums/means and whole-domain-pair-denominator contributions;empty means/extrema null and sums0;one disjoint joint partition',
        conservation='joint pair/collapse/correctness and conditional support margins jointly reproduce all120parent normal contrasts,all180normal supports,loss means/deltas;never infer intersection from separate marginal tables',
        interpretation='pairW includes one-correct;collapse only same predictions within a canonical querypair,not one global constant;cell rescue differs from answer rescue;all5seeds retained,348004 contribution descriptive not exclusion',
        changed='saved analysis only;no training,forward,gradient,model state load,new checkpoint,prompt,filter,tau/rate change or threshold relaxation',
        gate='diagnostic integrity only;preserve C348 candidatefalse/eligible1 and exact full-pass/nonnegative/strict/headroom components;no capability rescue from diagnostics',
        nonclaims='no causal optimizer or hardmax-starvation claim;no learned/forgotten temporal interpretation;no external generalization;no mechanism choice from one aggregate',
        parent_semantics='C348 four-argument saved reconstruction under no_neural;parent receipt/499closure and preflight attestation reused with zero fresh native preflights or ancestor scientific reruns',
        raw_loading='one evaluations bundle,one trace JSON,one measurements JSON per own diagnostic/reconstruction pass;parent reconstruction/software tests separately counted',
        parent_output_files=507,parent_test_proof_files=497,parent_validation_files=499,
        source_count=SOURCE_COUNT,input_count=INPUT_COUNT,own_tests=OWN_TESTS,full_tests=FULL_TESTS,modules=MODULES,
        validation_outputs=['validation-receipt.json','validation.log'],
        regression_proof_files=501,validation_retained_files=503,retained_output_files=509,outputs=list(OUTPUTS),
        capability_gate_applicable=False,gate_f_candidate=False,production_adoption=False,**WORK)


def validate_seal():
    require(digest(manifest()) == MANIFEST_SHA,'C349 manifest seal')


def parent_projection(saved):
    parent().check_summary(saved)
    require(saved['candidate_gate'] is False and type(saved['eligible_seed_count']) is int
            and saved['eligible_seed_count'] == 1,'preserve accepted C348 negative/one eligible')
    return [{k:row[k] for k in STATE_KEYS} for row in saved['seed_results']]


def measurements_adapter(value,saved):
    parent_projection(saved)
    require(type(value) is dict and set(value) == {'scores','terminal','terminal_contrasts'},'C348 measurements dict writer')
    require(type(value['scores']) is list and [(r['seed'],r['arm']) for r in value['scores']] == identities(),
            'all15 C348 score identities')
    require(blob(value['terminal']) == blob(saved['terminal']) and blob(value['terminal_contrasts']) == blob(saved['terminal_contrasts']),
            'C348 measurements/summary terminal binding')
    return value['scores']



def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


def training_exposure(arm, domain, split):
    require(arm in ARMS and domain in DOMAINS and split in ('TRAIN','HOLDOUT'), 'exposure coordinate')
    presentations = EXPOSURES[arm][domain]
    seen = presentations > 0; values_seen = split == 'TRAIN'
    return dict(name_family_seen_in_training=seen,value_combination_seen_in_training=values_seen,
        normal_prompt_seen_in_training=seen and values_seen,masked_views_seen_in_training=False,
        domain_presentations_per_logical_train_row=presentations,
        domain_presentations_per_logical_row=presentations if values_seen else 0)


def adapted_score(score, arm, domain):
    """Keep accepted numeric gates; replace only copied C329-era exposure annotations."""
    q = localizer(); cells,orders,passed = q.adapted_score(score,domain)
    result = []
    for is_order,rows in ((False,cells),(True,orders)):
        output = []
        for row in rows:
            copy = dict(row)
            copy.update(training_exposure(arm,domain,row['split']))
            if is_order:
                copy.update(threshold=.80,deficit=max(0.,.80-row['accuracy']),
                    fact_orders=[row['entities'],list(reversed(row['entities']))])
            else:
                thresholds = dict(zip(q.CRITERIA,q.THRESHOLDS,strict=True))
                copy.update(thresholds=thresholds,deficits={k:max(0.,thresholds[k]-row[k]) for k in q.CRITERIA})
            output.append(copy)
        result.append(output)
    return *result,passed


def decode_record(record):
    require(type(record) is dict and set(record) == {'seed','arm','score'}
            and type(record['seed']) is int and record['seed'] in SEEDS and record['arm'] in ARMS, 'C348 measurements record')
    scores = record['score']
    require(type(scores) is dict and set(scores) == {'original','interior'}
            and set(scores['original']) == set(map(str,range(2,7))), 'C348 score wrapper')
    cells,orders,flags,failures = [],[],{},{}
    for domain in DOMAINS:
        value = scores['interior'] if domain == 'interior4' else scores['original'][domain[-1]]
        cc,oo,passed = adapted_score(value,record['arm'],domain)
        tags = dict(seed=record['seed'],arm=record['arm'],domain=domain)
        cells.extend(dict(r,**tags) for r in cc); orders.extend(dict(r,**tags) for r in oo)
        flags[domain] = passed
        failures[domain] = dict(local=sum(not r['passed'] for r in cc),order=sum(not r['passed'] for r in oo))
    state = dict(seed=record['seed'],arm=record['arm'],original_pass={str(n):flags['original'+str(n)] for n in range(2,7)},
        interior_pass=flags['interior4'],retention_pass=all(flags[d] for d in DOMAINS[:-1]),failures=failures)
    return cells,orders,state


def matched_transition(control, candidate, order=False):
    q = localizer(); value = q.transition(control,candidate,order)
    criteria = ('both_order',) if order else q.CRITERIA
    values = {}
    for key in criteria:
        name = 'accuracy' if order else key
        threshold = .80 if order else q.THRESHOLDS[q.CRITERIA.index(key)]
        values[key] = dict(control=control[name],candidate=candidate[name],threshold=threshold,
            control_deficit=max(0.,threshold-control[name]),candidate_deficit=max(0.,threshold-candidate[name]))
    exposure_keys = tuple(training_exposure(ARMS[0],DOMAINS[0],'TRAIN'))
    return dict(**value,criterion_values=values,
        control_exposure={k:control[k] for k in exposure_keys},candidate_exposure={k:candidate[k] for k in exposure_keys})


def localize(measurements, saved):
    q = localizer(); scores = measurements_adapter(measurements,saved)
    cells,orders,states = [],[],[]
    for record in scores:
        cc,oo,state = decode_record(record)
        cells.extend(cc); orders.extend(oo); states.append(state)
    require(blob(states) == blob(parent_projection(saved)),'all15 parent flags/failure counts')
    lookup = {(r['seed'],r['arm']):r for r in saved['seed_results']}
    for seed,arm,domain,split in itertools.product(SEEDS,ARMS,DOMAINS,SPLITS):
        cc = [r for r in cells if (r['seed'],r['arm'],r['domain'],r['split']) == (seed,arm,domain,split)]
        total = q.counts(cc,[]); normal = lookup[seed,arm]['normal_by_domain'][domain][split]
        require([total[k] for k in ('rows','correct','query_pairs','both_query_correct')] ==
                [normal[k] for k in ('answers','correct','query_pairs','both_query_correct')],
                'all180 gate-cell/parent normal counts')
        require(sum(r['collapsed_pairs'] for r in cc) == normal['collapsed_pairs'],'gate-cell/parent collapse counts')
    indices = [{(r['seed'],r['arm'],r['domain'],*q.identity(r,order)):r for r in rows}
               for order,rows in ((False,cells),(True,orders))]
    require([len(i) for i in indices] == [WORK['local_cells'],WORK['order_cells']],'complete unique gate coordinates')
    transitions = [[],[]]
    for seed,control,domain in itertools.product(SEEDS,CONTROLS,DOMAINS):
        for order in (False,True):
            for coordinate in q.expected_keys(order):
                a,b = [indices[int(order)][(seed,arm,domain,*coordinate)] for arm in (control,CANDIDATE)]
                tags = {k:a[k] for k in ('seed','domain','split','profile','input_profile','language','entities')}
                tags.update(control_arm=control,candidate_arm=CANDIDATE)
                tags['fact_orders' if order else 'permutation'] = a['fact_orders' if order else 'permutation']
                transitions[int(order)].append(dict(**tags,**matched_transition(a,b,order)))
    strata = []; fields = ('arm','domain','split','profile','language')
    for key in itertools.product(ARMS,DOMAINS,SPLITS,q.SCORER_PROFILES,q.LANGUAGES):
        cc,oo = [[r for r in rows if tuple(r[k] for k in fields) == key] for rows in (cells,orders)]
        strata.append(dict(zip(fields,key,strict=True),input_profile=cc[0]['input_profile'],
            **training_exposure(key[0],key[1],key[2]),
            failed_seeds=sorted({r['seed'] for r in cc+oo if not r['passed']}),**q.counts(cc,oo)))
    changes = []
    for control,domain,criterion in itertools.product(CONTROLS,DOMAINS,(*q.CRITERIA,'both_order')):
        rows = [r for r in transitions[int(criterion=='both_order')] if (r['control_arm'],r['domain']) == (control,domain)]
        counts = {k:sum(criterion in r[k] for r in rows) for k in ('rescued','regressed','persistent','stable_pass')}
        changes.append(dict(control_arm=control,candidate_arm=CANDIDATE,domain=domain,criterion=criterion,pairs=len(rows),**counts))
    value = dict(seed_results=states,strata=strata,transition_summary=changes,
        failure_inventory=dict(local=sum(not r['passed'] for r in cells),two_order=sum(not r['passed'] for r in orders)))
    require(len(transitions[0]) == WORK['local_transitions'] and len(transitions[1]) == WORK['order_transitions'],
            'two-control gate transition inventory')
    return dict(cells=cells,two_order=orders,local_transitions=transitions[0],order_transitions=transitions[1]),value


def check_gate_summary(value):
    q = localizer(); saved = value['parent_validation_summary']; projected = parent_projection(saved)
    require(blob(value['seed_results']) == blob(projected),'parent state projection')
    fields = ('arm','domain','split','profile','language')
    require([tuple(r[k] for k in fields) for r in value['strata']] ==
            list(itertools.product(ARMS,DOMAINS,SPLITS,q.SCORER_PROFILES,q.LANGUAGES)),'complete216gate strata')
    for row in value['strata']:
        require(type(row['cells']) is int and row['cells'] == 30 and type(row['order_cells']) is int and row['order_cells'] == 15,
                'all5seed stratum sizes')
        require(set(row['patterns']) == set(q.PATTERNS) and set(row['criteria']) == set(q.CRITERIA),'all gate criteria/patterns')
        for n in [row['failed_cells'],*row['patterns'].values(),*row['criteria'].values()]: q.integer(n,0,30,'local stratum count')
        q.integer(row['failed_order_cells'],0,15,'order stratum count')
        require(sum(row['patterns'].values()) == 30 and row['failed_cells'] == 30-row['patterns']['pass'],'exclusive pattern partition')
        n = 16 if row['split'] == 'TRAIN' else 8
        require(type(row['rows']) is int and row['rows'] == 30*n and type(row['query_pairs']) is int and row['query_pairs'] == 15*n,
                'stratum denominator')
        q.integer(row['correct'],0,row['rows'],'correct answers'); q.integer(row['both_query_correct'],0,row['query_pairs'],'both correct')
        profiles = q.INTERIOR_PROFILES if row['domain'] == 'interior4' else q.ORIGINAL_PROFILES
        require(row['input_profile'] == profiles[q.SCORER_PROFILES.index(row['profile'])]
                and row['failed_seeds'] == sorted(set(row['failed_seeds']))
                and all(type(seed) is int and seed in SEEDS for seed in row['failed_seeds']),'profile/seed identities')
        expected = training_exposure(row['arm'],row['domain'],row['split'])
        require(all(type(row[k]) is type(v) and row[k] == v for k,v in expected.items()),'correct C348 exposure annotations')
    require([(r['control_arm'],r['domain'],r['criterion']) for r in value['transition_summary']] ==
            list(itertools.product(CONTROLS,DOMAINS,(*q.CRITERIA,'both_order'))),'complete60 gate transition summaries')
    for row in value['transition_summary']:
        n = 180 if row['criterion'] == 'both_order' else 360
        require(row['candidate_arm'] == CANDIDATE and type(row['pairs']) is int and row['pairs'] == n,'gate comparison denominator')
        require(sum(q.integer(row[k],0,n,'gate transition count') for k in ('rescued','regressed','persistent','stable_pass')) == n,
                'gate transition conservation')
        failed = [sum(r['failed_order_cells'] if row['criterion'] == 'both_order' else r['criteria'][row['criterion']]
                      for r in value['strata'] if r['arm'] == arm and r['domain'] == row['domain']) for arm in (row['control_arm'],CANDIDATE)]
        require(failed == [row['rescued']+row['persistent'],row['regressed']+row['persistent']],'gate transition/stratum failure binding')
    for arm,domain in itertools.product(ARMS,DOMAINS):
        group = [r for r in value['strata'] if r['arm'] == arm and r['domain'] == domain]
        expected = [r['failures'][domain] for r in projected if r['arm'] == arm]
        require(sum(r['failed_cells'] for r in group) == sum(r['local'] for r in expected)
                and sum(r['failed_order_cells'] for r in group) == sum(r['order'] for r in expected),'parent failure reconciliation')
    for arm,domain,split in itertools.product(ARMS,DOMAINS,SPLITS):
        group = [r for r in value['strata'] if (r['arm'],r['domain'],r['split']) == (arm,domain,split)]
        normal = [r['normal_by_domain'][domain][split] for r in saved['seed_results'] if r['arm'] == arm]
        for left,right in (('rows','answers'),('correct','correct'),('query_pairs','query_pairs'),('both_query_correct','both_query_correct')):
            require(sum(r[left] for r in group) == sum(r[right] for r in normal),'gate-stratum/parent normal total binding')
    actual = dict(local=sum(r['failed_cells'] for r in value['strata']),two_order=sum(r['failed_order_cells'] for r in value['strata']))
    require(blob(value['failure_inventory']) == blob(actual),'gate failure inventory')


def check_archive(archive, traces, measurements, saved, data, cx):
    p = parent(); previous = p.previous(); base = previous.source().base(); scores = measurements_adapter(measurements,saved)
    cx[-1].c.p267.validate_data(data)
    require(type(archive) is dict and set(archive) == {'schema','records'} and archive['schema'] == 'fold-c348-evaluations-v1',
            'C348 evaluations archive schema')
    records = archive['records']
    require(type(records) is list and type(traces) is list and [(r['seed'],r['arm']) for r in records] == identities()
            and [(r['seed'],r['arm']) for r in traces] == identities(),'complete15record/trace identities')
    for record,trace,score,state in zip(records,traces,scores,saved['seed_results'],strict=True):
        require(type(record) is dict and set(record) == {'seed','arm','state_sha256','evaluation_policy','raw','receipts'}
                and type(record['seed']) is int and type(trace['seed']) is int
                and type(record['state_sha256']) is str and re.fullmatch('[0-9a-f]{64}',record['state_sha256'])
                and record['state_sha256'] == trace['final_sha256'] and record['evaluation_policy'] == 'native_before'
                and set(record['raw']) == set(record['receipts']) == {'evaluation','replay'},'state/trace/policy writer identity')
        for mode in ('evaluation','replay'):
            base.validate_raw(record['raw'][mode],data,cx)
            require(blob(record['receipts'][mode]) == blob(dict(calls=171,query_calls=342,rows=16416,grad_calls=0)),
                    'C348 saved evaluation receipt')
        require(base.replay_error(record['raw']['evaluation'],record['raw']['replay'],data,cx) <= 1e-9,'saved raw replay')
        measured,_ = previous.readouts().summarize_mode(record['raw']['evaluation'],data,cx)
        require(blob(score) == blob(dict(seed=record['seed'],arm=record['arm'],score=measured)),
                'full raw114views/measurement scorer binding')
        require(blob(p.normal_report(record['raw']['evaluation'],data)) == blob(state['normal_by_domain']),
                'all180 raw/parent normal support binding')
    return records


def classify(prediction,target,other):
    require(all(type(v) is int for v in (prediction,target,other)) and 0 <= prediction < 256
            and 48 <= target <= 51 and 48 <= other <= 51 and target != other,'support identities')
    return 'correct' if prediction == target else 'wrong_observed' if prediction == other else 'absent_digit' if 48 <= prediction <= 51 else 'outside_catalog'


def normal_observations(records, data, saved):
    p = parent(); helper = p.diagnostic(); support = p.support().audit(); observations,terminal,reports = [],[],[]
    require(tuple(support.KINDS) == KINDS,'unchanged support categories')
    for record,state in zip(records,saved['seed_results'],strict=True):
        raw = record['raw']['evaluation']
        for domain,split in itertools.product(DOMAINS,SPLITS):
            tags = dict(seed=record['seed'],arm=record['arm'],domain=domain,split=split)
            tree = raw['interior'] if domain == 'interior4' else raw['original'][domain[-1]]; rows = data[split]
            targets = [r['target'] for r in rows]; others = [48+r['values'][1-r['entities'].index(r['query'])] for r in rows]
            group = []
            for profile in helper.profiles(domain):
                logits = tree[split][profile]['normal']; audited = support.audit_logits(logits,targets,others)
                by_id = {row['id']:item for row,item in zip(rows,audited,strict=True)}
                for pair in helper.terminal_view(logits,rows):
                    members = [by_id[rid] for rid in pair['row_ids']]
                    require([m['prediction'] for m in members] == pair['predictions'] and [m['target'] for m in members] == pair['targets'],
                            'same all256 terminal/support predictions')
                    require([m['other'] for m in members] == list(reversed(pair['targets'])),'canonical counterpart targets')
                    kinds = [m['kind'] for m in members]
                    require(kinds == [classify(a,b,c) for a,b,c in zip(pair['predictions'],pair['targets'],reversed(pair['targets']),strict=True)],
                            'independent support label agreement')
                    group.append(dict(**tags,profile=profile,**pair,kinds=kinds,collapsed=pair['predictions'][0] == pair['predictions'][1]))
            smooth = p.smooth_pair(torch.tensor([r['per_query_ce'] for r in group],dtype=torch.float64)).tolist()
            for row,loss in zip(group,smooth,strict=True): row['pair_smoothmax'] = loss
            normal = state['normal_by_domain'][domain][split]
            counts = {kind:sum(r['kinds'].count(kind) for r in group) for kind in KINDS}
            require(len(group) == normal['query_pairs'] and 2*len(group) == normal['answers']
                    and all(counts[k] == normal[k] for k in KINDS)
                    and sum(r['both_correct'] for r in group) == normal['both_query_correct']
                    and sum(r['collapsed'] for r in group) == normal['collapsed_pairs'],'raw normal/support/pair conservation')
            observations.extend(group); reports.append(dict(**tags,**normal))
            terminal.append(dict(**tags,normal=normal,**{key:helper.statistics([r[key] for r in group]) for key in OBJECTIVES}))
    require(len(observations) == WORK['query_pairs'] and 2*len(observations) == WORK['normal_answers'],'all normal observations')
    require(blob(terminal) == blob(saved['terminal']),'exact all180 parent terminal3objectives')
    return observations,terminal,reports


def check_observation(row):
    helper = arithmetic()
    require(type(row) is dict and set(row) == {*PAIR_METADATA,'arm','predictions','per_query_ce','mean_ce','pair_max',
            'pair_smoothmax','correct_answers','both_correct','kinds','collapsed'},'normal pair observation schema')
    require(type(row['seed']) is int and row['seed'] in SEEDS and row['arm'] in ARMS and row['domain'] in DOMAINS
            and row['split'] in SPLITS and row['profile'] in parent().diagnostic().profiles(row['domain']),'normal pair coordinate')
    require(type(row['row_ids']) is list and len(row['row_ids']) == len(set(row['row_ids'])) == 2
            and type(row['targets']) is list and len(row['targets']) == len(set(row['targets'])) == 2
            and all(type(row[k]) is list and len(row[k]) == 2 for k in ('predictions','per_query_ce','kinds')),'two canonical pair members')
    kinds = [classify(a,b,c) for a,b,c in zip(row['predictions'],row['targets'],reversed(row['targets']),strict=True)]
    require(row['kinds'] == kinds and type(row['correct_answers']) is int and row['correct_answers'] == kinds.count('correct')
            and type(row['both_correct']) is bool and row['both_correct'] is (row['predictions'] == row['targets'])
            and type(row['collapsed']) is bool and row['collapsed'] is (row['predictions'][0] == row['predictions'][1]),
            'pair correctness/support/collapse arithmetic')
    for x in row['per_query_ce']: helper.finite(x,True)
    require(row['mean_ce'] == math.fsum(row['per_query_ce'])/2 and row['pair_max'] == max(row['per_query_ce']),
            'pair CE reductions')
    a,b = row['per_query_ce']; stable = max(a,b)+math.log1p(math.exp(-abs(a-b)))-math.log(2)
    helper.close(row['pair_smoothmax'],stable,'stable fixed tau1 smoothmax')
    parent().check_loss_values({key:row[key] for key in OBJECTIVES})


def matched_pair(control,candidate):
    for row in (control,candidate): check_observation(row)
    require(control['arm'] in CONTROLS and candidate['arm'] == CANDIDATE
            and all(control[k] == candidate[k] for k in PAIR_METADATA),'exact matched pair metadata')
    q = arithmetic()
    return dict(**{k:control[k] for k in PAIR_METADATA},control_arm=control['arm'],candidate_arm=CANDIDATE,
        control_predictions=control['predictions'],candidate_predictions=candidate['predictions'],
        control_kinds=control['kinds'],candidate_kinds=candidate['kinds'],
        control_per_query_ce=control['per_query_ce'],candidate_per_query_ce=candidate['per_query_ce'],
        pair_transition=q.transition(control['both_correct'],candidate['both_correct']),
        collapse_transition=q.collapse_transition(control['collapsed'],candidate['collapsed']),
        query_transitions=[q.transition(a == 'correct',b == 'correct') for a,b in zip(control['kinds'],candidate['kinds'],strict=True)],
        control_losses={key:control[key] for key in OBJECTIVES},candidate_losses={key:candidate[key] for key in OBJECTIVES})


def joint_cell(rows,pair_transition,collapse_transition,denominator):
    require(pair_transition in PAIR_TRANSITIONS and collapse_transition in COLLAPSE_TRANSITIONS,'joint partition labels')
    selected = [r for r in rows if (r['pair_transition'],r['collapse_transition']) == (pair_transition,collapse_transition)]
    matrix = {a:{b:0 for b in KINDS} for a in KINDS}
    for row in selected:
        for a,b in zip(row['control_kinds'],row['candidate_kinds'],strict=True): matrix[a][b] += 1
    control_correct = sum(matrix['correct'].values()); candidate_correct = sum(matrix[a]['correct'] for a in KINDS)
    rescued = sum(matrix[a]['correct'] for a in KINDS if a != 'correct')
    regressed = sum(matrix['correct'][b] for b in KINDS if b != 'correct')
    return dict(pair_transition=pair_transition,collapse_transition=collapse_transition,pairs=len(selected),answers=2*len(selected),
        kind_transitions=matrix,control_correct=control_correct,candidate_correct=candidate_correct,
        answer_gain=candidate_correct-control_correct,rescued=rescued,regressed=regressed,
        query_pair_gain=len(selected)*((1 if pair_transition[1]=='C' else 0)-(1 if pair_transition[0]=='C' else 0)),
        **{key:arithmetic().loss_statistics([r['control_losses'][key] for r in selected],
                                          [r['candidate_losses'][key] for r in selected],denominator) for key in OBJECTIVES})


def joint_analysis(observations,saved):
    index = {}
    for row in observations:
        key = row['seed'],row['arm'],row['domain'],row['split']
        index.setdefault(key,[]).append(row)
    matched,comparisons = [],[]
    for tags,parent_row in zip(coordinates(),saved['terminal_contrasts'],strict=True):
        seed,control,domain,split = tags
        left,right = [index[seed,arm,domain,split] for arm in (control,CANDIDATE)]
        rows = [matched_pair(a,b) for a,b in zip(left,right,strict=True)]
        matched.extend(rows); denominator = parent_row['normal_contrast']['query_pairs']
        require(len(rows) == denominator,'complete comparison querypair denominator')
        cells = [joint_cell(rows,a,b,denominator) for a,b in itertools.product(PAIR_TRANSITIONS,COLLAPSE_TRANSITIONS)]
        comparisons.append(dict(parent_row,joint_cells=cells))
    require(len(matched) == WORK['query_pair_transitions'] and sum(len(r['query_transitions']) for r in matched) == WORK['answer_transitions'],
            'all matched pair/query transitions')
    return dict(observations=observations,matched_pairs=matched),comparisons


def check_joint_summary(value):
    helper = arithmetic(); q = localizer(); saved = value['parent_validation_summary']; reports = value['normal_support']
    require([(r['seed'],r['arm'],r['domain'],r['split']) for r in reports] == list(itertools.product(SEEDS,ARMS,DOMAINS,SPLITS)),
            'all180 normal report coordinates')
    state = {(r['seed'],r['arm']):r for r in saved['seed_results']}; lookup = {}
    for row in reports:
        tags = ('seed','arm','domain','split'); normal = {k:v for k,v in row.items() if k not in tags}
        require(blob(normal) == blob(state[row['seed'],row['arm']]['normal_by_domain'][row['domain']][row['split']]),
                'exact complete parent normal support')
        lookup[tuple(row[k] for k in tags)] = row
    require(blob(value['terminal']) == blob(saved['terminal']) and blob(value['terminal_contrasts']) == blob(saved['terminal_contrasts']),
            'all parent terminal losses and contrasts preserved')
    terminal = {(r['seed'],r['arm'],r['domain'],r['split']):r for r in value['terminal']}
    comparisons = value['joint_summary']; fields = ('seed','control_arm','domain','split')
    require([tuple(r[k] for k in fields) for r in comparisons] == coordinates(),'all120 joint comparison coordinates')
    for row,parent_row in zip(comparisons,saved['terminal_contrasts'],strict=True):
        require(set(row) == {*parent_row,'joint_cells'} and blob({k:row[k] for k in parent_row}) == blob(parent_row),
                'exact parent normal contrast and loss deltas')
        cells = row['joint_cells']; m = row['normal_contrast']['query_pairs']
        require([(r['pair_transition'],r['collapse_transition']) for r in cells] == list(itertools.product(PAIR_TRANSITIONS,COLLAPSE_TRANSITIONS)),
                'all16 joint cells including zeros')
        for cell in cells:
            require(set(cell) == {'pair_transition','collapse_transition','pairs','answers','kind_transitions','control_correct',
                    'candidate_correct','answer_gain','rescued','regressed','query_pair_gain',*OBJECTIVES},'joint cell schema')
            count = q.integer(cell['pairs'],0,m,'joint cell pairs')
            require(type(cell['answers']) is int and cell['answers'] == 2*count,'joint cell answers')
            matrix = cell['kind_transitions']
            require(set(matrix) == set(KINDS) and all(set(matrix[k]) == set(KINDS) for k in KINDS),'complete4x4 conditional support')
            require(sum(q.integer(matrix[a][b],0,2*count,'conditional support count') for a,b in itertools.product(KINDS,repeat=2)) == 2*count,
                    'joint support count conservation')
            ca = sum(matrix['correct'].values()); cb = sum(matrix[a]['correct'] for a in KINDS)
            rescue = sum(matrix[a]['correct'] for a in KINDS if a != 'correct'); regress = sum(matrix['correct'][b] for b in KINDS if b != 'correct')
            expected = dict(control_correct=ca,candidate_correct=cb,answer_gain=cb-ca,rescued=rescue,regressed=regress,
                query_pair_gain=count*((cell['pair_transition'][1]=='C')-(cell['pair_transition'][0]=='C')))
            require(all(type(cell[k]) is int and cell[k] == v for k,v in expected.items()),'joint gains/support arithmetic')
            for side,correct in enumerate((ca,cb)):
                is_correct = cell['pair_transition'][side] == 'C'
                collapsed = cell['collapse_transition'].split('_to_')[side] == 'same'
                require(correct == 2*count if is_correct else correct <= count,'pair correctness/support feasibility')
                require(not (is_correct and collapsed) or count == 0,'both-correct cannot be collapsed')
            for key in OBJECTIVES: helper.check_loss_statistics(cell[key],count,m)
        require(sum(c['pairs'] for c in cells) == m,'one disjoint joint partition')
        normal = row['normal_contrast']
        for key in ('control_correct','candidate_correct','answer_gain','rescued','regressed','query_pair_gain'):
            require(sum(c[key] for c in cells) == normal[key],'exact parent '+key)
        for label,key in (('CW','pair_regressed'),('WC','pair_rescued')):
            require(sum(c['pairs'] for c in cells if c['pair_transition'] == label) == normal[key],'parent pair transition '+key)
        for side,(arm,prefix) in enumerate(((row['control_arm'],'control'),(CANDIDATE,'candidate'))):
            source = lookup[row['seed'],arm,row['domain'],row['split']]
            require(sum(c['pairs'] for c in cells if c['pair_transition'][side] == 'C') == source['both_query_correct'],
                    'both-correct joint margin')
            require(sum(c['pairs'] for c in cells if c['collapse_transition'].split('_to_')[side] == 'same') == source['collapsed_pairs'],
                    'collapse joint margin')
            for kind in KINDS:
                margin = sum(sum(c['kind_transitions'][kind].values()) if side == 0 else sum(c['kind_transitions'][a][kind] for a in KINDS) for c in cells)
                require(margin == source[kind],'exact support joint margin')
            for key in OBJECTIVES:
                total = math.fsum(c[key][prefix+'_sum'] for c in cells)
                target = terminal[row['seed'],arm,row['domain'],row['split']][key]['mean']
                helper.close(total/m,target,'joint full terminal loss reconstruction')
        for key in OBJECTIVES:
            helper.close(math.fsum(c[key]['delta_contribution'] for c in cells),row[key+'_delta'],'joint signed loss contribution conservation')
    require(len(comparisons) == WORK['comparison_groups'] and sum(len(r['joint_cells']) for r in comparisons) == WORK['joint_cells'],
            'complete1920 joint cells')


def check_summary(value):
    hashes = ('source_measurements_sha256','source_trace_sha256','source_parent_summary_sha256','gate_localization_sha256','normal_joint_transitions_sha256')
    require(type(value) is dict and set(value) == {*WORK,'diagnostic_complete','parent_validation_summary','seed_results','strata',
            'transition_summary','failure_inventory','normal_support','joint_summary','terminal','terminal_contrasts',*hashes},
            'C349 diagnostic summary schema')
    require(value['diagnostic_complete'] is True and all(type(value[k]) is int and value[k] == n for k,n in WORK.items()),
            'saved-only diagnostic work')
    require(all(type(value[k]) is str and re.fullmatch('[0-9a-f]{64}',value[k]) for k in hashes)
            and value['source_parent_summary_sha256'] == digest(value['parent_validation_summary']),'diagnostic provenance hashes')
    check_gate_summary(value)
    check_joint_summary(value)


def analyze(measurements,traces,archive,saved,data,cx):
    records = check_archive(archive,traces,measurements,saved,data,cx)
    localization,gate = localize(measurements,saved)
    observations,terminal,reports = normal_observations(records,data,saved)
    normal,joint = joint_analysis(observations,saved)
    value = dict(diagnostic_complete=True,parent_validation_summary=saved,**gate,normal_support=reports,joint_summary=joint,
        terminal=terminal,terminal_contrasts=saved['terminal_contrasts'],source_measurements_sha256=digest(measurements),
        source_trace_sha256=digest(traces),source_parent_summary_sha256=digest(saved),gate_localization_sha256=digest(localization),
        normal_joint_transitions_sha256=digest(normal),**WORK)
    check_summary(value)
    return localization,normal,value


def load_inputs(parent_out,data_out,cx,read):
    previous = parent().previous(); base = previous.source().base()
    data,old,new = previous.load_data(data_out,read)
    require(base.digest(data) == base.DATA_SHA and base.digest(old) == base.PROMPTS_SHA
            and base.digest(new) == base.digest(cx[2].new_prompts(data)),'canonical source data/prompts')
    cx[-1].c.p267.validate_data(data); cx[2].check_prompts(data,old,new,cx[3],cx[-1])
    archive = torch.load(parent_out/'evaluations.pt',map_location='cpu',weights_only=True)
    return read(parent_out/'measurements.json'),read(parent_out/'training-traces.json'),archive,read(parent_out/'validation-summary.json'),data


def reconstructed(parent_out,data_out,cx,read):
    measurements,traces,archive,saved,data = load_inputs(parent_out,data_out,cx,read)
    before = parent().previous().state_hash((measurements,traces,archive,saved,data))
    result = analyze(measurements,traces,archive,saved,data,cx)
    require(parent().previous().state_hash((measurements,traces,archive,saved,data)) == before,'saved source mutation')
    return result


def run_diagnostic(out,parent_out,data_out,cx,read):
    localization,normal,value = reconstructed(parent_out,data_out,cx,read)
    for name,item in zip(OUTPUTS,(manifest(),localization,normal,value),strict=True):
        with (out/name).open('xb') as stream: stream.write(blob(item))
    return value


def semantic_recheck(out,parent_out,data_out,cx,read):
    localization,normal,value = reconstructed(parent_out,data_out,cx,read)
    for name,item in zip(OUTPUTS,(manifest(),localization,normal,value),strict=True):
        require(blob(read(out/name)) == blob(item),'saved joint localization reconstruction:'+name)
    return value


def report_results(value,emit):
    check_summary(value)
    for key,label in (('seed_results','C349 parent seed result'),('strata','C349 gate stratum'),
            ('transition_summary','C349 gate transition'),('normal_support','C349 normal support'),
            ('terminal','C349 parent terminal objective'),('terminal_contrasts','C349 parent terminal contrast'),
            ('joint_summary','C349 joint decomposition')):
        for row in value[key]: emit(label,row)
    emit('C349 failure inventory',value['failure_inventory'])
    emit('C349 source provenance',{k:v for k,v in value.items() if k.endswith('_sha256')})
    saved = value['parent_validation_summary']
    emit('C349 preserved parent result',{k:saved[k] for k in ('candidate_gate','eligible_seed_count','gate_components','strict_interior_gains',
        'strict_interior_headroom','strict_interior_ceiling')})
    emit('C349 diagnostic inventory',dict(WORK))
    return dict(WORK)


def report_failures(out,read,emit):
    value = read(out/'validation-summary.json'); check_summary(value)
    rows = read(out/'gate-localization.json')
    require(digest(rows) == value['gate_localization_sha256'],'published gate details fingerprint')
    inventory = {}; groups = []
    for key,label,size in (('cells','C349 failed local',WORK['local_cells']),('two_order','C349 failed both_order',WORK['order_cells'])):
        require(type(rows[key]) is list and len(rows[key]) == size,'failure report coordinate inventory')
        failed = [row for row in rows[key] if not row['passed']]
        inventory['local' if key == 'cells' else 'two_order'] = len(failed); groups.append((label,failed))
    require(inventory == value['failure_inventory'],'complete gate failures')
    for label,failed in groups:
        for row in failed: emit(label,row)
    return inventory
