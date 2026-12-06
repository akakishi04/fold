"""C349: canonical saved-logit fixtures; no model fitting or scientific forwards."""
from __future__ import annotations
import copy
import inspect
import itertools
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import torch
from fold_lm.v05_benchmarks import model_c349_saved_smoothmax_localization as s
from fold_lm.v05_benchmarks import model_c348_pair_smoothmax as p
from tests_lm import test_v05_c340_length5_training as fixtures
from tests_lm import test_v05_c333_paired_gate_localization as scalar_fixtures


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def fixture():
    """Explicitly invented outputs exercise real parent scorers, never a training run."""
    previous = p.previous(); cx = previous.source().base().context(); x = cx[-1]
    data = x.c.p267.dataset(); old = x.parent.prompt_dataset(data,x.p313); new = cx[2].new_prompts(data)
    tables,y = p.prepared(data,old,new,cx); base = fixtures.fixtures.raw_fixture(data,'native')
    for tree in [*base['original'].values(),base['interior']]:
        for split,profiles in tree.items():
            for views in profiles.values():
                for view,z in views.items():
                    z.fill_(-4.)
                    if view == 'normal':
                        for i,row in enumerate(data[split]): z[i,row['target']] = 4.
                    else: z[:,48] = 4.
    traces,records,states = [],[],[]
    for seed,arm in s.identities():
        raw = fixtures.tree_copy(base)
        if seed != s.SEEDS[2]:
            for domain,split in itertools.product(s.DOMAINS,s.SPLITS):
                tree = raw['interior'] if domain == 'interior4' else raw['original'][domain[-1]]
                if domain not in ('interior4','original6'): continue
                for profile in p.diagnostic().profiles(domain):
                    z = tree[split][profile]['normal'].clone(); z.fill_(-4.)
                    for number,(a,b) in enumerate(p.diagnostic().canonical_pairs(data[split])):
                        ta,tb = [data[split][i]['target'] for i in (a,b)]; absent = min(set(range(48,52))-{ta,tb})
                        control = [(ta,tb),(ta,tb),(tb,ta),(ta,ta),(ta,ta),(tb,ta),(absent,absent),(ta,tb)]
                        candidate = [(ta,tb),(tb,ta),(ta,tb),(absent,absent),(ta,tb),(200,200),(tb,ta),(ta,ta)]
                        if arm == 'mean_ce': control[3] = (tb,ta); control[5] = (200,absent)
                        predictions = (candidate if arm == s.CANDIDATE else control)[number%8]
                        for i,prediction in zip((a,b),predictions,strict=True):
                            z[i,data[split][i]['target']] = 1.; z[i,prediction] = 4.+.25*s.ARMS.index(arm)
                    tree[split][profile]['normal'] = z
            if seed == s.SEEDS[0]:
                tree = raw['original']['4']
                for split in s.SPLITS:
                    z = tree[split]['repeat']['query_blind'].clone(); z.fill_(-4.)
                    for i,row in enumerate(data[split]): z[i,row['target']] = 4.
                    tree[split]['repeat']['query_blind'] = z
        state = {'explicit_synthetic_state':torch.tensor([float(seed),float(s.ARMS.index(arm))],dtype=torch.float64)}; states.append(state)
        trace = {key:'explicitly_synthetic_paired' for key in ('initial_sha256','core_initial_sha256','logical_training_sha256',
            'schedule_sha256','mask_sha256','family_exposure_per_cycle','actual_exposure_per_cycle','event_indices',
            'training_input_sha256','actual_training_stream_sha256','length_mask_sha256','pair_metadata_sha256')}
        losses = dict(mean_ce=1.,pair_max=1.5,pair_smoothmax=1.2)
        trace.update(seed=seed,arm=arm,nonpadding_token_presentations=3168000,final_sha256=previous.state_hash(state),
            loss_history=[dict(losses,selected=losses[arm])],optimizer_group_lrs=[list(p.RATES[arm])]*p.STEPS,
            steps=2400,optimizer_steps=2400,optimizer_creations=1,
            policy_receipt=dict(calls=2400,query_calls=4800,rows=115200,grad_calls=2400),
            measured_training_work=dict(calls=2400,rows=115200,core_calls=9600))
        traces.append(trace)
        records.append(dict(seed=seed,arm=arm,state_sha256=trace['final_sha256'],evaluation_policy='native_before',
            raw={mode:fixtures.tree_copy(raw) for mode in ('evaluation','replay')},
            receipts={mode:dict(calls=171,query_calls=342,rows=16416,grad_calls=0) for mode in ('evaluation','replay')}))
    # Only invented optimizer-history verification is stubbed. Canonical metadata,
    # full114-view scorers, replay, supports, terminal losses and parent gate stay real.
    with patch.object(p,'check_trace'),x.guarded.no_neural():
        measurements,saved = p.analyze(traces,records,states,data,cx,tables,y)
    if saved['candidate_gate'] is not False or saved['eligible_seed_count'] != 1:
        raise AssertionError('synthetic parent must keep negative/one eligible contract')
    return measurements,traces,dict(schema='fold-c348-evaluations-v1',records=records),saved,data,cx,old,new


