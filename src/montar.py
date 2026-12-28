"""Junta as listas, pagina.html, audio/*.mp3 e fotos/ em um único index.html que funciona sem internet.

    pip install cmudict
    python src/montar.py
"""
import base64
import hashlib
import json
import re
from pathlib import Path

from pronuncia import fones, ipa_palavra, le as pronuncia, som_palavra

AQUI = Path(__file__).resolve().parent
SEM_LENTO = "vwg"  # palavras e gramática: a página toca o normal mais devagar


def linhas(arquivo):
    for l in (AQUI / arquivo).read_text("utf8").splitlines():
        if l and l[:2] != "# ":
            yield l


def chave(en):
    return re.sub(r"[^\w' -]", "", en).strip().lower()


class Falas:
    """Guarda cada frase uma vez. O id vem do texto: mudar a ordem das listas não troca os áudios nem o progresso."""

    def __init__(self):
        self.todas, self.por_texto, self.palavras = {}, {}, {}
        self.significado, self.so_na_frase = {}, {}

    def nova(self, tipo, en, pt, nota=""):
        i = f"{tipo}-{hashlib.sha1(en.encode()).hexdigest()[:7]}"
        ipa, som = pronuncia(en)
        self.todas[i] = {"id": i, "t": en, "ipa": ipa, "som": som, "pt": pt, "nota": nota}
        if tipo != "a":  # a voz da outra pessoa não serve para o resto
            self.por_texto.setdefault(chave(en), i)
        return i

    def usa(self, tipo, en, pt, nota=""):
        return self.por_texto.get(chave(en)) or self.nova(tipo, en, pt, nota)

    def palavra(self, w):
        """Id do áudio de uma palavra solta."""
        if chave(w) in self.por_texto:
            return self.por_texto[chave(w)]
        i = "w-" + re.sub(r"\W", "_", w.lower())
        self.palavras[i] = w
        return i

    def poe_cards(self):
        faltam = set()
        for f in self.todas.values():
            ws = list(dict.fromkeys(re.findall(r"[\wÀ-ÿ'\-]+", f["t"])))
            if len(ws) < 2 or re.fullmatch(r"[a-z]+, \w+, \w+", f["t"]):
                continue
            cards = []
            for w in ws:
                w = w if re.match(r"I\b|[A-Z]{2}", w) or w in NOMES else w.lower()
                sig = self.so_na_frase.get((f["t"], w.lower())) or self.significado.get(w.lower())
                if not sig:
                    faltam.add(w)
                    continue
                fs = fones(w)
                cards.append([w, ipa_palavra(fs), sig, self.palavra(w), som_palavra(fs)])
            f["forma"] = cards
        if faltam:
            raise SystemExit("faltam em palavras.txt: " + " ".join(sorted(faltam)))


NOMES = set("""Ana Mike Smith Silva Brazil Brazilian Canada London Rio Rome Romans York English Portuguese Paulo São Main SIM ID
Monday Tuesday Wednesday Thursday Friday Saturday Sunday Wi-Fi N May Facebook""".split())


def le_temas(arquivo, tipo, falas):
    temas = []
    for l in linhas(arquivo):
        if l[0] == "@":
            i, pt, en = l[1:].split("|")
            temas.append({"id": i, "pt": pt, "en": en, "frases": []})
            continue
        en, pt, nota = l.lstrip("*").split("|")
        i = falas.nova(tipo, en, pt, nota)
        if l[0] == "*":
            falas.todas[i]["ess"] = 1
        temas[-1]["frases"].append(i)
        if " " not in en:
            falas.significado.setdefault(en.lower(), pt)
    return temas


