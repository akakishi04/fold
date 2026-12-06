# C349 post-authoring review

Reviewed scientific source:92a8d237f1d95d13bcceee616672018e7c9392d3.
Acceptance parent:8978ac70ca95ad7c04699de6064caf2cfbb22c58.
Source tree:321c31859cbef45283179e28178da1f6463d0d25.
Review date:2026-12-06 Japan time.

## Review state

post_authoring_review = PASS
post_authoring_review_target = 92a8d237f1d95d13bcceee616672018e7c9392d3
Review status:committed-byte/static review PASS; runtime gate pending.

An independent reviewer,who authored none of OWN7,re-fetched every committed
remote file through EOF,read the complete code/tests/launchers/preregistration,
recomputed the seal and actual suite inventory,and reconciled all author receipts.
No blocker remained. Independent review receipt SHA256:
a39fd24613da13a6b20ab7a801ccb4ef9a84ccc2f7184c676fd0784d270e8431.
The reviewer did not rerun native science or claim Windows full-suite execution.

Review scope is the complete committed OWN7,its actual parent/helper contracts,
author execution evidence and publication/runtime boundary. The reviewed source
commit adds only OWN7;it changes no accepted source,test,threshold or artifact.
The subsequent readiness commit changes only documentation and retains all OWN7
blobs exactly. The main merge is not a scientific execution ExpectedHead.

## Immutable source inventory

All7files,total209495bytes,were checked against Git blobs and SHA256. Final
normal,CP932 andstatic author receipts bind these exact bytes,including the
preregistration. There was no source normalization or other edit after those QA
runs. All files are UTF-8,contain no NUL and use mode100644.

| Path | Bytes | Git blob | SHA256 |
| --- | ---: | --- | --- |
| fold_lm/v05_benchmarks/model_c349_saved_smoothmax_localization.py | 41886 | 03471f324cce275043241f582c40d914938e0d75 | d71f64ae29a21613bf570462c01f1cf841379ab8343ef99f4fbc45d404d53fd6 |
| tools/c349_execution.py | 45283 | 61382982340a1f30d8e9fb497a8b4c4616b90509 | c471e5ee5fc34021552a13dcaab5ac266e66c33503ef8d9e186888ac5b124712 |
| tests_lm/test_v05_c349_saved_smoothmax_localization.py | 34840 | 31f9ade8dbdbad4b69acbbb68d4a0e5f9cd92943 | c4739ebeb65c90a9a43666624529231e2f80c84b6fdf9733fff3f68a817e4a45 |
| tests_lm/test_v05_c349_execution.py | 66295 | 580ee0b0de987f1de37b7974c144680bd94f1a3b | 259668741d4e3ee9b676ed24362733b23acac1c42b8acec3b07f7e6d20650077 |
| tools/run_c349.ps1 | 966 | d6540ff5bcd35fa9a344ac756b53d9178bb70459 | a88627dd043a4c1980ef111f659ad96152010bc46dfd3636e479f065b5e26810 |
| tools/invoke_c349.ps1 | 5110 | 7e72d70106603a70f8863d445083efd7f894e943 | 6c38c496113ed5ea880cac3b5954cfbeabe8707ccecf3368c9f22ecf11188962 |
| docs/experiment-ledger-addendum-c349-preregistration.md | 15115 | bea897587a346b3ace5be75d2a94f4d6a3e17346 | c0b013568608bc73b665f5b271401b0b1aa567aa06342dadc5bedd1be01118b4 |

## Manifest and actual regression inventory

Sealed manifest:7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186.
The digest is recomputed from the final scientific module. Counts come from its
sealed manifest;validators do not introduce a second child registration tuple.
965sourcepins=958+7. Protectedinputs10703=10189+507parentoutputs+7OWN.

The actual registered loader builds6905unique ordered test IDs/249modules:
OWN80=48science+32execution. All6825parent IDs/247groups are the exact prefix.
Raw6906candidates minus the sole inherited C204 exclusion gives6905;no new
exclusion or skip. Inventory construction is not execution of all6905tests.