class C349ScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads(); torch.set_num_threads(2)
        cls.measurements,cls.traces,cls.archive,cls.saved,cls.data,cls.cx,cls.old,cls.new = fixture()
        with cls.cx[-1].guarded.no_neural():
            cls.expected = s.analyze(cls.measurements,cls.traces,cls.archive,cls.saved,cls.data,cls.cx)
        cls.by_state = {}
        for row in cls.expected[1]['observations']:
            cls.by_state.setdefault((row['seed'],row['arm'],row['domain'],row['split']),[]).append(row)
    @classmethod
    def tearDownClass(cls): torch.set_num_threads(cls.threads)
    def summary(self): return copy.deepcopy(self.expected[2])
    def saved_copy(self): return copy.deepcopy(self.saved)
    def archive_copy(self): return fixtures.tree_copy(self.archive)
    def pair(self,arm='pair_max',domain='interior4',index=0):
        return copy.deepcopy(self.by_state[s.SEEDS[0],arm,domain,'TRAIN'][index])
    def archive_check(self,archive=None,traces=None,measurements=None,saved=None):
        return s.check_archive(self.archive if archive is None else archive,self.traces if traces is None else traces,
            self.measurements if measurements is None else measurements,self.saved if saved is None else saved,self.data,self.cx)
    def paths(self,folder):
        out,parent,data = [Path(folder)/name for name in ('out','parent','data')]
        for path in (out,parent,data): path.mkdir()
        for name,value in (('dataset.json',self.data),('original-prompts.json',self.old),('interior-prompts.json',self.new)):
            (data/name).write_bytes(s.blob(value))
        for name,value in (('measurements.json',self.measurements),('training-traces.json',self.traces),('validation-summary.json',self.saved)):
            (parent/name).write_bytes(s.blob(value))
        torch.save(self.archive,parent/'evaluations.pt')
        return out,parent,data
    def write_expected(self,out):
        for name,value in zip(s.OUTPUTS,(s.manifest(),*self.expected),strict=True): (out/name).write_bytes(s.blob(value))

    def test_01_manifest_work_and_actual_own_inventory(self):
        s.validate_seal(); self.assertEqual(s.identities(),p.identities()); self.assertEqual(s.coordinates(),list(itertools.product(p.SEEDS,p.CONTROLS,p.DOMAINS,p.SPLITS)))
        self.assertRegex(s.ACCEPTANCE_BASE,'^[0-9a-f]{40}$')
        self.assertEqual((s.SOURCE_COUNT,s.INPUT_COUNT,s.MODULES),(p.SOURCE_COUNT+7,p.INPUT_COUNT+507+7,p.MODULES+2))
        modules = ('tests_lm.test_v05_c349_saved_smoothmax_localization','tests_lm.test_v05_c349_execution')
        own = unittest.TestLoader().loadTestsFromNames(modules)
        self.assertEqual(s.OWN_TESTS,own.countTestCases()); self.assertEqual(s.FULL_TESTS,p.FULL_TESTS+own.countTestCases())
        self.assertEqual(len(s.OWN),7); self.assertEqual(len(s.OUTPUTS),4)
    def test_02_no_neural_work_and_no_new_capability_gate(self):
        for key in ('train_steps','model_forward_calls','gradient_calls','optimizer_steps','model_state_loads','new_checkpoint_writes','network_calls'):
            self.assertEqual(s.WORK[key],0)
        self.assertEqual([s.WORK[k] for k in ('evaluation_bundle_loads','training_trace_loads','measurement_loads')],[1,1,1])
        self.assertFalse(s.manifest()['capability_gate_applicable']); self.assertFalse(s.manifest()['production_adoption'])
    def test_03_canonical_pairs_and_full_three_arm_cohort(self):
        self.assertEqual(self.data,fixtures.fixtures.data_fixture()); self.assertEqual([len(self.data[k]) for k in s.SPLITS],[192,96])
        self.assertEqual({r['target'] for rows in self.data.values() for r in rows},{48,49,50,51})
        for rows in self.data.values():
            for a,b in p.diagnostic().canonical_pairs(rows):
                self.assertNotEqual(rows[a]['query'],rows[b]['query']); self.assertNotEqual(rows[a]['target'],rows[b]['target'])
    def test_04_parent_measurement_adapter_exact_dict_writer(self):
        self.assertEqual(s.measurements_adapter(self.measurements,self.saved),self.measurements['scores'])
        for wrong in (self.measurements['scores'],dict(self.measurements,extra=[]),dict(self.measurements,scores=self.measurements['scores'][:-1])):
            with self.assertRaises(ValueError): s.measurements_adapter(wrong,self.saved)
        changed = copy.deepcopy(self.measurements); changed['terminal'][0]['mean_ce']['mean'] += .1
        with self.assertRaises(ValueError): s.measurements_adapter(changed,self.saved)
    def test_05_parent_full_schema_and_negative_one_eligible_contract(self):
        p.check_summary(self.saved); self.assertEqual(len(s.parent_projection(self.saved)),15)
        self.assertEqual(set(s.parent_projection(self.saved)[0]),set(s.STATE_KEYS))
        self.assertEqual(s.blob(self.expected[2]['parent_validation_summary']),s.blob(self.saved))
        for key,value in (('candidate_gate',True),('eligible_seed_count',0),('all_replays',False)):
            changed = self.saved_copy(); changed[key] = value
            with self.assertRaises(ValueError): s.parent_projection(changed)
    def test_06_complete_all_gate_and_joint_inventories(self):
        gate,normal,value = self.expected
        self.assertEqual([len(gate[k]) for k in ('cells','two_order','local_transitions','order_transitions')],[6480,3240,4320,2160])
        self.assertEqual(len(normal['observations']),38880); self.assertEqual(len(normal['matched_pairs']),25920)
        self.assertEqual(sum(len(r['query_transitions']) for r in normal['matched_pairs']),51840)
        self.assertEqual([len(value[k]) for k in ('strata','transition_summary','normal_support','joint_summary')],[216,60,180,120])
        self.assertEqual(sum(len(r['joint_cells']) for r in value['joint_summary']),1920)
    def test_07_same_mixed45_exposures_and_untrained_original6(self):
        expected = dict(zip(s.DOMAINS,(200,200,50,50,0,100),strict=True))
        for arm,domain,split in itertools.product(s.ARMS,s.DOMAINS,s.SPLITS):
            row = s.training_exposure(arm,domain,split)
            self.assertEqual(row['domain_presentations_per_logical_train_row'],expected[domain])
            self.assertEqual(row['domain_presentations_per_logical_row'],expected[domain] if split=='TRAIN' else 0)
            self.assertFalse(row['masked_views_seen_in_training'])
            self.assertIs(row['normal_prompt_seen_in_training'],split=='TRAIN' and expected[domain]>0)
            self.assertIs(row['value_combination_seen_in_training'],split=='TRAIN')
    def test_08_old_scorer_exposure_annotations_replaced_without_mutation(self):
        score = self.measurements['scores'][0]['score']['original']['5']; before = s.blob(score)
        self.assertFalse(s.localizer().adapted_score(score,'original5')[0][0]['name_family_seen_in_training'])
        actual = s.adapted_score(score,'mean_ce','original5')[0][0]
        self.assertTrue(actual['name_family_seen_in_training']); self.assertEqual(actual['domain_presentations_per_logical_train_row'],50)
        self.assertEqual(s.blob(score),before)
    def test_09_numeric_gate_patterns_and_threshold_edges_unchanged(self):
        q = s.localizer(); values = dict(zip(q.CRITERIA,q.THRESHOLDS,strict=True))
        self.assertFalse(any(q.failure_flags(values).values()))
        for key in q.CRITERIA:
            changed = dict(values); changed[key] -= 1e-12; self.assertTrue(q.failure_flags(changed)[key])
        for kind,wanted in (('pass','pass'),('normal','normal_binding_only'),('mask','mask_only'),('mixed','mixed')):
            cells,_,_ = s.adapted_score(scalar_fixtures.score(kind),'pair_smoothmax','interior4')
            failed = [r for r in cells if not r['passed']]
            self.assertEqual(len(failed),int(kind!='pass'))
            if failed:self.assertEqual(failed[0]['pattern'],wanted)
    def test_10_gate_transitions_match_both_controls_and_exact_coordinates(self):
        for key in ('local_transitions','order_transitions'):
            rows = self.expected[0][key]
            self.assertEqual({r['control_arm'] for r in rows},set(s.CONTROLS)); self.assertTrue(all(r['candidate_arm']==s.CANDIDATE for r in rows))
        a = copy.deepcopy(self.expected[0]['cells'][0]); b = dict(a); b['language'] = 'impossible'
        with self.assertRaises(ValueError): s.matched_transition(a,b)
    def test_11_parent_gate_counts_and_missing_score_coordinate_rejected(self):
        changed = copy.deepcopy(self.measurements); changed['scores'][0]['score']['original']['2']['cells'].pop()
        with self.assertRaises(ValueError): s.localize(changed,self.saved)
        changed = copy.deepcopy(self.measurements); changed['scores'][0]['score']['original']['2']['passed'] = False
        with self.assertRaises(ValueError): s.localize(changed,self.saved)
    def test_12_archive_schema_identity_and_trace_binding_rejected(self):
        for key,value in (('schema','fold-c347-evaluations-v1'),('records',self.archive['records'][:-1])):
            changed = dict(self.archive); changed[key]=value
            with self.assertRaises(ValueError): self.archive_check(archive=changed)
        traces = copy.deepcopy(self.traces); traces[0]['final_sha256']='0'*64
        with self.assertRaises(ValueError): self.archive_check(traces=traces)
        records=list(self.archive['records']); records[0],records[1]=records[1],records[0]
        with self.assertRaises(ValueError): self.archive_check(archive=dict(self.archive,records=records))
    def test_13_raw_receipt_policy_and_saved_replay_are_bound(self):
        for field,value in (('evaluation_policy','changed'),('receipts',dict(evaluation={},replay={}))):
            records=list(self.archive['records']); records[0]=dict(records[0],**{field:value})
            with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
        records=list(self.archive['records']); row=records[0]; raw=dict(row['raw']); replay=fixtures.tree_copy(raw['replay'])
        replay['original']['2']['TRAIN']['repeat']['normal'] = replay['original']['2']['TRAIN']['repeat']['normal'].clone()
        replay['original']['2']['TRAIN']['repeat']['normal'][0,0] += .1
        raw['replay']=replay; records[0]=dict(row,raw=raw)
        with self.assertRaises(ValueError): self.archive_check(archive=dict(self.archive,records=records))
    def test_14_full_raw_scores_recomputed_not_trusted_measurements(self):
        changed=copy.deepcopy(self.measurements); score=changed['scores'][0]['score']['original']['2']['cells'][0]
        score['answer_nll'] += .1
        with self.assertRaises(ValueError):self.archive_check(measurements=changed)
    def test_15_all256_support_kinds_and_unfiltered_argmax(self):
        self.assertEqual([s.classify(v,48,49) for v in (48,49,50,200)],list(s.KINDS))
        z=torch.zeros((len(self.data['TRAIN']),256),dtype=torch.float64)
        self.assertTrue(all(r['predictions']==[0,0] for r in p.diagnostic().terminal_view(z,self.data['TRAIN'])))
        z[:,200]=12.; pair=p.diagnostic().terminal_view(z,self.data['TRAIN'])[0]
        self.assertEqual(pair['predictions'],[200,200])
        for invalid in ((True,48,49),(256,48,49),(48,48,48)):
            with self.assertRaises(ValueError): s.classify(*invalid)
    def test_16_ce_and_smoothmax_agree_with_independent_arithmetic(self):
        for row in self.expected[1]['observations'][::433]:
            a,b=row['per_query_ce']; stable=max(a,b)+math.log1p(math.exp(-abs(a-b)))-math.log(2)
            self.assertAlmostEqual(row['mean_ce'],(a+b)/2,places=13); self.assertEqual(row['pair_max'],max(a,b))
            self.assertAlmostEqual(row['pair_smoothmax'],stable,places=12); s.check_observation(row)
    def test_17_canonical_pair_reordering_and_bad_metadata(self):
        rows=self.data['TRAIN']; z=self.archive['records'][0]['raw']['evaluation']['original']['2']['TRAIN']['repeat']['normal']
        order=list(range(0,192,2))+list(range(1,192,2)); key=lambda r:tuple(r['row_ids'])
        a=p.diagnostic().terminal_view(z[order],[rows[i] for i in order]);b=p.diagnostic().terminal_view(z,rows)
        self.assertEqual(s.blob(sorted(a,key=key)),s.blob(sorted(b,key=key)))
        changed=copy.deepcopy(rows); x,y=p.diagnostic().canonical_pairs(changed)[0];changed[x]['query']=changed[y]['query']
        with self.assertRaises(ValueError):p.diagnostic().terminal_view(z,changed)
    def test_18_pairW_includes_one_correct_and_collapsed_is_not_global_constant(self):
        a,b=self.pair(domain='original2'),self.pair(s.CANDIDATE,domain='original2')
        b['predictions'][1]=b['predictions'][0];b.update(kinds=['correct','wrong_observed'],correct_answers=1,both_correct=False,collapsed=True)
        row=s.matched_pair(a,b);self.assertEqual(row['pair_transition'],'CW');self.assertEqual(row['collapse_transition'],'distinct_to_same')
        self.assertEqual(row['query_transitions'],['CC','CW'])
    def test_19_exact_match_rejects_other_profile_split_seed_or_row(self):
        a,b=self.pair(),self.pair(s.CANDIDATE)
        for key,value in (('seed',s.SEEDS[1]),('split','HOLDOUT'),('profile',p.diagnostic().profiles('interior4')[1]),('row_ids',['wrong','identities'])):
            changed=copy.deepcopy(b);changed[key]=value
            with self.assertRaises(ValueError):s.matched_pair(a,changed)
        with self.assertRaises(ValueError):s.matched_pair(b,a)
    def test_20_observation_forged_kind_boolean_and_loss_rejected(self):
        row=self.pair()
        for key,value in (('kinds',['outside_catalog']*2),('both_correct',1),('collapsed',1),('mean_ce',-.1),('pair_smoothmax',float('nan'))):
            changed=copy.deepcopy(row);changed[key]=value
            with self.assertRaises(ValueError):s.check_observation(changed)
    def test_21_joint_grid_contains_zero_cells_and_null_loss_means(self):
        comparison=self.expected[2]['joint_summary'][0]
        self.assertEqual([(c['pair_transition'],c['collapse_transition']) for c in comparison['joint_cells']],list(itertools.product(s.PAIR_TRANSITIONS,s.COLLAPSE_TRANSITIONS)))
        empty=[c for c in comparison['joint_cells'] if c['pairs']==0];self.assertTrue(empty)
        for cell in empty:
            self.assertEqual(sum(sum(z.values()) for z in cell['kind_transitions'].values()),0)
            for loss in s.OBJECTIVES:
                self.assertEqual(cell[loss]['delta_sum'],0.);self.assertIsNone(cell[loss]['delta_mean']);self.assertIsNone(cell[loss]['delta_min'])
    def test_22_joint_intersection_is_not_product_of_marginal_counts(self):
        rows=[r for r in self.expected[1]['matched_pairs'] if r['seed']==s.SEEDS[0] and r['control_arm']=='pair_max' and r['domain']=='interior4' and r['split']=='TRAIN']
        joint=s.joint_cell(rows,'WC','same_to_distinct',len(rows))
        expected=sum(r['pair_transition']=='WC' and r['collapse_transition']=='same_to_distinct' for r in rows)
        self.assertEqual(joint['pairs'],expected);self.assertGreater(expected,0)
        self.assertLess(expected,sum(r['pair_transition']=='WC' for r in rows))
    def test_23_conditional_support_matrices_match_atomic_queries(self):
        rows=[r for r in self.expected[1]['matched_pairs'] if r['seed']==s.SEEDS[0] and r['control_arm']=='pair_max' and r['domain']=='interior4' and r['split']=='TRAIN']
        for pt,ct in itertools.product(s.PAIR_TRANSITIONS,s.COLLAPSE_TRANSITIONS):
            cell=s.joint_cell(rows,pt,ct,len(rows))
            for a,b in itertools.product(s.KINDS,repeat=2):
                expected=sum(x==a and y==b for r in rows if (r['pair_transition'],r['collapse_transition'])==(pt,ct)
                    for x,y in zip(r['control_kinds'],r['candidate_kinds'],strict=True))
                self.assertEqual(cell['kind_transitions'][a][b],expected)
    def test_24_signed_loss_contributions_use_whole_comparison_denominator(self):
        cells=self.expected[2]['joint_summary'][-1]['joint_cells'];parent=self.saved['terminal_contrasts'][-1]
        for key in s.OBJECTIVES:
            self.assertAlmostEqual(math.fsum(c[key]['delta_contribution'] for c in cells),parent[key+'_delta'],places=12)
        stats=s.arithmetic().loss_statistics([1.,3.],[2.,5.],10)
        self.assertEqual(stats['delta_mean'],1.5);self.assertEqual(stats['delta_contribution'],.3)
    def test_25_joint_summary_missing_duplicate_or_reordered_cells_rejected(self):
        for kind in ('missing','duplicate','reordered'):
            value=self.summary();cells=value['joint_summary'][0]['joint_cells']
            if kind=='missing':cells.pop()
            elif kind=='duplicate':cells[-1]=copy.deepcopy(cells[0])
            else:cells[0],cells[1]=cells[1],cells[0]
            with self.assertRaises(ValueError):s.check_summary(value)
    def test_26_joint_pair_and_answer_counts_are_independently_checked(self):
        for key in ('pairs','answers','control_correct','candidate_correct','answer_gain','query_pair_gain','rescued','regressed'):
            value=self.summary();value['joint_summary'][0]['joint_cells'][0][key]+=1
            with self.assertRaises(ValueError):s.check_summary(value)
    def test_27_conditional_kind_matrix_and_margins_cannot_be_forged(self):
        value=self.summary();value['joint_summary'][0]['joint_cells'][0]['kind_transitions']['correct']['correct']+=1
        with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['joint_summary'][0]['joint_cells'][0]['kind_transitions']['correct'].pop('outside_catalog')
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_28_empty_loss_statistics_and_terminal_conservation_tampering(self):
        value=self.summary();cell=next(c for c in value['joint_summary'][0]['joint_cells'] if c['pairs']==0)
        cell['mean_ce']['control_mean']=0.
        with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['joint_summary'][0]['joint_cells'][0]['pair_smoothmax']['delta_contribution']+=.1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_29_parent_normal_loss_and_gate_results_are_not_recomputed_as_pass(self):
        for key in ('normal_support','terminal','terminal_contrasts'):
            value=self.summary();value[key].pop()
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();flags=value['parent_validation_summary']['gate_components'];flags['nonnegative_vs_mean_ce']=not flags['nonnegative_vs_mean_ce']
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_30_gate_summary_criteria_and_transition_counts_reject_tamper(self):
        for key in ('strata','transition_summary'):
            value=self.summary();value[key].pop()
            with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['transition_summary'][0]['rescued']+=1
        with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['failure_inventory']['local']+=1
        with self.assertRaises(ValueError):s.check_summary(value)
        value=self.summary();value['strata'][0]['correct']-=1
        with self.assertRaises(ValueError):s.check_summary(value)
    def test_31_exposure_mutation_and_unrecognized_failed_seed_rejected(self):
        for key,val in (('domain_presentations_per_logical_train_row',999),('failed_seeds',[999]),('input_profile','fictional')):
            value=self.summary();value['strata'][0][key]=val
            with self.assertRaises(ValueError):s.check_summary(value)
    def test_32_provenance_hashes_bind_complete_parent_and_output_objects(self):
        value=self.expected[2]
        self.assertEqual(value['source_measurements_sha256'],s.digest(self.measurements))
        self.assertEqual(value['source_trace_sha256'],s.digest(self.traces));self.assertEqual(value['source_parent_summary_sha256'],s.digest(self.saved))
        self.assertEqual(value['gate_localization_sha256'],s.digest(self.expected[0]));self.assertEqual(value['normal_joint_transitions_sha256'],s.digest(self.expected[1]))
        changed=self.summary();changed['source_parent_summary_sha256']='0'*64
        with self.assertRaises(ValueError):s.check_summary(changed)
    def test_33_source_loader_loads_exactly_one_bundle_and_three_jsons(self):
        with tempfile.TemporaryDirectory() as tmp:
            out,parent,data=self.paths(tmp);seen=[]
            def reader(path):seen.append(Path(path));return read(path)
            original=torch.load
            with patch.object(torch,'load',wraps=original) as load,self.cx[-1].guarded.no_neural():
                actual=s.load_inputs(parent,data,self.cx,reader)
            self.assertEqual(load.call_count,1);self.assertEqual(load.call_args.kwargs,dict(map_location='cpu',weights_only=True))
            self.assertEqual([str(p.relative_to(parent)) for p in seen if p.parent==parent],['measurements.json','training-traces.json','validation-summary.json'])
            self.assertEqual(s.blob(actual[0]),s.blob(self.measurements));self.assertEqual(s.blob(actual[3]),s.blob(self.saved))
    def test_34_loader_rejects_changed_canonical_data_before_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,parent,data=self.paths(tmp);changed=copy.deepcopy(self.data);changed['TRAIN'][0]['target']=200
            (data/'dataset.json').write_bytes(s.blob(changed))
            with self.assertRaises(ValueError):s.load_inputs(parent,data,self.cx,read)
    def test_35_real_saved_path_writes_reconstructs_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out,parent,data=self.paths(tmp)
            with self.cx[-1].guarded.no_neural():
                actual=s.run_diagnostic(out,parent,data,self.cx,read)
                checked=s.semantic_recheck(out,parent,data,self.cx,read)
            self.assertEqual(s.blob(actual),s.blob(self.expected[2]));self.assertEqual(s.blob(checked),s.blob(actual))
            self.assertEqual({p.name for p in out.iterdir()},set(s.OUTPUTS))
            with patch.object(s,'reconstructed',return_value=self.expected),self.assertRaises(FileExistsError):s.run_diagnostic(out,parent,data,self.cx,read)
    def test_36_every_persisted_output_is_reconstructed_and_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);self.write_expected(out)
            for name in s.OUTPUTS:
                original=(out/name).read_bytes();(out/name).write_bytes(s.blob({'corrupt':True}))
                with patch.object(s,'reconstructed',return_value=self.expected),self.assertRaises(ValueError):s.semantic_recheck(out,Path('parent'),Path('data'),self.cx,read)
                (out/name).write_bytes(original)
    def test_37_reconstruction_guards_against_source_mutation(self):
        source=(self.measurements,self.traces,self.archive,self.saved,self.data)
        changed=copy.deepcopy(self.traces)
        def mutate(*args):changed[0]['arm']='bad';return self.expected
        with patch.object(s,'load_inputs',return_value=(self.measurements,changed,self.archive,self.saved,self.data)),patch.object(s,'analyze',side_effect=mutate):
            with self.assertRaises(ValueError):s.reconstructed(Path('parent'),Path('data'),self.cx,read)
        self.assertEqual(source[1][0]['arm'],s.ARMS[0])
    def test_38_reporting_covers_full_joint_grid_and_all_parent_components(self):
        emitted=[];value=s.report_results(self.expected[2],lambda k,v:emitted.append((k,v)))
        self.assertEqual(value,s.WORK)
        joint=[v for k,v in emitted if k=='C349 joint decomposition'];self.assertEqual(len(joint),120)
        self.assertEqual(sum(len(v['joint_cells']) for v in joint),1920)
        saved=next(v for k,v in emitted if k=='C349 preserved parent result')
        self.assertFalse(saved['candidate_gate']);self.assertEqual(saved['eligible_seed_count'],1)
        self.assertEqual(saved['gate_components'],self.saved['gate_components'])
    def test_39_failure_report_emits_every_failed_cell_without_success_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);self.write_expected(out);emitted=[]
            actual=s.report_failures(out,read,lambda k,v:emitted.append((k,v)))
            self.assertEqual(actual,self.expected[2]['failure_inventory'])
            self.assertEqual(len(emitted),sum(actual.values()));self.assertTrue(all(not row['passed'] for _,row in emitted))
            rows=read(out/'gate-localization.json');rows['cells'].pop();(out/'gate-localization.json').write_bytes(s.blob(rows))
            with self.assertRaises(ValueError):s.report_failures(out,read,lambda *x:None)
    def test_40_real_diagnostic_path_stays_within_no_neural_boundary(self):
        source=inspect.getsource(s.analyze)
        for name in ('check_archive','localize','normal_observations','joint_analysis','check_summary'):self.assertIn(name+'(',source)
        self.assertEqual(len(inspect.signature(s.run_diagnostic).parameters),5);self.assertEqual(len(inspect.signature(s.semantic_recheck).parameters),5)
        self.assertIn('load_inputs(',inspect.getsource(s.reconstructed))
        for name in ('run_diagnostic','semantic_recheck'):self.assertIn('reconstructed(',inspect.getsource(getattr(s,name)))
    def test_41_direct_saved_helpers_match_inherited_registered_lineage(self):
        self.assertIs(s.parent(),p)
        self.assertIs(s.arithmetic(),p.parent())
        self.assertEqual(s.localizer().__name__,'fold_lm.v05_benchmarks.model_c330_saved_gate_localization')
        self.assertEqual(tuple(s.KINDS),tuple(p.support().audit().KINDS))
        self.assertEqual(p.diagnostic().__name__,'fold_lm.v05_benchmarks.model_c345_saved_objective_audit')
        self.assertEqual(p.support().audit().__name__,'fold_lm.v05_benchmarks.model_c337_saved_value_support')
    def test_42_lifecycle_immutable_manifest_and_legacy_seal(self):
        root=Path(__file__).resolve().parents[1];handoff=(root/'docs/experiment-ledger-and-handoff.md').read_text(encoding='utf-8')
        self.assertIn('89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604',handoff)
        formal=handoff.split('## Formal state',1)[1].split('\n## ',1)[0]
        if 'C349 ACTIVE /' in formal:self.assertIn(s.MANIFEST_SHA,handoff)
        else:
            path=root/'docs/experiment-ledger-addendum-c349-c350.md'
            if path.exists():self.assertIn(s.MANIFEST_SHA,path.read_text(encoding='utf-8'))
            else:self.assertIn(s.MANIFEST_SHA,(root/'docs/experiment-ledger-addendum-c349-preregistration.md').read_text(encoding='utf-8'))
    def test_43_no_finite_precision_or_aggregate_loss_rescues_capability(self):
        self.assertFalse(self.expected[2]['parent_validation_summary']['candidate_gate'])
        self.assertEqual(self.expected[2]['parent_validation_summary']['eligible_seed_count'],1)
        self.assertIn('no capability rescue',s.manifest()['gate']);self.assertIn('no seed exclusions',s.manifest()['matching'])
        self.assertEqual(s.manifest()['thresholds'],dict(accuracy=.90,query_pair_accuracy=.80,evidence_drop=.35,query_drop=.35,both_order=.80))
    def test_44_normal_reports_keep_every_support_kind_and_both_languages(self):
        reports=self.expected[2]['normal_support'];self.assertEqual(sum(r['answers'] for r in reports),77760)
        observations=self.expected[1]['observations'];self.assertEqual({r['language'] for r in observations},{'en','ja'})
        self.assertEqual({k for r in observations for k in r['kinds']},set(s.KINDS))
        self.assertEqual({r['profile'] for r in observations if r['domain']=='interior4'},set(p.diagnostic().profiles('interior4')))
    def test_45_loss_reductions_handle_large_finite_values_and_ties(self):
        for a,b in ((1.,1.),(1.,1000.),(1000.,1.),(0.,0.)):
            row=self.pair(domain='original2');row['per_query_ce']=[a,b];row['mean_ce']=(a+b)/2;row['pair_max']=max(a,b)
            row['pair_smoothmax']=float(p.smooth_pair(torch.tensor([[a,b]],dtype=torch.float64))[0]);s.check_observation(row)
            self.assertGreaterEqual(row['pair_smoothmax']+1e-12,row['mean_ce']);self.assertLessEqual(row['pair_smoothmax'],row['pair_max']+1e-12)
    def test_46_full_summary_rejects_extra_missing_or_boolean_work_fields(self):
        for key,value in (('train_steps',False),('normal_answers',True),('diagnostic_complete',1)):
            changed=self.summary();changed[key]=value
            with self.assertRaises(ValueError):s.check_summary(changed)
        changed=self.summary();changed['new_field']=None
        with self.assertRaises(ValueError):s.check_summary(changed)
    def test_47_same_raw_mutations_cannot_hide_behind_unchanged_parent_summaries(self):
        records=list(self.archive['records']);record=records[0];raw={mode:fixtures.tree_copy(record['raw'][mode]) for mode in ('evaluation','replay')}
        for tree in raw.values():
            tree['original']['2']['TRAIN']['repeat']['normal']=tree['original']['2']['TRAIN']['repeat']['normal'].clone()
            tree['original']['2']['TRAIN']['repeat']['normal'][0,200]=99.
        records[0]=dict(record,raw=raw)
        with self.assertRaises(ValueError):self.archive_check(archive=dict(self.archive,records=records))
    def test_48_no_global_mutation_of_parent_seeds_arms_or_manifest(self):
        self.assertEqual((s.SEEDS,s.ARMS,s.CONTROLS,s.CANDIDATE),(p.SEEDS,p.ARMS,p.CONTROLS,p.CANDIDATE));p.validate_seal()
        self.assertEqual(p.MANIFEST_SHA,'305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b')
        self.assertEqual(p.FULL_TESTS,6825);self.assertEqual(p.MODULES,247)


if __name__ == '__main__':unittest.main()
