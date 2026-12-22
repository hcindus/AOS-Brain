# Broadcasting a game to YouTube

No MP4. MP4 is for uploads; live video goes out as **RTMP**, and browsers have no RTMP API. So the page
produces the picture and the sound, and one small local process carries them out.

```
the game's canvas ──captureStream(60)──┐
the game's audio  ──MediaStreamDestination──┤→ MediaRecorder (WebM, 250 ms fragments)
                                            │
                                   POST /chunk → broadcast-relay (127.0.0.1:8905)
                                            │
                             ffmpeg  -c:v libx264 -c:a aac -f flv
                                            │
                                   rtmp://a.rtmp.youtube.com/live2/<key>
```

## Pieces

| piece | what it is |
|---|---|
| `broadcast.html` | the broadcast desk: pick a game, press Start. Captures the canvas and the game's own audio graph, records WebM, posts fragments. |
| `tools/broadcast-relay.py` | `127.0.0.1:8905`, `broadcast-relay.service`. Receives fragments, feeds ffmpeg, reports what is actually happening. |
| `~/.config/mortimer/credentials/youtube.env` | `YT_STREAM_KEY=...` — 600, never in a chat, never in a log. |
| `cabinet-http.service` | serves `~/Desktop/afb` on 8877, so the page and the game share an origin. |

## The stream key

```
mkdir -p ~/.config/mortimer/credentials
printf 'YT_STREAM_KEY=%s\n' 'your-key-here' > ~/.config/mortimer/credentials/youtube.env
chmod 600 ~/.config/mortimer/credentials/youtube.env
systemctl --user restart broadcast-relay      # it reads the key at start
curl -s 127.0.0.1:8905/health                 # "key_present": true
```

The key never leaves this box: the relay reads it, builds the RTMP URL itself, and `/status` reports
only that a key is present, never what it is.

## A dry run, no key and no audience

```
http://127.0.0.1:8877/broadcast.html?autostart=1&seconds=15&sink=/tmp/live-test.flv
```

`sink=` writes the same H.264/AAC stream to a file instead of YouTube. Then:

```
ffprobe -v error -show_entries stream=codec_name,width,height -of csv=p=0 /tmp/live-test.flv
h264,960,600
aac
```

## Going live

1. `http://127.0.0.1:8877/broadcast.html`
2. pick the game, press **Start broadcast**
3. YouTube Studio → Go Live — the stream appears once ffmpeg says `Output #0`

## The booth

Speech synthesis is **not** part of the page's audio graph, so the announcers cannot be captured by
`captureStream`. The crowd, the hits, the whistle and the buzzer are captured; the voices are not. To
include them, capture the system output instead — `ffmpeg -f pulse -i default` alongside the video, or
OBS with desktop audio.

## What is verified, and what is not

**Verified:** the relay, the transcode and the container. A synthetic WebM pushed through
`/start` → `/chunk` → `/stop` came out of ffmpeg as `h264,640,360` + `aac` in an FLV file.

**Not verified:** the browser half end to end. Headless Firefox will not keep a page alive with a
canvas running — it exits at the screenshot or before the recorder starts — so the last leg
(MediaRecorder → POST → relay) has only been seen in pieces: the page loads the game and reports it
(`/status` log: `page: game loaded, canvas 960x600`), and the relay accepts fragments from any source.
The dry run above is the ten-second check that closes it.
