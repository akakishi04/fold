"""C351: unchanged saved gate localization and matched normal transitions."""
from __future__ import annotations
import hashlib
import importlib
import itertools
import json
import re
import torch

EXPERIMENT_ID = 'C351-v5b-saved-query-swap-localization'
STAGE = 'V5-B-SAVED-QUERY-SWAP-LOCALIZATION'
SEEDS = tuple(range(350001,350006))
ARMS = ('mean_ce','query_swap')
CONTROLS = ('mean_ce',)
CANDIDATE = 'query_swap'
DOMAINS = tuple('original'+str(n) for n in range(2,7))+('interior4',)
SPLITS = ('TRAIN','HOLDOUT')
OBJECTIVES = ('mean_ce','pair_max','query_swap_aux','query_swap')
KINDS = ('correct','wrong_observed','absent_digit','outside_catalog')
PAIR_TRANSITIONS = ('CC','CW','WC','WW')
COLLAPSE_TRANSITIONS = ('distinct_to_distinct','distinct_to_same','same_to_distinct','same_to_same')
STATE_KEYS = ('seed','arm','original_pass','interior_pass','retention_pass','failures')
PAIR_METADATA = ('seed','domain','split','profile','row_ids','targets','language','entities','values','permutation')
EXPOSURES = {arm:dict(original2=200,original3=200,original4=50,original5=50,original6=0,interior4=100) for arm in ARMS}
OWN = ('fold_lm/v05_benchmarks/model_c351_saved_query_swap_localization.py',
       'tools/c351_execution.py','tests_lm/test_v05_c351_saved_query_swap_localization.py',
       'tests_lm/test_v05_c351_execution.py','tools/run_c351.ps1','tools/invoke_c351.ps1',
       'docs/experiment-ledger-addendum-c351-preregistration.md')
OUTPUTS = ('diagnostic-plan.json','gate-localization.json','normal-transitions.json','validation-summary.json')
OWN_TESTS, FULL_TESTS, MODULES = 72, 7082, 253
SOURCE_COUNT, INPUT_COUNT = 979, 11741
WORK = dict(checkpoint_records=10,domain_records=60,local_cells=4320,order_cells=2160,
    local_transitions=2160,order_transitions=1080,normal_answers=51840,query_pairs=25920,
    answer_transitions=25920,query_pair_transitions=12960,normal_support_summaries=120,
    comparison_groups=60,terminal_summaries=120,terminal_contrast_count=60,
    evaluation_bundle_loads=1,training_trace_loads=1,measurement_loads=1,
    train_steps=0,model_forward_calls=0,gradient_calls=0,optimizer_steps=0,
    model_state_loads=0,new_checkpoint_writes=0,network_calls=0)
ACCEPTANCE_BASE = '8367f1da57962fa61a64d05ec6cfcf1f68669e93'
MANIFEST_SHA = '2156c4393ac49a85d764f3681c6d4d8d5d6d0ea45de7820186b82c587868eb1a'


def parent():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c350_query_swap_aux')


