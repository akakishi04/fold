"""C351 canonical invented saved logits; no training or model forward fixtures."""
from __future__ import annotations
import copy
import inspect
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import torch
from fold_lm.v05_benchmarks import model_c351_saved_query_swap_localization as s
from fold_lm.v05_benchmarks import model_c350_query_swap_aux as p
from tests_lm import test_v05_c340_length5_training as fixtures


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def fixture():
    """Handwritten synthetic predictions exercise real canonical scorers and gates."""
    previous = p.previous(); cx = previous.source().base().context(); x = cx[-1]
    data = x.c.p267.dataset(); old = x.parent.prompt_dataset(data,x.p313); new = cx[2].new_prompts(data)
    tables,y = p.prepared(data,old,new,cx); base = fixtures.fixtures.raw_fixture(data,'native')
    for tree in [*base['original'].values(),base['interior']]:
        for split,profiles in tree.items():
            for views in profiles.values():
                for view,z in views.items():
                    z.fill_(-4.)
                    if view == 'normal':
                        for i,row in enumerate(data[split]):z[i,row['target']] = 4.
                    else:z[:,48] = 4.
    traces,records,states = [],[],[]
    for seed,arm in s.identities():
        raw = fixtures.tree_copy(base)
        imperfect = seed in ((350001,350004) if arm == s.CANDIDATE else (350002,350004,350005))
        if imperfect:
            for split in s.SPLITS:
                for profile in p.diagnostic().profiles('original6'):
                    z = raw['original']['6'][split][profile]['normal'].clone(); z.fill_(-4.)
                    for index,(a,b) in enumerate(p.diagnostic().canonical_pairs(data[split])):
                        ta,tb = [data[split][i]['target'] for i in (a,b)]; absent = min(set(range(48,52))-{ta,tb})
                        control = [(ta,tb),(ta,tb),(tb,ta),(ta,ta),(ta,ta),(200,absent),(absent,absent),(ta,tb)]
                        candidate = [(ta,tb),(tb,ta),(ta,tb),(absent,absent),(ta,tb),(200,200),(tb,ta),(ta,ta)]
                        predictions = (candidate if arm == s.CANDIDATE else control)[index%8]
                        for i,prediction in zip((a,b),predictions,strict=True):
                            z[i,data[split][i]['target']] = 1.; z[i,prediction] = 4.+.25*s.ARMS.index(arm)
                    raw['original']['6'][split][profile]['normal'] = z
        if seed == 350004:
            for domain,view in (('4','query_blind'),('5','evidence_blind')):
                for split in s.SPLITS:
                    if view not in raw['original'][domain][split]['repeat']:continue
                    z = raw['original'][domain][split]['repeat'][view].clone();z.fill_(-4.)
                    for i,row in enumerate(data[split]):z[i,row['target']] = 4.
                    raw['original'][domain][split]['repeat'][view] = z
        state = {'explicit_synthetic_state':torch.tensor([float(seed),float(s.ARMS.index(arm))],dtype=torch.float64)};states.append(state)
        trace = {key:'explicitly_synthetic_paired' for key in ('initial_sha256','core_initial_sha256','logical_training_sha256',
            'schedule_sha256','mask_sha256','family_exposure_per_cycle','actual_exposure_per_cycle','event_indices',
            'training_input_sha256','actual_training_stream_sha256','length_mask_sha256','pair_metadata_sha256')}
        losses = dict(mean_ce=1.,pair_max=1.5,query_swap_aux=.7,query_swap=1.7)
        trace.update(seed=seed,arm=arm,nonpadding_token_presentations=3168000,final_sha256=previous.state_hash(state),
            loss_history=[dict(losses,selected=losses[arm])],optimizer_group_lrs=[list(p.RATES[arm])]*p.STEPS,
            steps=2400,optimizer_steps=2400,optimizer_creations=1,
            policy_receipt=dict(calls=2400,query_calls=4800,rows=115200,grad_calls=2400),
            measured_training_work=dict(calls=2400,rows=115200,core_calls=9600))
        traces.append(trace)
        records.append(dict(seed=seed,arm=arm,state_sha256=trace['final_sha256'],evaluation_policy='native_before',
            raw={mode:fixtures.tree_copy(raw) for mode in ('evaluation','replay')},
            receipts={mode:dict(calls=171,query_calls=342,rows=16416,grad_calls=0) for mode in ('evaluation','replay')}))
    # Only invented training-history validation is stubbed. Canonical metadata,
    # full114-view scoring, replay, supports, all4 terminal objectives and gates run.
    with patch.object(p,'check_trace'),x.guarded.no_neural():
        measurements,saved = p.analyze(traces,records,states,data,cx,tables,y)
    if saved['candidate_gate'] is not False or saved['eligible_seed_count'] != 3:
        raise AssertionError('synthetic parent must retain accepted negative/three eligible boundary')
    return measurements,traces,dict(schema='fold-c350-evaluations-v1',records=records),saved,data,cx,old,new


