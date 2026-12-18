"""External CI gate; frozen project/native guard stay byte-identical."""
import importlib,json,os,pathlib,subprocess,sys,unittest
ROOT=pathlib.Path.cwd();sys.path.insert(0,str(ROOT/'tests'))
from test_linux_hook_diagnostic_gate import LinuxHookDiagnosticGate
BASELINE=('test_image_range','test_message_sender_direction','test_voice_bubble_admission','test_voice_hook_safety','test_diagnostics','test_contour_wrap_reasons','test_contour','test_bubble_lifecycle_contract','test_render_path_diagnostics','test_file_card_coverage','test_startup_profile','test_bubble_geometry','test_glass_edge','test_whole_height_cap_removal','test_whole_height_repair1','test_native_mask','test_bounds_repair_policy')
ADDED=('test_image_resolver','test_record_card','test_background_adapter','test_background_geometry_diagnostic','test_owner_diagnostics')
class FrozenNativeGuard(unittest.TestCase):
 def test_linux_native_release_guard_still_rejects(self):
  r=subprocess.run([sys.executable,'tests/test_source.py'],capture_output=True,text=True,timeout=30)
  self.assertEqual(r.returncode,1)
  self.assertIn('Release gate requires macOS Apple runtime',r.stdout+r.stderr)
 def test_record_fixture_compiler_sdk_present(self):
  import shutil
  self.assertTrue(shutil.which('clang-19'))
  self.assertTrue((pathlib.Path(os.environ['RASCAL_IOS_SDK'])/'SDKSettings.plist').is_file())
class PerfFreeze(unittest.TestCase):
 def test_frozen_perf_algorithm_voice_and_renderer_exact(self):
  import hashlib
  expected={'Headers/RascalWeChatBubbleLiquidImageResolver.h': '65148435b0d3c4224733aa692b0b2ab521b70b5b434b22ef9c6081accf8a35cd', 'Headers/RascalWeChatBubbleLiquidImageRange.h': '6e09b335b7c272ece7de459749a252c9c5160ebc0830b1613987276c0bb684be', 'Sources/RascalWeChatBubbleLiquidVoice.h': 'ed4b27201e6a43fe8356de71b37bea40d8c8cfe4478d532372f24f8b5c41cdf9', 'Sources/RascalWeChatBubbleLiquidBubble.m': '4267546e1516ba5abf361635d4f4e464258942cf2a05d0e29a1f85e3725dbf08', 'Sources/RascalWeChatBubbleLiquidRecordCardRuntime.h': 'ff40e3731d041984b2f5f5ffe9e280497911bf09f67aaf41cbd9687bbd893ccf', 'Sources/RascalWeChatBubbleLiquidCore.m': 'bace20b1576560079b1043f96c8823c83a7a2bf9fb78010076ba3c975d9fbd2a', 'Hooks/RascalWeChatBubbleLiquidMain.m': 'fbb597e6e396a0336712f00c7ffe1ee0ae882d067779120dbbb76773245ea8bc', 'tests/baselines/repair1-unchanged.json': '7e415007f0fea0360d444bb312a948ae673951167808481a2061f60a7624b2af', 'tests/baselines/chatopen-voice-image-only.json': '3c6150525e1ad4e7257d487b43a1f0ab050c02d93872e569d71b315f4f3b444e', 'tests/test_image_resolver.py': '910a38d9c9dd6ab7e10c09790fb197d7561f487aa956556c81d891992754e954', 'tests/image_resolver_fixture.c': '0ff0cf09e3fc78b0c16fbb5bebe9e5078cf710bb8809791b8974fae19acbc5f8', 'tests/test_whole_height_repair1.py': '4452fdeb5fc2d64d7dbe4d430c0e41c642a63cd6cf215d846ceed2958d7fa625'}
  for n,h in expected.items():self.assertEqual(hashlib.sha256((ROOT/n).read_bytes()).hexdigest(),h,n)
 def test_perf_manifest_identity_self_hash_and_file_count(self):
  m=json.loads((ROOT/'source-manifest.json').read_text())
  self.assertEqual(m['candidate'],'wbl-0.6.5-chatopen-perf-1');self.assertEqual(m['version'],'0.6.5');self.assertEqual(m['file_count'],119)
  self.assertEqual(m['frozen_input_archive_sha256'],'f9f311988fb0f743eb837327603c59aff2e9d618b9e9d184205bf0248cf45b90')
 def test_shared_sync_pass_cleanup_and_record_diagnostics(self):
  from test_background_adapter import function
  b=(ROOT/'Sources/RascalWeChatBubbleLiquidBubble.m').read_text()
  install=function(b,'void rascal_wechatbubbleliquid_installBubble(')
  self.assertIn('BOOL imagePass=rascal_wbl_image_begin(YES);',install)
  self.assertIn('@finally { rascal_wbl_image_end(imagePass); }',install)
  record=(ROOT/'Sources/RascalWeChatBubbleLiquidRecordCardRuntime.h').read_text()
  model=function(record,'static NSString *rascal_wbl_record_modelReason(')
  self.assertIn('BOOL imagePass=rascal_wbl_image_begin(NSThread.isMainThread);',model)
  self.assertIn('@finally { rascal_wbl_image_end(imagePass); }',model)
  self.assertIn('@"imageResolution"',record);self.assertIn('@"preflightTiming"',record)

suite=unittest.TestSuite();suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(PerfFreeze));suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(LinuxHookDiagnosticGate));suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(FrozenNativeGuard))
for module in BASELINE+ADDED:suite.addTests(unittest.defaultTestLoader.loadTestsFromName(module))
r=unittest.TextTestRunner(verbosity=2).run(suite)
skips=[{'test':str(t),'reason':reason} for t,reason in r.skipped]
# Missing fixture toolchains must fail, never be hidden behind syntax skips.
allowed=('Foundation','Apple','QuartzCore','macOS','Darwin')
invalid=[x for x in skips if not any(a.lower() in x['reason'].lower() for a in allowed)]
report={'platform':'Ubuntu Linux x86_64','testsRun':r.testsRun,'passed':r.testsRun-len(skips)-len(r.failures)-len(r.errors),'skipped':len(skips),'skippedDetails':skips,'failures':len(r.failures),'errors':len(r.errors),'successful':r.wasSuccessful() and not invalid,'unexpectedSkips':invalid,'nativeAppleRuntimeExecuted':False,'nativeRuntimeClaim':False,'nativeReleaseGuardPreserved':True,'strictSyntaxArchitectures':['arm64','arm64e'],'productionUnitsPerArchitecture':10,'baselineModules':list(BASELINE),'addedModules':list(ADDED),'rootlessPackageBuilt':False,'packageVerified':False}
(ROOT/'tests/linux-gate-results.json').write_text(json.dumps(report,indent=2)+'\n')
assert report['successful'],'Ubuntu portable/SDK gate failed; inspect private logs'
print('PASS Ubuntu portable/SDK gate; Apple/WeChat runtime NOT EXECUTED')