Full ID SHA256:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
Parent ID SHA256:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
OWN ID SHA256:bd20b20ce41793df55d09fd870a7ddd7cc619e79ca8c3ae40091d9fa063cb5e6.

## Executed author checks

Actual author runtime:Python3.12.16,Torch2.10.0+cpu,NumPy2.3.5.
Registered user runtime remains WindowsPython3.13.15,Torch2.10.0+cu130,
NumPy2.3.5,CPUfloat64/twothreads in.venv-py31315. Linux author checks are not
substituted for the native Windows full Validate.

| Author check | Result | Evidence SHA256 |
| --- | --- | --- |
| Complete OWN80 normal | PASS63.100844s | 3563e36f1236b1e7175b03adabd62928ce2f5968a5e68ae568bf7755e47606fe |
| Complete OWN80 CP932-default-text-open simulation | PASS66.491001s | 69486b0e5c89a4f8bdf64067a0ffb925a57c0606eb70ecada911bbe6f72891e5 |
| Compile/import/pyflakes/globals/actual inventory | PASS | 9020ef373df9408bd49bd0bdaf7d052bd27476a3340394c56f24a12a6908d06f |
| Actual PowerShell7.5.4 AST parse | PASS,0errors | 0ce13526689dc6e0d447314a3109a7cf7bf383732237655ca8b6b5fcfc3aeef0 |

Both complete suites have requested=started=success80unique IDs,with0failures,
errors,skips,expected failures andunexpected successes. Normal logSHA:
424e2f8ab45b45388f8d3ca829bad27bd7c0e3694c1308b01bc12d31373dab84.
CP932logSHA:5ee4099fd413d2d6c20504bee12619f6e336928d5fa142649a8eb12466eda62c.
CP932simulation changes unspecified text-open encoding onLinux;it is not a full
Windows emulation. The actual PowerShell fixture proves a failed Validate calls
neither scientific runner nor publisher.

The4owned Python files compile/import and passpyflakes. Bytecode audit covers
380codeobjects/2691global loads with0undefined globals. Runtime test assertions
exercise the exact inspected functions. Free-name/source-string checks are not
inferred merely from py_compile or docstrings.

Authors also ran their complete48science and32runner suites. During authoring,
the runner test caught a missing manifest validation_outputs field;the field was
added and the manifest resealed before final QA. Science negative-test fixtures
needed explicit cloning of shared tensor leaves,toggling the actual existing
flag and checking the actual C330helper module. Those draft failures are retained
as author records;they are not native scientific attempts. Complete final80+80
runs use the corrected,unchanged committed bytes.

## Parent writer and execution contracts

Parent is accepted C348trained schema,not C347diagnostic. Its exact execution is
4743cb7ff4a40b0266043aaabbbbed205b7403b8;primary013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91;
envelope6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f.
Runner pin4d364402c53854386a161dd7ab045ed89a271767 andscience pin
54f58f49874848e3f81a2a8252dd2470416785b0 match the registered parent.

The explicit measurements adapter reads the actual dictionary writer fields
scores/terminal/terminal_contrasts and checks all15score identities and exact
terminal bindings. Full saved raw views reproduce those numeric scores;state
hashes bind traces and replay remains checked. The complete parent validation
summary is retained withcandidatefalse/eligible1 and all subgates/headroom.

Immediate C348semantic_recheck takes4arguments(out,data_out,cx,read). Child
run_diagnostic/semantic_recheck take5(out,parent_out,data_out,cx,read). Their actual
worker and fresh-verifier dispatch calls match those signatures. All saved
analysis/reconstruction and reporters runinside no_neural. No C349training
preflight,forward,gradient,optimizer,state-load or checkpoint creation is introduced.
Parent reconstruction and historical software fixtures have separate accounting.

All507parent files remain protected:6science+primary+envelope+499validationfiles.
The REAL C348verify_validation checks all497regressionproofs plus closedlog/receipt,
not just a shape-compatible fabricated closure. It validates structured native
preflight evidence and binds its digest to the envelope;C348preflight andsuite
counters remain1inValidate/0inExecute. Independent primary/envelope hash fixtures
reject each wrong input before science. Parent outputs are disjoint from inherited
inputs and own source additions;there is no omission or doublecount.