class C351ScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads();torch.set_num_threads(2)
        cls.measurements,cls.traces,cls.archive,cls.saved,cls.data,cls.cx,cls.old,cls.new = fixture()
        with cls.cx[-1].guarded.no_neural():
            cls.expected = s.analyze(cls.measurements,cls.traces,cls.archive,cls.saved,cls.data,cls.cx)
        cls.by_state = {}
        for row in cls.expected[1]['observations']:
            cls.by_state.setdefault((row['seed'],row['arm'],row['domain'],row['split']),[]).append(row)
    @classmethod
    def tearDownClass(cls):torch.set_num_threads(cls.threads)
    def summary(self):return copy.deepcopy(self.expected[2])
    def saved_copy(self):return copy.deepcopy(self.saved)
    def pair(self,arm='mean_ce',seed=350004,domain='original6',index=0):
        return copy.deepcopy(self.by_state[seed,arm,domain,'TRAIN'][index])
    def archive_check(self,archive=None,traces=None,measurements=None,saved=None):
        return s.check_archive(self.archive if archive is None else archive,self.traces if traces is None else traces,
            self.measurements if measurements is None else measurements,self.saved if saved is None else saved,self.data,self.cx)
    def paths(self,folder):
        out,parent,data = [Path(folder)/name for name in ('out','parent','data')]
        for path in (out,parent,data):path.mkdir()
        for name,value in (('dataset.json',self.data),('original-prompts.json',self.old),('interior-prompts.json',self.new)):
            (data/name).write_bytes(s.blob(value))
        for name,value in (('measurements.json',self.measurements),('training-traces.json',self.traces),('validation-summary.json',self.saved)):
            (parent/name).write_bytes(s.blob(value))
        torch.save(self.archive,parent/'evaluations.pt')
        return out,parent,data
    def write_expected(self,out):
        for name,value in zip(s.OUTPUTS,(s.manifest(),*self.expected),strict=True):(out/name).write_bytes(s.blob(value))

    def test_01_manifest_and_actual_registered_inventory(self):
        s.validate_seal();self.assertEqual(s.identities(),p.identities());self.assertRegex(s.ACCEPTANCE_BASE,'^[0-9a-f]{40}$')
        self.assertEqual(s.coordinates(),list(itertools.product(p.SEEDS,p.CONTROLS,p.DOMAINS,p.SPLITS)))
        modules=('tests_lm.test_v05_c351_saved_query_swap_localization','tests_lm.test_v05_c351_execution')
        actual=unittest.TestLoader().loadTestsFromNames(modules).countTestCases()
        self.assertEqual(s.OWN_TESTS,actual);self.assertEqual(s.FULL_TESTS,p.FULL_TESTS+actual)
        self.assertEqual((s.SOURCE_COUNT,s.INPUT_COUNT,s.MODULES),(p.SOURCE_COUNT+7,p.INPUT_COUNT+515+7,p.MODULES+2))
        self.assertEqual(len(s.OWN),7);self.assertEqual(len(s.OUTPUTS),4)
    def test_02_saved_only_work_and_fixed_gates(self):
        for key in ('train_steps','model_forward_calls','gradient_calls','optimizer_steps','model_state_loads','new_checkpoint_writes','network_calls'):
            self.assertEqual(s.WORK[key],0)
        self.assertEqual([s.WORK[k] for k in ('evaluation_bundle_loads','training_trace_loads','measurement_loads')],[1,1,1])
        self.assertFalse(s.manifest()['capability_gate_applicable']);self.assertFalse(s.manifest()['production_adoption'])
        self.assertEqual(s.manifest()['thresholds'],dict(accuracy=.90,query_pair_accuracy=.80,evidence_drop=.35,query_drop=.35,both_order=.80))
    def test_03_fixture_is_canonical_and_complete(self):
        self.assertEqual(self.data,fixtures.fixtures.data_fixture())
        self.assertEqual([len(self.data[k]) for k in s.SPLITS],[192,96])
        self.assertEqual({r['target'] for rows in self.data.values() for r in rows},{48,49,50,51})
        self.assertEqual({r['language'] for r in self.expected[1]['observations']},{'en','ja'})
        self.assertEqual({k for r in self.expected[1]['observations'] for k in r['kinds']},set(s.KINDS))
    def test_04_measurements_adapter_checks_actual_dict_writer(self):
        self.assertEqual(s.measurements_adapter(self.measurements,self.saved),self.measurements['scores'])
        for wrong in (self.measurements['scores'],dict(self.measurements,extra=[]),dict(self.measurements,scores=self.measurements['scores'][:-1])):
            with self.assertRaises(ValueError):s.measurements_adapter(wrong,self.saved)
        value=copy.deepcopy(self.measurements);value['terminal'][0]['query_swap_aux']['mean']+=.1
        with self.assertRaises(ValueError):s.measurements_adapter(value,self.saved)
    def test_05_parent_full_schema_and_negative_three_eligible_preserved(self):
        p.check_summary(self.saved);self.assertEqual(len(s.parent_projection(self.saved)),10)
        self.assertEqual(set(s.parent_projection(self.saved)[0]),set(s.STATE_KEYS))
        self.assertEqual(s.blob(self.expected[2]['parent_validation_summary']),s.blob(self.saved))
        for key,val in (('candidate_gate',True),('eligible_seed_count',0),('all_replays',False)):
            value=self.saved_copy();value[key]=val
            with self.assertRaises(ValueError):s.parent_projection(value)
    def test_06_all_gate_and_normal_inventories(self):
        gate,normal,value=self.expected
        self.assertEqual([len(gate[k]) for k in ('cells','two_order','local_transitions','order_transitions')],[4320,2160,2160,1080])
        self.assertEqual(len(normal['observations']),25920);self.assertEqual(len(normal['matched_pairs']),12960)
        self.assertEqual(sum(len(r['query_transitions']) for r in normal['matched_pairs']),25920)
        self.assertEqual([len(value[k]) for k in ('strata','transition_summary','normal_support','normal_transition_summary')],[144,30,120,60])
    def test_07_original6_train_label_has_zero_fit_exposure(self):
        for arm in s.ARMS:
            six=s.training_exposure(arm,'original6','TRAIN');self.assertFalse(six['normal_prompt_seen_in_training'])
            self.assertFalse(six['name_family_seen_in_training']);self.assertTrue(six['value_combination_seen_in_training'])
            self.assertEqual(six['domain_presentations_per_logical_row'],0)
            for domain,expected in zip(s.DOMAINS,(200,200,50,50,0,100),strict=True):
                self.assertEqual(s.training_exposure(arm,domain,'TRAIN')['domain_presentations_per_logical_row'],expected)
                self.assertEqual(s.training_exposure(arm,domain,'HOLDOUT')['domain_presentations_per_logical_row'],0)
        with self.assertRaises(ValueError):s.training_exposure('pair_max','original6','TRAIN')
    def test_08_numeric_localizer_matches_accepted_arithmetic(self):
        score=self.measurements['scores'][0]['score']['original']['6'];a,b,passed=s.localizer().adapted_score(score,'original6')
        x,y,flag=s.adapted_score(score,'mean_ce','original6');self.assertEqual(passed,flag)
        for left,right in zip(a+b,x+y,strict=True):
            for k,v in left.items():
                if k not in s.training_exposure('mean_ce','original6',left['split']):self.assertEqual(right[k],v)
    def test_09_threshold_edges_and_failure_patterns_are_unchanged(self):
        q=s.localizer();values=dict(zip(q.CRITERIA,q.THRESHOLDS,strict=True))
        self.assertEqual(q.pattern(q.failure_flags(values)),'pass')
        for key in q.CRITERIA:
            changed=dict(values);changed[key]-=1e-12;flags=q.failure_flags(changed)
            self.assertEqual([k for k,v in flags.items() if v],[key])
            self.assertEqual(q.pattern(flags),'mask_only' if key.endswith('drop') else 'normal_binding_only')
        changed=dict(values,accuracy=0.,query_drop=0.)
        self.assertEqual(q.pattern(q.failure_flags(changed)),'mixed')
    def test_10_saved_state_failure_counts_are_not_trusted(self):
        value=self.saved_copy();value['seed_results'][0]['failures']['original2']['local']+=1
        with self.assertRaises(ValueError):s.localize(self.measurements,value)
        value=copy.deepcopy(self.measurements);value['scores'][0]['score']['original']['2']['cells'].pop()
        with self.assertRaises(ValueError):s.localize(value,self.saved)
    def test_11_archive_requires_all_ten_identities_and_exact_schema(self):
        for records in (self.archive['records'][:-1],list(reversed(self.archive['records'])),[self.archive['records'][0]]*10):
            with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
        with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,schema='fold-c348-evaluations-v1'))
    def test_12_archive_state_policy_and_receipt_binding(self):
        for key,value in (('state_sha256','0'*64),('evaluation_policy','filtered')):
            records=list(self.archive['records']);records[0]=dict(records[0],**{key:value})
            with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
        records=list(self.archive['records']);record=records[0];receipts=copy.deepcopy(record['receipts']);receipts['evaluation']['calls']-=1
        records[0]=dict(record,receipts=receipts)
        with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
    def test_13_raw_nonfinite_shape_and_replay_drift_rejected(self):
        for mode,kind in (('evaluation','nan'),('evaluation','shape'),('replay','drift')):
            records=list(self.archive['records']);record=records[0];raw=dict(record['raw']);tree=fixtures.tree_copy(raw[mode])
            z=tree['original']['2']['TRAIN']['repeat']['normal'].clone()
            if kind=='nan':z[0,0]=float('nan')
            elif kind=='shape':z=z[:,:255]
            else:z[0,0]+=.1
            tree['original']['2']['TRAIN']['repeat']['normal']=z;raw[mode]=tree;records[0]=dict(record,raw=raw)
            with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
    def test_14_full_saved_scores_recomputed_from_raw_views(self):
        value=copy.deepcopy(self.measurements);value['scores'][0]['score']['original']['2']['cells'][0]['answer_nll']+=.1
        with self.assertRaises(ValueError):self.archive_check(measurements=value)
        records=list(self.archive['records']);record=records[0];raw={m:fixtures.tree_copy(record['raw'][m]) for m in ('evaluation','replay')}
        for tree in raw.values():
            z=tree['original']['2']['TRAIN']['repeat']['normal'].clone();z[0,200]=99.;tree['original']['2']['TRAIN']['repeat']['normal']=z
        records[0]=dict(record,raw=raw)
        with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
    def test_15_support_is_unfiltered_full256_first_index_argmax(self):
        self.assertEqual([s.classify(v,48,49) for v in (48,49,50,200)],list(s.KINDS))
        z=torch.zeros((len(self.data['TRAIN']),256),dtype=torch.float64)
        self.assertTrue(all(r['predictions']==[0,0] for r in p.diagnostic().terminal_view(z,self.data['TRAIN'])))
        z[:,200]=12.;self.assertEqual(p.diagnostic().terminal_view(z,self.data['TRAIN'])[0]['predictions'],[200,200])
        for bad in ((True,48,49),(256,48,49),(48,48,48)):
            with self.assertRaises(ValueError):s.classify(*bad)
    def test_16_canonical_pairing_survives_row_reordering(self):
        rows=self.data['TRAIN'];z=self.archive['records'][0]['raw']['evaluation']['original']['2']['TRAIN']['repeat']['normal']
        order=list(range(0,192,2))+list(range(1,192,2));key=lambda r:tuple(r['row_ids'])
        a=p.diagnostic().terminal_view(z[order],[rows[i] for i in order]);b=p.diagnostic().terminal_view(z,rows)
        self.assertEqual(s.blob(sorted(a,key=key)),s.blob(sorted(b,key=key)))
        changed=copy.deepcopy(rows);a,b=p.diagnostic().canonical_pairs(changed)[0];changed[a]['query']=changed[b]['query']
        with self.assertRaises(ValueError):p.diagnostic().terminal_view(z,changed)
    def test_17_observation_schema_and_semantic_tampering_rejected(self):
        original=self.pair()
        for key,value in (('kinds',['outside_catalog']*2),('both_correct',1),('collapsed',1),('targets',[48,48]),('row_ids',['same','same']),('values',[True,1])):
            row=copy.deepcopy(original);row[key]=value
            with self.assertRaises(ValueError):s.check_observation(row)
        row=copy.deepcopy(original);row['unknown']=0
        with self.assertRaises(ValueError):s.check_observation(row)
    def test_18_pair_wrong_includes_one_correct_and_collapse_is_per_pair(self):
        a=self.pair(domain='original2');b=self.pair(s.CANDIDATE,domain='original2')
        b['predictions'][1]=b['predictions'][0];b.update(kinds=['correct','wrong_observed'],correct_answers=1,both_correct=False,collapsed=True)
        row=s.matched_pair(a,b);self.assertEqual(row['pair_transition'],'CW');self.assertEqual(row['collapse_transition'],'distinct_to_same')
        self.assertEqual(row['query_transitions'],['CC','CW'])
    def test_19_match_requires_exact_seed_profile_split_and_rows(self):
        a,b=self.pair(),self.pair(s.CANDIDATE)
        for key,value in (('seed',s.SEEDS[1]),('split','HOLDOUT'),('profile',p.diagnostic().profiles('original6')[1]),('row_ids',['other','rows'])):
            changed=copy.deepcopy(b);changed[key]=value
            with self.assertRaises(ValueError):s.matched_pair(a,changed)
        with self.assertRaises(ValueError):s.matched_pair(b,a)
    def test_20_normal_matching_rejects_missing_duplicate_and_reordered_rows(self):
        rows=self.expected[1]['observations']
        for altered in (rows[:-1],[*rows[:-1],rows[0]],[rows[1],rows[0],*rows[2:]]):
            with self.assertRaises(ValueError):s.normal_analysis(altered,self.saved)
    def test_21_all_zero_and_nonzero_partition_cells_are_retained(self):
        for row in self.expected[2]['normal_transition_summary']:
            for name in ('answer_correctness','pair_correctness'):self.assertEqual(set(row[name]),set(s.PAIR_TRANSITIONS))
            self.assertEqual(set(row['collapse_transitions']),set(s.COLLAPSE_TRANSITIONS))
            self.assertEqual(set(row['support_transitions']),set(s.KINDS))
            self.assertTrue(all(set(v)==set(s.KINDS) for v in row['support_transitions'].values()))
        perfect=self.expected[2]['normal_transition_summary'][0]
        self.assertEqual(perfect['answer_correctness']['CC'],perfect['answers']);self.assertEqual(perfect['answer_correctness']['WW'],0)
    def test_22_answer_support_matrix_matches_atomic_truth(self):
        rows=[r for r in self.expected[1]['matched_pairs'] if (r['seed'],r['domain'],r['split'])==(350004,'original6','TRAIN')]
        summary=next(r for r in self.expected[2]['normal_transition_summary'] if (r['seed'],r['domain'],r['split'])==(350004,'original6','TRAIN'))
        for a,b in itertools.product(s.KINDS,repeat=2):
            count=sum(x==a and y==b for r in rows for x,y in zip(r['control_kinds'],r['candidate_kinds'],strict=True))
            self.assertEqual(summary['support_transitions'][a][b],count)
        for transition in s.PAIR_TRANSITIONS:self.assertEqual(summary['answer_correctness'][transition],sum(r['query_transitions'].count(transition) for r in rows))
    def test_23_pair_and_collapse_partitions_match_atomic_truth(self):
        for summary in self.expected[2]['normal_transition_summary'][::11]:
            rows=[r for r in self.expected[1]['matched_pairs'] if (r['seed'],r['domain'],r['split'])==(summary['seed'],summary['domain'],summary['split'])]
            for label in s.PAIR_TRANSITIONS:self.assertEqual(summary['pair_correctness'][label],sum(r['pair_transition']==label for r in rows))
            for label in s.COLLAPSE_TRANSITIONS:self.assertEqual(summary['collapse_transitions'][label],sum(r['collapse_transition']==label for r in rows))
        self.assertIn('separate marginal tables',s.manifest()['conservation'])
    def test_24_partition_missing_duplicate_counts_and_boolean_rejected(self):
        for key in ('answer_correctness','pair_correctness','collapse_transitions'):
            value=self.summary();partition=value['normal_transition_summary'][0][key];partition.pop(next(iter(partition)))
            with self.assertRaises(ValueError):s.check_summary(value)
            value=self.summary();partition=value['normal_transition_summary'][0][key];partition[next(iter(partition))]=True
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['normal_transition_summary'][0]['answer_correctness']['CC']-=1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_25_support_matrix_missing_cells_or_forged_margins_rejected(self):
        for action in ('missing','increment','move'):
            value=self.summary();matrix=value['normal_transition_summary'][0]['support_transitions']
            if action=='missing':matrix['correct'].pop('outside_catalog')
            elif action=='increment':matrix['correct']['correct']+=1
            else:matrix['correct']['correct']-=1;matrix['correct']['wrong_observed']+=1
            with self.assertRaises(ValueError):s.check_summary(value)
    def test_26_pair_collapse_and_parent_contrast_bindings_reject_forgery(self):
        for name,a,b in (('pair_correctness','CC','CW'),('collapse_transitions','distinct_to_distinct','distinct_to_same')):
            value=self.summary();partition=value['normal_transition_summary'][0][name];partition[a]-=1;partition[b]+=1
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['normal_transition_summary'][0]['normal_contrast']['rescued']+=1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_27_parent_normal_and_all_four_terminal_objectives_preserved(self):
        value=self.expected[2];self.assertEqual(s.blob(value['terminal']),s.blob(self.saved['terminal']))
        self.assertEqual(s.blob(value['terminal_contrasts']),s.blob(self.saved['terminal_contrasts']))
        self.assertEqual(tuple(s.OBJECTIVES),tuple(p.OBJECTIVES))
        for key in ('normal_support','terminal','terminal_contrasts','normal_transition_summary'):
            value=self.summary();value[key].pop()
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['terminal'][0]['query_swap_aux']['mean']+=.1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_28_gate_summary_criterion_and_count_tampering_rejected(self):
        for key in ('strata','transition_summary'):
            value=self.summary();value[key].pop()
            with self.assertRaises(ValueError):s.check_summary(value)
        for section,key in (('transition_summary','rescued'),('strata','correct')):
            value=self.summary();value[section][0][key]+=1
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['failure_inventory']['local']+=1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_29_gate_exposure_and_invalid_failed_seed_rejected(self):
        for key,val in (('domain_presentations_per_logical_train_row',999),('failed_seeds',[999]),('input_profile','fictional')):
            value=self.summary();value['strata'][0][key]=val
            with self.assertRaises(ValueError):s.check_summary(value)
    def test_30_provenance_binds_complete_parent_and_output_objects(self):
        value=self.expected[2]
        for key,item in (('source_measurements_sha256',self.measurements),('source_trace_sha256',self.traces),('source_parent_summary_sha256',self.saved),
                         ('gate_localization_sha256',self.expected[0]),('normal_transitions_sha256',self.expected[1])):
            self.assertEqual(value[key],s.digest(item))
        changed=self.summary();changed['source_parent_summary_sha256']='0'*64
        with self.assertRaises(ValueError):s.check_summary(changed)
    def test_31_loader_uses_exactly_one_bundle_and_three_parent_jsons(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,parent,data=self.paths(tmp);seen=[]
            def reader(path):seen.append(Path(path));return read(path)
            with patch.object(torch,'load',wraps=torch.load) as load,self.cx[-1].guarded.no_neural():
                actual=s.load_inputs(parent,data,self.cx,reader)
            self.assertEqual(load.call_count,1);self.assertEqual(load.call_args.kwargs,dict(map_location='cpu',weights_only=True))
            self.assertEqual([p.name for p in seen if p.parent==parent],['measurements.json','training-traces.json','validation-summary.json'])
            self.assertEqual(s.blob(actual[0]),s.blob(self.measurements));self.assertEqual(s.blob(actual[3]),s.blob(self.saved))
    def test_32_loader_rejects_changed_canonical_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,parent,data=self.paths(tmp);changed=copy.deepcopy(self.data);changed['TRAIN'][0]['target']=200
            (data/'dataset.json').write_bytes(s.blob(changed))
            with self.assertRaises(ValueError):s.load_inputs(parent,data,self.cx,read)
    def test_33_real_saved_path_writes_reconstructs_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out,parent,data=self.paths(tmp)
            with self.cx[-1].guarded.no_neural():
                actual=s.run_diagnostic(out,parent,data,self.cx,read)
                checked=s.semantic_recheck(out,parent,data,self.cx,read)
            self.assertEqual(s.blob(actual),s.blob(self.expected[2]));self.assertEqual(s.blob(checked),s.blob(actual))
            self.assertEqual({p.name for p in out.iterdir()},set(s.OUTPUTS))
            with patch.object(s,'reconstructed',return_value=self.expected),self.assertRaises(FileExistsError):s.run_diagnostic(out,parent,data,self.cx,read)
    def test_34_every_persisted_output_is_reconstructed_and_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);self.write_expected(out)
            for name in s.OUTPUTS:
                original=(out/name).read_bytes();(out/name).write_bytes(s.blob({'corrupt':True}))
                with patch.object(s,'reconstructed',return_value=self.expected),self.assertRaises(ValueError):s.semantic_recheck(out,Path('parent'),Path('data'),self.cx,read)
                (out/name).write_bytes(original)
    def test_35_reconstruction_detects_source_mutation(self):
        changed=copy.deepcopy(self.traces)
        def mutate(*args):changed[0]['arm']='bad';return self.expected
        with patch.object(s,'load_inputs',return_value=(self.measurements,changed,self.archive,self.saved,self.data)),patch.object(s,'analyze',side_effect=mutate):
            with self.assertRaises(ValueError):s.reconstructed(Path('parent'),Path('data'),self.cx,read)
        self.assertEqual(self.traces[0]['arm'],s.ARMS[0])
    def test_36_reporting_covers_all_normal_transitions_and_parent_components(self):
        emitted=[];self.assertEqual(s.report_results(self.expected[2],lambda k,v:emitted.append((k,v))),s.WORK)
        self.assertEqual(len([v for k,v in emitted if k=='C351 normal transition']),60)
        saved=next(v for k,v in emitted if k=='C351 preserved parent result')
        self.assertFalse(saved['candidate_gate']);self.assertEqual(saved['eligible_seed_count'],3)
        self.assertEqual(saved['gate_components'],self.saved['gate_components'])
        self.assertEqual(len([v for k,v in emitted if k=='C351 parent terminal objective']),120)
    def test_37_failure_reporting_emits_every_failure_and_checks_output_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);self.write_expected(out);emitted=[]
            counts=s.report_failures(out,read,lambda k,v:emitted.append((k,v)))
            self.assertEqual(counts,self.expected[2]['failure_inventory']);self.assertEqual(len(emitted),sum(counts.values()))
            self.assertTrue(all(not row['passed'] for _,row in emitted))
            rows=read(out/'gate-localization.json');rows['cells'].pop();(out/'gate-localization.json').write_bytes(s.blob(rows))
            with self.assertRaises(ValueError):s.report_failures(out,read,lambda *x:None)
    def test_38_actual_saved_call_path_and_five_argument_abi(self):
        source=inspect.getsource(s.analyze)
        for name in ('check_archive','localize','normal_observations','normal_analysis','check_summary'):self.assertIn(name+'(',source)
        for name in ('run_diagnostic','semantic_recheck'):
            self.assertEqual(len(inspect.signature(getattr(s,name)).parameters),5)
            self.assertIn('reconstructed(',inspect.getsource(getattr(s,name)))
        self.assertIn('load_inputs(',inspect.getsource(s.reconstructed))
        self.assertIn('terminal_report(',inspect.getsource(s.normal_observations))
    def test_39_accepted_helpers_and_parent_globals_are_unchanged(self):
        self.assertIs(s.parent(),p);self.assertIs(s.arithmetic(),p.parent().arithmetic())
        self.assertEqual(s.localizer().__name__,'fold_lm.v05_benchmarks.model_c330_saved_gate_localization')
        self.assertEqual((s.SEEDS,s.ARMS,s.CONTROLS,s.CANDIDATE),(p.SEEDS,p.ARMS,p.CONTROLS,p.CANDIDATE));p.validate_seal()
        self.assertEqual(p.MANIFEST_SHA,'47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a')
        root=Path(__file__).resolve().parents[1]
        self.assertIn('89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604',(root/'docs/experiment-ledger-and-handoff.md').read_text(encoding='utf-8'))
    def test_40_summary_schema_boolean_work_and_capability_boundaries(self):
        for key,val in (('train_steps',False),('normal_answers',True),('diagnostic_complete',1)):
            value=self.summary();value[key]=val
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['unexpected']=None
        with self.assertRaises(ValueError):s.check_summary(value)
        self.assertIn('no capability rescue',s.manifest()['gate']);self.assertIn('no seed or domain exclusions',s.manifest()['matching'])
        self.assertTrue(self.saved['strict_interior_ceiling']);self.assertFalse(self.expected[2]['parent_validation_summary']['candidate_gate'])


if __name__ == '__main__':unittest.main()
