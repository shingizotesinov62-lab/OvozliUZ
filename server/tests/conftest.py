import sys
import types as pytypes
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Lightweight SDK stubs keep unit tests independent of live provider packages/keys.
google_pkg = pytypes.ModuleType("google")
genai_pkg = pytypes.ModuleType("google.genai")
genai_types = pytypes.ModuleType("google.genai.types")

class _UnusedClient:
    def __init__(self, *args, **kwargs):
        raise AssertionError("Provider SDK should be replaced by each test")

class _GenerateContentConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

class _Tool:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

class _GoogleSearch:
    pass

genai_pkg.Client = _UnusedClient
genai_types.GenerateContentConfig = _GenerateContentConfig
genai_types.Tool = _Tool
genai_types.GoogleSearch = _GoogleSearch
google_pkg.genai = genai_pkg
sys.modules.setdefault("google", google_pkg)
sys.modules.setdefault("google.genai", genai_pkg)
sys.modules.setdefault("google.genai.types", genai_types)

groq_pkg = pytypes.ModuleType("groq")
groq_pkg.Groq = _UnusedClient
sys.modules.setdefault("groq", groq_pkg)
