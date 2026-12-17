"""Restored cut content (see docs/CUT_CONTENT.md). Read by tools/build.py.

Everything here is switched off unless the player says yes to the question at the start of a new game,
which sets the story flag in FLAG. Story flags are saved per save slot and cleared on New Game, and
fl609-fl994 are used by nothing in the original game (docs/CUT_CONTENT.md, engine notes).

SCRIPTS maps a command script (relative to Script/script/) to:
  lines:   {name: (Japanese, English)}  appended to the end of the matching script_j file. Command text
           refers to them as {name}; the build substitutes the real line number.
  uncomment: [N or (N, 'novoice')]  re-enable a line the developers commented out (the
           "; ※セリフ削除" blocks: "; setname / ; playvoice / ; settext N / ; bwait"), behind the
           switch, in its original place. 'novoice' drops a playvoice whose cue isn't in the bank.
  patches: [(old, new)]  exact text replacements in the command script ('\n' line breaks). Each old
           text must occur exactly once.

Engine rules to keep in mind when writing patches:
  * `if` blocks can't be nested: when the condition is false the interpreter skips to the FIRST
    following `endif`. Gate a block that contains ifs with
        if fl900 = 0 / jump rst_xxx_skip / endif ... *rst_xxx_skip
  * `jump`/`selection` targets are found by searching the whole script for "*label" (prefix match,
    first hit wins), so restored labels start with "rst_" and must not be a prefix of another label.
  * Choice texts: max 22 characters. Pages are paginated by the build (68 units per page).
"""

FLAG = 'fl900'
# Other restoration flags: fl901 = Ai killed Karen (set by the restored ev_al006, read by Ai's ending).

# Event records the original game switched off (enabled = 0). The build switches them on and adds
# FLAG = 1 to their conditions, so they only fire with restored content. Their scripts are the
# whole-file replacements in translation/restore/ (<path>.cmd + <path>.tsv).
EVENTS = ['ev_al002', 'ev_al006', 'ev_al010', 'ev_al014']   # Kokoro's and Karen's deaths and disappearances

