# LucPlayList

Tocador leve de playlists do YouTube: só o áudio, sem navegador embutido,
sem conta e sem feed. Cole o link da playlist, aperte o play e deixe
tocando em segundo plano gastando pouca memória — a ideia é ficar abaixo
de 200 MB. As barras ao redor do CD reagem ao som que está saindo do PC.

Compatível com Windows 7, 8.1 e superiores.

![LucPlayList](screenshot.png)

Fiz porque procurei um programa assim, simples e leve de verdade, e não
achei.

> **Não pretendo atualizar.** Publico o programa do jeito que está, sem
> promessa de correção ou recurso novo. O código é livre (licença MIT):
> se um dia você quiser uma versão nova, peça a alguma IA para atualizar
> a partir deste código, ou modifique você mesmo do seu jeito.

## Como usar

1. Cole o link de uma playlist do YouTube e clique em **Carregar**
   (ou aperte Enter).
2. Dê dois cliques numa faixa para tocar.
3. **Salvar playlist** guarda o link na lista da esquerda; dois cliques
   nela recarregam a playlist, e o lápis renomeia.

Tem aleatório sem repetir no ciclo, repetir tudo/uma, barra de progresso
com tempo, volume e pulo automático de faixa indisponível.

## Personalizando

Estes arquivos são opcionais e ficam ao lado do executável (ou do
`lucplaylist.py`, ou em `%LOCALAPPDATA%\LucPlayList\`):

- **Aviso sonoro:** quer um som avisando quando uma música está
  indisponível e o programa vai pular para a próxima? Largue um arquivo
  de áudio MP3 chamado **`aviso_pulando.mp3`** nessa pasta. Ele toca o
  aviso e pula em seguida. Sem o arquivo, pula direto, em silêncio.
- **Imagem do disco:** a arte do selo do CD é o arquivo **`DiscImg.png`**
  (512×512). Troque por qualquer imagem quadrada com esse nome que o
  programa recorta em círculo. Sem ela, o selo fica roxo.
- **Ícone:** `icone.ico` é o ícone da janela.

As playlists salvas ficam em `%LOCALAPPDATA%\LucPlayList\playlists.json`.

## Rodando pelo código

Requer Python 3.8+ (no Windows 7, use o Python 3.8) e o
[VLC](https://www.videolan.org/) instalado, de 32 ou 64 bits igual ao
do Python.

```
pip install PyQt5 python-vlc yt-dlp
python lucplaylist.py
```

Opcional, para as barras seguirem o som real (sem isso elas usam uma
animação): `pip install pyaudiowpatch numpy`

## Compilando o .exe

No Windows, o jeito fácil é rodar o **`compilar.bat`** que vem junto:
ele instala o que precisa e gera o programa na pasta `dist\LucPlayList`.

Na mão, os comandos são estes:

```
pip install PyQt5 python-vlc yt-dlp pyaudiowpatch numpy pyinstaller
pyinstaller --noconfirm --windowed --name "LucPlayList" --icon icone.ico --add-data "DiscImg.png;." lucplaylist.py
```

O modo padrão (pasta, não arquivo único) abre mais rápido e usa menos
memória. O VLC continua precisando estar instalado na máquina de quem
for usar.

## Aviso

Projeto pessoal, sem afiliação com o YouTube ou o Google. Use apenas com
áudio que você tem autorização para acessar.