def manifest():
    return dict(experiment_id=EXPERIMENT_ID,stage=STAGE,acceptance_base=ACCEPTANCE_BASE,
        parent_execution='5ace50aa451bca94f37e4b6438285b66c8b591a6',
        parent_summary='aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95',
        parent_envelope='ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3',
        question='which unchanged local and both-order gate coordinates account for C350 remaining original6 failures and how query_swap versus meanCE rescues or regresses matched normal answers and query pairs',
        seeds=list(SEEDS),arms=list(ARMS),controls=list(CONTROLS),candidate=CANDIDATE,domains=list(DOMAINS),
        source_schema='fold-c350-evaluations-v1;C350 measurements dict scores/terminal/terminal_contrasts;all10 trace/record identities;complete preserved parent summary',
        parent_state_keys=[*STATE_KEYS,'support','normal_by_domain','training_nonpadding_tokens'],
        matching='all5seeds2arms6domains2splits3profiles2languages;all successes and failures;canonical metadata pairs;no seed or domain exclusions',
        scorer='unchanged C330 numeric adapted_score/counts/transition reused as in C349;only mixed45 exposure annotations supplied by child',
        exposures={arm:dict(value) for arm,value in EXPOSURES.items()},
        exposure_unit='per canonical logical TRAIN row across profiles;original6 TRAIN names/prompts have zero fit exposure;all masked/HOLDOUT prompts unfitted',
        thresholds=dict(accuracy=.90,query_pair_accuracy=.80,evidence_drop=.35,query_drop=.35,both_order=.80),
        normal='unchanged full256 first-index argmax and C337 support classifier;complete canonical pair metadata;120 normal reports reconcile with accepted parent',
        transitions='all60 comparisons retain exhaustive answer and both-correct pair CC/CW/WC/WW partitions,complete4x4 support-kind matrix and complete2x2 within-pair collapse matrix including zeros',
        conservation='support margins,answer/pair correctness,rescues/regressions and collapse margins exactly reconcile parent normal reports and all60 contrasts;separate marginal tables do not identify joint intersections',
        terminal='recompute all120 parent terminal records with all4 unchanged objectives from saved logits and preserve exact60 terminal contrasts;no new joint loss decomposition',
        interpretation='pairW includes one-correct;collapse means equal predictions within a pair,not a global constant;local failure patterns are descriptive,not training causality',
        changed='saved analysis only;no training,neural forward/backward,state install,new checkpoint,network,prompt,coefficient,learning-rate or threshold change',
        gate='diagnostic integrity only;preserve C350 candidatefalse/eligible3,all subgates and zero interior headroom;no capability rescue or reseeding',
        nonclaims='no optimizer cause,gradient mechanism,capacity or convergence claim;fresh C350 seeds do not permit causal cross-experiment attribution;no broader generalization',
        parent_semantics='C350 four-argument saved reconstruction under no_neural;complete507 parent validation closure and preflight attestation checked without new native preflight or ancestor science rerun',
        raw_loading='one evaluation bundle,one trace JSON,one measurements JSON per own diagnostic/reconstruction pass;parent reconstruction and software fixtures separately accounted',
        parent_output_files=515,parent_test_proof_files=505,parent_validation_files=507,
        source_count=SOURCE_COUNT,input_count=INPUT_COUNT,own_tests=OWN_TESTS,full_tests=FULL_TESTS,modules=MODULES,
        validation_outputs=['validation-receipt.json','validation.log'],
        regression_proof_files=509,validation_retained_files=511,retained_output_files=517,outputs=list(OUTPUTS),
        capability_gate_applicable=False,gate_f_candidate=False,production_adoption=False,**WORK)


def localizer():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c330_saved_gate_localization')



def arithmetic():
    return importlib.import_module('fold_lm.v05_benchmarks.model_c347_saved_loss_transition')



def identities():
    return list(itertools.product(SEEDS,ARMS))



def coordinates():
    return list(itertools.product(SEEDS,CONTROLS,DOMAINS,SPLITS))



def validate_seal():
    require(digest(manifest()) == MANIFEST_SHA,'C351 manifest seal')



def parent_projection(saved):
    parent().check_summary(saved)
    require(saved['candidate_gate'] is False and type(saved['eligible_seed_count']) is int
            and saved['eligible_seed_count'] == 3,'preserve accepted C350 negative/three eligible')
    return [{k:row[k] for k in STATE_KEYS} for row in saved['seed_results']]



