"""Gera o manifesto loja.json de um Release e seleciona pre-releases antigas para apagar."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

CANAIS = ("teste", "estavel")


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def gerar_manifesto(nome, versao, canal, arquivos, package_id, executavel, web_url, icone=None):
    if canal not in CANAIS:
        raise ValueError(f"canal invalido: {canal!r} (use 'teste' ou 'estavel')")
    manifesto = {"nome": nome, "versao": versao, "canal": canal}
    for arquivo in arquivos:
        caminho = Path(arquivo)
        n = caminho.name.lower()
        sha = _sha256(caminho)
        if n.endswith(".apk"):
            if "android" in manifesto:
                raise ValueError("mais de um arquivo .apk")
            if not package_id:
                raise ValueError("arquivo .apk exige package_id")
            manifesto["android"] = {"packageId": package_id, "arquivo": caminho.name, "sha256": sha}
        elif n.endswith("-setup.exe") or n.endswith(".msi"):
            if "windows" in manifesto:
                raise ValueError("mais de um arquivo do Windows")
            manifesto["windows"] = {"tipo": "instalador", "arquivo": caminho.name, "sha256": sha}
        elif n.endswith("-windows.zip"):
            if "windows" in manifesto:
                raise ValueError("mais de um arquivo do Windows")
            if not executavel:
                raise ValueError("zip do Windows exige executavel")
            manifesto["windows"] = {"tipo": "zip", "arquivo": caminho.name, "sha256": sha,
                                    "executavel": executavel}
        else:
            raise ValueError(f"arquivo nao reconhecido: {caminho.name}")
    if icone:
        manifesto["icone"] = icone
    if web_url:
        manifesto["web"] = {"url": web_url}
    return manifesto


def selecionar_para_apagar(releases, manter=10):
    candidatas = [r for r in releases if r.get("prerelease") and str(r.get("tag", "")).startswith("dev-")]
    candidatas.sort(key=lambda r: r["criado"], reverse=True)
    return [r["tag"] for r in candidatas[manter:]]


def _main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limpar", metavar="RELEASES_JSON")
    p.add_argument("--nome")
    p.add_argument("--versao")
    p.add_argument("--canal")
    p.add_argument("--saida")
    p.add_argument("--package-id")
    p.add_argument("--executavel")
    p.add_argument("--web-url")
    p.add_argument("--icone")
    p.add_argument("arquivos", nargs="*")
    a = p.parse_args(argv)

    if a.limpar:
        with open(a.limpar, encoding="utf-8-sig") as f:
            releases = json.load(f)
        for tag in selecionar_para_apagar(releases):
            print(tag)
        return 0

    for obrigatorio in ("nome", "versao", "canal", "saida"):
        if not getattr(a, obrigatorio):
            p.error(f"--{obrigatorio} e obrigatorio")
    manifesto = gerar_manifesto(a.nome, a.versao, a.canal, a.arquivos, a.package_id,
                                a.executavel, a.web_url, a.icone)
    with open(a.saida, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
        print(f"erro: {e}", file=sys.stderr)
        sys.exit(1)
