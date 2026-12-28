"""Transforma o inglês em IPA e na leitura em português, a partir do dicionário CMU (inglês americano).

A sílaba forte sai em MAIÚSCULAS: water -> UÓ-dâr. Mudanças à mão ficam em TROCAS e FRACAS.
"""
import re

import cmudict

CMU = cmudict.dict()
# Palavras com mais de uma pronúncia ou que faltam no dicionário.
TROCAS = {k: v.split() for k, v in {
    "live": "L IH1 V", "read": "R IY1 D", "excuse": "IH0 K S K Y UW1 Z", "perfect": "P ER1 F IH0 K T",
    "minute": "M IH1 N AH0 T", "our": "AW1 ER0", "house": "HH AW1 S", "check-in": "CH EH1 K IH2 N",
    "vegetables": "V EH1 JH T AH0 B AH0 L Z", "vegetable": "V EH1 JH T AH0 B AH0 L",
    "comfortable": "K AH1 M F T ER0 B AH0 L", "são": "S AW1", "paulo": "P AW1 L OW0", "ana": "AE1 N AH0",
    "interesting": "IH1 N T R AH0 S T IH0 NG", "wednesday": "W EH1 N Z D EY2", "often": "AO1 F AH0 N",
    "305": "TH R IY1 OW1 F AY1 V", "911": "N AY1 N W AH1 N W AH1 N", "clothes": "K L OW1 Z", "tofu": "T OW1 F UW0",
    "rio": "R IY1 OW0", "silva": "S IH1 L V AH0", "sandwich": "S AE1 N W IH0 CH", "hi": "HH AY1", "sim": "S IH1 M",
    "a": "AH0", "the": "DH AH0", "with": "W IH1 DH", "was": "W AH1 Z", "what": "W AH1 T", "because": "B IH0 K AH1 Z",
    "when": "W EH1 N", "where": "W EH1 R", "which": "W IH1 CH", "why": "W AY1", "while": "W AY1 L", "white": "W AY1 T",
    "what's": "W AH1 T S", "wheel": "W IY1 L", "forty": "F AO1 R T IY0", "wanna": "W AA1 N AH0", "gonna": "G AH1 N AH0",
    "again": "AH0 G EH1 N", "hippo": "HH IH1 P OW0", "suitcase": "S UW1 T K EY2 S", "new": "N UW1", "news": "N UW1 Z",
    "tuesday": "T UW1 Z D EY2", "student": "S T UW1 D AH0 N T", "id": "AY1 D IY1", "loose": "L UW1 S", "lose": "L UW1 Z",
    "use": "Y UW1 Z", "library": "L AY1 B R EH2 R IY0", "vegetarian": "V EH2 JH AH0 T EH1 R IY0 AH0 N",
    "thirty": "TH ER1 T IY0", "sometimes": "S AH1 M T AY2 M Z", "email": "IY1 M EY2 L", "emails": "IY1 M EY2 L Z",
    "engineer": "EH2 N JH AH0 N IH1 R", "thirteen": "TH ER2 T IY1 N", "fourteen": "F AO2 R T IY1 N",
    "fifteen": "F IH2 F T IY1 N", "seventeen": "S EH2 V AH0 N T IY1 N", "eighteen": "EY2 T IY1 N", "nineteen": "N AY2 N T IY1 N",
    "ninety": "N AY1 N T IY0", "sixteen": "S IH2 K S T IY1 N", "bought": "B AO1 T", "cost": "K AO1 S T",
    "costs": "K AO1 S T S", "boss": "B AO1 S", "dogs": "D AO1 G Z", "crosswalk": "K R AO1 S W AO2 K",
    "arrive": "AH0 R AY1 V", "camera": "K AE1 M R AH0", "yours": "Y AO1 R Z", "downtown": "D AW2 N T AW1 N",
    "round-trip": "R AW2 N D T R IH1 P", "law": "L AO1", "close": "K L OW1 S", "mr": "M IH1 S T ER0", "t-shirt": "T IY1 SH ER2 T", "wi-fi": "W AY1 F AY2", "n": "EH1 N", "caught": "K AO1 T",
    "costume": "K AA1 S T UW0 M", "coffee": "K AO1 F IY0", "water": "W AO1 T ER0", "your": "Y AO1 R", "you're": "Y AO1 R",
    "favorite": "F EY1 V R AH0 T", "salmon": "S AE1 M AH0 N", "for": "F AO1 R", "to": "T UW1", "and": "AE1 N D",
    "tomorrow": "T AH0 M AA1 R OW0", "sorry": "S AA1 R IY0", "family": "F AE1 M L IY0", "every": "EH1 V R IY0",
    "actually": "AE1 K CH AH0 W AH0 L IY0", "eventually": "IH0 V EH1 N CH AH0 W AH0 L IY0", "usually": "Y UW1 ZH AH0 W AH0 L IY0",
}.items()}
# No meio da frase, estas palavras perdem a força.
FRACAS = {k: v.split() for k, v in {
    "and": "AH0 N D", "to": "T AH0", "for": "F ER0", "of": "AH0 V", "at": "AH0 T", "than": "DH AH0 N", "an": "AH0 N",
    "your": "Y ER0", "as": "AH0 Z", "from": "F R AH0 M", "can": "K AH0 N",
}.items()}
IPA = dict(AA="ɑ", AE="æ", AO="ɔ", AW="aʊ", AY="aɪ", EH="ɛ", EY="eɪ", IH="ɪ", IY="i", OW="oʊ", OY="ɔɪ", UH="ʊ", UW="u",
           CH="tʃ", DH="ð", HH="h", JH="dʒ", NG="ŋ", R="r", SH="ʃ", TH="θ", Y="j", ZH="ʒ")
