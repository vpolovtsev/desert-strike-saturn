"""Consumer-visible tooling safety edges; no SDK, GPU or emulator required."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
import wave


ROOT = Path(__file__).resolve().parents[1]


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MediaSafety(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.media = load_tool("media")
        self.media.ROOT = self.root
        (self.root / "assets").mkdir()

    def test_image_cannot_replace_approved_art_before_loading_gpu(self):
        approved = self.root / "assets" / "approved.png"
        approved.write_bytes(b"existing approved source")
        with self.assertRaisesRegex(ValueError, "approved assets"):
            self.media.image(types.SimpleNamespace(output=approved))
        self.assertEqual(approved.read_bytes(), b"existing approved source")

    def test_direct_score_render_cannot_overwrite_approved_audio(self):
        score = load_tool("score")
        score.repo = self.root
        approved = self.root / "assets" / "02-last-light.wav"
        approved.write_bytes(b"approved soundtrack")
        with self.assertRaisesRegex(ValueError, "approved audio"):
            score.compose(0, score.songs[0], approved.parent)
        self.assertEqual(approved.read_bytes(), b"approved soundtrack")

    def test_local_proposal_cannot_overwrite_project_source(self):
        local = load_tool("local_patch")
        source = self.root / "game.c"
        source.write_text("approved source", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "build/candidates"):
            local.propose(self.root, ["game.c"], "change source", source, 1)
        self.assertEqual(source.read_text(encoding="utf-8"), "approved source")

    def test_audit_rejects_playable_but_non_red_book_audio(self):
        sizes = {"title.pic": 72192, "mesa.pic": 72192, "vault.pic": 72192, "fen.pic": 72192,
                 "union.spr": 46080, "court.spr": 46080, "choir.spr": 46080,
                 "buildings.spr": 48384, "ground.spr": 12288}
        (self.root / "saturn-dev.json").write_text(
            json.dumps({"assets": {"assets/" + name: size for name, size in sizes.items()},
                        "tracks": ["02-off-rate", "03-valid"]}),
            encoding="utf-8")
        for name, size in sizes.items():
            (self.root / "assets" / name).write_bytes(bytes(size))
        music = self.root / "assets" / "music"
        music.mkdir()
        for index, track in enumerate(("02-off-rate", "03-valid")):
            with wave.open(str(music / (track + ".wav")), "wb") as wav:
                wav.setparams((2, 2, 48000 if index == 0 else 44100, 0, "NONE", "PCM"))
                wav.writeframes(bytes(588 * 4))
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            self.assertEqual(self.media.audit(), 1)
        reports = [json.loads(line) for line in captured.getvalue().splitlines() if line.startswith("{")]
        self.assertFalse(reports[0]["red_book_valid"])
        self.assertEqual(reports[0]["sample_rate"], 48000)

    def test_truncated_pcm_is_not_reported_as_valid(self):
        path = self.root / "truncated.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setparams((2, 2, 44100, 0, "NONE", "PCM"))
            wav.writeframes(bytes(588 * 4))
        data = path.read_bytes()
        path.write_bytes(data[:-2])
        with self.assertRaisesRegex(ValueError, "frame alignment"):
            self.media.wav_report(path)


class UsageAccounting(unittest.TestCase):
    def test_worker_files_are_not_double_counted_and_maintenance_is_included(self):
        usage = load_tool("usage")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            session = root / "main.jsonl"
            workers = root / "main"
            workers.mkdir()
            header = {"type": "session", "id": "session"}
            message = {"type": "message", "id": "reply", "message": {
                "role": "assistant", "provider": "ollama", "model": "qwen3-coder:30b",
                "usage": {"input": 10, "output": 3, "totalTokens": 13, "cost": {"total": 0}}}}
            maintenance = {"type": "model_usage", "id": "probe", "purpose": "task-completion-probe",
                           "provider": "openai-codex", "model": "gpt-6-luna",
                           "usage": {"input": 2, "output": 1, "cacheRead": 8, "totalTokens": 11,
                                     "cost": {"total": 0.25}}}
            session.write_text(json.dumps({"type": "title", "title": "Recorded task"}) + "\n" +
                               json.dumps(header) + "\n" + json.dumps(maintenance) + "\n", encoding="utf-8")
            worker = workers / "worker.jsonl"
            worker.write_text("\n".join(map(json.dumps, [header, message, message])) + "\n", encoding="utf-8")
            (workers / "changes.jsonl").write_text('{"type":"change"}\n', encoding="utf-8")
            result = usage.summarize([session, worker], include_workers=True)
            self.assertEqual(result["models"]["ollama/qwen3-coder:30b"]["requests"], 1)
            cloud = result["models"]["openai-codex/gpt-6-luna"]
            self.assertEqual((cloud["requests"], cloud["cacheRead"], cloud["recorded_cost_usd"]), (1, 8, 0.25))


if __name__ == "__main__":
    unittest.main()