SCRIPTS = {
    # ------------------------------------------------------------------ deleted lines (※セリフ削除)
    # Lines merged into a neighbouring line (so restoring them would repeat it) and lines cut to fix a
    # contradiction are left out; see docs/CUT_CONTENT.md.
    '01SK/ev_sk001.txt': {'uncomment': [70, 72, 74, 75, 76, 77, 78]},   # Sekai's mom knows Makoto's dad
    '01SK/ev_sk016.txt': {'uncomment': [12, 13]},
    '03KK/ev_kk003.txt': {                                               # Karen covers for Kokoro
        'uncomment': [38, 39, 40, 41, 42],
        # With those lines cut, Otome's next line was shortened to "Karen?" voiced by a prologue clip
        # (pr_2021); her own recording of the full line is kk_0519.
        'lines': {'ot43': ('「可憐、そんなところでニヤニヤして、どうかしたの？」', '"Karen, what are you grinning about over there?"')},
        'patches': [('playvoice pr_2021\nsettext 43\nbwait\n',
                     'if fl900 = 1\n\tplayvoice kk_0519\n\tsettext {ot43}\n\tbwait\n\tjump rst_kk003_43\nendif\n'
                     'playvoice pr_2021\nsettext 43\nbwait\n*rst_kk003_43\n')],
    },
    '04ST/ev_st006.txt': {'uncomment': [(47, 'novoice')]},
    '05OT/ev_ot001.txt': {'uncomment': [(41, 'novoice')]},
    # ------------------------------------------------------------------ the switch
    'ev_pr000.txt': {
        # deleted lines: the giant swing seen from the bridge, Kokoro's dad's boat (no voice recorded),
        # "we're the only ones on this beach", Karen's "too bad Sis survived" (1306-1307 were merged into 1305)
        'uncomment': [263, (291, 'novoice'), 471, 1352, 1353, 1354, 1355],
        'lines': {
            'ask': ('このパッチは、本編から削られた内容を復元できます。　一部の場面は、翻訳者がつなぎの文章を補っています。　復元版で遊びますか？',
                    'This patch can restore content that was cut from the original game. Some scenes were completed by the translators to fit. Play with the restored content?'),
            'ask2': ('この設定は、このプレイの間は変更できません。',
                     'This choice applies to this playthrough and can\'t be changed later.'),
            'no': ('オリジナル版で遊ぶ', 'Original game'),
            'yes': ('復元版で遊ぶ', 'Restored content'),
        },
        'patches': [(
            'var bgtime = 0\n\n; 背景：黒\nsetbg bg000,fade,1,30\n\n; テキストウインドウ表示\ntexton\n',
            'var bgtime = 0\n\n; 背景：黒\nsetbg bg000,fade,1,30\n\n; テキストウインドウ表示\ntexton\n'
            '\n; ★復元：カットコンテンツの選択（fl900）\n'
            'delname\nsettext {ask}\nbwait\nsettext {ask2}\nbwait\n'
            'selection 2,{no},rst_pr000_off,{yes},rst_pr000_on\n'
            '*rst_pr000_on\nvar fl900 = 1\n*rst_pr000_off\ntextclear\n',
        )],
    },

    # ------------------------------------------------------------------ Ai's route
    # ev_ai003: Hikari and Otome tease Makoto about who he's secretly dating. The Kokoro and Karen
    # versions (branches 07, 11, 16, 19) are written and voiced but nothing jumps to them; the final
    # game sends those cases to the "no one" branch instead.
    '08AI/ev_ai003.txt': {
        'lines': {},
        'patches': [
            # Hikari: with the switch on, Kokoro/Karen as top romance go to "there is someone"
            ('; 心攻略済み、愛情度最高\nif lptop2 = 3\n\tjump ev_ai003_08\nendif\n',
             '; ★復元：心・可憐の噂話（光）\nif fl900 = 0\n\tjump rst_ai003_hk\nendif\n'
             'if lptop2 = 3\n\tjump ev_ai003_07\nendif\nif lptop2 = 7\n\tjump ev_ai003_07\nendif\n*rst_ai003_hk\n'
             '; 心攻略済み、愛情度最高\nif lptop2 = 3\n\tjump ev_ai003_08\nendif\n'),
            # ... and the dispatch inside that branch learns about them (only reachable when restored)
            ('if lptop2 = 6\n\tjump ev_ai003_14\nendif\n',
             'if lptop2 = 6\n\tjump ev_ai003_14\nendif\n; ★復元\nif lptop2 = 3\n\tjump ev_ai003_11\nendif\n'
             'if lptop2 = 7\n\tjump ev_ai003_15\nendif\n'),
            # Otome: same thing
            ('; 心攻略済み、愛情度最高\nif lptop2 = 3\n\tjump ev_ai003_17\nendif\n',
             '; ★復元：心・可憐の噂話（乙女）\nif fl900 = 0\n\tjump rst_ai003_ot\nendif\n'
             'if lptop2 = 3\n\tjump ev_ai003_16\nendif\nif lptop2 = 7\n\tjump ev_ai003_16\nendif\n*rst_ai003_ot\n'
             '; 心攻略済み、愛情度最高\nif lptop2 = 3\n\tjump ev_ai003_17\nendif\n'),
            ('if lptop2 = 1\n\tjump ev_ai003_22\nendif\n',
             'if lptop2 = 1\n\tjump ev_ai003_22\nendif\n; ★復元\nif lptop2 = 3\n\tjump ev_ai003_20\nendif\n'
             'if lptop2 = 7\n\tjump ev_ai003_23\nendif\n'),
            # Ai's jealousy questions: the Kokoro and Karen versions (lines 139-143, 163-167, voiced)
            # were replaced by a rewritten ending ("★内容改変しました"). Restore the original question.
            ('*ev_ai003_32\n',
             '*ev_ai003_32\n; ★復元：心について問い詰める\nif fl900 = 1\n\tjump rst_ai003_kk\nendif\n'),
            ('*ev_ai003_36\n',
             '*ev_ai003_36\n; ★復元：可憐について問い詰める\nif fl900 = 1\n\tjump rst_ai003_kr\nendif\n'),
            ('; ●合流０１\n*ev_ai003_37\n',
             '; ★復元：心・可憐の問い詰め（元の内容）\n'
             '*rst_ai003_kk\nsetchr 1,ch08_07,2,2,0,10\nsetname 9\nplayvoice ai_3653\nsettext 139\nbwait\n'
             'setchr 1,ch00_00,1,1,0,10\nsetname 1\nsettext 140\nbwait\n'
             'selection 2,142,ev_ai003_03,143,ev_ai003_04\n'
             '*rst_ai003_kr\nsetchr 1,ch08_07,2,2,0,10\nsetname 9\nplayvoice ai_3693\nsettext 163\nbwait\n'
             'setchr 1,ch00_00,1,1,0,10\nsetname 1\nsettext 164\nbwait\n'
             'selection 2,166,ev_ai003_03,167,ev_ai003_04\n\n'
             '; ●合流０１\n*ev_ai003_37\n'),
        ],
    },

    # ------------------------------------------------------------------ the all-escape ending
    # Branches for "Kokoro/Karen is dead" were removed ("★…は死亡しないので省略") but their text
    # survives (lines 109-113, 133-137, 430-437, 591-612) and most of it is voiced.
    '00Common/ev_ed023.txt': {
        'patches': [
            # departure scene: who is missing
            ('if fl401 = 1\n\tjump ev_ed023_17\nendif\n',
             'if fl401 = 1\n\tjump ev_ed023_17\nendif\n; ★復元：心が死んでいる\nif fl402 = 1\n\tjump rst_ed023_kk\nendif\n'),
            ('if fl405 = 1\n\tjump ev_ed023_21\nendif\n',
             'if fl405 = 1\n\tjump ev_ed023_21\nendif\n; ★復元：可憐が死んでいる\nif fl406 = 1\n\tjump rst_ed023_kr\nendif\n'),
            ('; ●合流０１\n*ev_ed023_27\n',
             '; ★復元：分岐１８　心が死んでいる（言葉が最後まで待つ）\n*rst_ed023_kk\ndelname\ntextclear\ntextoff\nwait 30\n'
             'setbg bg010,fade,1,30\ntexton\nsetname 1\nsettext 109\nbwait\nplaybgm bgm22\nsettext 110\nbwait\n'
             'setname 3\nplayvoice ed_3866\nsettext 111\nbwait\nsetname 1\nsettext 112\nbwait\nsettext 113\nbwait\njump ev_ed023_29\n\n'
             '; ★復元：分岐２２　可憐が死んでいる（乙女が最後まで待つ）\n*rst_ed023_kr\ndelname\ntextclear\ntextoff\nwait 30\n'
             'setbg bg010,fade,1,30\ntexton\nsetname 1\nsettext 133\nbwait\nplaybgm bgm22\nsettext 134\nbwait\n'
             'setname 6\nplayvoice ed_3930\nsettext 135\nbwait\nsetname 1\nsettext 136\nbwait\nsettext 137\nbwait\njump ev_ed023_29\n\n'
             '; ●合流０１\n*ev_ed023_27\n'),
            # Otome's ending without Karen
            ('; ★可憐死亡しないので省略\n\n; ●分岐０１　可憐が生きている\n\n; 可憐差分被せ\nsetbg cg690,fade,1,30\n',
             '; ★可憐死亡しないので省略\n; ★復元\nif fl406 = 1\n\tjump rst_ed019_kr\nendif\n\n; ●分岐０１　可憐が生きている\n\n; 可憐差分被せ\nsetbg cg690,fade,1,30\n'),
            ('settext 428\nbwait\n\n; イベント終了\n\n; ●分岐０２　可憐が死んでいる\n; ★可憐死亡しないので省略\n',
             'settext 428\nbwait\n\n; イベント終了\njump rst_ed019_end\n\n; ●分岐０２　可憐が死んでいる（★復元）\n*rst_ed019_kr\n'
             'setname 1\nsettext 430\nbwait\nsetname 6\nplayvoice ed_3238\nsettext 431\nbwait\nsetname 1\nsettext 432\nbwait\n'
             'setname 6\nplayvoice ed_3242\nsettext 433\nbwait\nsetname 1\nsettext 434\nbwait\nsettext 435\nbwait\nsettext 436\nbwait\n'
             'settext 437\nbwait\n*rst_ed019_end\n'),
            # Ai's ending without Karen (fl901 = Ai killed Karen, set by the restored ev_al006)
            ('; ★可憐死亡しないので省略\n\n; ●分岐０１　可憐が生きている\n\n; 可憐差分被せ\nsetbg cg700,fade,1,30\n',
             '; ★可憐死亡しないので省略\n; ★復元\nif fl406 = 1\n\tjump rst_ed022_kr\nendif\n\n; ●分岐０１　可憐が生きている\n\n; 可憐差分被せ\nsetbg cg700,fade,1,30\n'),
            ('; イベント終了\n\n; ●分岐０２　可憐が死んでいる\n; ●分岐０３　愛が殺している\n; ●分岐０４　それ以外\n; ●合流０１\n; ★可憐死亡しないので省略\n',
             '; イベント終了\njump rst_ed022_end\n\n; ●分岐０２　可憐が死んでいる（★復元）\n*rst_ed022_kr\nsetbg cg701,fade,1,30\n'
             'setname 1\nsettext 591\nbwait\nsetname 9\nplayvoice ed_3484\nsettext 592\nbwait\nsetname 1\nsettext 593\nbwait\n'
             'setname 9\nplayvoice ed_3488\nsettext 594\nbwait\nsetname 1\nsettext 595\nbwait\n'
             'if fl901 = 0\n\tjump rst_ed022_other\nendif\n'
             '; ●分岐０３　愛が殺している\nsetname 9\nplayvoice ed_3499\nsettext 597\nbwait\nsetname 1\nsettext 598\nbwait\n'
             'setname 9\nplayvoice ed_3503\nsettext 599\nbwait\nsetname 1\nsettext 600\nbwait\nsetname 9\nplayvoice ed_3507\nsettext 601\nbwait\n'
             'setname 1\nsettext 602\nbwait\nsetname 9\nplayvoice ed_3511\nsettext 603\nbwait\nsetname 1\nsettext 604\nbwait\n'
             'setname 9\nplayvoice ed_3515\nsettext 605\nbwait\njump rst_ed022_merge\n'
             '; ●分岐０４　それ以外\n*rst_ed022_other\nsetname 9\nplayvoice ed_3521\nsettext 607\nbwait\n'
             '; ●合流０１\n*rst_ed022_merge\nsetname 1\nsettext 609\nbwait\nsettext 610\nbwait\nsettext 611\nbwait\nsettext 612\nbwait\n'
             '*rst_ed022_end\n'),
        ],
    },

    # Never End: the per-girl cameo lines skip dead girls, except Karen's and Kokoro's ("★死亡イベントな
    # しにつき判定省略"). The labels to skip to are still there.
    '00Common/ev_ed005.txt': {
        'patches': [
            ('*ev_ed005_04\n', '*ev_ed005_04\n; ★復元：可憐の生存チェック\nif fl406 = 1\n\tjump ev_ed005_06\nendif\n'),
            ('*ev_ed005_12\n', '*ev_ed005_12\n; ★復元：心の生存チェック\nif fl402 = 1\n\tjump ev_ed005_14\nendif\n'),
        ],
    },
    # Solo sneak-off ending: Makoto's lament for a dead girl. Kokoro's and Karen's were deleted with no
    # text left ("→削除"); written for the restoration on the same pattern as the others.
    '00Common/ev_ed014.txt': {
        'lines': {
            'kk1': ('心ちゃんが消えてしまったのは、誰かのせいなんかじゃない。　この閉塞した状況が産んだものなのではないかと……。',
                    'Kokoro-chan didn\'t disappear because of anyone. Maybe it was this suffocating situation that caused it...'),
            'kk2': ('みんなの中で、そして俺の中で心ちゃんの記憶が薄らいでいくことが怖い。',
                    'I\'m afraid of Kokoro-chan\'s memory fading in everyone, and in me.'),
            'kk3': ('いつも元気いっぱいで、無邪気に「誠くん」と俺のあとをついて回っていた心ちゃんがいないこの世界に、俺だけがいることが辛い。',
                    'It hurts to be the only one left in a world without Kokoro-chan, who was always so full of energy and followed me everywhere, innocently calling "Makoto-kun."'),
            'kk4': ('心ちゃんのことを考えて、心ちゃんを救えなかった俺のこともみんなのことも許せなくて、我慢できなくて、辛くて、どうにかなりそうだった。',
                    'Thinking about Kokoro-chan, I couldn\'t forgive myself for failing to save her, or anyone else. I couldn\'t stand it. It hurt so much. I felt like I was going to lose my mind.'),
            'kr1': ('可憐が消えてしまったのは、誰かのせいなんかじゃない。　この閉塞した状況が産んだものなのではないかと……。',
                    'Karen didn\'t disappear because of anyone. Maybe it was this suffocating situation that caused it...'),
            'kr2': ('みんなの中で、そして俺の中で可憐の記憶が薄らいでいくことが怖い。',
                    'I\'m afraid of Karen\'s memory fading in everyone, and in me.'),
            'kr3': ('「先輩、先輩」と屈託なく笑って、からかいながらも俺を慕ってくれていた可憐がいないこの世界に、俺だけがいることが辛い。',
                    'It hurts to be the only one left in a world without Karen, who laughed so freely and called me "Senpai, Senpai," teasing me but always looking up to me.'),
            'kr4': ('可憐のことを考えて、可憐を救えなかった俺のこともみんなのことも許せなくて、我慢できなくて、辛くて、どうにかなりそうだった。',
                    'Thinking about Karen, I couldn\'t forgive myself for failing to save her, or anyone else. I couldn\'t stand it. It hurt so much. I felt like I was going to lose my mind.'),
        },
        'patches': [
            ('; 分岐０５　心が死んでいる→削除\n',
             '; 分岐０５　心が死んでいる（★復元）\nif fl402 = 1\n\tjump rst_ed014_kk\nendif\n'),
            ('; 分岐０９　可憐が死んでいる→削除\n',
             '; 分岐０９　可憐が死んでいる（★復元）\nif fl406 = 1\n\tjump rst_ed014_kr\nendif\n'),
            ('; ●分岐０３　世界が死んでいる\n*ev_ed014_01\n',
             '; ★復元：分岐０５　心が死んでいる\n*rst_ed014_kk\nplaybgm bgm07\nsetname 1\nsettext {kk1}\nbwait\nsettext {kk2}\nbwait\n'
             'settext {kk3}\nbwait\nsettext {kk4}\nbwait\njump ev_ed014_09\n\n'
             '; ★復元：分岐０９　可憐が死んでいる\n*rst_ed014_kr\nplaybgm bgm07\nsetname 1\nsettext {kr1}\nbwait\nsettext {kr2}\nbwait\n'
             'settext {kr3}\nbwait\nsettext {kr4}\nbwait\njump ev_ed014_09\n\n'
             '; ●分岐０３　世界が死んでいる\n*ev_ed014_01\n'),
        ],
    },

    # Otome's romance event 5 (pre-confession): when Karen is dead, Makoto's blunt "I don't have
    # feelings for you" gets a different reaction (lines 40-41, 40 voiced as ot_2951).
    '05OT/ev_ot004.txt': {
        'patches': [
            ('; ※可憐は死亡しないのでチェック不要\n',
             '; ※可憐は死亡しないのでチェック不要\n; ★復元\nif fl406 = 1\n\tjump rst_ot004_kr\nendif\n'),
            ('; 合流０３へ\n\n; ●分岐０６　可憐は死亡している\n; 省略\n; ●合流０３\n',
             '; 合流０３へ\njump rst_ot004_m\n\n; ●分岐０６　可憐は死亡している（★復元）\n*rst_ot004_kr\n'
             'setchr 1,ch05_05,1,1,0,10\nsetname 6\nplayvoice ot_2951\nsettext 40\nbwait\nsetname 1\nsettext 41\nbwait\n'
             '; ●合流０３\n*rst_ot004_m\n'),
        ],
        'uncomment': [14],
    },

    # ------------------------------------------------------------------ Kotonoha's showdown
    # cg373 is cg372 after Kotonoha drops the bloody saw. The script plays the clatter but never
    # switches to it.
    '02KT/ev_kt006e.txt': {
        'lines': {},
        'patches': [(
            '; SE：金属物を落とす　カシャーン\nplayse se081\n',
            '; SE：金属物を落とす　カシャーン\nplayse se081\n'
            '; ★復元：のこぎりを落とした差分\nif fl900 = 1\n\tsetbg cg373,fade,1,20\n\twait 60\nendif\n',
        )],
    },
}