def le_situacoes(falas):
    cenas, passo = [], None
    for l in linhas("situacoes.txt"):
        if l[0] == "@":
            i, pt, en, texto = l[1:].split("|")
            cenas.append({"id": i, "pt": pt, "en": en, "texto": texto, "passos": {}})
        elif l[0] == "#":
            passo = cenas[-1]["passos"][l[1:]] = {"fala": None, "respostas": []}
        elif l[0] == ">":
            passo["fala"] = falas.nova("a", *l[2:].split("|"))
        else:
            en, pt, destino = l[2:].split("|")
            passo["respostas"].append([falas.usa("s", en, pt), destino, int(l[0] == "-")])
    for c in cenas:
        alvos = {d for p in c["passos"].values() for _, d, serve in p["respostas"] if serve}
        if alvos | {"1"} != set(c["passos"]):
            raise SystemExit(f"passos soltos em {c['id']}: {alvos ^ set(c['passos'])}")
    return cenas


def le_historias(falas):
    historias, vez = [], 0
    for l in linhas("historias.txt"):
        if l[0] == "@":
            i, pt, en, texto = l[1:].split("|")
            historias.append({"id": i, "pt": pt, "en": en, "texto": texto, "tempos": [[], [], []]})
            vez = 0
        else:
            en, pt = l.split("|")
            # "I read" se escreve igual no presente e no passado, mas o som muda.
            historias[-1]["tempos"][vez % 3].append([falas.usa("g", en, pt), pt])
            vez += 1
    return historias


def formas_do_verbo(l):
    base, pas, part, ing, s, obj, pt, opt = l.split("|")
    eu, eupas, elapas, ger, inf, ela = pt.split(",")
    dela, seu = re.sub(r"\bmy\b", "her", obj), re.sub(r"\bmy\b", "your", obj)
    optd, opts = opt.replace("minha lição de casa", "a lição de casa dela"), opt.replace("minha", "sua")
    return [
        ("Presente", f"I {base} {obj}.", f"Eu {eu} {opt}."),
        ("He, she, it: com “s”", f"She {s} {dela}.", f"Ela {ela} {optd}."),
        ("Agora mesmo", f"I'm {ing} {obj}.", f"Estou {ger} {opt}."),
        ("Passado", f"I {pas} {obj}.", f"Eu {eupas} {opt}."),
        ("Já fiz: have + particípio", f"I have already {part} {obj}.", f"Eu já {eupas} {opt}."),
        ("Futuro", f"I will {base} {obj}.", f"{'Vou' if inf != 'ir' else 'Irei'} {inf if inf != 'ir' else ''} {opt}.".replace("  ", " ")),
        ("Plano já decidido", f"I'm going to {base} {obj}.", f"Vou {inf + ' ' if inf != 'ir' else ''}{opt}."),
        ("Não", f"I don't {base} {obj}.", f"Eu não {eu} {opt}."),
        ("Não, no passado", f"I didn't {base} {obj}.", f"Eu não {eupas} {opt}."),
        ("Pergunta", f"Do you {base} {seu}?", f"Você {ela} {opts}?"),
        ("Pergunta no passado", f"Did you {base} {seu}?", f"Você {elapas} {opts}?"),
    ]


def graus(l):
    a, comp, sup, pt, mais, omais = l.split("|")
    return [
        ("Muito", f"Very {a}.", f"Muito {pt}."),
        ("Mais", f"{comp.capitalize()}.", f"{mais.capitalize()}."),
        ("O mais", f"{sup.capitalize()}.", f"{omais.capitalize()}."),
        ("Demais", f"Too {a}.", f"{pt.capitalize()} demais."),
        ("Não", f"Not {a}.", f"Não é {pt}."),
    ]


def le_gramatica(falas):
    """Cada item é ["e", id] para um exemplo ou ["v", id, formas] para um verbo ou adjetivo que abre."""
    classes = []
    for l in linhas("gramatica.txt"):
        if l[0] == "@":
            i, pt, texto = l[1:].split("|")
            classes.append({"id": i, "pt": pt, "texto": texto, "itens": []})
        elif l[0] == ">":
            en, pt, nota = l[2:].split("|")
            i = falas.nova("g", en, pt, nota)
            classes[-1]["itens"].append(["e", i])
        else:
            formas = formas_do_verbo(l[2:]) if l[0] == "v" else graus(l[2:])
            item = ["v", falas.por_texto[l[2:].split("|")[0]], [[n, falas.usa("g", en, pt), pt] for n, en, pt in formas]]
            if l[0] == "v":
                b, pas, part = l[2:].split("|")[:3]
                item.append(f"{b}, {pas}, {part}")
            classes[-1]["itens"].append(item)
    return classes


