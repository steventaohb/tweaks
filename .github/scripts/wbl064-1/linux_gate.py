"""External CI gate; frozen project/native guard stay byte-identical."""
import importlib,json,os,pathlib,subprocess,sys,unittest
ROOT=pathlib.Path.cwd();sys.path.insert(0,str(ROOT/'tests'))
from test_linux_hook_diagnostic_gate import LinuxHookDiagnosticGate
BASELINE=('test_image_range','test_message_sender_direction','test_voice_bubble_admission','test_voice_hook_safety','test_diagnostics','test_contour_wrap_reasons','test_contour','test_bubble_lifecycle_contract','test_render_path_diagnostics','test_file_card_coverage','test_startup_profile','test_bubble_geometry','test_glass_edge','test_whole_height_cap_removal','test_whole_height_repair1','test_native_mask','test_bounds_repair_policy')
ADDED=('test_record_card','test_background_adapter','test_background_geometry_diagnostic','test_owner_diagnostics')
class FrozenNativeGuard(unittest.TestCase):
 def test_linux_native_release_guard_still_rejects(self):
  r=subprocess.run([sys.executable,'tests/test_source.py'],capture_output=True,text=True,timeout=30)
  self.assertEqual(r.returncode,1)
  self.assertIn('Release gate requires macOS Apple runtime',r.stdout+r.stderr)
 def test_record_fixture_compiler_sdk_present(self):
  import shutil
  self.assertTrue(shutil.which('clang-19'))
  self.assertTrue((pathlib.Path(os.environ['RASCAL_IOS_SDK'])/'SDKSettings.plist').is_file())
suite=unittest.TestSuite();suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(LinuxHookDiagnosticGate));suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(FrozenNativeGuard))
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