# ---------------------------------------------------------------------- "anxious" morning greetings
# Every morning script (16 of them) has an omitted "●<girl> 不安" (anxious) greeting per girl. The girls'
# lines were recorded once, in ev_mn019's voice range at exactly those slots (cl_1538-cl_2025): subdued
# good-mornings. The game never says when "anxious" applies; the restoration uses it once someone has
# died or vanished (dcount > 0), after the bad-mood and romance checks. Makoto's replies are written.
# Unclear clips (sighs) are shown as "……" / "あ……" rather than guessed words.
_ANXIOUS = [  # (tag, slot number, name in comments, setname, sprite, [(voice or None, Japanese, English), ...])
    ('sk', 1, '世界', 2, 'ch01_03', [('cl_1538', '「あ、誠……」', '"Oh, Makoto..."'),
                                     (None, '「おはよう、世界。　……元気ないな。　大丈夫か？」', '"Morning, Sekai. ...You seem down. Are you okay?"'),
                                     ('cl_1542', '「うん」', '"Yeah."')]),
    ('kt', 2, '言葉', 3, 'ch02_03', [('cl_1605', '「あ、誠くん……」', '"Oh, Makoto-kun..."'),
                                     (None, '「おはよう、言葉」', '"Morning, Kotonoha."'),
                                     ('cl_1609', '「……おはようございます」', '"...Good morning."')]),
    ('kk', 3, '心', 4, 'ch03_03', [('cl_1670', '「誠くん……」', '"Makoto-kun..."'),
                                   (None, '「おはよう、心ちゃん。　……眠れなかったのかい？」', '"Morning, Kokoro-chan. ...Couldn\'t you sleep?"'),
                                   ('cl_1674', '「……」', '"..."')]),
    ('st', 4, '刹那', 5, 'ch04_03', [('cl_1808', '「はぁ……」', '"Sigh..."'),
                                     (None, '「おはよう、清浦。　大丈夫か？」', '"Morning, Kiyoura. You okay?"'),
                                     ('cl_1812', '「うん」', '"Yeah."')]),
    ('ot', 5, '乙女', 6, 'ch05_03', [('cl_1950', '「はぁ……」', '"Sigh..."'),
                                     (None, '「おはよう、加藤。　ため息なんかついて、どうした？」', '"Morning, Katou. What\'s with the sigh?"'),
                                     ('cl_1954', '「あ、おはよう」', '"Oh, morning."')]),
    ('hk', 6, '光', 7, 'ch06_03', [('cl_1883', '「あ……」', '"Ah..."'),
                                   (None, '「おはよう、黒田。　……今日はやけに静かだな」', '"Morning, Kuroda. ...You\'re awfully quiet today."')]),
    ('kr', 7, '可憐', 8, 'ch07_03', [('cl_1739', '「先輩……」', '"Senpai..."'),
                                     (None, '「おはよう、可憐。　……可憐？」', '"Morning, Karen. ...Karen?"'),
                                     ('cl_1743', '「あ、はい」', '"Oh, yes."')]),
    ('ai', 8, '愛', 9, 'ch08_03', [('cl_2021', '「あぁ……」', '"Ah..."'),
                                   (None, '「おはよう、山県。　……大丈夫か？」', '"Morning, Yamagata. ...Are you okay?"'),
                                   ('cl_2025', '「あ、うん」', '"Oh, yeah."')]),
]

# Day 21 ("it's been exactly three weeks"): each girl's branch ends with "; 食料判定へジャンプ" (jump to the
# food check), but the label it jumps to just ends the event, and text lines 26-100 of ev_mn019 are blank.
# The girls' recordings for that gap survive (cl_1335-cl_1460): each one starts to voice her worry about
# being stranded and then backs off. Restored: when food is running low (below 40), the girl Makoto is
# closest to (lptop, the same girl as in the three-weeks talk) speaks up. The threshold is our guess.
_THREE_WEEKS = [  # (tag, lptop, setname, sprite, rows)
    ('sk', 1, 2, 'ch01_03', [('cl_1335', '「あのね、誠……」', '"Um, Makoto..."'),
                             (None, '「ん？　どうした、世界」', '"Hm? What\'s up, Sekai?"'),
                             ('cl_1339', '「ううん、なんでもないの。　後でね」', '"No, it\'s nothing. Later."')]),
    ('kt', 2, 3, 'ch02_03', [('cl_1352', '「あの……誠くん？」', '"Um... Makoto-kun?"'),
                             (None, '「ん？　どうしたんだ、言葉」', '"Hm? What is it, Kotonoha?"'),
                             ('cl_1356', '「ううん、なんでもないです。　後で、お話ししたいです」', '"No, it\'s nothing. I\'d like to talk later."')]),
    ('kk', 3, 4, 'ch03_03', [('cl_1369', '「誠くん、心、いつになったらお家に帰れるのかな？」', '"Makoto-kun, when will Kokoro get to go home?"'),
                             (None, '「心ちゃん……」', '"Kokoro-chan..."'),
                             ('cl_1373', '「うぅ、ごめんね。　心が弱音吐いちゃダメなのに」', '"Uu, sorry. Kokoro shouldn\'t be whining."')]),
    ('st', 4, 5, 'ch04_03', [('cl_1401', '「あの……伊藤……」', '"Um... Itou..."'),
                             (None, '「どうした、清浦？」', '"What\'s wrong, Kiyoura?"'),
                             ('cl_1405', '「伊藤は、このまま待っていて助けが来ると思う？」', '"Itou, do you think help will come if we just keep waiting?"'),
                             (None, '「それは……」', '"That\'s..."'),
                             ('cl_1409', '「ううん。　変なこと聞いた。　忘れて」', '"No. That was a weird question. Forget it."')]),
    ('ot', 5, 6, 'ch05_03', [('cl_1439', '「あのさ、伊藤」', '"Hey, Itou."'),
                             (None, '「ん？　なんだよ、加藤」', '"Hm? What is it, Katou?"'),
                             ('cl_1443', '「あ、あはは……ううん、なんでもない」', '"Ah, ahaha... No, never mind."')]),
    ('hk', 6, 7, 'ch06_03', [('cl_1422', '「あのさ、伊藤……」', '"Hey, Itou..."'),
                             (None, '「ん？　どうした、黒田」', '"Hm? What\'s up, Kuroda?"'),
                             ('cl_1426', '「ううん、なんでもない。　後でまた話すから」', '"No, it\'s nothing. I\'ll talk to you later."')]),
    ('kr', 7, 8, 'ch07_03', [('cl_1386', '「あのですね、先輩」', '"Um, you see, Senpai..."'),
                             (None, '「ん？　なんだ、可憐」', '"Hm? What is it, Karen?"'),
                             ('cl_1390', '「ううん、なんでもないでーす。　また後で、ちょっと」', '"Nope, nothing~. Maybe later."')]),
    ('ai', 8, 9, 'ch08_03', [('cl_1456', '「あのね、誠……」', '"Um, Makoto..."'),
                             (None, '「ん？　どうした、愛」', '"Hm? What is it, Ai?"'),
                             ('cl_1460', '「うん。　あのね、後で話があるの。　じゃ」', '"Yeah. Um, I have something to tell you later. See you."')]),
]


def _three_weeks():
    lines, blocks = {}, []
    head = ['*ev_mn019_09', '; ★復元：食料判定（３週間目の不安）', f'if {FLAG} = 0', '\tjump rst_fdchk_end', 'endif',
            'if food > 39', '\tjump rst_fdchk_end', 'endif']
    for tag, top, who, sprite, rows in _THREE_WEEKS:
        head += [f'if lptop = {top}', f'\tjump rst_fdtalk_{tag}', 'endif']
        body = [f'*rst_fdtalk_{tag}', f'setchr 1,{sprite},2,2,0,10']
        for j, (voice, jp, en) in enumerate(rows):
            key = f'tw_{tag}{j}'
            lines[key] = (jp, en)
            body += [f'setname {1 if voice is None else who}'] + ([f'playvoice {voice}'] if voice else []) + [f'settext {{{key}}}', 'bwait']
        body.append('jump rst_fdchk_end')
        blocks.append('\n'.join(body))
    text = '\n'.join(head) + '\njump rst_fdchk_end\n' + '\n'.join(blocks) + '\n*rst_fdchk_end\n'
    return lines, [('*ev_mn019_09\n', text)]


_MORNINGS = ['ev_mn%03d.txt' % n for n in (0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19)]


