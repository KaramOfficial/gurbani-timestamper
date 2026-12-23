# Smaller copies of the saved model output (trial, 23 Dec; nothing uses it yet)

`fmt.py` packs one `ang<N>.lp.npz` so that unpacking gives back every byte. B (`enc_b`/`dec_b`) is the smaller one.
`run_mac.sh` tested it on the Mac's own files: Angs 1, 92, 196, 302, 466, 956, 1272, 1356, 1429, 1430 (2,750 words)
and Chaupai Sahib and Kirtan Sohila (byte check only).

| kept | size against today | words whose time changed | of those, over 50 ms |
|---|---|---|---|
| everything, B | 0.40 | 0 | 0 |
| everything, A (simpler) | 0.49 | 0 | 0 |
| all four offsets, scores under 0.01% dropped | about 0.04 | 156 | 54 |
| one 40 ms grid of the four | about 0.18 | 195 | 74 |
| spikes only | under 0.01 | 344 | 131 |

B took 1.2 to 2.1 s to open per Ang on the Mac with five running at once (today about 0.1 s), and about 25 s to write.
All 1438 files are 12.73 GB today (release manifest); at the measured ratio B would be about 5.1 GB (estimate).