def le_sons(falas):
    sons = []

    def p(en, pt):
        fs = fones(en)
        return {"t": en, "ipa": ipa_palavra(fs), "som": som_palavra(fs), "pt": pt, "k": falas.palavra(en)}

    for l in linhas("sons.txt"):
        if l[0] == "@":
            i, pt, texto = l[1:].split("|")
            sons.append({"id": i, "pt": pt, "texto": texto, "pares": [], "lista": []})
        elif l[0] == "-":
            en, pt, nota = l[2:].split("|")
            sons[-1]["lista"].append(p(en, pt) | {"nota": nota})
        else:
            a, b, c, d = l.split("|")
            sons[-1]["pares"].append([p(a, b), p(c, d)])
    return sons


def le_mapas(falas):
    mapas = []
    for l in linhas("mapas.txt"):
        i, t, pt, dica, lista = l.split("|")
        fs = fones(t)
        mapas.append({"id": i, "t": t, "som": som_palavra(fs), "pt": pt, "dica": dica,
                      "audio": falas.palavra(t), "itens": [falas.por_texto[p.lower()] for p in lista.split(";")]})
    return mapas


def le_novidades():
    versoes = []
    for l in linhas("novidades.txt"):
        if l[0] == "@":
            versoes.append([*l[1:].split("|"), []])
        else:
            versoes[-1][2].append(l)
    return versoes


def dados():
    falas = Falas()
    d = {"frases": le_temas("frases.txt", "f", falas), "vocab": le_temas("vocabulario.txt", "v", falas)}
    d["cenas"] = le_situacoes(falas)
    d["historias"] = le_historias(falas)
    d["classes"] = le_gramatica(falas)
    for l in linhas("palavras.txt"):
        k, sig = l.rsplit("=", 1)
        if ">" in k:
            falas.so_na_frase[tuple(k.split(">"))] = sig
        else:
            falas.significado[k] = sig
    d["sons"] = le_sons(falas)
    d["mapas"] = le_mapas(falas)
    falas.poe_cards()
    d["fotos"] = {falas.por_texto[k]: f for k, f in json.loads((AQUI / "fotos.json").read_text("utf8")).items()}
    sem = [falas.todas[i]["t"] for m in d["mapas"] for i in m["itens"] if i not in d["fotos"]]
    if sem:
        raise SystemExit(f"mapas sem foto: {sem}")
    d["falas"] = list(falas.todas.values())
    d["versoes"] = le_novidades()
    return d, falas.palavras


def nomes_dos_sons(d, palavras):
    return [f"{n}-{m}" for n in [f["id"] for f in d["falas"]] + list(palavras) for m in ("n" if n[0] in SEM_LENTO else "nl")]


def seguro(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def main():
    d, palavras = dados()

    def b64(p):
        return base64.b64encode((AQUI.parent / p).read_bytes()).decode()

    sons = {n: b64(f"audio/{n}.mp3") for n in nomes_dos_sons(d, palavras)}
    fotos = {f["arquivo"]: b64(f"fotos/{f['arquivo']}") for f in d["fotos"].values()}
    html = (AQUI / "pagina.html").read_text("utf8")
    for k, v in {"__ESS__": str(sum("ess" in f for f in d["falas"])), "__VERSAO__": d["versoes"][0][0],
                 "__DATA__": d["versoes"][0][1][:5], "__DADOS__": seguro(d), "__SONS__": seguro(sons),
                 "__FOTOS__": seguro(fotos)}.items():
        html = html.replace(k, v)
    (AQUI.parent / "index.html").write_text(html, "utf8")
    print(len(d["falas"]), "falas,", len(palavras), "palavras,", len(sons), "áudios,", len(fotos), "fotos,",
          round(len(html) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