def measurements_adapter(value,saved):
    parent_projection(saved)
    require(type(value) is dict and set(value) == {'scores','terminal','terminal_contrasts'},'C350 measurements dict writer')
    require(type(value['scores']) is list and [(r['seed'],r['arm']) for r in value['scores']] == identities(),
            'all10 C350 score identities')
    require(blob(value['terminal']) == blob(saved['terminal']) and blob(value['terminal_contrasts']) == blob(saved['terminal_contrasts']),
            'C350 measurements/summary terminal binding')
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
            and type(record['seed']) is int and record['seed'] in SEEDS and record['arm'] in ARMS, 'C350 measurements record')
    scores = record['score']
    require(type(scores) is dict and set(scores) == {'original','interior'}
            and set(scores['original']) == set(map(str,range(2,7))), 'C350 score wrapper')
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
    require(blob(states) == blob(parent_projection(saved)),'all10 parent flags/failure counts')
    lookup = {(r['seed'],r['arm']):r for r in saved['seed_results']}
    for seed,arm,domain,split in itertools.product(SEEDS,ARMS,DOMAINS,SPLITS):
        cc = [r for r in cells if (r['seed'],r['arm'],r['domain'],r['split']) == (seed,arm,domain,split)]
        total = q.counts(cc,[]); normal = lookup[seed,arm]['normal_by_domain'][domain][split]
        require([total[k] for k in ('rows','correct','query_pairs','both_query_correct')] ==
                [normal[k] for k in ('answers','correct','query_pairs','both_query_correct')],
                'all120 gate-cell/parent normal counts')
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
            'single-control gate transition inventory')
    return dict(cells=cells,two_order=orders,local_transitions=transitions[0],order_transitions=transitions[1]),value



def check_gate_summary(value):
    q = localizer(); saved = value['parent_validation_summary']; projected = parent_projection(saved)
    require(blob(value['seed_results']) == blob(projected),'parent state projection')
    fields = ('arm','domain','split','profile','language')
    require([tuple(r[k] for k in fields) for r in value['strata']] ==
            list(itertools.product(ARMS,DOMAINS,SPLITS,q.SCORER_PROFILES,q.LANGUAGES)),'complete144gate strata')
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
        require(all(type(row[k]) is type(v) and row[k] == v for k,v in expected.items()),'correct C350 exposure annotations')
    require([(r['control_arm'],r['domain'],r['criterion']) for r in value['transition_summary']] ==
            list(itertools.product(CONTROLS,DOMAINS,(*q.CRITERIA,'both_order'))),'complete30 gate transition summaries')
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
    require(type(archive) is dict and set(archive) == {'schema','records'} and archive['schema'] == 'fold-c350-evaluations-v1',
            'C350 evaluations archive schema')
    records = archive['records']
    require(type(records) is list and type(traces) is list and [(r['seed'],r['arm']) for r in records] == identities()
            and [(r['seed'],r['arm']) for r in traces] == identities(),'complete10record/trace identities')
    for record,trace,score,state in zip(records,traces,scores,saved['seed_results'],strict=True):
        require(type(record) is dict and set(record) == {'seed','arm','state_sha256','evaluation_policy','raw','receipts'}
                and type(record['seed']) is int and type(trace['seed']) is int
                and type(record['state_sha256']) is str and re.fullmatch('[0-9a-f]{64}',record['state_sha256'])
                and record['state_sha256'] == trace['final_sha256'] and record['evaluation_policy'] == 'native_before'
                and set(record['raw']) == set(record['receipts']) == {'evaluation','replay'},'state/trace/policy writer identity')
        for mode in ('evaluation','replay'):
            base.validate_raw(record['raw'][mode],data,cx)
            require(blob(record['receipts'][mode]) == blob(dict(calls=171,query_calls=342,rows=16416,grad_calls=0)),
                    'C350 saved evaluation receipt')
        require(base.replay_error(record['raw']['evaluation'],record['raw']['replay'],data,cx) <= 1e-9,'saved raw replay')
        measured,_ = previous.readouts().summarize_mode(record['raw']['evaluation'],data,cx)
        require(blob(score) == blob(dict(seed=record['seed'],arm=record['arm'],score=measured)),
                'full raw114views/measurement scorer binding')
        require(blob(p.normal_report(record['raw']['evaluation'],data)) == blob(state['normal_by_domain']),
                'all120 raw/parent normal support binding')
    return records



