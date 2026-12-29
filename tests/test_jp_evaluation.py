"""Synthetic regressions for shared JP alignment and scoring; no corpora required."""
import io,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from baseline.paths import ROOT
from evaluation import jp_evalb,jp_preprocessing
from score import DevEvaluator,pos_score,preprocess,score_files,score_trees
from spmrl_data import HEADER
from stanza.models.constituency import parser_training
from stanza.models.constituency.tree_reader import read_trees
from stanza.server.parser_eval import ParseResult,ScoredTree

def trees(text):return read_trees(text,use_tqdm=False)

class JointEvaluationTest(unittest.TestCase):
    def test_identical_trees(self):
        gold = trees("(TOP (S (NP (N a) (N b)) (VP (V c))))")
        scores, alignment, per_tree = score_trees(gold, gold)
        self.assertTrue(all(value["f1"] == 1.0 for value in scores.values()))
        self.assertEqual(alignment["tokens"][1]["gold"], [1, 2])
        self.assertEqual(per_tree, [1.0])

    def test_final_token_split(self):
        gold = trees("(TOP (S (NP (N ab))))")
        system = trees("(TOP (S (NP (N a) (N b))))")
        scores, alignment, _ = score_trees(gold, system)
        self.assertEqual(scores["sentence"]["f1"], 1.0)
        self.assertEqual(scores["token"]["f1"], 0.0)
        self.assertEqual(scores["pos"]["f1"], 0.0)
        self.assertEqual(scores["constituency"]["f1"], 1.0)
        self.assertEqual(alignment["tokens"][0]["gold"], [0, 1])
        self.assertEqual(alignment["tokens"][0]["system"], [0, 2])

    def test_sentence_split_and_merge(self):
        gold = trees("(TOP (S (NP (N a) (N b)) (VP (V c) (N d))))")
        system = trees("(TOP (S (NP (N a) (N b)))) (TOP (S (VP (V c) (N d))))")
        for reference, predicted in ((gold, system), (system, gold)):
            scores, _, _ = score_trees(reference, predicted)
            self.assertEqual(scores["sentence"]["f1"], 0.0)
            self.assertEqual(scores["token"]["f1"], 1.0)
            self.assertEqual(scores["pos"]["f1"], 1.0)
            self.assertEqual(scores["constituency"]["matched"], 2)
            self.assertAlmostEqual(scores["constituency"]["f1"], 4 / 7)

    def test_alignment_keeps_following_match(self):
        scores, alignment = preprocess([["ab", "c"], ["d"]], [["a", "b", "c"], ["d"]])
        self.assertEqual(scores["token"]["matched"], 2)
        self.assertEqual(scores["sentence"]["matched"], 2)
        self.assertEqual(alignment["tokens"][-1]["gold"], [2, 3])
        self.assertEqual(alignment["tokens"][-1]["system"], [3, 4])

    def test_pos_is_aligned_by_terminal(self):
        gold = trees("(TOP (S (N a) (V a) (. .)))")
        system = trees("(TOP (S (V a) (N a) (. .)))")
        scores, _, _ = score_trees(gold, system)
        self.assertEqual(scores["pos"]["matched"], 1)
        self.assertAlmostEqual(scores["pos"]["f1"], 1 / 3)

    def test_mismatched_text_rejected(self):
        with self.assertRaises(jp_preprocessing.UDError):
            preprocess([["ab"]], [["ac"]])

    def test_pos_training_scorer(self):
        gold = "1\ta\t_\t_\tN\t_\t0\troot\t_\t_\n\n"
        system = "1\ta\t_\t_\tV\t_\t0\troot\t_\t_\n\n"
        self.assertEqual(pos_score(io.StringIO(system), io.StringIO(gold), verbose=False), (0, 0, 0))

    def test_dev_evaluator_uses_jp_brackets(self):
        self.assertIs(parser_training.EvaluateParser, DevEvaluator)
        gold = trees("(TOP (S (NP (N a)) (VP (V b))))")[0]
        system = trees("(TOP (S (NP (N a)) (AP (V b))))")[0]
        result = ParseResult(gold, [ScoredTree(system, None)], None, None)
        response = DevEvaluator().process([result])
        self.assertAlmostEqual(response.f1, 100 * 2 / 3)
        self.assertEqual(response.treeF1, [response.f1])

    def test_export_preserves_passages(self):
        def document(tags):
            lines = [HEADER]
            for index, tag in enumerate(tags, 1):
                lines.extend([f"# newdoc id = passage-{index}", f"# sent_id = sentence-{index}",
                              "# text = a", "\t".join(["1", "a", "_", "_", tag, "_", "_", "_", "_",
                                                        "StartChar=0|EndChar=1", "(TOP (S (" + tag, ")))"]), ""])
            return "\n".join(lines) + "\n"
    
        with TemporaryDirectory() as directory:
            gold = Path(directory) / "gold.conllup"
            system = Path(directory) / "system.conllup"
            trace = Path(directory) / "alignment.jsonl"
            gold.write_text(document(["N", "N"]), encoding="utf-8")
            system.write_text(document(["N", "V"]), encoding="utf-8")
            scores = score_files(gold, system, trace)
            self.assertEqual(scores["pos"]["f1"], 0.5)
            self.assertEqual(scores["constituency"]["f1"], 1.0)
            original_trace = trace.read_text(encoding="utf-8")
            records = [json.loads(line) for line in original_trace.splitlines()]
            self.assertEqual([item["document"] for item in records], ["passage-1", "passage-2"])
            self.assertTrue(all(item["tokens"][0]["gold"] == [0, 1] for item in records))
            system.write_text(document(["N", "V"]).replace("1\ta\t", "1\tb\t"), encoding="utf-8")
            with self.assertRaises(ValueError):
                score_files(gold, system, trace)
            self.assertEqual(trace.read_text(encoding="utf-8"), original_trace)

    def test_duplicate_brackets_match_once_per_counterpart(self):
        duplicate = ("NP", 0, 1)
        self.assertEqual(jp_evalb.cal_bracket([duplicate], [duplicate, duplicate])[0], 1)
        self.assertEqual(jp_evalb.cal_bracket([duplicate, duplicate], [duplicate, duplicate])[0], 2)

    def test_native_label_and_duplicate_policy(self):
        gold = trees("(TOP (S (NP-SBJ (NP (N a))) (VP (V b))))")
        scores, _, _ = score_trees(gold, gold)
        # Function suffixes are normalized, while duplicate constituents remain distinct.
        self.assertEqual(scores["constituency"]["gold"], 4)
        self.assertEqual(scores["constituency"]["matched"], 4)
        self.assertEqual(scores["constituency"]["f1"], 1.0)
