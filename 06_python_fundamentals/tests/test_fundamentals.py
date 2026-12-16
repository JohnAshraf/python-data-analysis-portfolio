import sys, pathlib
import numpy as np, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import students as st, ml_prep as mp

A = st.parse("sherif said 5 3.4 1234"); B = st.parse("ahmed hossam 2 3.1 54321")

def test_parse_valid_and_invalid():
    assert A == st.Student("sherif", "said", 5, 3.4, "1234")
    for bad in ["only four fields here", "a b x 3.0 1", "a b 2 5.0 1", "a b 2 3.0 12ab", "a b 99 3.0 1"]:
        with pytest.raises(ValueError): st.parse(bad)

def test_add_rejects_duplicate_reg_numbers():
    assert len(st.add([A], B)) == 2
    with pytest.raises(ValueError): st.add([A], st.parse("x y 1 2.0 1234"))

def test_remove_does_not_skip_items():
    # the original removed while iterating; building a new list is safe even with several matches
    assert st.remove([A, B], "1234") == [B]
    with pytest.raises(KeyError): st.remove([A], "999")

def test_update_search_sort():
    assert st.search(st.update_gpa([A, B], "54321", "3.9"), "54321").gpa == 3.9
    assert [s.reg for s in st.sort_by([A, B], "gpa", True)] == ["1234", "54321"]
    assert [s.reg for s in st.sort_by([A, B], "term", False)] == ["54321", "1234"]
    with pytest.raises(ValueError): st.update_gpa([A], "1234", "7")

def test_save_load_roundtrip(tmp_path):
    p = tmp_path / "s.txt"; st.save(p, [A, B]); assert st.load(p) == [A, B] and st.load(tmp_path / "missing.txt") == []

def test_zscore_uses_training_statistics_for_new_data():
    X = np.random.default_rng(1).integers(0, 5001, (1000, 20)); Z, m, s = mp.zscore(X)
    assert np.allclose(Z.mean(axis=0), 0, atol=1e-9) and np.allclose(Z.std(axis=0), 1)
    Z2, _, _ = mp.zscore(X[:5] + 1000, m, s); assert Z2.mean() > Z[:5].mean()          # shifted data stays shifted (not re-centred)

def test_split_sizes_disjoint_and_reproducible():
    X = np.arange(1000).reshape(-1, 1); tr, va, te = mp.train_val_test_split(X, seed=3)
    assert (len(tr), len(va), len(te)) == (600, 200, 200)
    assert len(set(tr.ravel()) | set(va.ravel()) | set(te.ravel())) == 1000
    assert np.array_equal(tr, mp.train_val_test_split(X, seed=3)[0])