def classify(prediction,target,other):
    require(all(type(v) is int for v in (prediction,target,other)) and 0 <= prediction < 256
            and 48 <= target <= 51 and 48 <= other <= 51 and target != other,'support identities')
    return 'correct' if prediction == target else 'wrong_observed' if prediction == other else 'absent_digit' if 48 <= prediction <= 51 else 'outside_catalog'


def check_observation(row):
    require(type(row) is dict and set(row) == {*PAIR_METADATA,'arm','predictions','correct_answers','both_correct','kinds','collapsed'},
            'normal pair observation schema')
    require(type(row['seed']) is int and row['seed'] in SEEDS and row['arm'] in ARMS and row['domain'] in DOMAINS
            and row['split'] in SPLITS and row['profile'] in parent().diagnostic().profiles(row['domain']), 'normal pair coordinate')
    require(type(row['row_ids']) is list and len(row['row_ids']) == len(set(row['row_ids'])) == 2
            and all(type(v) is str and v for v in row['row_ids'])
            and all(type(row[k]) is list and len(row[k]) == 2 for k in ('targets','predictions','kinds','entities','values','permutation')),
            'complete pair metadata')
    require(row['language'] in localizer().LANGUAGES and tuple(row['entities']) in localizer().SUBSETS
            and row['permutation'] in (row['entities'],list(reversed(row['entities'])))
            and all(type(v) is int and 0 <= v <= 3 for v in row['values']) and len(set(row['values'])) == 2
            and row['targets'] == [48+v for v in row['values']], 'canonical entity/value/target pairing')
    kinds = [classify(a,b,c) for a,b,c in zip(row['predictions'],row['targets'],reversed(row['targets']),strict=True)]
    require(row['kinds'] == kinds and type(row['correct_answers']) is int and row['correct_answers'] == kinds.count('correct')
            and type(row['both_correct']) is bool and row['both_correct'] is (row['predictions'] == row['targets'])
            and type(row['collapsed']) is bool and row['collapsed'] is (row['predictions'][0] == row['predictions'][1]),
            'pair support/correctness/collapse arithmetic')


def normal_observations(records,data,saved):
    p = parent(); helper = p.diagnostic(); support = p.support().audit()
    observations,terminal,reports = [],[],[]
    require(tuple(support.KINDS) == KINDS,'unchanged full256 support kinds')
    for record,state in zip(records,saved['seed_results'],strict=True):
        raw = record['raw']['evaluation']; normal = state['normal_by_domain']
        terminal.extend(p.terminal_report(raw,data,normal,record['seed'],record['arm']))
        for domain,split in itertools.product(DOMAINS,SPLITS):
            tags = dict(seed=record['seed'],arm=record['arm'],domain=domain,split=split)
            tree = raw['interior'] if domain == 'interior4' else raw['original'][domain[-1]]
            rows = data[split]; targets = [r['target'] for r in rows]
            others = [48+r['values'][1-r['entities'].index(r['query'])] for r in rows]
            group = []
            for profile in helper.profiles(domain):
                logits = tree[split][profile]['normal']; audited = support.audit_logits(logits,targets,others)
                by_id = {r['id']:v for r,v in zip(rows,audited,strict=True)}
                for pair in helper.terminal_view(logits,rows):
                    members = [by_id[rid] for rid in pair['row_ids']]
                    require([m['prediction'] for m in members] == pair['predictions']
                            and [m['target'] for m in members] == pair['targets']
                            and [m['other'] for m in members] == list(reversed(pair['targets'])), 'canonical terminal/support agreement')
                    keep = {k:pair[k] for k in ('row_ids','targets','language','entities','values','permutation','predictions','correct_answers','both_correct')}
                    row = dict(**tags,profile=profile,**keep,kinds=[m['kind'] for m in members],
                        collapsed=pair['predictions'][0] == pair['predictions'][1])
                    check_observation(row); group.append(row)
            n = normal[domain][split]
            require(len(group) == n['query_pairs'] and 2*len(group) == n['answers']
                    and all(sum(r['kinds'].count(k) for r in group) == n[k] for k in KINDS)
                    and sum(r['both_correct'] for r in group) == n['both_query_correct']
                    and sum(r['collapsed'] for r in group) == n['collapsed_pairs'], 'all normal/support/pair conservation')
            observations.extend(group); reports.append(dict(**tags,**n))
    require(len(observations) == WORK['query_pairs'] and 2*len(observations) == WORK['normal_answers'], 'all normal observations')
    require(blob(terminal) == blob(saved['terminal']), 'exact120 parent terminal4objectives')
    return observations,terminal,reports


