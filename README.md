# Inglês no bolso

App para aprender inglês em português: frases do dia a dia, vocabulário, histórias em presente, passado e futuro, gramática com as formas dos verbos, conversas em que você escolhe a resposta, treino dos sons difíceis para brasileiros, mapas mentais com fotos e uma revisão diária. Tudo com áudio normal e lento, em inglês americano.

**Para usar:** abra a [página publicada](https://1301-frb.github.io/ingles-no-bolso/) no celular e toque em **Instalar no celular**. Também dá para baixar o `index.html`: ele é um arquivo único, com os áudios dentro, e funciona sem internet.

## Mudar ou acrescentar conteúdo

- `src/frases.txt` e `src/vocabulario.txt`: frases e palavras, uma por linha
- `src/situacoes.txt`: as conversas, com as respostas e para onde cada uma leva
- `src/historias.txt`: as histórias, com cada frase nos três tempos
- `src/gramatica.txt`: verbos, adjetivos e exemplos
- `src/sons.txt`: os pares de palavras parecidas e as listas de pronúncia
- `src/mapas.txt`, `src/fotos.json` e `fotos/`: os mapas e as fotos, com autor, origem e licença
- `src/palavras.txt`: o significado de cada palavra em “palavra por palavra”
- `src/novidades.txt`: a versão mostrada no topo e o que mudou
- `src/pronuncia.py`: cria o alfabeto fonético e a leitura em português
- `src/pagina.html`: o visual da página

Depois de mudar:

    pip install cmudict numpy sherpa-onnx==1.12.40
    python src/gerar_audio.py <pasta do kokoro> <pasta do whisper>   # só os áudios que faltam
    python src/montar.py                                             # refaz o index.html

O nome de cada áudio vem do texto da frase, então a ordem das listas pode mudar à vontade.

## Créditos

A voz é sintética, feita com o modelo aberto [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0). A pronúncia escrita parte do [CMU Pronouncing Dictionary](http://www.speech.cs.cmu.edu/cgi-bin/cmudict). As fotos vêm do conjunto [Open Images](https://storage.googleapis.com/openimages/web/index.html), com licença [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), e foram recortadas; os autores estão em `src/fotos.json` e embaixo de cada mapa.