def _anxious_greetings():
    lines, patches = {}, []
    for tag, k, jname, who, sprite, rows in _ANXIOUS:
        body = [f'*rst_greet_{tag}', f'setchr 2,ch00_00,1,1,0,10,{sprite},2,2,0,10']
        for j, (voice, jp, en) in enumerate(rows):
            key = f'anx_{tag}{j}'
            lines[key] = (jp, en)
            body += [f'setname {1 if voice is None else who}'] + ([f'playvoice {voice}'] if voice else []) + [f'settext {{{key}}}', 'bwait']
        body.append('jump greeting_end')
        patches.append((f'\tjump greeting_{k}3\nendif\n',
                        f'\tjump greeting_{k}3\nendif\n; ★復元：不安（誰かが死亡・失踪している）\n'
                        f'if fl900 = 0\n\tjump rst_gskip_{tag}\nendif\nif dcount > 0\n\tjump rst_greet_{tag}\nendif\n*rst_gskip_{tag}\n'))
        patches.append((f'; ●{jname}　不安\n', f'; ●{jname}　不安（★復元）\n' + '\n'.join(body) + '\n'))
    return lines, patches


_lines, _patches = _anxious_greetings()
for _f in _MORNINGS:
    SCRIPTS['10morning/' + _f] = {'lines': dict(_lines), 'patches': list(_patches)}
_l, _p = _three_weeks()
SCRIPTS['10morning/ev_mn019.txt']['lines'].update(_l)
SCRIPTS['10morning/ev_mn019.txt']['patches'] += _p

# ---------------------------------------------------------------------- Rainy Day 3: the omitted hints
# ev_al018's comments list hint branches marked "※省略" (one per item the group still lacks). Hikari's and
# Ai's lines were recorded (al_2004-al_2384); Makoto's lines between them are lost and written here on
# the pattern of the surviving branches ("If you ask me, what we need is ..."). They are reached from the
# hint dispatch (flag_080) before the generic branch, in the order the comments list them.
_M, _H, _A = (1, None, None), (7, 'ch06_00', None), (9, 'ch08_00', None)
_HINTS = [   # (branch, item flag, [(speaker, voice, Japanese, English)])
    ('03', 511, [   # tools
        ('M', None, '「俺が思うに、俺たちに必要なのは、工具みたいな基本的な道具だと思うんだ」', '"If you ask me, what we need are some basic tools."'),
        ('H', 'al_2004', '「基本的な道具？」', '"Basic tools?"'),
        ('A', 'al_2008', '「ナイフやキリみたいな、切ったり穴を開けたりするものだけでも揃うと、やれることって増えるよね」', '"Even just having things that cut or make holes, like knives and awls, would let us do a lot more."'),
        ('H', 'al_2010', '「ふーん。　私、そういうのここに来るまで使ったことないから、イメージ湧かない」', '"Hmm. I\'d never used stuff like that before coming here, so I can\'t picture it."'),
        ('M', None, '「黒田は、家でトンカチひとつ握ったことないのかよ」', '"Kuroda, have you never even held a hammer at home?"'),
        ('H', 'al_2014', '「うっさいわね、ほっといてよ。　それで、その便利な道具は？」', '"Shut up, leave me alone. So, where are these handy tools?"'),
        ('M', None, '「それが、どこにもないんだよな」', '"That\'s the thing. There aren\'t any."'),
        ('H', 'al_2018', '「そんなに日常的によく使うものなら、ここのコテージにだってどこかに備え付けられてるんじゃないの？」', '"If they\'re that common, wouldn\'t this cottage have some lying around somewhere?"'),
        ('M', None, '「そうか……もう一度、コテージの中を探してみるかな」', '"Good point... Maybe I\'ll search the cottage again."'),
        ('H', 'al_2022', '「知らないけど。　ま、せいぜい頑張って探してみれば？」', '"Don\'t ask me. Well, knock yourself out looking."')]),
    ('04', 503, [   # slingshot
        ('M', None, '「俺が思うに、俺たちに必要なのは、遠くの獲物を狙える道具だと思うんだ」', '"If you ask me, what we need is something to hit prey from a distance."'),
        ('H', 'al_2034', '「そんなのどうするのよ」', '"And what would you do with that?"'),
        ('M', None, '「鳥とか、小さい動物を捕まえるんだよ。　ほら、あれだ……なんて言ったっけ」', '"Catch birds and small animals. You know, that thing... what\'s it called again?"'),
        ('H', 'al_2038', '「どんな形のものかわかんないんだから、名前がわかるわけないじゃない」', '"How would I know the name? I don\'t even know what it looks like."'),
        ('M', None, '「Ｙ字の枝にゴムを張って、石を飛ばすやつだよ」', '"The Y-shaped stick with a rubber band that shoots stones."'),
        ('H', 'al_2042', '「ああ、パチンコ」', '"Oh, a pachinko."'),
        ('A', 'al_2044', '「パチンコって、あの、日本にしかない賭け事の？」', '"Pachinko? You mean the gambling machines only Japan has?"'),
        ('H', 'al_2046', '「ううん、そっちじゃなくて、こう、ゴムを引っ張って打ち出すおもちゃがあるのよ」', '"No, not those. It\'s a toy where you pull back the rubber and shoot."'),
        ('A', 'al_2048', '「スリングショットみたいな？」', '"Like a slingshot?"'),
        ('M', None, '「そうそう、それだよ」', '"Yeah, that\'s it."'),
        ('A', 'al_2052', '「そっか、パチンコね。　遠くから狙えるから便利だよね」', '"I see, a slingshot. It\'s handy because you can aim from far away."'),
        ('M', None, '「本体は、普通は金属のパイプなんだけどな」', '"The frame\'s usually made of metal pipe, though."'),
        ('A', 'al_2056', '「パイプじゃなくて、木の枝でも代用できるんじゃないかな」', '"Couldn\'t a tree branch work instead of a pipe?"'),
        ('M', None, '「なるほど。　あとはゴムか……」', '"Good idea. Then all I need is rubber..."'),
        ('H', 'al_2060', '「そうなの？　このコテージを最初に掃除したとき、ビニールに入った太いゴム紐見たけど」', '"Really? When we first cleaned this cottage, I saw a thick rubber cord in a plastic bag."'),
        ('M', None, '「本当か！？　どこにやったんだよ」', '"Really?! Where did it go?"'),
        ('H', 'al_2064', '「知らない。　誰も注目してなかったし、最初の掃除の時に捨てちゃってるかもよ」', '"No idea. Nobody paid attention to it. It might\'ve been thrown out when we first cleaned."')]),
    ('05', 504, [   # bow (弓 is also a girl's name, Yumi)
        ('M', None, '「俺が思うに、俺たちに必要なのは、弓だと思うんだ」', '"If you ask me, what we need is a yumi."'),
        ('H', 'al_2074', '「伊藤の脳内彼女？」', '"Yumi? Is that your imaginary girlfriend, Itou?"'),
        ('M', None, '「違う！　弓矢の弓だよ！　狩りに使うんだ」', '"No! A yumi, a bow! As in bow and arrow! For hunting!"'),
        ('A', 'al_2078', '「あると、狩りの時にすっごく便利だね」', '"That\'d be really handy for hunting."'),
        ('H', 'al_2080', '「そうなの？」', '"Would it?"'),
        ('M', None, '「遠くから獲物を狙えるし、慣れれば誰でも使えるからな」', '"You can hit prey from far away, and anyone can use one once they get the hang of it."'),
        ('H', 'al_2084', '「なるほどね。　じゃあ作れば？」', '"I see. Then make one."'),
        ('M', None, '「簡単に言うなよ。　弦になるような丈夫な紐がないんだ」', '"Easy for you to say. We don\'t have any cord strong enough for the string."'),
        ('A', 'al_2088', '「弓のストリングになる紐なら、森の植物で代用できるかも」', '"For the bowstring, maybe some plant from the forest could work."'),
        ('M', None, '「本当か？」', '"Really?"'),
        ('A', 'al_2092', '「確証は無いけど、このジャングルなら……。　今度、調べておくね」', '"I\'m not sure, but in a jungle like this... I\'ll look into it next time."')]),
    ('11', 501, [   # axe
        ('M', None, '「俺が思うに、俺たちに必要なのは、斧だと思うんだ」', '"If you ask me, what we need is an axe."'),
        ('A', 'al_2242', '「斧は便利だよね」', '"An axe would be handy."'),
        ('H', 'al_2244', '「斧なんて何に使うのよ」', '"What would you even use an axe for?"'),
        ('M', None, '「そりゃ、いろいろだよ。　木を切ったり……とにかく、いろいろだ」', '"All kinds of things. Chopping trees, and... well, all kinds of things."'),
        ('H', 'al_2248', '「はいはい」', '"Sure, sure."'),
        ('A', 'al_2250', '「あのね、木を切ってきて薪を割ったり、柵を作るのにも使えるし、ここは木が多いから、あると何かにつけて使えるんだよ」', '"Well, you can cut trees, split firewood, build fences... There are so many trees here, it\'d come in handy for everything."'),
        ('H', 'al_2252', '「そっか。　伊藤のアホな説明聞いて、いらないかと思ったけど、それ聞いたら納得」', '"I see. After Itou\'s dumb explanation I thought we didn\'t need one, but put like that, it makes sense."'),
        ('M', None, '「悪かったな、アホで」', '"Sorry for being dumb."'),
        ('H', 'al_2256', '「薪割ったりするのに使うようなものなら、案外近くにありそうね」', '"If it\'s something people use to split firewood, it might be closer than you think."')]),
    ('15', 512, [   # fishing gear
        ('M', None, '「俺が思うに、俺たちに必要なのは、釣り道具だと思うんだ」', '"If you ask me, what we need is fishing gear."'),
        ('H', 'al_2332', '「確かに、海に囲まれてるんだから、釣りをしない手はないわね」', '"True, we\'re surrounded by ocean. It\'d be a waste not to fish."'),
        ('M', None, '「だろ？　黒田、釣り竿とか持ってないか？」', '"Right? Kuroda, you don\'t happen to have a fishing rod?"'),
        ('H', 'al_2336', '「持ってませーん」', '"Nope~."'),
        ('M', None, '「だよな……どこかにないかな」', '"Figured... I wonder if there\'s one around somewhere."'),
        ('H', 'al_2340', '「私らみたく遭難してるならともかく、ここに来て釣りをしない人もいないだろうから、探せばどこかにあるでしょ」', '"Unless they were castaways like us, nobody would come here and not fish. If you look, there\'s probably one somewhere."')]),
    ('16', 500, [   # kitchen knife
        ('M', None, '「俺が思うに、俺たちに必要なのは、刃物だと思うんだ」', '"If you ask me, what we need is a blade."'),
        ('H', 'al_2350', '「あんたがもてあそんだ女に手渡して、『ほら、ここをブスリとやってごらん』って、手ほどきでもするの？」', '"So you can hand it to one of the girls you toyed with and coach her, \'Go on, stab right here\'?"'),
        ('M', None, '「なんでそうなるんだよ！　俺が誰をもてあそんだって言うんだ」', '"How do you get that?! Who exactly have I toyed with?"'),
        ('H', 'al_2354', '「はいはい。　あんた、女の子たちに普段からどう言われてるか知らないから、そうやってシラを切れると思っちゃうのね」', '"Sure, sure. You don\'t know what the girls say about you, so you think you can play dumb."'),
        ('M', None, '「……と、とにかく！　包丁みたいな刃物があれば、料理だって楽になるだろ」', '"...A-anyway! If we had a blade, like a kitchen knife, cooking would be a lot easier."'),
        ('A', 'al_2358', '「でも、包丁はご飯作るときにすごく切実だよね」', '"Yeah, a kitchen knife really matters when you\'re cooking."'),
        ('A', 'al_2362', '「本格的にコテージの中を探さないといけないかもね」', '"Maybe we need to search the cottage properly."')]),
    ('17', 513, [   # good stones
        ('M', None, '「俺が思うに、俺たちに必要なのは、手頃な石だと思うんだ」', '"If you ask me, what we need are some good stones."'),
        ('H', 'al_2372', '「ああ、みんなにぶつけてほしいのね」', '"Oh, so you want everyone to throw them at you."'),
        ('M', None, '「なんでだよ！」', '"Why would I want that?!"'),
        ('H', 'al_2376', '「伊藤は存在自体が罪であり、罰を受けるべきだから」', '"Because Itou\'s very existence is a crime that deserves punishment."'),
        ('M', None, '「ひどい言われようだな……石を並べて、通りかかった船から見えるように、ＳＯＳの文字を作るんだよ」', '"That\'s harsh... I want to line up stones into an SOS so passing ships can see it."'),
        ('H', 'al_2380', '「そんなの無理じゃない？　目立つような石は頑張って拾えばいいとしても、船が見つかるとか超無理そう」', '"Isn\'t that hopeless? Even if we gather stones that stand out, a ship actually spotting it sounds super unlikely."'),
        ('M', None, '「やってみなきゃわからないだろ。　黒田も手伝ってくれよ」', '"You won\'t know unless you try. Give me a hand, Kuroda."'),
        ('H', 'al_2384', '「そんなことしたら、その石を投げつけてやるから」', '"If you make me, I\'ll throw those stones at you."')]),
]