def matched_pair(control,candidate):
    for row in (control,candidate): check_observation(row)
    require(control['arm'] in CONTROLS and candidate['arm'] == CANDIDATE
            and all(control[k] == candidate[k] for k in PAIR_METADATA), 'exact matched normal metadata')
    q = arithmetic()
    return dict(**{k:control[k] for k in PAIR_METADATA},control_arm=control['arm'],candidate_arm=CANDIDATE,
        control_predictions=control['predictions'],candidate_predictions=candidate['predictions'],
        control_kinds=control['kinds'],candidate_kinds=candidate['kinds'],
        pair_transition=q.transition(control['both_correct'],candidate['both_correct']),
        collapse_transition=q.collapse_transition(control['collapsed'],candidate['collapsed']),
        query_transitions=[q.transition(a == 'correct',b == 'correct') for a,b in zip(control['kinds'],candidate['kinds'],strict=True)])


def comparison_summary(rows,parent_row):
    matrix = {a:{b:0 for b in KINDS} for a in KINDS}
    answer = dict.fromkeys(PAIR_TRANSITIONS,0); pairs = dict.fromkeys(PAIR_TRANSITIONS,0)
    collapse = dict.fromkeys(COLLAPSE_TRANSITIONS,0)
    for row in rows:
        pairs[row['pair_transition']] += 1; collapse[row['collapse_transition']] += 1
        for transition,a,b in zip(row['query_transitions'],row['control_kinds'],row['candidate_kinds'],strict=True):
            answer[transition] += 1; matrix[a][b] += 1
    return dict(**{k:parent_row[k] for k in ('seed','control_arm','candidate_arm','domain','split')},
        answers=2*len(rows),query_pairs=len(rows),normal_contrast=parent_row['normal_contrast'],
        answer_correctness=answer,pair_correctness=pairs,support_transitions=matrix,collapse_transitions=collapse)


def normal_analysis(observations,saved):
    index = {}; unique = set()
    for row in observations:
        check_observation(row)
        key = row['seed'],row['arm'],row['domain'],row['split']
        identity = (*key,row['profile'],*row['row_ids'])
        require(identity not in unique,'unique normal pair coordinates'); unique.add(identity)
        index.setdefault(key,[]).append(row)
    require(set(index) == set(itertools.product(SEEDS,ARMS,DOMAINS,SPLITS)), 'complete normal pair groups')
    matched,comparisons = [],[]
    for tags,parent_row in zip(coordinates(),saved['terminal_contrasts'],strict=True):
        seed,control,domain,split = tags
        left,right = [index[seed,arm,domain,split] for arm in (control,CANDIDATE)]
        rows = [matched_pair(a,b) for a,b in zip(left,right,strict=True)]
        require(len(rows) == parent_row['normal_contrast']['query_pairs'], 'complete normal comparison denominator')
        matched.extend(rows); comparisons.append(comparison_summary(rows,parent_row))
    require(len(matched) == WORK['query_pair_transitions']
            and sum(len(r['query_transitions']) for r in matched) == WORK['answer_transitions'], 'all matched normal transitions')
    return dict(observations=observations,matched_pairs=matched),comparisons


