from types import SimpleNamespace

import pytest

from wimcg.storage import HuggingFaceStorage


class FakeApi:
    def __init__(self, files, tree=(), lfs=()):
        self.files, self.tree, self.lfs, self.commits = files, tree, lfs, []

    def list_repo_files(self, repo_id, repo_type, revision):
        return self.files

    def create_commit(self, repo_id, repo_type, revision, operations, commit_message):
        self.commits.append(operations)

    def list_repo_tree(self, *args, **kwargs):
        return self.tree

    def list_lfs_files(self, *args, **kwargs):
        return self.lfs


def _store(api) -> HuggingFaceStorage:
    store = HuggingFaceStorage.__new__(HuggingFaceStorage)
    store.repo_id, store.revision, store.api = "u/r", "main", api
    store._http = SimpleNamespace(read=lambda key: b"remote")
    store._pending, store._deleted = {}, set()
    return store


def test_hf_delete_hides_the_folder_and_goes_in_one_commit():
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete

    api = FakeApi(["parquet/old/2015.parquet", "json/old/manifest.json", "json/catalog.json"])
    store = _store(api)
    store.write("parquet/old/2016.parquet", b"x")
    store.delete("parquet/old/")
    store.delete("json/missing/")  # não existe: ignorado
    assert store.read("parquet/old/2015.parquet") is None and store.read("json/catalog.json") == b"remote"
    store.write("json/catalog.json", b"new")
    store.commit("remove old")
    (ops,) = api.commits
    assert [type(o) for o in ops] == [CommitOperationDelete, CommitOperationAdd]
    assert ops[0].path_in_repo == "parquet/old/" and ops[0].is_folder and ops[1].path_in_repo == "json/catalog.json"


def test_hf_orphans_are_files_no_current_path_uses():
    lfs = lambda sha: SimpleNamespace(sha256=sha)
    tree = [SimpleNamespace(path="a.parquet", lfs=lfs("1")), SimpleNamespace(path="b.json", lfs=None)]
    files = [SimpleNamespace(file_oid="1", size=10), SimpleNamespace(file_oid="2", size=20)]
    assert [f.file_oid for f in _store(FakeApi([], tree, files)).orphan_large_files()] == ["2"]
    # Sem nenhum arquivo em uso, a listagem está errada: não devolve tudo como órfão.
    with pytest.raises(RuntimeError):
        _store(FakeApi([], [tree[1]], files)).orphan_large_files()
