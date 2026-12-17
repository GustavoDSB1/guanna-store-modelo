import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from gerar_loja_json import gerar_manifesto, selecionar_para_apagar

SCRIPT = Path(__file__).parent / "gerar_loja_json.py"


def test_classifica_apk_e_zip(tmp_path):
    apk = tmp_path / "app-1.0.0+5-android.apk"; apk.write_bytes(b"a")
    z = tmp_path / "app-1.0.0+5-windows.zip"; z.write_bytes(b"b")
    m = gerar_manifesto("App", "1.0.0+5", "teste", [str(apk), str(z)], "com.x.app", "app.exe", None)
    assert m["android"] == {"packageId": "com.x.app", "arquivo": apk.name,
                            "sha256": hashlib.sha256(b"a").hexdigest()}
    assert m["windows"]["tipo"] == "zip" and m["windows"]["executavel"] == "app.exe"
    assert m["windows"]["arquivo"] == z.name
    assert m["windows"]["sha256"] == hashlib.sha256(b"b").hexdigest()
    assert m["nome"] == "App" and m["versao"] == "1.0.0+5" and m["canal"] == "teste"


def test_instalador_windows(tmp_path):
    for nome in ("App-setup.exe", "App.msi"):
        f = tmp_path / nome; f.write_bytes(b"x")
        m = gerar_manifesto("App", "1.0.0+1", "estavel", [str(f)], None, None, None)
        assert m["windows"]["tipo"] == "instalador"
        assert "executavel" not in m["windows"]


def test_canal_invalido_falha():
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "beta", [], None, None, None)


def test_apk_sem_package_id_falha(tmp_path):
    apk = tmp_path / "app-android.apk"; apk.write_bytes(b"a")
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "teste", [str(apk)], None, None, None)


def test_zip_sem_executavel_falha(tmp_path):
    z = tmp_path / "app-windows.zip"; z.write_bytes(b"b")
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "teste", [str(z)], None, None, None)


def test_arquivo_desconhecido_falha(tmp_path):
    f = tmp_path / "leiame.txt"; f.write_bytes(b"b")
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "teste", [str(f)], None, None, None)


def test_icone_ausente_por_padrao_e_presente_quando_passado():
    assert "icone" not in gerar_manifesto("A", "1.0.0+1", "teste", [], None, None, None)
    m = gerar_manifesto("A", "1.0.0+1", "teste", [], None, None, None, "icon.png")
    assert m["icone"] == "icon.png"


def test_dois_apks_falha(tmp_path):
    a = tmp_path / "a-android.apk"; a.write_bytes(b"1")
    b = tmp_path / "b-android.apk"; b.write_bytes(b"2")
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "teste", [str(a), str(b)], "com.x", None, None)


def test_dois_arquivos_windows_falha(tmp_path):
    a = tmp_path / "A.msi"; a.write_bytes(b"1")
    b = tmp_path / "A-windows.zip"; b.write_bytes(b"2")
    with pytest.raises(ValueError):
        gerar_manifesto("A", "1.0.0+1", "teste", [str(a), str(b)], None, "a.exe", None)


def test_web_sem_arquivos():
    assert gerar_manifesto("Site", "1.0.0+2", "estavel", [], None, None, "https://x.pages.dev")["web"] == {"url": "https://x.pages.dev"}


def test_limpeza_nunca_apaga_estavel_nem_as_10_mais_novas():
    rels = [{"tag": f"dev-{i}", "prerelease": True, "criado": f"2026-01-{i:02d}T00:00:00Z"} for i in range(1, 15)]
    rels.append({"tag": "v1.0.0", "prerelease": False, "criado": "2026-01-01T00:00:00Z"})
    assert sorted(selecionar_para_apagar(rels)) == ["dev-1", "dev-2", "dev-3", "dev-4"]


def test_limpeza_ignora_prerelease_fora_do_padrao_dev():
    rels = [{"tag": "rc-1", "prerelease": True, "criado": "2026-01-01T00:00:00Z"},
            {"tag": "dev-1", "prerelease": False, "criado": "2026-01-01T00:00:00Z"}]
    assert selecionar_para_apagar(rels, manter=0) == []


def test_cli_gera_arquivo_e_limpar(tmp_path):
    apk = tmp_path / "app-android.apk"; apk.write_bytes(b"a")
    saida = tmp_path / "loja.json"
    r = subprocess.run([sys.executable, str(SCRIPT), "--nome", "Ação", "--versao", "1.0.0+3",
                        "--canal", "teste", "--saida", str(saida), "--package-id", "com.x.app",
                        str(apk)], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout == ""
    raw = saida.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "Ação" in raw.decode("utf-8")
    assert json.loads(raw)["android"]["packageId"] == "com.x.app"

    rels = [{"tag": f"dev-{i}", "prerelease": True, "criado": f"2026-01-{i:02d}T00:00:00Z"} for i in range(1, 13)]
    rj = tmp_path / "releases.json"; rj.write_text(json.dumps(rels), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "--limpar", str(rj)], capture_output=True, text=True)
    assert r.returncode == 0
    assert sorted(r.stdout.splitlines()) == ["dev-1", "dev-2"]


def test_cli_erro_vai_para_stderr(tmp_path):
    saida = tmp_path / "loja.json"
    r = subprocess.run([sys.executable, str(SCRIPT), "--nome", "A", "--versao", "1.0.0+1",
                        "--canal", "beta", "--saida", str(saida)], capture_output=True, text=True)
    assert r.returncode != 0 and r.stdout == "" and r.stderr
    assert not saida.exists()