def check_normal_summary(value):
    q = localizer(); saved = value['parent_validation_summary']; reports = value['normal_support']
    fields = ('seed','arm','domain','split')
    require([tuple(r[k] for k in fields) for r in reports] == list(itertools.product(SEEDS,ARMS,DOMAINS,SPLITS)),
            'all120 normal report coordinates')
    state = {(r['seed'],r['arm']):r for r in saved['seed_results']}; lookup = {}
    for row in reports:
        normal = {k:v for k,v in row.items() if k not in fields}
        require(blob(normal) == blob(state[row['seed'],row['arm']]['normal_by_domain'][row['domain']][row['split']]), 'exact parent normal support')
        lookup[tuple(row[k] for k in fields)] = row
    require(blob(value['terminal']) == blob(saved['terminal']) and blob(value['terminal_contrasts']) == blob(saved['terminal_contrasts']),
            'all4 parent terminal objectives and60 contrasts preserved')
    comparisons = value['normal_transition_summary']; tags = ('seed','control_arm','domain','split')
    require([tuple(r[k] for k in tags) for r in comparisons] == coordinates(), 'all60 normal comparison coordinates')
    for row,parent_row in zip(comparisons,saved['terminal_contrasts'],strict=True):
        keys = ('seed','control_arm','candidate_arm','domain','split')
        require(set(row) == {*keys,'answers','query_pairs','normal_contrast','answer_correctness','pair_correctness','support_transitions','collapse_transitions'}
                and all(type(row[k]) is type(parent_row[k]) and row[k] == parent_row[k] for k in keys)
                and blob(row['normal_contrast']) == blob(parent_row['normal_contrast']), 'exact parent comparison binding')
        normal = row['normal_contrast']; n,m = normal['answers'],normal['query_pairs']
        require(type(row['answers']) is int and row['answers'] == n and type(row['query_pairs']) is int and row['query_pairs'] == m,
                'normal comparison denominators')
        answer,pairs,matrix,collapse = [row[k] for k in ('answer_correctness','pair_correctness','support_transitions','collapse_transitions')]
        for partition,labels,total in ((answer,PAIR_TRANSITIONS,n),(pairs,PAIR_TRANSITIONS,m),(collapse,COLLAPSE_TRANSITIONS,m)):
            require(type(partition) is dict and set(partition) == set(labels)
                    and sum(q.integer(partition[k],0,total,'partition count') for k in labels) == total, 'exhaustive normal partition including zeros')
        require(type(matrix) is dict and set(matrix) == set(KINDS)
                and all(type(matrix[a]) is dict and set(matrix[a]) == set(KINDS) for a in KINDS), 'complete4x4 support transition matrix')
        require(sum(q.integer(matrix[a][b],0,n,'support transition count') for a,b in itertools.product(KINDS,repeat=2)) == n,
                'support transition conservation')
        answer_from_matrix = dict(CC=matrix['correct']['correct'],
            CW=sum(matrix['correct'][b] for b in KINDS if b != 'correct'),
            WC=sum(matrix[a]['correct'] for a in KINDS if a != 'correct'),
            WW=sum(matrix[a][b] for a,b in itertools.product(KINDS,repeat=2) if a != 'correct' and b != 'correct'))
        require(answer == answer_from_matrix and answer['WC'] == normal['rescued'] and answer['CW'] == normal['regressed']
                and answer['WC']-answer['CW'] == normal['answer_gain'], 'answer correctness/support/parent transitions')
        require(pairs['WC'] == normal['pair_rescued'] and pairs['CW'] == normal['pair_regressed']
                and pairs['WC']-pairs['CW'] == normal['query_pair_gain'], 'parent pair rescue/regression')
        for side,arm in enumerate((row['control_arm'],CANDIDATE)):
            source = lookup[row['seed'],arm,row['domain'],row['split']]
            require(sum(answer[k] for k in PAIR_TRANSITIONS if k[side] == 'C') == source['correct']
                    and sum(pairs[k] for k in PAIR_TRANSITIONS if k[side] == 'C') == source['both_query_correct'], 'correctness margins')
            require(sum(collapse[k] for k in COLLAPSE_TRANSITIONS if k.split('_to_')[side] == 'same') == source['collapsed_pairs'],
                    'within-pair collapse margins')
            for kind in KINDS:
                margin = sum(matrix[kind].values()) if side == 0 else sum(matrix[a][kind] for a in KINDS)
                require(margin == source[kind],'parent support-kind margins')
    require(len(comparisons) == WORK['comparison_groups']
            and sum(r['answers'] for r in comparisons) == WORK['answer_transitions']
            and sum(r['query_pairs'] for r in comparisons) == WORK['query_pair_transitions'], 'complete matched normal accounting')


