`narrator.wav` = ナレーターの声の基準（Voice Reference）。`python3 tools/ep.py voice-design` で候補を作り、
試聴して `python3 tools/ep.py voice-accept <file>` で採用する。全エピソードの音声はこの声で生成される。
一度決めたら変えない（変えると過去回との声の一貫性が失われ、音声の再利用もできなくなる）。