C349Validate runs its6905tests once. Execute verifies/reuses the503-file closure
(501proofs+receipt/log) and runs0extra suites. Scientific and separatefreshverifier
paths each perform10703input and503validation-file finaluncachedrereads. Retained
output inventory509=503validation+4science+primary+envelope. Runtime report and
failure report execute before final artifact equality,so reporting cannot silently
change accepted output bytes. Synthetic real-worker mutation tests enforce this.

## Scientific semantics

All15states,5seeds,6domains,2splits,3profiles andbothlanguages remain included.
Normal coverage77760answers/38880pairs;matchedcoverage51840answers/25920pairs.
Gate localization6480local/3240ordercells,4320local/2160ordertransitions. Numeric
C330scorer thresholds stay unchanged;old exposure labels are replaced with the
actual identical mixed45exposures. Original6TRAINnames/prompts andallmasked views
were never fitted. Gate-cell andindividual-answer transitions remain distinct.

Every one of120comparisons has all16pair-correctness-by-collapse cells,including
zeros;1920total. Each contains its full4x4individual support-kind transition matrix,
all3terminal loss sums/means/deltas andfull-comparison denominator contributions.
Correct meansbothqueries correct at the pair level;wrong includes one-correct.
Collapse means identical predictions within a pair,not a global constant answer.
The single disjoint joint partition reproduces all parent marginal counts andlosses.

Terminal losses use exact parent evaluation functions andscale-aware arithmetic
conservation. Empty cells retainzero sums/contributions andnull means/extrema.
No posthoc seed exclusion,tau/rate search,prediction repair or desired-sign gate.
The large348004contribution is descriptive. DiagnosticPASS does not changeC348's
negative capability result or identify the causal optimizer mechanism.

## Dependency, handoff and launch boundaries

Independent review resolved58existing direct,lazy,context andrunner-helper files.
Every blob is unchanged from the accepted parent lineage. Source-backed exact
map inheritance andactualmodel/context dependency checks remain fail-closed.
No new unpinned deciding dependency was found. The complete native958-entry
parent source map was not downloaded;coverage is established from the accepted
pinned chain andexecuted map reconstruction,not merepresence in the Git tree.

The fixed reports fit the publisher's10MiB cap with normal operational headroom.
C348has568failedlocal+277failedorder cells. A conservative complete-schema bound
for C349result/failure emissions is6282386CRLFbytes,leaving4203374bytes before the
10485760bytecap for validation andother operational text. The bound expands every
stringvalue to64ASCIIcharacters,integers to10digits,andfloats/nulls to the longest
finite double representation. Previous validation text was249480LFbytes.
Unbounded stalled heartbeat time is not covered by this fixed-report bound.
Volume audit SHA256:d8082c094da42a8f265ff0903c0ea96b9b9a20f26e4772d2ba55c087dd402f2b.

The permanent C272seal remains
89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
The exact historical seal must be retained;the authoritative handoff uses the
full accepted value. Historical tests remain immutable and lifecycle-aware;
there is no new mutable-handoff exclusion.

Dispatcherinvoke_active_v2 parses the selectedlauncher;the user's short block
parses thedispatcher itself. TheC349launcher parsesitselfandrunner and enforces
PowerShellCore7.3+,branch,trackedtree,ExpectedHead anduniquely ACTIVE C349 before
formal logging/publication,andagainafterValidate. Validatefailure remainslocal
SKIPPED withpublish_attempted=False. AcceptedC348isnotrerun;publisher-onlyfailure
requires transportrepair. Freeze featurewhiletheuserexecutes.

The readiness commit must preserve the acceptance handoff byte-for-byte as
handoff-history/c349-pre-activation.md and retain all7reviewed source blobs.
After it is committed,the final11historical handoff consumers andactual C349guard
must pass onthat exact readinessHEAD before the command is supplied. Their final
receipt can be recorded inmain's integration note without advancing feature.
C350remainsNOT REGISTERED untilC349formal judgment.