def check_summary(value):
    hashes = ('source_measurements_sha256','source_trace_sha256','source_parent_summary_sha256','gate_localization_sha256','normal_transitions_sha256')
    require(type(value) is dict and set(value) == {*WORK,'diagnostic_complete','parent_validation_summary','seed_results','strata',
            'transition_summary','failure_inventory','normal_support','normal_transition_summary','terminal','terminal_contrasts',*hashes},
            'C351 diagnostic summary schema')
    require(value['diagnostic_complete'] is True and all(type(value[k]) is int and value[k] == n for k,n in WORK.items()),
            'saved-only complete diagnostic work')
    require(all(type(value[k]) is str and re.fullmatch('[0-9a-f]{64}',value[k]) for k in hashes)
            and value['source_parent_summary_sha256'] == digest(value['parent_validation_summary']), 'diagnostic provenance hashes')
    check_gate_summary(value); check_normal_summary(value)


def analyze(measurements,traces,archive,saved,data,cx):
    records = check_archive(archive,traces,measurements,saved,data,cx)
    localization,gate = localize(measurements,saved)
    observations,terminal,reports = normal_observations(records,data,saved)
    normal,comparisons = normal_analysis(observations,saved)
    value = dict(diagnostic_complete=True,parent_validation_summary=saved,**gate,normal_support=reports,
        normal_transition_summary=comparisons,terminal=terminal,terminal_contrasts=saved['terminal_contrasts'],
        source_measurements_sha256=digest(measurements),source_trace_sha256=digest(traces),source_parent_summary_sha256=digest(saved),
        gate_localization_sha256=digest(localization),normal_transitions_sha256=digest(normal),**WORK)
    check_summary(value)
    return localization,normal,value


def report_results(value,emit):
    check_summary(value)
    for key,label in (('seed_results','C351 parent seed result'),('strata','C351 gate stratum'),
            ('transition_summary','C351 gate transition'),('normal_support','C351 normal support'),
            ('terminal','C351 parent terminal objective'),('terminal_contrasts','C351 parent terminal contrast'),
            ('normal_transition_summary','C351 normal transition')):
        for row in value[key]:emit(label,row)
    emit('C351 failure inventory',value['failure_inventory'])
    emit('C351 source provenance',{k:v for k,v in value.items() if k.endswith('_sha256')})
    saved = value['parent_validation_summary']
    emit('C351 preserved parent result',{k:saved[k] for k in ('candidate_gate','eligible_seed_count','gate_components','strict_interior_gains',
        'strict_interior_headroom','strict_interior_ceiling')})
    emit('C351 diagnostic inventory',dict(WORK))
    return dict(WORK)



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
        require(blob(read(out/name)) == blob(item),'saved gate and normal localization reconstruction:'+name)
    return value



def report_failures(out,read,emit):
    value = read(out/'validation-summary.json'); check_summary(value)
    rows = read(out/'gate-localization.json')
    require(digest(rows) == value['gate_localization_sha256'],'published gate details fingerprint')
    inventory = {}; groups = []
    for key,label,size in (('cells','C351 failed local',WORK['local_cells']),('two_order','C351 failed both_order',WORK['order_cells'])):
        require(type(rows[key]) is list and len(rows[key]) == size,'failure report coordinate inventory')
        failed = [row for row in rows[key] if not row['passed']]
        inventory['local' if key == 'cells' else 'two_order'] = len(failed); groups.append((label,failed))
    require(inventory == value['failure_inventory'],'complete gate failures')
    for label,failed in groups:
        for row in failed: emit(label,row)
    return inventory