def _rainy_hints():
    lines, blocks, checks = {}, [], []
    who = {'M': (1, 'ch00_07', 1), 'H': (7, 'ch06_00', 2), 'A': (9, 'ch08_00', 2)}
    for br, flag, rows in _HINTS:
        checks.append(f'if fl{flag} = 0\n\tjump rst_al018_{br}\nendif')
        body = [f'; ★復元：分岐{br}（省略されていたヒント）', f'*rst_al018_{br}', 'setchr 1,ch00_07,1,1,0,10']
        last = None
        for j, (sp, voice, jp, en) in enumerate(rows):
            key = f'h{br}_{j}'
            lines[key] = (jp, en)
            name, sprite, pos = who[sp]
            if sp != 'M' and sp != last:
                body.append(f'setchr 1,{sprite},{pos},{pos},0,10')
            body += [f'setname {name}'] + ([f'playvoice {voice}'] if voice else []) + [f'settext {{{key}}}', 'bwait']
            last = sp
        body.append('jump ev_al019_26')
        blocks.append('\n'.join(body))
    dispatch = ('if dcount > 0\n\tjump ev_al019_19\nendif\n'
                '; ★復元：省略されていたヒント分岐（道具・パチンコ・弓・斧・釣具・包丁・手ごろな石）\n'
                'if fl900 = 0\n\tjump rst_al018_skip\nendif\n' + '\n'.join(checks) + '\n*rst_al018_skip\n')
    return lines, [('if dcount > 0\n\tjump ev_al019_19\nendif\n', dispatch),
                   ('*ev_al019_26\n', '\n\n'.join(blocks) + '\n\n*ev_al019_26\n')]


_l, _p = _rainy_hints()
SCRIPTS['00Common/ev_al018.txt'] = {'lines': _l, 'patches': _p}

