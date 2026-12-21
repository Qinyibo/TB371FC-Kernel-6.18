from pathlib import Path
import difflib
here=Path(__file__).parent
def patch(file,needle,insert):
    orig=(here/file).read_text()
    assert orig.count(needle)==1
    result=orig.replace(needle,insert+needle)
    return ''.join(difflib.unified_diff(orig.splitlines(True),result.splitlines(True),'a/android/'+file,'b/android/'+file))
src=patch('arch.go','\t\t\t\tallInstalledModules[e] = true', '''				// PRODUCT_PACKAGES uses :32 and :64 to select an install
				// variant. Neither suffix is part of the Soong module name.
				e = strings.TrimSuffix(strings.TrimSuffix(e, ":32"), ":64")
''')
tests=patch('arch_test.go','func TestArchMutator(t *testing.T) {', '''func TestArchProductPackageBitness(t *testing.T) {
	result := GroupFixturePreparers(
		prepareForArchTest,
		FixtureMergeEnv(map[string]string{"SOONG_SPLIT_OPT_IN_VARIANTS_ON_DEMAND": "true"}),
		FixtureModifyConfig(func(config Config) {
			config.TestProductVariables.PartitionVarsForSoongMigrationOnlyDoNotUse.ProductPackagesSet = map[string]ProductPackagesVariables{
				"all": {ProductPackages: []string{"both", "primary:64", "secondary:32"}},
			}
		}),
	).RunTestWithBp(t, `
		module { name: "both", host_supported: true }
		module { name: "primary", host_supported: true }
		module { name: "secondary", host_supported: true }
		module { name: "ondemand", host_supported: true }
	`)
	want := result.ModuleVariantsForTests("both")
	if len(want) <= len(result.ModuleVariantsForTests("ondemand")) {
		t.Fatal("expected the product package to have eagerly created variants")
	}
	for _, name := range []string{"primary", "secondary"} {
		if got := result.ModuleVariantsForTests(name); !reflect.DeepEqual(want, got) {
			t.Errorf("%s variants = %q, want %q", name, got, want)
		}
	}
}

''')
for name,s in [('bitness.patch',src),('regression.patch',tests),('soong.patch',src+tests)]:
    (here/name).write_text(s,encoding='utf8',newline='\n')
