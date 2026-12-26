# Round r7: blind sample of moved cuts (26 Dec 2026)

64 moved cuts, 16 per kind, drawn at random after the full run from Angs outside the 107 test Angs and
outside the 46 cuts read earlier. Each strip showed the two cuts as A and B in random order; I picked the
better one (or "no clearer") before looking up which was the new one.

| kind | better | worse | no clearer |
|---|---|---|---|
| start earlier | 12 | 3 | 1 |
| start later | 12 | 3 | 1 |
| line end later | 10 | 0 | 6 |
| line start earlier | 11 | 2 | 3 |

The three worse start-earlier moves (1063:18 ਲੇਵੈ, 742:35 ਵਾਸਾ, 1170:21 ਰਾਮ) all moved a ਲ/ਵ/ਰ start back over
an unvoiced stretch, which is breath, since those sounds are voiced. move.py now leaves such moves out (237
of 3,526). That rule came from this sample, so it is not independently tested; it only removes moves.

| kind | Ang:line | word | cut | old | new | verdict |
|---|---|---|---|---|---|---|
| start-later | 497:11 | ਭੰਜਨ | start | 122.0 | 122.1 | better |
| start-later | 39:38 | ਉਪਾਵ | start | 354.2 | 354.32 | even |
| line-end | 1165:33 | ਬਾਧਿਲਾ | end | 288.75 | 288.83 | better |
| start-later | 1343:2 | ਨਾਮੁ; | start | 6.48 | 6.88 | worse |
| line-end | 1032:23 | ਜਾਨਾ | end | 210.16 | 210.25 | better |
| line-start | 222:34 | ਸੋ | start | 253.49 | 253.36 | better |
| line-end | 325:3 | ਹੈ | end | 19.07 | 19.15 | better |
| start-later | 404:10 | ਊਚਾ; | start | 117.8 | 117.92 | better |
| start-later | 265:45 | ਕਟਾਵੈ | start | 344.24 | 344.42 | better |
| start-later | 730:16 | ਸਦੜਾ | start | 135.62 | 135.71 | better |
| line-start | 1380:17 | ਫਰੀਦਾ. | start | 163.11 | 162.92 | better |
| line-start | 1301:32 | ਗਰਤ | start | 312.05 | 311.94 | better |
| line-end | 820:27 | ਡਾਰਨ | end | 296.74 | 296.83 | better |
| line-start | 367:27 | ਫਲ | start | 189.93 | 189.58 | worse |
| line-start | 896:39 | ਰਾਮਕਲੀ | start | 219.11 | 219.01 | better |
| start-earlier | 237:21 | ਅਸਥਾਨੁ; | start | 150.3 | 150.08 | better |
| line-start | 131:29 | ਸਗਲੀ | start | 302.66 | 302.47 | better |
| line-end | 1406:4 | ਸੁਬਾਸੁ | end | 81.92 | 82.27 | better |
| start-earlier | 383:4 | ਰਾਖਿ | start | 34.25 | 34.05 | better |
| start-earlier | 815:29 | ਡਾਂਡ | start | 248.77 | 248.37 | even |
| start-earlier | 541:17 | ਸਤਿਗੁਰੂ, | start | 239.95 | 239.84 | better |
| start-earlier | 1126:31 | ਰਹੈ | start | 327.78 | 327.66 | better |
| line-end | 230:51 | ਪਿਆਸਾ | end | 384.05 | 384.32 | better |
| line-end | 244:5 | ਖੁਆਈ | end | 53.89 | 54.0 | better |
| line-end | 269:33 | ਰਹਤ | end | 235.15 | 235.37 | even |
| start-later | 275:7 | ਦਾਸ | start | 46.15 | 46.3 | better |
| start-earlier | 1235:12 | ਸਗਲ | start | 140.11 | 139.95 | better |
| line-start | 326:47 | ਸਤਿ | start | 333.81 | 333.62 | even |
| start-later | 543:26 | ਦਾਤੇ; | start | 280.69 | 280.79 | better |
| line-start | 1298:33 | ਕੋਟਿ | start | 325.73 | 325.65 | even |
| start-later | 693:5 | ਠਗਉਰੀ; | start | 48.16 | 48.3 | better |
| line-start | 694:22 | ਚਿਤ | start | 171.57 | 171.4 | even |
| line-start | 1084:15 | ਖੁਦਾਇ | start | 136.59 | 136.39 | worse |
| start-later | 1294:16 | ਅਚਿਤ | start | 242.61 | 242.79 | worse |
| start-earlier | 1382:19 | ਕਪਰੁ | start | 164.24 | 163.85 | better |
| line-start | 49:11 | ਸਿਰੀਰਾਗੁ | start | 105.88 | 105.64 | better |
| start-later | 18:14 | ਕੇਤੜੇ; | start | 104.56 | 104.81 | worse |
| start-later | 16:34 | ਪੈਧੈ. | start | 305.91 | 306.01 | better |
| start-earlier | 280:45 | ਜੀਵਾਈਐ | start | 339.08 | 338.94 | better |
| line-end | 1121:26 | ਸ੍ਰੋਤ | end | 298.57 | 298.9 | even |
| line-end | 1341:29 | ਪਾਪ | end | 257.65 | 257.85 | even |
| start-later | 33:34 | ਬਾਣੀ | start | 304.2 | 304.41 | better |
| start-later | 965:50 | ਵੁਠਾ | start | 391.83 | 391.91 | better |
| start-later | 30:7 | ਪਰਜਾਲੇ | start | 64.41 | 64.69 | better |
| line-start | 1022:48 | ਜਿਨਿ | start | 412.03 | 411.93 | better |
| line-start | 1378:10 | ਫਰੀਦਾ. | start | 95.33 | 95.08 | better |
| start-earlier | 770:12 | ਵਰੁ | start | 151.76 | 151.65 | better |
| start-earlier | 327:25 | ਰਹਉ; | start | 177.54 | 177.14 | better |
| start-earlier | 1063:18 | ਲੇਵੈ; | start | 155.47 | 155.39 | worse |
| start-earlier | 742:35 | ਵਾਸਾ | start | 254.26 | 254.18 | worse |
| start-earlier | 966:32 | ਤੂੰ | start | 264.17 | 264.09 | better |
| line-start | 1382:16 | ਫਰੀਦਾ. | start | 134.31 | 134.13 | better |
| start-earlier | 514:5 | ਨਿਰਜੋਗੁ | start | 34.82 | 34.67 | better |
| line-end | 148:42 | ਕੇ | end | 356.16 | 356.24 | even |
| line-start | 1156:56 | ਕੋਟਿ | start | 392.32 | 392.24 | better |
| line-start | 627:19 | ਸੰਤਹੁ; | start | 96.13 | 96.05 | better |
| line-end | 701:14 | ਪਰਾ | end | 155.7 | 155.78 | even |
| start-earlier | 1170:21 | ਰਾਮ | start | 151.08 | 150.96 | worse |
| line-end | 1306:25 | ਬਿਹਾਤ | end | 265.72 | 266.07 | even |
| line-end | 1394:13 | ਪਿਤ | end | 178.87 | 178.95 | better |
| line-end | 496:23 | ਜਾਨਾਤ | end | 254.8 | 254.99 | better |
| start-later | 433:3 | ਭਵਿਆ | start | 36.49 | 36.59 | better |
| line-end | 683:25 | ਤੇਰਾ | end | 288.35 | 288.58 | better |
| start-earlier | 1163:7 | ਅਠਾਰਹ | start | 46.12 | 45.89 | better |