# ---------------------------------------------------------------------- food events: both girls together
# Each food crisis event (ev_al100-103) has an "X only" and a "Y only" version, picked by affection. The
# "both together" versions were recorded (fd_0314-fd_0496) but cut; "only" suggests they were for when one
# of the pair is gone. Restored: when both girls are alive, both come to tell Makoto. Makoto's lines are
# taken from the single versions, with a few bridging lines written for the second girl.
_FOOD = {   # file: (first girl (tag, setname, sprite, death flag), second girl, end label, compare line, rows)
    'ev_al100': (('sk', 2, 'ch01', 400), ('kt', 3, 'ch02', 401), 'ev_al100_02', 'if sk02 < kt02', [
        ('A', 'fd_0314', '「ねえ、誠。　ちょっと」', '"Hey, Makoto. Got a sec?"'),
        ('M', None, '「どうしたんだ？　言葉まで一緒になって」', '"What\'s up? Kotonoha\'s with you too."'),
        ('B', 'fd_0320', '「良くない状況なんです」', '"We\'re in a bad situation."'),
        ('M', None, '「そんな深刻な顔をして、良くない状況って……何があったの？」', '"With faces that serious... What do you mean, a bad situation? What happened?"'),
        ('B', 'fd_0324', '「食べ物が……ないんです」', '"There\'s no... food."'),
        ('M', None, '「えっ！？」', '"Huh?!"'),
        ('A', 'fd_0328', '「昨日までのごはんで、全部食べつくしちゃったみたい」', '"Looks like we ate everything we had with the meals up to yesterday."'),
        ('M', None, '「おいおい。　じゃあ、どうするんだよ！」', '"Whoa, whoa. Then what are we supposed to do?!"'),
        ('A', 'fd_0332', '「どうするって……それが分からないから、誠に相談してるんだよ」', '"What are we supposed to do... That\'s why we\'re asking you, Makoto, because we don\'t know."'),
        ('M', None, '「うっ。　そ、そうだな……じゃあ、今日はみんなで食料を集める日にしよう」', '"Ugh. R-right... Then today, let\'s make it a day where everyone gathers food."'),
        ('B', 'fd_0336', '「いいんですか？」', '"Is that all right?"'),
        ('M', None, '「ああ。　他のことをする予定だったやつも全部予定を変えて、全員で食べ物を集めればなんとかなるんじゃないか」', '"Yeah. If everyone who planned to do something else changes plans and we all gather food together, we should manage."'),
        ('A', 'fd_0340', '「うん。　そう思う」', '"Yeah. I think so too."'),
        ('M', None, '「よし。　それじゃ、みんなに声をかけてくる」', '"All right. I\'ll go tell everyone."'),
        ('N', None, 'こうして、今日は全員で食べ物を探す日になった。　予定は狂ったけど、仕方がない……。', 'And so, today became a day where everyone searched for food. It threw off our plans, but it couldn\'t be helped...')]),
    'ev_al101': (('kk', 4, 'ch03', 402), ('kr', 8, 'ch07', 406), 'ev_al101_02', 'if kk02 < kr02', [
        ('A', 'fd_0354', '「誠くぅん……」', '"Makoto-kuuun..."'),
        ('M', None, '「心ちゃんか。　可憐も、どうかしたのかい？」', '"Kokoro-chan. Karen too. What\'s wrong?"'),
        ('A', 'fd_0358', '「お腹すいた……」', '"I\'m hungry..."'),
        ('M', None, '「えぇっ！？　朝ごはんは？」', '"Whaat?! What about breakfast?"'),
        ('B', 'fd_0364', '「それが……昨日のごはんで、食べ物は全部食べつくしちゃったみたいなんですよ」', '"Well... it looks like we ate all the food at dinner yesterday."'),
        ('A', 'fd_0368', '「バナナ一本もなかったよ……」', '"There wasn\'t even a single banana..."'),
        ('M', None, '「はぁ……前も食べ尽くして一日無駄にして食料集めをしたっていうのに、何やってんだろうな」', '"Sigh... We already ran out once before and wasted a whole day gathering food. What are we doing?"'),
        ('A', 'fd_0372', '「ご、ごめんなさい」', '"I-I\'m sorry."'),
        ('B', 'fd_0376', '「先輩、ごめんなさぁい……」', '"Senpai, I\'m sorryyy..."'),
        ('M', None, '「わーっ！　二人とも泣くなって！　二人のせいじゃないってば！」', '"Whoa! Don\'t cry, you two! It\'s not your fault!"'),
        ('B', 'fd_0380', '「うぅ……そうですか？」', '"Uuu... Really?"'),
        ('M', None, '「ああ。　誰かのせいとかじゃないよ。　覚悟を決めて、全員でまた食料集めをしよう。　みんなに声をかけてきて」', '"Yeah. It\'s not anyone\'s fault. Let\'s bite the bullet and all gather food again. Go tell everyone."'),
        ('A', 'fd_0384', '「うん」', '"Okay."'),
        ('B', 'fd_0388', '「伝えてきまーす」', '"I\'ll go tell them~"'),
        ('N', None, 'こうして、また俺たちは一日かけて全員で食べ物を探すこととなった。', 'And so, once again we spent a whole day with everyone searching for food.'),
        ('N', None, '何やってるんだろうな……はぁ。', 'What are we doing... sigh.')]),
    'ev_al102': (('hk', 7, 'ch06', 405), ('st', 5, 'ch04', 403), 'ev_al102_02', 'if hk02 < st02', [
        ('A', 'fd_0404', '「ちょっと、伊藤……」', '"Hey, Itou..."'),
        ('M', None, '「ん？　どうした、黒田。　清浦まで暗い顔して、変なものでも食ったか？」', '"Hm? What\'s up, Kuroda? You and Kiyoura both look gloomy. Eat something weird?"'),
        ('A', 'fd_0408', '「食べてないわよ！」', '"We did NOT!"'),
        ('M', None, '「な、なんだよ。　そんなにムキになることないだろ」', '"Wh-what? No need to get so worked up."'),
        ('A', 'fd_0412', '「変なものどころか……何もないのよ」', '"Forget something weird... there\'s nothing at all."'),
        ('M', None, '「は？　何を言ってるんだ」', '"Huh? What are you talking about?"'),
        ('B', 'fd_0418', '「ごはんのストック、ゼロ」', '"Food stock: zero."'),
        ('M', None, '「そんな……だって、前もその前も食料切らせて、全員で食べ物探しをしただろ。　まさかそんな……」', '"No way... We ran out last time and the time before, and everyone went looking for food. You can\'t be serious..."'),
        ('B', 'fd_0422', '「マジです」', '"Dead serious."'),
        ('A', 'fd_0426', '「伊藤……どうしよう……」', '"Itou... what do we do..."'),
        ('M', None, '「ぐぐ……」', '"Nghhh..."'),
        ('B', 'fd_0430', '「伊藤？」', '"Itou?"'),
        ('M', None, '「あーもうっ！！　仕方ないだろ！　今日は全員全部の予定キャンセルな！　今日は全員で食べ物探し！　いいな！」', '"Argh!! Can\'t be helped! Everyone\'s plans are canceled today! Today everyone searches for food! Got it?!"'),
        ('B', 'fd_0436', '「らじゃー」', '"Roger."'),
        ('A', 'fd_0440', '「みんなにも言って来るね」', '"I\'ll go tell everyone."'),
        ('N', None, 'こうして、またまた俺たちは一日かけて全員で食べ物を探す日を費やすこととなった。', 'And so, yet again, we spent a whole day with everyone searching for food.'),
        ('N', None, '三度目だぞ……どうかしてる。　そう思うが、空きっ腹はどうしようもないのだった……。', 'That\'s the third time... We\'re out of our minds. Or so I think, but there\'s nothing you can do about an empty stomach...')]),
    'ev_al103': (('ot', 6, 'ch05', 404), ('ai', 9, 'ch08', 407), 'ev_al103_02', 'if ot02 < ai02', [
        ('A', 'fd_0456', '「伊藤……ちょっと話があるんだけど」', '"Itou... can we talk?"'),
        ('M', None, '「なんだよ。　朝飯食ったら、今日も予定をいっぱいこなすからな。　のんびり話をしてる暇なんてないぞ」', '"What? After breakfast we\'ve got a full schedule again today. No time to sit around chatting."'),
        ('A', 'fd_0460', '「その……朝ごはんのことなんだ」', '"Um... it\'s about breakfast."'),
        ('M', None, '「おいおい。　また食べ尽くして、もうありませんとか言うつもりじゃないだろうな」', '"Whoa, whoa. Don\'t tell me we ate everything again and there\'s nothing left."'),
        ('A', 'fd_0464', '「……」', '"..."'),
        ('M', None, '「お、おい。　まさか……」', '"H-hey. Don\'t tell me..."'),
        ('A', 'fd_0468', '「ないの……全く」', '"There\'s none... at all."'),
        ('M', None, '「うわ……またやっちまったのか……俺たちは」', '"Ugh... We did it again..."'),
        ('A', 'fd_0472', '「うん……ごめんね……」', '"Yeah... I\'m sorry..."'),
        ('M', None, '「いや、加藤のせいじゃないし。　えーと……何度目だ、ひのふのみの……４度目だぞ、もう俺らみんながおかしいとしか思えないよ」', '"No, it\'s not your fault, Katou. Let\'s see... how many times now, one, two, three... That\'s the fourth time. I can only think we\'ve all lost our minds."'),
        ('A', 'fd_0476', '「そうなのかな……」', '"You think so..."'),
        ('B', 'fd_0480', '「加藤さん？　みんなが朝ごはんを……って、あれ？　伊藤も……」', '"Katou-san? Everyone\'s waiting for breakfast... huh? Itou too..."'),
        ('M', None, '「山県、みんなを集めてくれ」', '"Yamagata, gather everyone."'),
        ('B', 'fd_0484', '「朝ごはんの後にしたほうがいいと思うな。　みんなお腹すかせて、不機嫌になってきてるみたいで……」', '"I think it\'d be better after breakfast. Everyone\'s hungry and getting cranky..."'),
        ('M', None, '「そりゃお腹すかせるさ。　だって、食べ物の備蓄がここにはないんだ」', '"Of course they\'re hungry. There\'s no food stockpile here."'),
        ('B', 'fd_0488', '「えっ！？　それって……」', '"Huh?! You mean..."'),
        ('M', None, '「ああ。　全員集めて、これから朝ごはんも含めて、当座の食料を探すための一日費やすことに決めた」', '"Yeah. I\'ve decided we\'ll gather everyone and spend the day finding enough food to get by, starting with breakfast."'),
        ('B', 'fd_0492', '「わ、わかったよ……みんなにも、そう言うね」', '"O-okay... I\'ll tell everyone."'),
        ('A', 'fd_0496', '「私も、行って来る！」', '"I\'ll go too!"'),
        ('M', None, '「そうだな。　手分けして呼び戻して、早く食料集めを始められたほうがいいもんな。　頼むよ」', '"Right. If we split up to call them back, we can start gathering food sooner. Thanks."'),
        ('N', None, 'こうして、俺達は４度目の食料収集日を設けることとなった。', 'And so, we had our fourth food-gathering day.'),
        ('N', None, 'こんなことばかりしていたら、俺達は一生かかっても島を出られない気がする。', 'If we keep doing this, I feel like we\'ll never get off this island in our whole lives.'),
        ('N', None, 'それどころか……食べ物もないんじゃ、このまま過ごすこともできないんじゃないか。', 'Not only that... with no food, we might not even survive.'),
        ('N', None, '俺が思っている以上に、マズい状況なのかもしれないな……これは。', 'This might be a worse situation than I think...')]),
}


def _food_both(name, a, b, end, compare, rows):
    lines = {}
    body = [f'; ★復元：二人そろって知らせに来る（{name}）', f'*rst_{name}_both', 'setchr 1,ch00_00,1,1,0,10']
    last, shown = None, set()
    for j, (sp, voice, jp, en) in enumerate(rows):
        key = f'both{j}'
        lines[key] = (jp, en)
        if sp == 'N' and last != 'N':
            body += ['delchr 3,1,10,2,10,3,10', 'setbg bg000,fade,1,30']
        if sp in 'AB':
            tag, who, sprite, _ = a if sp == 'A' else b
            if sp not in shown:   # two people: Makoto 1, girl 2. Three (as in ev_kk002): left 3, centre 0, right 4
                if sp == 'A' and 'B' not in shown:
                    body.append(f'setchr 1,{sprite}_00,2,2,0,10')
                else:
                    body += [f'setchr 2,ch00_00,1,0,0,10,{a[2]}_00,2,4,0,10', f'setchr 1,{b[2]}_00,3,3,0,10']
                shown.add(sp)
            body += [f'setname {who}', f'playvoice {voice}']
        else:
            body.append('setname 1')
        body += [f'settext {{{key}}}', 'bwait']
        last = sp
    body.append(f'jump {end}')
    check = (f'; ★復元：二人とも生きていれば、二人そろって知らせに来る\n'
             f'if fl900 = 0\n\tjump rst_{name}_skip\nendif\nif fl{a[3]} = 1\n\tjump rst_{name}_skip\nendif\n'
             f'if fl{b[3]} = 1\n\tjump rst_{name}_skip\nendif\njump rst_{name}_both\n*rst_{name}_skip\n')
    return {'lines': lines, 'patches': [
        (f'{compare}\n', check + f'{compare}\n'),
        (f'*{end}\n', f'jump {end}\n\n' + '\n'.join(body) + f'\n\n*{end}\n')]}


for _n, (_a, _b, _end, _cmp, _rows) in _FOOD.items():
    SCRIPTS[f'00Common/{_n}.txt'] = _food_both(_n, _a, _b, _end, _cmp, _rows)