SOM = dict(AA="á", AE="é", AO="ó", AW="au", AY="ai", EH="é", EY="ei", IH="i", OW="ou", OY="ói", UH="u", AH="â", ER="âr",
           CH="tch", DH="dh", HH="rr", JH="dj", NG="ng", SH="x", TH="th", W="u", Y="i", ZH="j")
COMECO = {tuple(x.split()) for x in """P R|T R|K R|B R|D R|G R|F R|TH R|SH R|P L|K L|B L|G L|F L|S L|S P|S T|S K|S M|S N
G W|S W|T W|K W|D W|S P R|S T R|S K R|S P L|S K W|K Y|P Y|B Y|F Y|M Y|HH Y|V Y""".replace("\n", "|").split("|")}


def fones(palavra, no_meio=False, antes_de_vogal=False):
    p = palavra.lower().replace("’", "'")
    if p == "the" and antes_de_vogal:
        return ["DH", "IY0"]
    if no_meio and p in FRACAS:
        return FRACAS[p]
    if p in TROCAS:
        return TROCAS[p]
    if p in CMU:
        return CMU[p][0]
    raise SystemExit(f"sem pronúncia: {palavra}")


def silabas(fs):
    """Divide em sílabas, deixando o máximo de consoantes no começo de cada uma."""
    vogais = [i for i, f in enumerate(fs) if f[-1].isdigit()]
    if not vogais:
        return [fs]
    cortes = [0]
    for a, b in zip(vogais, vogais[1:]):
        meio = fs[a + 1:b]
        n = next((n for n in range(len(meio) + 1)
                  if len(meio) - n == 0 or (len(meio) - n == 1 and meio[n] != "NG") or tuple(meio[n:]) in COMECO))
        cortes.append(a + 1 + n)
    return [fs[i:j] for i, j in zip(cortes, cortes[1:] + [len(fs)])]


def ipa_palavra(fs):
    sils, saida = silabas(fs), ""
    for s in sils:
        forca = next((f[-1] for f in s if f[-1].isdigit()), "0")
        if len(sils) > 1:
            saida += {"1": "ˈ", "2": "ˌ"}.get(forca, "")
        for f in s:
            b = f.rstrip("012")
            if b == "AH":
                saida += "ə" if f[-1] == "0" else "ʌ"
            elif b == "ER":
                saida += "ər" if f[-1] == "0" else "ɜr"
            elif b in ("IY", "UW") and f[-1] != "0":
                saida += IPA[b] + "ː"
            else:
                saida += IPA.get(b, b.lower())
    return saida


def som_palavra(fs):
    # Entre vogais, antes de sílaba fraca, o "t" americano soa como um "d" rápido.
    fs = ["D" if f == "T" and 0 < i < len(fs) - 1 and (fs[i - 1][-1].isdigit() or fs[i - 1] == "R") and fs[i + 1][-1] == "0"
          else f for i, f in enumerate(fs)]
    sils, saida = silabas(fs), []
    for s in sils:
        t = ""
        for i, f in enumerate(s):
            b, prox = f.rstrip("012"), s[i + 1].rstrip("012") if i + 1 < len(s) else ""
            if b in ("IY", "UW"):
                longo = f[-1] != "0" and prox != "R"
                t += {"IY": "i", "UW": "u"}[b] * (2 if longo else 1)
            elif b == "G":
                t += "gu" if prox[:1] in ("I", "E", "Y") and prox != "ER" else "g"
            elif b in ("T", "D") and prox in ("IH", "IY", "Y"):
                t += b.lower() + "’"
            else:
                t += SOM.get(b, b.lower())
        forte = len(sils) > 1 and any(f[-1] == "1" for f in s)
        saida.append(t.upper() if forte else t)
    return "-".join(saida)


def palavras_do(texto):
    return re.findall(r"\w+", texto)


def le(texto):
    """'How are you?' -> ('haʊ ɑr juː', 'rrau ár iuu?')."""
    pedacos = re.findall(r"[A-Za-zÀ-ÿ0-9'’\-]+|[^\w\s'’\-]+", texto)
    palavras = [i for i, p in enumerate(pedacos) if re.match(r"[\wÀ-ÿ]", p)]
    ipa, som = [], []
    for i, p in enumerate(pedacos):
        if i not in palavras:
            som[-1] += p
            continue
        depois = pedacos[i + 1] if i + 1 < len(pedacos) else "."
        segue = i + 1 in palavras
        vogal = segue and fones(depois)[0][-1].isdigit()
        fs = fones(p, no_meio=segue and len(palavras) > 1, antes_de_vogal=vogal)
        if p == "A" and not segue:  # a letra A
            fs = ["EY1"]
        if p == "read" and "wrote" in palavras_do(texto):  # o passado se escreve igual e soa "red"
            fs = ["R", "EH1", "D"]
        ipa.append(ipa_palavra(fs))
        som.append(som_palavra(fs))
    return " ".join(ipa), " ".join(som)
