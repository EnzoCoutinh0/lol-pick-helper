"""Configuração comum dos testes: pasta de dados temporária e a raiz do projeto no caminho."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# core.data_dir() usa %APPDATA%: os testes nunca tocam nos dados de verdade
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="lolpick-testes-")
