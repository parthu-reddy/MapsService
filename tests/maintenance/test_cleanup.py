"""Independent cleanup refusal cases; no real workspace/Docker deletion."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import datetime as dt
import hashlib
import json
import os
import time

# Resolved, so paths have no symlinked prefix (macOS /var -> /private/var) on any platform.
REAL_TMP = os.path.realpath(tempfile.gettempdir())

spec=importlib.util.spec_from_file_location('cleanup',Path(__file__).resolve().parents[2]/'scripts/maintenance/cleanup.py')
cleanup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class CleanupSafety(unittest.TestCase):
    def test_only_explicit_disposable_paths(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder)
            for rel in ['.tools/go-cache','.tools/npm-cache','.tools/pip-cache','.tools/go','.tools/P09/graph','evidence','data/originals']:
                (root/rel).mkdir(parents=True)
                self.assertEqual(cleanup.allowed(root,rel,set()),rel in cleanup.CACHES)
            self.assertFalse(cleanup.allowed(root,'../go-cache',set()))
            self.assertFalse(cleanup.allowed(root,'.tools/../evidence',set()))

    def test_references_and_symlinks_refuse(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);(root/'.tools/go-cache').mkdir(parents=True)
            self.assertFalse(cleanup.allowed(root,'.tools/go-cache',{'.tools/go-cache/aa/proof'}))
            (root/'.tools/npm-cache').symlink_to(root/'.tools/go-cache',target_is_directory=True)
            self.assertFalse(cleanup.allowed(root,'.tools/npm-cache',set()))
            keep=root/'.tools/go-cache/aa/proof';keep.parent.mkdir();keep.write_bytes(b'proof')
            spare=keep.parent/'spare';spare.write_bytes(b'disposable')
            other=root/'.tools/go-cache/bb';other.mkdir();(other/'cache').write_bytes(b'cache')
            refs={str(keep.relative_to(root))}
            self.assertEqual(set(cleanup.cache_candidates(root,'.tools/go-cache',refs)),{spare,other})
            self.assertEqual(cleanup.cache_candidates(root,'.tools/go-cache',{'.tools/go-cache'}),[])
            with self.assertRaises(ValueError):cleanup.cache_candidates(root,'.tools/npm-cache',set())
            self.assertEqual(keep.read_bytes(),b'proof')
            # The global proof ledger may be large; unrelated references must
            # not be rescanned for every file while preserving the same allowlist.
            class ObservedReferences(set):
                iterations = 0
                def __iter__(self):
                    self.iterations += 1
                    return super().__iter__()
            observed = ObservedReferences(refs | {
                'evidence/retained/' + str(i) + '/proof.json' for i in range(10000)
            } | {'.tools/go-cache-other/not-this-cache'})
            self.assertEqual(set(cleanup.cache_candidates(root,'.tools/go-cache',observed)),{spare,other})
            self.assertEqual(observed.iterations,1)

    def test_cache_cutoff_only_adds_protection_at_inclusive_boundary(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);cache=root/'.tools/go-cache';cache.mkdir(parents=True)
            old=cache/'aa/old';boundary=cache/'aa/new';future=cache/'bb/future'
            for path,stamp in [(old,99),(boundary,100),(future,101)]:
                path.parent.mkdir(exist_ok=True);path.write_bytes(b'owned fixture')
                os.utime(path,(stamp,stamp))
            self.assertEqual(set(cleanup.cache_candidates(root,'.tools/go-cache',set(),keep_since=100)),{old})
            self.assertEqual(cleanup.cache_candidates(root,'.tools/go-cache',{str(old.relative_to(root))},keep_since=100),[])
            self.assertEqual(set(cleanup.cache_candidates(root,'.tools/go-cache',set())),{old.parent,future.parent})
            self.assertEqual(boundary.read_bytes(),b'owned fixture')

    def test_schema_install_requires_both_retained_package_files(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);rel='.tools/P13/releases/20261022T133430.326609Z/schema/node_modules';p=root/rel;p.mkdir(parents=True)
            self.assertFalse(cleanup.allowed(root,rel,set()))
            (p.parent/'package.json').write_text('{}');(p.parent/'package-lock.json').write_text('{}')
            self.assertTrue(cleanup.allowed(root,rel,set()))
            self.assertFalse(cleanup.allowed(root,rel,{rel+'/ajv/proof.js'}))

    def test_docker_labels_and_protection_are_required(self):
        owned={'mapsservice.p03.hygiene':'retained-run'}
        self.assertTrue(cleanup.disposable(owned,'maps-hygiene-old',set()))
        self.assertFalse(cleanup.disposable(owned,'maps-hygiene-old',{'maps-hygiene-old'}))
        self.assertFalse(cleanup.disposable({},'maps-hygiene-old',set()))
        self.assertFalse(cleanup.disposable({'com.docker.compose.project':'deployment'},'deployment_shared_pgdata',set()))
        self.assertFalse(cleanup.disposable({'mapsservice.environment':'production'},'maps-production',set()))

    def test_orphan_cleanup_requires_exact_old_private_fixture_and_no_active_protection(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);rid='20261024T130642.479953Z'
            runtime=root/'.tools/P05/controls'/rid;runtime.mkdir(parents=True);(runtime/'fixture.json').write_text('{}')
            now=dt.datetime(2026,10,26,tzinfo=dt.timezone.utc)
            obj=dict(Name='/maps-controls-provider-584ed7eb66',Created='2026-10-24T13:06:42Z',Config=dict(Labels={'mapsservice.p05.controls':rid}),State=dict(Status='running'))
            self.assertTrue(cleanup.orphaned_controls(obj,root,set(),now,24))
            self.assertFalse(cleanup.orphaned_controls(obj,root,{obj['Name'][1:]},now,24))
            self.assertFalse(cleanup.orphaned_controls({**obj,'Created':'2026-10-25T23:00:00Z'},root,set(),now,24))
            self.assertFalse(cleanup.orphaned_controls({**obj,'Name':'/another-project'},root,set(),now,24))
            self.assertFalse(cleanup.orphaned_controls({**obj,'Config':{'Labels':{}}},root,set(),now,24))
            receipt=root/'evidence/P05/controls-runs'/rid/'report.json';receipt.parent.mkdir(parents=True);receipt.write_text('{"status":"running"}')
            self.assertFalse(cleanup.orphaned_controls(obj,root,set(),now,24))
            receipt.write_text('{"status":"failed"}')
            self.assertTrue(cleanup.orphaned_controls(obj,root,set(),now,24))

    def test_successful_export_cleanup_preserves_failed_changed_referenced_and_linked_files(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);rid='20261024T130642.479953Z'
            p=root/'.tools/P03/repository-hygiene'/rid/'image.tar';p.parent.mkdir(parents=True);p.write_bytes(b'export')
            os.utime(p,(time.time()-7200,)*2)
            receipt=root/'evidence/P03/repository-hygiene'/rid/'report.json';receipt.parent.mkdir(parents=True)
            d=dict(status='passed',errors=[],finished_at_utc='2026-10-24T14:00:00Z',image_export_sha256=hashlib.sha256(b'export').hexdigest())
            receipt.write_text(json.dumps(d))
            self.assertEqual(cleanup.completed_exports(root,set()),[(p,d['image_export_sha256'])])
            self.assertEqual(cleanup.completed_exports(root,{str(p.relative_to(root))}),[])
            receipt.write_text(json.dumps({**d,'status':'failed'}));self.assertEqual(cleanup.completed_exports(root,set()),[])
            receipt.write_text(json.dumps(d));p.write_bytes(b'changed');os.utime(p,(time.time()-7200,)*2)
            self.assertEqual(cleanup.completed_exports(root,set()),[])
            p.unlink();p.symlink_to(receipt);self.assertEqual(cleanup.completed_exports(root,set()),[])

    def test_relative_runner_is_detected_from_working_directory(self):
        root=Path('/owned/MapsService')
        listing='999999 /usr/bin/Python Python scripts/roadnative/probe.py\n'
        with patch.object(cleanup.subprocess,'check_output',return_value=listing), patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'p999999\nn/owned/MapsService\n','')):
            self.assertEqual(cleanup.busy_processes(root),[999999])
        with patch.object(cleanup.subprocess,'check_output',return_value=listing), patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'p999999\nn/another/project\n','')):
            self.assertEqual(cleanup.busy_processes(root),[])

    def test_exact_preview_and_pinned_tool_runtime_exemptions(self):
        import hashlib
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);(root/'.tools/P02/actual-map-preview').mkdir(parents=True)
            preview=['/usr/bin/python3','-u','-m','http.server','8181','--bind','127.0.0.1','--directory','.tools/P02/actual-map-preview']
            self.assertTrue(cleanup.non_build_process(root,preview))
            for replacement in ['.tools/npm-cache','evidence','.tools/P02/actual-map-preview/../foreign']:
                self.assertFalse(cleanup.non_build_process(root,preview[:-1]+[replacement]))
            self.assertFalse(cleanup.non_build_process(root,preview+['--cgi']))
            public=preview.copy();public[public.index('127.0.0.1')]='0.0.0.0'
            self.assertFalse(cleanup.non_build_process(root,public))
            runtime=root/'.tmp-owned';runtime.mkdir();script=runtime/'trusted-worker.js';script.write_bytes(b'independent provider fixture')
            argv=['/Applications/Codex.app/Contents/Resources/cua_node/bin/node','--experimental-vm-modules',str(script)]
            with patch.object(cleanup.tempfile,'gettempdir',return_value=str(root)),patch.dict(cleanup.TOOL_RUNTIME_SHA256,{'trusted-worker.js':hashlib.sha256(script.read_bytes()).hexdigest()}):
                self.assertTrue(cleanup.non_build_process(root,argv))
                self.assertFalse(cleanup.non_build_process(root,['node',*argv[1:]]))
                script.write_bytes(b'changed runtime')
                self.assertFalse(cleanup.non_build_process(root,argv))
            self.assertFalse(cleanup.non_build_process(root,['node','scripts/build.mjs']))
            wrapper=root/'.codex/plugins/cache/openai-bundled/unified-computer-use/26.1023.50603/require-browser-access.mjs'
            wrapper.parent.mkdir(parents=True);wrapper.write_bytes(b'process.env.BROWSER_USE_ACCESS_EXECUTOR_ID ??= "";\n')
            imported=['/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node','--import',wrapper.as_uri(),'/Applications/ChatGPT.app/Contents/Resources/cua_node/lib/node_modules/@oai/cua-repl/bin/cua-repl.mjs']
            with patch.object(cleanup.Path,'home',return_value=root):
                self.assertTrue(cleanup.non_build_process(root,imported))
                for bad in [imported+['--build'],['node',*imported[1:]],[*imported[:3],'scripts/build.mjs'],[imported[0],'--require',*imported[2:]],[imported[0],imported[1],wrapper.as_uri()+'?x=1',imported[3]]]:
                    self.assertFalse(cleanup.non_build_process(root,bad))
                wrapper.write_bytes(b'process.env.BROWSER_USE_ACCESS_EXECUTOR_ID ??= "";\nrunBuild();')
                self.assertFalse(cleanup.non_build_process(root,imported))
                wrapper.unlink();target=root/'other.mjs';target.write_bytes(b'process.env.BROWSER_USE_ACCESS_EXECUTOR_ID ??= "";\n');wrapper.symlink_to(target)
                self.assertFalse(cleanup.non_build_process(root,imported))

    def test_docker_inspection_does_not_capture_environment_or_driver_secrets(self):
        calls=[]
        def call(argv):
            calls.append(argv)
            return '"maps-fixture"\n"2026-10-20T00:00:00Z"\n{"mapsservice.fixture.run":"owned"}\n"exited"\n'
        d=cleanup.inspect_resource('container','id',call)
        self.assertEqual(d['State']['Status'],'exited')
        self.assertIn('--format',calls[0])
        self.assertNotIn('.Config.Env',' '.join(calls[0]))
        self.assertNotIn('.Options',' '.join(calls[0]))
        with patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'p123\nn/owned/image.tar\n','')):
            self.assertEqual(cleanup.open_files([Path('/owned/image.tar')]),{'/owned/image.tar'})
        with patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],2,'','inspection unavailable')):
            with self.assertRaises(RuntimeError):cleanup.open_files([Path('/owned/image.tar')])

    def test_retained_preview_requires_fresh_exact_supervisor_and_children(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);state=root/'.tools/regional/phone-preview/state.json';state.parent.mkdir(parents=True)
            pin=root/'config/toolchain/cloudflared.json';pin.parent.mkdir(parents=True);pin.write_text('{"version":"pinned"}')
            row={'status':'running','supervisor_pid':1234,'application_pid':1235,'tunnel_pid':1236,'heartbeat_at':dt.datetime.now(dt.timezone.utc).isoformat()}
            state.write_text(json.dumps(row));argv=['/usr/bin/python3','scripts/regional/phone_preview.py','serve']
            tunnel=[str(root/'.tools/cloudflared/pinned/cloudflared'),'tunnel','--config',str(root/'.tools/regional/phone-preview/empty.yml'),'--no-autoupdate','--url','http://127.0.0.1:8840','--protocol','http2','--metrics','127.0.0.1:18840']
            commands={1235:[str(root/'.tools/regional/phone-preview/maps-release')],1236:tunnel}
            import shlex
            def result(args,**kwargs):return subprocess.CompletedProcess(args,0,'1234 '+shlex.join(commands[int(args[2])])+'\n','')
            with patch.object(cleanup.subprocess,'run',side_effect=result):
                self.assertTrue(cleanup.non_build_process(root,argv,1234))
                self.assertFalse(cleanup.non_build_process(root,argv))
                self.assertFalse(cleanup.non_build_process(root,argv,9999))
                self.assertFalse(cleanup.non_build_process(root,argv+['--build'],1234))
                commands[1235]=['go','build','./cmd/maps-release'];self.assertFalse(cleanup.non_build_process(root,argv,1234))
                commands[1235]=[str(root/'.tools/regional/phone-preview/maps-release')]
                state.write_text(json.dumps({**row,'heartbeat_at':(dt.datetime.now(dt.timezone.utc)-dt.timedelta(seconds=20)).isoformat()}));self.assertFalse(cleanup.non_build_process(root,argv,1234))

    def test_dashboard_job_exemption_requires_serving_child_and_current_registry(self):
        with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
            root=Path(folder);p=root/'.tools/work-dashboard/jobs/owned.json';p.parent.mkdir(parents=True)
            row={'state':'running','session_id':'owned-session','instance':'a'*32,'pid':4322,'heartbeat_at':dt.datetime.now(dt.timezone.utc).isoformat()};p.write_text(json.dumps(row))
            script='scripts/implementation/work_dashboard.py';argv=['python3',script,'job','--session-id','owned-session','--title','Retained','board','--','python3',script,'serve','--no-build']
            import shlex
            expected=[str(root/'.tools/work-dashboard/maps-work-dashboard'),'--root',str(root),'--port','8820']
            with patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'4321 '+shlex.join(expected)+'\n','')):
                self.assertTrue(cleanup.non_build_process(root,argv,4321))
                self.assertFalse(cleanup.non_build_process(root,argv[:-1],4321))
                self.assertFalse(cleanup.non_build_process(root,argv,9999))
                p.write_text(json.dumps({**row,'instance':'invalid'}));self.assertFalse(cleanup.non_build_process(root,argv,4321))


if __name__=='__main__':unittest.main()