# ---------------------------------------------------------------------- the rescue ship: a lookout over two days
# ev_kk016 / ev_kr016 (the rescue ship is sighted from the cape) were written as a lookout you kept over
# several days: Kokoro's version is headed "心のみ（初回）" ("first time"), and the voice bank holds, cut
# out of the scene's voice-id gaps, a first day on which nothing comes and the girl gets bored (kk_3532-3560,
# kr_3421-3454, kk_3332-3383 for the version with both of them) and a next day on which she comes back
# (kk_3471-3483, kr_3352-3368). The shipped game joins the first day straight to the sighting. Restored:
# day one ends with no ship, and the sighting happens the next day. Makoto's lines in between are written.
# Not used: kk_3544 / kr_3435 ("お姉も"?; unclear what they answer).
_LOOKOUT_BOTH = [   # Karen (8) and Kokoro (4) together; Karen's lines sit in the kk_ bank
    (8, 'kk_3332', '「うーん……先輩」', '"Mmm... Senpai."'),
    (1, None, '「どうした、可憐？」', '"What\'s up, Karen?"'),
    (8, 'kk_3336', '「ただ海を見てるのなんて退屈です」', '"Just staring at the sea is boring."'),
    (1, None, '「遊びに来てるんじゃないんだぞ。　見張りなんだから、退屈なのは当たり前だろ」', '"We\'re not here to have fun. We\'re keeping watch. Of course it\'s boring."'),
    (8, 'kk_3340', '「そうじゃなくて、可憐は先輩と遊びたいんです」', '"That\'s not it. Karen wants to play with you, Senpai."'),
    (4, 'kk_3346', '「んー……」', '"Mmmm..."'),
    (1, None, '「遊ぶって……こんな崖の上で、何して遊ぶんだよ」', '"Play? What are we supposed to play up on a cliff?"'),
    (8, 'kk_3353', '「ちょっとした火遊び？」', '"A little playing with fire?"'),
    (1, None, '「ぶっ！？　な、な、何言ってんだよ！」', '"Pfft?! Wh-wh-what are you saying?!"'),
    (8, 'kk_3357', '「ふひひ。　先輩、大慌てです」', '"Hehehe. Senpai\'s all flustered."'),
    (1, None, '「からかうなって……。　はぁ、今日はもう船も来そうにないな。　暗くなる前に戻ろう」', '"Quit teasing me... Sigh. Doesn\'t look like any ship\'s coming today. Let\'s head back before it gets dark."'),
    (4, 'kk_3363', '「え、もういいの？」', '"Huh, we\'re done?"'),
    (1, None, '「日が暮れてくると、崖の上は足元が見えなくなって危ないんだ」', '"Once the sun goes down, you can\'t see your footing up here. It\'s dangerous."'),
    (4, 'kk_3367', '「そうなの？」', '"Really?"'),
    (1, None, '「ああ。　足を滑らせたら、真っ逆さまに海まで落ちちゃうからね」', '"Yeah. If you slip, you\'ll fall headfirst all the way down to the sea."'),
    (4, 'kk_3371', '「そうなんだ。　それ、怖い」', '"I see. That\'s scary."'),
    (1, None, '「それに、今日はなんだか、どっと疲れたよ……」', '"Besides, I\'m worn out for some reason today..."'),
    (4, 'kk_3375', '「疲れることがあったの？」', '"Did something tiring happen?"'),
    (1, None, '「誰かさんに、からかわれたからな」', '"A certain someone kept teasing me."'),
    (8, 'kk_3379', '「もう、先輩、失礼です」', '"Geez, Senpai, how rude."'),
    (1, None, '「はいはい。　また明日来よう」', '"Yeah, yeah. Let\'s come back tomorrow."'),
    (8, 'kk_3383', '「ちぇっ」', '"Tch."'),
    ('day', None, None, None),
    (1, None, 'その日、船は現れなかった。', 'That day, no ship appeared.'),
    (1, None, '翌日。　俺たちは三人で、再び岬の上から海を見張っていた。', 'The next day, the three of us were back on the cape, watching the sea.'),
]
_LOOKOUT_KK = [
    (4, 'kk_3532', '「ふぅ……誠くん」', '"Phew... Makoto-kun."'),
    (1, None, '「ん？　どうしたんだい？」', '"Hm? What\'s wrong?"'),
    (4, 'kk_3536', '「ただ海を見てるのなんて、意外と退屈」', '"Just watching the sea is more boring than I thought."'),
    (1, None, '「退屈なら、先にコテージに戻っていいよ」', '"If you\'re bored, you can head back to the cottage first."'),
    (4, 'kk_3540', '「誠くんを置いていけないよー」', '"I can\'t leave you behind, Makoto-kun!"'),
    (1, None, '「はは、ありがとう。　……でも、今日はもう船は来そうにないな。　そろそろ帰ろうか」', '"Haha, thanks. ...But it doesn\'t look like any ship\'s coming today. Shall we head back?"'),
    (4, 'kk_3548', '「ん？　もういいの？」', '"Hm? We\'re done?"'),
    (1, None, '「日が暮れてくると、崖の上は足元が見えなくなって危ないんだ」', '"Once the sun goes down, you can\'t see your footing up here. It\'s dangerous."'),
    (4, 'kk_3552', '「そうなの？」', '"Really?"'),
    (1, None, '「ああ。　足を滑らせたら、真っ逆さまに海まで落ちちゃうからね」', '"Yeah. If you slip, you\'ll fall headfirst all the way down to the sea."'),
    (4, 'kk_3556', '「そうなんだ……それって怖いね」', '"I see... That\'s scary."'),
    (1, None, '「だから、続きはまた明日にしよう」', '"So let\'s pick this up again tomorrow."'),
    (4, 'kk_3560', '「わかった」', '"Okay."'),
    ('day', None, None, None),
    (1, None, 'その日、船は現れなかった。', 'That day, no ship appeared.'),
    (1, None, '翌日。　俺は再び、岬の上から海を見張っていた。', 'The next day, I was back on the cape, watching the sea.'),
    (4, 'kk_3471', '「誠くーん！」', '"Makoto-kuuun!"'),
    (1, None, '「心ちゃん。　今日も来てくれたのかい」', '"Kokoro-chan. You came again today?"'),
    (4, 'kk_3475', '「また来ちゃったのだー」', '"I came agaaain!"'),
    (1, None, '「今日は、ちゃんと見張りしてくれよ？」', '"Keep a proper lookout today, okay?"'),
    (4, 'kk_3479', '「するよ。　今日こそ見つけようね」', '"I will. Let\'s find it today for sure."'),
    (1, None, '「うん。　……でも、そう簡単に船が通るとは限らないからな」', '"Yeah. ...But there\'s no telling if a ship will even pass by."'),
    (4, 'kk_3483', '「それでも祈ろう。　助けは来るって」', '"Let\'s pray anyway. That help will come."'),
    (1, None, '「……そうだな」', '"...You\'re right."'),
]
_LOOKOUT_KR = [
    (8, 'kr_3421', '「うーん……先輩」', '"Mmm... Senpai."'),
    (1, None, '「どうした？」', '"What is it?"'),
    (8, 'kr_3425', '「ただ海を見てるのなんて退屈です」', '"Just staring at the sea is boring."'),
    (1, None, '「遊びに来てるんじゃないんだぞ。　船を見張ってるんだから、退屈なのは当たり前だろ」', '"We\'re not here to have fun. We\'re watching for ships. Of course it\'s boring."'),
    (8, 'kr_3429', '「そうじゃなくて、可憐は先輩と遊びたいんです」', '"That\'s not it. Karen wants to play with you, Senpai."'),
    (1, None, '「遊ぶって……こんな崖の上で、何して遊ぶんだよ」', '"Play? What are we supposed to play up on a cliff?"'),
    (8, 'kr_3442', '「ちょっとした火遊び？」', '"A little playing with fire?"'),
    (1, None, '「ぶっ！？　な、な、何言ってんだよ！」', '"Pfft?! Wh-wh-what are you saying?!"'),
    (8, 'kr_3446', '「先輩、大慌てです」', '"Senpai\'s all flustered."'),
    (1, None, '「からかうなって……。　はぁ、今日はもう船も来そうにないな。　暗くなる前に戻るぞ」', '"Quit teasing me... Sigh. Doesn\'t look like any ship\'s coming today. We\'re heading back before it gets dark."'),
    (8, 'kr_3450', '「えー、もうちょっといましょうよー」', '"Awww, let\'s stay a little longer."'),
    (1, None, '「だーめ。　また明日来ればいいだろ」', '"Nope. We can come back tomorrow."'),
    (8, 'kr_3454', '「ちぇー」', '"Hmph."'),
    ('day', None, None, None),
    (1, None, 'その日、船は現れなかった。', 'That day, no ship appeared.'),
    (1, None, '翌日。　俺は再び、岬の上から海を見張っていた。', 'The next day, I was back on the cape, watching the sea.'),
    (8, 'kr_3352', '「先輩！」', '"Senpai!"'),
    (1, None, '「可憐？　なんだ、今日も来たのか」', '"Karen? What, you came again today?"'),
    (8, 'kr_3356', '「えへへ。　また来ちゃいました」', '"Ehehe. I came again."'),
    (1, None, '「今日も退屈だって騒ぐつもりか？」', '"Planning to complain about being bored again?"'),
    (8, 'kr_3360', '「どうしましょうかね？」', '"Hmm, should I?"'),
    (1, None, '「おい。　邪魔するなら追い返すからな」', '"Hey. If you get in the way, I\'m sending you back."'),
    (8, 'kr_3364', '「わあ、しませんよ。　今日こそ、見つけますからね」', '"Wah, I won\'t! Today we\'ll find it for sure."'),
    (1, None, '「すごい自信だな」', '"You sound awfully sure of yourself."'),
    (8, 'kr_3368', '「可憐は幸運の女神なのです！」', '"Karen is a goddess of good luck!"'),
    (1, None, '「幸運の女神ね……本当にそうだといいんだけどな」', '"A goddess of good luck, huh... I sure hope so."'),
]


def _lookout(tag, rows, cg):
    """Day one ends, the screen goes black for the "next day" narration, then the lookout picture returns."""
    lines, body = {}, ['; ★復元：見張り一日目（船は来ない）→翌日', f'if {FLAG} = 0', f'\tjump rst_{tag}_skip', 'endif']
    day = next(i for i, r in enumerate(rows) if r[0] == 'day')
    back = day + 1                       # first row after the narration
    while back < len(rows) and rows[back][0] == 1 and rows[back][1] is None:
        back += 1
    for j, (who, voice, jp, en) in enumerate(rows):
        if j == day:
            body += ['setbg bg000,fade,1,30', 'wait 30']
            continue
        if j == back:
            body.append(f'setbg {cg},fade,1,30')
        key = f'{tag}{j}'
        lines[key] = (jp, en)
        body += [f'setname {who}'] + ([f'playvoice {voice}'] if voice else []) + [f'settext {{{key}}}', 'bwait']
    if back == len(rows):
        body.append(f'setbg {cg},fade,1,30')
    return lines, '\n'.join(body) + f'\n*rst_{tag}_skip\n'


def _lookout_entry(sites):
    lines, patches = {}, []
    for anchor, tag, rows, cg in sites:
        l, block = _lookout(tag, rows, cg)
        lines.update(l)
        patches.append((anchor, anchor + block))
    return {'lines': lines, 'patches': patches}


_A46 = 'setname 1\nsettext 46\nbwait\n'
_A97 = 'setname 1\nsettext 97\nbwait\n'
SCRIPTS['03KK/ev_kk016.txt'] = _lookout_entry([(_A46, 'lkb', _LOOKOUT_BOTH, 'cg495'), (_A97, 'lkk', _LOOKOUT_KK, 'cg493')])
SCRIPTS['07KR/ev_kr016.txt'] = _lookout_entry([(_A46, 'lkb', _LOOKOUT_BOTH, 'cg495'), (_A97, 'lkr', _LOOKOUT_KR, 'cg490')])

# ---------------------------------------------------------------------- Rainy Day 3: Ai's lines and the boat
# Gun hint: "山形のセリフ:L17「えっ！」 これを削除し、愛を会話に参加させないように修正" (Ai's lines 17 and 19
# were removed to keep her out of the talk; al_2114/al_2118). Signpost hint: line 179 commented out (al_2559).
# Branch 20 "壊れたボート がない" and its route branches 29 (Otome/Ai start, fl557), 30 (Kokoro/Karen start,
# fl555), 31 (others) plus merge 02 were omitted; Ai's and Hikari's lines survive (al_2577-al_2629,
# al_2785/al_2789). Makoto's lines are written. Not restored: branch 34 (Ai found the broken boat: no event
# for that exists) and branch 36 (a sunny-day version of this talk: nothing triggers it).
_al018 = SCRIPTS['00Common/ev_al018.txt']
_al018['uncomment'] = [179]
_al018['patches'] += [
    ('setname 1\nsettext 16\nbwait\n',
     'setname 1\nsettext 16\nbwait\nif fl900 = 1\n\tsetchr 1,ch08_05,2,2,0,10\n\tsetname 9\n\tplayvoice al_2114\n\tsettext 17\n\tbwait\nendif\n'),
    ('playvoice al_2116\nsettext 18\nbwait\n',
     'playvoice al_2116\nsettext 18\nbwait\nif fl900 = 1\n\tsetchr 1,ch08_06,2,2,0,10\n\tsetname 9\n\tplayvoice al_2118\n\tsettext 19\n\tbwait\nendif\n'),
]
_BOAT = {
    '20': [('M', None, '「俺が思うに、俺たちに必要なのは、ボートだと思うんだ」', '"If you ask me, what we need is a boat."')],
    '29': [
        ('A', 'al_2577', '「船から運び出したゴムボートなら、空気を抜いて、ここのコテージにしまってあるけど……」', '"There\'s the rubber boat we brought off the ship. It\'s deflated and stored here in the cottage..."'),
        ('H', 'al_2579', '「あれ？　ってことは、そのゴムボートに乗って海に漕ぎ出せば、島から出られるんじゃない？」', '"Huh? So if we row out to sea in that rubber boat, can\'t we get off the island?"'),
        ('M', None, '「じゃあ、黒田が一人で漕ぎ出して、助けを呼んできてくれよ」', '"Then you row out alone and bring back help, Kuroda."'),
        ('H', 'al_2583', '「それはやだ」', '"No way."'),
        ('A', 'al_2585', '「あのゴムボートは一応６人乗りだけど、ああいう救命ボートの定員って、すぐに救助されることを想定した数だし」', '"That rubber boat technically seats six, but a lifeboat\'s capacity assumes you\'ll be rescued quickly."'),
        ('H', 'al_2587', '「そうなの？」', '"Really?"'),
        ('A', 'al_2589', '「遭難して漂流した人の話なんかだと、そのくらいのボートでも、長い航海だと一人か二人でも手狭だろうって」', '"From what castaways who drifted at sea say, on a long voyage even a boat that size is cramped for just one or two people."'),
        ('H', 'al_2591', '「ええー、でも長い航海って……あ、そうか。　この島がどこで、どう行けば船や別の島があるか、わかんないのか」', '"Ehh, but a long voyage... Oh, right. We don\'t know where this island is, or which way there\'d be ships or other islands."'),
        ('M', None, '「今頃気づいたのか」', '"You only just realized?"'),
        ('H', 'al_2595', '「ふん、最初からわかってたわよ」', '"Hmph, I knew that from the start."'),
        ('M', None, '「あてもなく漕ぎ出すのは危険すぎる、か……。　ゴムボートは、いざという時のために取っておこう」', '"Rowing out with nowhere to go is too dangerous, huh... Let\'s save the rubber boat for when we really need it."')],
    '30': [
        ('A', 'al_2603', '「伊藤が乗ってきたゴムボートなら、空気を抜いて、ここのコテージにしまってあるけど」', '"There\'s the rubber boat you came on, Itou. It\'s deflated and stored here in the cottage."'),
        ('H', 'al_2605', '「ああ。　逃げ出すついでに、ちっちゃい子をたぶらかしたときに使ってたやつ」', '"Oh, the one you used to sweet-talk little girls while you were running away."'),
        ('M', None, '「人聞きの悪いこと言うな！　心ちゃんと可憐を助けたんだよ！」', '"Don\'t make it sound like that! I was rescuing Kokoro-chan and Karen!"'),
        ('M', None, '「……でも、あのゴムボートじゃ小さすぎる。　この島がどこかもわからないのに、あれで沖へ出るのは無理だ」', '"...But that rubber boat\'s too small. We don\'t even know where this island is. We can\'t head out to sea in that."')],
    '31': [
        ('A', 'al_2613', '「せめて、ボートでもあればね」', '"If only we at least had a boat."'),
        ('M', None, '「なければ、作ればいい。　いかだを組むのはどうだ？」', '"If we don\'t have one, we make one. How about building a raft?"'),
        ('H', 'al_2617', '「なんだ。　じゃあ、それでみんなで脱出できるじゃないの」', '"Oh. Then we can all escape on that, can\'t we?"'),
        ('M', None, '「いかだで全員は無理だよ。　誰かが助けを呼びに行くんだ。　……黒田、行ってくれるか？」', '"A raft can\'t carry everyone. Someone has to go for help. ...Kuroda, would you go?"'),
        ('H', 'al_2621', '「いやー、私、船酔いに弱くって」', '"Ahh, I get seasick really easily."'),
        ('M', None, '「じゃあ、黒田は島に置いていくしかないな」', '"Then I guess we\'ll have to leave you on the island."'),
        ('H', 'al_2625', '「やめてよね、ほんとに！」', '"Don\'t you dare, seriously!"'),
        ('M', None, '「冗談だって。　でも、いかだを作るなら、まずは材料集めからだな」', '"I\'m kidding. But if we\'re building a raft, we\'d have to start by gathering materials."'),
        ('H', 'al_2629', '「頑張りなさいよ」', '"Good luck with that."'),
        ('M', None, '「手伝う気ゼロかよ……」', '"Zero interest in helping, huh..."')],
    'j2': [
        ('M', None, '「どこかに、もっとちゃんとした船でも流れ着いてたらいいんだけどな」', '"I wish a proper boat had washed up somewhere."'),
        ('H', 'al_2785', '「確かにね」', '"True."'),
        ('A', 'al_2789', '「まだ、島全体を歩き回ったわけじゃないから、どこかに漂着しているのかもしれないね」', '"We haven\'t walked the whole island yet, so maybe something has drifted ashore somewhere."'),
        ('M', None, '「そうだな。　晴れたら、海岸の方も探してみるか」', '"Right. When it clears up, maybe I\'ll search along the coast."')],
}
_WHO = {'M': (1, 'ch00_07', 1), 'H': (7, 'ch06_00', 2), 'A': (9, 'ch08_00', 2)}


def _boat_blocks():
    out = []
    for br, rows in _BOAT.items():
        body = [f'; ★復元：{"合流０２" if br == "j2" else "分岐" + br}（省略されていたボートの話）', f'*rst_al018_{br}']
        if br == '20':
            body.append('setchr 1,ch00_07,1,1,0,10')
        last = None
        for j, (sp, voice, jp, en) in enumerate(rows):
            key = f'b{br}_{j}'
            _al018['lines'][key] = (jp, en)
            name, sprite, pos = _WHO[sp]
            if sp != 'M' and sp != last:
                body.append(f'setchr 1,{sprite},{pos},{pos},0,10')
            body += [f'setname {name}'] + ([f'playvoice {voice}'] if voice else []) + [f'settext {{{key}}}', 'bwait']
            last = sp
        if br == '20':
            body += ['if fl557 = 1', '\tjump rst_al018_29', 'endif', 'if fl555 = 1', '\tjump rst_al018_30', 'endif',
                     'jump rst_al018_31']
        else:
            body.append('jump ev_al019_26' if br == 'j2' else 'jump rst_al018_j2')
        out.append('\n'.join(body))
    return '\n\n'.join(out)


_al018['patches'] += [
    ('if fl513 = 0\n\tjump rst_al018_17\nendif\n', 'if fl513 = 0\n\tjump rst_al018_17\nendif\nif fl516 = 0\n\tjump rst_al018_20\nendif\n'),
    ('\n*ev_al019_26\n', '\n' + _boat_blocks() + '\n\n*ev_al019_26\n'),
]
